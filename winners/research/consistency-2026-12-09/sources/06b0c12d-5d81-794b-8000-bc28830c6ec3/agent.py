from __future__ import annotations
import json
import math
import re
import time
from typing import Any
from src.agent.proxy_client import ProxyClient
LIGHT = 'anthropic/claude-haiku-5.5'
HEAVY = 'anthropic/claude-sonnet-5.5'
SPARE = 'openai/gpt-6-luna'
LOOP_CALLS = 42
LOOP_TOKENS = 8000
ALL_CALLS = 60
SPEND_SOFT = 0.036
SPEND_HARD = 0.054
HEAVY_ROOM = 0.015
SPEND_STRETCH = (0.008, 0.014)
ROW_CHARS = 240
LIGHT_LINE = 0.066
RESCUE_LINE = 0.062
RESCUE_CALLS = 6
RESCUE_STEPS = 4
RESCUE_ROOM = 30.0
RESCUE_NOTE = '[Cairn] The spending line for this episode is reached and the cart is still empty. With the few calls left, put in the cart the best listing already found that meets every requirement (open one first only if none was read) and check out. If nothing found so far can meet the requirements, search once more; end without a purchase only when nothing in the store can fit.'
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
READ_AGREE = 0.75
READ_ROOM = 8.0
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
SWEEP_BIG = 60
BIG_OPENS = 2
SWEEP_SPARE = 20
SWEEP_SEARCHES = 2
SWEEP_PAGES = 2
SWEEP_ROWS = (7, 48)
LABEL_SHARE = 0.4
SWEEP_KEEP = 6
SWEEP_OVER = 2
PAGE_REACH = 3
LEAD_OPENS = 2
LEAD_ITEM = 4
LEAD_TOP = 2
SWAP_SHOW = 6
LEAD_KEEP = 4
SERIES_PINNED = 2
SERIES_PAGES = 6
CODE_SEARCHES = 2
CODE_PAGES = 2
REFUSED_NOTE = '[Cairn] The store refused this checkout: no order was placed and the episode goes on, whatever other fields of the result say. Apply what the note says, fix the cart if it needs it, and check out again.'
CONDITION = '\\b(?:if|unless|whenever|provided)\\b'
OPEN_NOT = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\\b'
SHORT_KEEP = 8
SPELL_TRIES = 2
SPELL_KEEP = 8
AUDIT_LACKING = 20
SET_SHOWN = 2
STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
HUNT_WHOLE = 49
HUNT_GRACE = 25.0
HUNT_VALUE_CHARS = 30
HUNT_CHOICES = 3
UNIT_VALUE = '(\\d[\\d.]*)\\s*([a-z]{2,4})'
ASK_WORDS = '\\b(?:one|each|single|first|time|many|much|several|list|once|separate\\w*|split|short\\w*|questions?|ask\\w*|turn|lot|too|all)\\b'
HUNT_ROUNDS = 2
HUNT_KEEP = 10
BELOW_ROUNDS = 2
DRY_SEARCHES = 3
DRY_NOTES = 2
HUNT_IDLE = 4
HUNT_PAGE_NEW = 5
HUNT_FIT_WORDS = 4
HUNT_CHEAP_ROWS = 2
HUNT_CHEAP_WORDS = 3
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
LAST_PAGE_ROOM = 6
LINK_PAGES = 2
CHEAPER_OPENS = 3
CHEAP_END_OPENS = 5
PAGE_CHEAP = 5
PAGE_CHEAP_ONE = 1
END_READS = 2
END_ROOM = 14
DEAR_SHARE = 2 / 3
DEAR_ROOM = 12
SOLD_PEERS = 2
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
RETELL_FROM = 4
LIST_SIZE = 3
LIST_MIXED = 3
LIST_STEPS = (2, 2)
LIST_STEPS_MIXED = (2, 2)
LIST_STEPS_MANY = (2, 2, 1)
LIST_CAP = 2
WIDE_LAST = 3
PLAN_DEPTH = 6
LIST_FRESH = 2
ASK_TRIES = 8
GROUP_LABELS = 1
CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to)(?:_|$)'
CAP_NOT = 'result|row|page|count|size|num|item|step'
CAP_PRICED = 'price|cost|budget|spend|money|amount'
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
PAGE_ARG = '(?:^|_)(?:page|pg|offset|cursor|token|next|after|resume|skip|index)(?:_|$)'
CAP_LONE = '(?:^|_)(?:most|upper|highest|ceil\\w*)(?:_|$)'
COUNT_SAYS = '\\b(?:how many|number of|count of|amount of)\\b[^.;]{0,20}\\b(?:results?|rows?|items?|listings?|records?|entries|matches|hits)\\b|\\b(?:results?|rows?|items?|listings?|records?|entries|matches|hits)\\s+(?:to\\s+)?(?:return|show|list)\\b|\\bper page\\b|\\bpage size\\b'
CAP_SOFT = '(?:^|_)(?:most|limit|upper|top|highest|ceil\\w*)(?:_|$)'
CAP_SAYS = '\\b(?:max(?:imum)?|at most|up to|no more than|ceiling|cap|limit|upper|below|under)\\b[^.;]{0,40}\\b(?:price|cost|amount|spend)|\\b(?:price|cost|amount)\\b[^.;]{0,40}\\b(?:max(?:imum)?|at most|up to|no more than|ceiling|cap|limit|upper|below|under)\\b'
EARLY_TRAILS = 6
CHAIN_SEARCHES = 6
EARLY_OPENS = 12
CAP_CHANCE = 0.05
WALK_ROOM = 10
WALK_CALLS = 4
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'
LIST_MODE = 'field|filter|facet|brows|categor|list|structured'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\']{1,12}'
FLOOR = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + AMOUNT + ')\\s*$'
CEIL = '\\b(?:at most|no (?:more|greater|larger|higher) than|up to|max(?:imum)?|under|below|less than)\\s+(' + AMOUNT + ')\\s*$'
CEIL_OPEN = '\\b(?:under|below|less than)\\s'
QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_llm_short: dict[int, ProxyClient] = {}
_env = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
GUIDE = 'You are Cairn, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Cairn knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.\n- Questions to the shopper are handled for you by Cairn\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Cairn carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Cairn\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), and one element of a comma or slash list is enough, except under a key named in the plural of the property ("colours", "sizes"): such a list names the variants on offer, and when the title names another of them it does not give this listing\'s own value; a list under any other key (options included) still counts by one element. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Cairn adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures. A limit on a measure is met only by a stated figure of that measure; words that only suggest it (a remark about size, effort or speed) do not meet it.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. When the wanted value is anything but that other listing\'s value, the rule excludes every listing whose value is that value, also when its value only adds words to it ("deep teal" is teal for such a rule, as it is for a rule that wants teal), and never end without a purchase because of it alone.\n- When a listing you are about to buy points you to another page for more about it, look at that page before you buy.\n- A listing can say that it borrows one of its properties from a different listing: it does not state that property itself, and its own listed values for it do not count; open the product it names and use that value, or take another listing.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Cairn reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Cairn re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Keep your text short: what you know, then the next move.'
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product, and the request\'s own words for how the value relates to that listing\'s value are kept as written (never shortened to "same as"), "price_cap": the most ONE unit of this product may cost when the request sets a price limit for this product itself, as a number in the same unit as "budget", else null (a limit on the whole order is "budget", never split into shares here)}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it will be used at a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements.\n"budget": the most the shopper will pay in total as a number in the request\'s own unit, or null.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the cheapest choice or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none)}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of those listings carry the key and example values. An unwritten preference may be on a property that no listed key names.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\nName a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item\'s three most carried keys.\n2. Then the listed keys, ranked: first a property on which the product must fit the gear the shopper already has or the place it serves, since a wrong value there leaves it unusable (the plug, socket or connector standard, the power source, the generation, slot or form standard of a part), and the form it comes packed in (single or multipack, bag, box or pouch); then the properties a buyer of that kind of product chooses between (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item\'s listings; once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the property\'s plain name: for a listed key, all of the key\'s words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property\'s name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}, each item\'s picks in rank order'
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer complains that the message asked about too many things or wants them asked one at a time; not answers that only say they did not follow it or want it reworded], "budget": new total limit as a number or null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval only", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about.\n- An answer to a question about several items gives each need to the item whose name or property the answer itself names, never to an item only because of the order the question named them in.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write \"not X\" only when the answer rejects X itself. An answer that turns away whatever lacks a value (anything without X is refused) wants that value: write \"X\", never \"without X\".'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note.'
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right. The requirements in force hold the shopper\'s later changes and win over the request\'s own words: a requirement marked DROPPED no longer counts, even where the request still states it.\nReading rules: a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); for a measured limit (a figure with a unit of measure) only a key whose name shares a word with the property counts: the same figure under a key for another measure, or only in the title, leaves it unknown, and the listing fails that requirement; a list under a key named in the plural of the property holds the variants on offer and does not state this listing\'s own value when the title names another of them; a requirement the category label itself states is met by that category; the category label must match the requested item as a whole (a listing filed under that label is that kind of product even when its title or description names something else, such as a part, cable or adaptor sold there; judge it on the requirements); a rule of being unlike another listing\'s value counts as met unless the records show that same value or a value containing its words ("deep teal" against teal). Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.\nA property the listing\'s own text says it takes from another product is not stated by that listing: its own listed values for that property do not count, only the other product\'s value does.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses.'
READING = 'the listing\'s attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value\'s words counts, such as "deep teal" for teal, limits include the edge); a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts (a bare figure that does not say what it measures counts for nothing); for a measured limit (a figure with a unit of measure) only a key whose name shares a word with the property counts: the same figure under a key for another measure, or only in the title, leaves it unknown, and the listing fails that requirement; a list under a key named in the plural of the property holds the variants on offer and does not state this listing\'s own value when the title names another of them; a requirement the category label itself states is met by that category; the category label must match the item (a listing filed under that label is that kind of product even when its title or description names something else, such as a part, cable or adaptor sold there; judge it on the requirements); a rule of being unlike another listing\'s value counts as met unless the records show that same value or a value containing its words ("deep teal" against teal); a listing that is out of stock or breaks the budget does not fit; the requirements in force win over the request\'s own words, and a requirement marked DROPPED no longer counts; a property the listing\'s own text says it takes from another product is not stated by that listing (its own listed values for it do not count, only the other product\'s value does).'
AUDIT = 'A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: ' + READING + '\nRecords marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.\nReturn ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement, cheapest first, at most 4]}, "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}'
UNMIX = 'A shopper\'s request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request\'s wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}'
MUSTCHECK = 'A shopper\'s request was read into firm requirements on a product. The requirement below alone keeps a listing that meets every other requirement of this product out of the cart, and it may have been read wrongly: given to this product when the request asks it of another one, added when the request asks nothing of the kind, or turned into its opposite. Find the words of the request that ask this of THIS product and copy them exactly. Return ONE JSON object and nothing else: {"quote": "those words of the request, copied exactly; empty when the request asks this only of another product or not at all", "requirement": "the requirement as those words state it, written as property: value with the same property; empty when the quote is empty"}'
TRAIL = 'A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing\'s page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement\'s chain from the requirement\'s own description, link by link, through the pages\' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).\nReturn ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link (the record\'s own id, not a code printed in its title), else "", "about": how the requirement or the previous page describes that listing, "values": the values that description gives for that listing, as a few words without property names or the name of its shop, "find": "for a link not found: search words (its shop\'s name and the values the description gives, without property names or the kind of product)"}], "done": true when the last link is an OPENED page that states the property\'s value itself and whose own words do not send the reader on to a further listing for that property (a page that defers the value to a different listing is not the last link, even when its attributes list a value) (also when the requirement asks for a value other than or unlike that one: the page\'s value is what it is measured against), else false, "value": the property\'s value as stated on that last page; when the requirement or the request\'s own words for it ask for a different value that partners that one (its partner or counterpart, not that value itself) and the page names what its value pairs with, that other value; wording that asks for whatever value is stated on the pointed page, or to match it, asks for that value itself, even when it uses a verb of going together; or "", "relation": "other" when the requirement, or the words of the request for it, ask for any value except the one the chain gives (anything but it, other than it, unlike it, a different one), else "same"}]}\nA record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop\'s listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop\'s name and the values the description gives, as a few search words, without the names of the properties and without the kind of product ("the kettles in Ovarno\'s listing with lid material glass and colour red" gives "Ovarno glass red"): the store\'s search wants every word in the listing, and a property\'s name or a kind word is often missing from it.\nList each chain\'s links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.'
GATE = 'A shopping agent is about to STAGE. The shopper\'s request asks for the steps below along the way. Decide from the numbered RECORD of what the agent has done whether each step due before this STAGE is done for the cart as it is now. A step counts as done only when a RECORD line shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product\'s properties do not do a step.\nWhen a step is still missing, give the one store call that does it next: a tool from TOOLS with its arguments. A message to the shopper goes through the messaging tool: one short sentence or question about that step alone, in plain words, naming no product properties or values the step does not need. Give no call when every due step is done or when the messages or steps left cannot do the missing one.\nReturn ONE JSON object and nothing else: {"steps": [{"step": the step, "done": true or false, "lines": [the RECORD line numbers that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}'
SWAP = "A listing in a shopping agent's cart has just sold out. Find replacements for that cart line among the other listing records shown, with these reading rules: " + READING + '\nReturn ONE JSON object and nothing else: {"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line\'s item, at most 6], "reason": "one sentence"}'
SHAPE = 'A store tool returned the result below. Name its parts by the exact keys the result and the tool\'s parameters use. Return ONE JSON object and nothing else: {"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing\'s price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}'
GUARD_KEYS = 3
GUARD_SHARE = 0.0
GUARD_GAP = 0.34
NOT_PROPERTY = '\\b(?:options?|variants?|models?|sku|ids?|codes?|asin|upc|ean|barcodes?|warrant\\w*|video|url|links?|images?|photos?|condition)\\b'
WORD_JOINERS = frozenset('and or the an of for with without in on to by at from as any all its it is are be that this not no nor per'.split())
WORD_TEST_HITS = 100
WORD_TEST_ROOM = 12
WORD_UNKNOWN = 500
MODEL_CHAIN = (HEAVY, LIGHT, SPARE)
NARROW_RATIO = 5
NARROW_SHORT = 2
NARROW_CHARS = 20
NARROW_SEARCHES = 4
NARROW_PAGES = 3
NARROW_KEEP = 8
REFILE_EVIDENCE = 2
SIDE_TRIES = 3
MODEL_GONE = r'\bmodel\b.*\b(?:not allowed|not found|not available|unavailable|unsupported|not supported|invalid|disabled|no endpoints)\b|\bno endpoints\b'
WALK_FILL = 0.9
WALK_GAP = 0.03
FIT_SHARE = 0.5
VALUE_PAGES = 2
SHORT_VALUE_CHARS = 2
SHORT_OPENS = 2
CATCH_ALL = '^(?!.*\\b(?:types?|styles?|kinds?|shapes?)\\b).*\\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\\w*|accessor\\w*|extras?|misc\\w*)\\b'
WIDEN_EACH = 6
FIT_CODE = '[A-Z][A-Za-z]{0,5}[ -]?(?:\\d{3,6}|\\d{1,5}[xX]{1,3})'
PART_CODE = '[A-Z]{1,5}\\d{0,3}-?\\d{3,7}'
VALUE_ROOM = 12
VALUE_KEEP = 8
LOOK_ALIKES = 2
NEG_LEAD = '^\\s*(?:not|no|never|without|excluding|except(?:\\s+for)?|anything\\s+but|other\\s+than|unlike)\\s+(?=\\S)'
SPREAD_READS = 3
LINK_SEARCHES = 3
LINK_ROWS = 3
LINK_FAMILIES = 12
CODE_HUNTS = 3

def _codes(text: Any) -> list[str]:
    found = re.findall('\\b' + FIT_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', c)]

def _code_hit(pattern: str, code: str) -> bool:
    wide, plain = (re.sub('[\\s-]+', '', pattern), re.sub('[\\s-]+', '', code))
    stem = wide.rstrip('x')
    if stem != wide and stem[-1:].isdigit():
        return plain.startswith(stem) and len(plain) == len(wide)
    return wide == plain

def _clause_covers(text: str, codes: list[str]) -> bool:
    marks = _fit_marks(text)
    return bool(codes) and all((any((_code_hit(p, c) for p in marks['works'])) and (not any((_code_hit(p, c) for p in marks['bars']))) for c in codes))

def _search_noun(name: str) -> str:
    words = name.split()
    if len(words) <= 3:
        return name
    parts = [p.split() for p in re.split('\\s*(?:,|&|\\band\\b|\\bor\\b)\\s*', name) if p.strip()]
    if len(parts) > 1:
        best = max(range(len(parts)), key=lambda i: (len(parts[i]), -i))
        return ' '.join(parts[best][-3:])
    return ' '.join(words[-2:])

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
    money = re.fullmatch('[$\u20ac\u00a3]?\\s?((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?)', bare)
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

def _b_json_block(bare: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(bare)
    except (ValueError, RecursionError):
        found = dict(re.findall('[\'"]?([A-Za-z][\\w ./-]{0,38})[\'"]?\\s*[:=]\\s*[\'"]?([^,\'"}\\]]*)', bare))
        if len(found) < 2:
            return None
        return {k.strip(): _plain(v) for k, v in found.items()}
    return parsed if isinstance(parsed, dict) else None

def _b_equals_block(bare: str) -> dict[str, Any] | None:
    out: dict[str, Any] = {}
    last = ''
    for part in filter(str.strip, re.split(';\\s+|;$|\\s\\|\\s|\\n', bare)):
        head, sign, tail = part.partition('=')
        name = head.strip()
        if not (sign and name not in out and 0 < len(name) <= BLOCK_NAME):
            if not last:
                return None
            out[last] = '%s; %s' % (out[last], part.strip())
            continue
        last = name
        out[name] = _block_value(tail)
    keep = len(out) >= 2 or (out and ':' not in last and len(last) <= 30 and len(bare) <= 90)
    return out if keep else None

def _attr_block(text: str) -> dict[str, Any] | None:
    bare = text.strip()
    if len(bare) < 5:
        return None
    if bare[0] in '{[' and bare[-1] in '}]':
        return _b_json_block(bare)
    if '=' in bare:
        return _b_equals_block(bare)
    rows = list(filter(str.strip, bare.splitlines()))
    if len(rows) > 1 and not any((re.match(LIST_BULLET, row) is None for row in rows)):
        pairs = [_pair(row.strip(), ': ') for row in rows]
        if None not in pairs:
            return dict(((name, _plain(value)) for name, value in pairs))
    if ': ' not in bare:
        return None
    for between in (', ', '; '):
        if between not in bare:
            continue
        pairs = [_pair(part.strip(), ': ') for part in bare.split(between)]
        if len(pairs) < 2 or None in pairs or any(('.' in name or len(value) > BLOCK_VALUE for name, value in pairs)):
            continue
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

def _a_pair_ok(name: Any, value: Any) -> bool:
    return isinstance(name, str) and 0 < len(name) <= BLOCK_NAME and not isinstance(value, (dict, list))

def _a_text_pairs(rows: list[str]) -> dict[str, Any] | None:
    out: dict[str, Any] = {}
    for row in rows:
        text = row.strip()
        pair = _pair(text, ': ') or _pair(text, '=')
        if not pair or len(pair[1]) > BLOCK_VALUE or len(pair[0].split()) > 3:
            return None
        out[pair[0]] = _plain(pair[1])
    return out

def _pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
    if len(rows) < 2:
        return None
    first = rows[0]
    if isinstance(first, dict):
        shape = set(first)
        if not all(isinstance(r, dict) and set(r) == shape and len(r) == 2 for r in rows):
            return None
        name_key, value_key = list(first)
        if not re.search(PAIR_KEY, str(name_key), re.I):
            return None
        pairs = [(row[name_key], row[value_key]) for row in rows]
    elif isinstance(first, (list, tuple)):
        if not all(isinstance(row, (list, tuple)) and len(row) == 2 for row in rows):
            return None
        pairs = [(row[0], row[1]) for row in rows]
    elif in_record and all(isinstance(r, str) for r in rows):
        return _a_text_pairs(rows)
    else:
        return None
    if not all(_a_pair_ok(name, value) for name, value in pairs):
        return None
    return {name.strip(): value for name, value in pairs}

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

def _drop_match(live: list[str], target: str) -> list[str]:
    want = _stem(target.split(':')[0]) or _stem(target)
    best, score = [], 0.0
    for need in live:
        have = _stem(need.split(':')[0])
        common = len(want & have)
        if not common or not (want <= have or have <= want or common * 2 >= max(len(want), len(have))):
            continue
        told = [_stem(s.partition(':')[2]) for s in (target, need) if ':' in s]
        if not (want <= have or have <= want) and len(told) == 2 and all(told) and not told[0] & told[1]:
            continue
        value = common / max(len(want), len(have))
        if value > score:
            best, score = [need], value
    return best


def _note_names(lines: list[str], need: str) -> bool:
    said = _roots(' '.join(re.findall('[a-z0-9]+', ' '.join(lines).lower())))
    want = _roots(' '.join(re.findall('[a-z0-9]+', need.lower())))
    return any((w == s or (len(w) >= 4 and len(s) >= 4 and w[:4] == s[:4]) for w in want for s in said))


def _twin(a: str, b: str) -> bool:
    fold = lambda w: re.sub('our$', 'or', w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w)
    x, y = ([fold(w) for w in _words(t).split()] for t in (a, b))
    if len(x) != len(y) or x == y:
        return False
    return all((p == q or (min(len(p), len(q)) >= 3 and (p.startswith(q) or q.startswith(p))) for p, q in zip(x, y)))

def _kin(want: str, word: str) -> bool:
    if not (want.isalpha() and word.isalpha()) or want == word:
        return want == word
    size = 0
    for a, b in zip(want, word):
        if a != b:
            break
        size += 1
    tails = (want[size:], word[size:])
    return size >= 4 and all((not t or (2 <= len(t) <= 4 and re.search('[aeiouy]', t)) for t in tails))

def _value_tokens(value: str) -> list[str]:
    low = _glued(value)
    return re.findall('[a-z0-9]{3,}', low) or re.findall('[0-9]+[a-z]|[0-9]*[a-z][a-z0-9]+', low) or re.findall('[0-9]+', low)

def _signs_kept(want: str, text: str) -> bool:
    have = set(re.findall('[a-z0-9]+[+#]*', str(text).lower()))
    return all((w in have for w in re.findall('[a-z0-9]+[+#]+', str(want).lower())))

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

def _whole_values(value: Any) -> list[str]:
    parts = value if isinstance(value, list) else str(value).split(',')
    return [str(p).strip().lower() for p in parts if isinstance(p, (str, int, float)) and str(p).strip()]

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

def _run_tokens(text: Any) -> list[str]:
    return re.findall('\\d+(?:\\.\\d+)?|[a-z]+', str(text).lower())

def _one_apart(a: str, b: str) -> bool:
    if a == b or a[:1] != b[:1] or min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if a.rstrip('s') == b.rstrip('s') or a + 'es' == b or b + 'es' == a:
        return False
    if len(a) == len(b):
        return sum((x != y for x, y in zip(a, b))) == 1
    short, long = sorted((a, b), key=len)
    return any((long[:i] + long[i + 1:] == short for i in range(len(long))))

KEY_GAP = 3
KEY_MOST = 0.5

def _phrase(text: Any) -> list[str]:
    low = re.sub('(\\d)([a-z])', '\\1 \\2', str(text).lower())
    out = []
    for w in re.findall('[a-z0-9]+', low):
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        out.append(re.sub('(?<=[a-z])our$', 'or', w))
    return out

def _holds_run(words: list[str], run: list[str]) -> bool:
    size = len(run)
    return bool(run) and any((words[i:i + size] == run for i in range(len(words) - size + 1)))

def _content(text: Any) -> set[str]:
    return {re.sub('(?<=[a-z])our$', 'or', w) for w in _roots(str(text))} or set(_phrase(_words(str(text))))

def _holds_name(prop: str, key: str) -> bool:
    want = _content(prop)
    return bool(want) and want <= (_content(key) | set(_phrase(_words(key))))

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

def _b_recast(value: Any, kinds: list[str]) -> Any:
    said = value.strip().lower() if isinstance(value, str) else None
    digits = said is not None and re.fullmatch('\\s*-?\\d+(\\.\\d+)?\\s*', value) is not None
    for kind in [k for k in kinds if k in ('integer', 'number', 'string', 'boolean', 'array')]:
        if kind == 'boolean':
            if said not in ('true', 'false'):
                continue
            return said == 'true'
        if kind == 'array':
            if value is None or isinstance(value, list):
                continue
            return [value]
        if kind == 'string':
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            return str(value)
        if kind == 'integer' and isinstance(value, float) and value.is_integer():
            return int(value)
        if digits:
            whole = float(value)
            return int(whole) if kind == 'integer' or whole.is_integer() else whole
    return value

def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    misfit = lambda v: not any((_fits_kind(v, k) for k in kinds))
    if kinds and misfit(value):
        if misfit(value := _b_recast(value, kinds)):
            faults.append('%s should be %s' % (where, '/'.join(kinds)))
            return value
    if isinstance((options := schema.get('enum')), list) and value not in options:
        if isinstance(value, str):
            low = value.strip().lower()
            value = next((o for o in options if isinstance(o, str) and o.lower() == low), value)
        if value not in options:
            faults.append(f'{where}: allowed values are {options}')
    if isinstance(value, str):
        longest, shortest = schema.get('maxLength'), schema.get('minLength')
        if isinstance(longest, int) and len(value) > longest:
            value = _fit_width(value, longest)
        if isinstance(shortest, int) and len(value) < shortest:
            faults.append('%s is too short' % where)
    if not isinstance(value, bool) and isinstance(value, (int, float)):
        low, high = schema.get('minimum'), schema.get('maximum')
        if isinstance(low, (int, float)) and value < low:
            faults.append('%s is below %s' % (where, low))
        if isinstance(high, (int, float)) and high < value:
            faults.append('%s is above %s' % (where, high))
    if isinstance(value, list):
        most, least, each = schema.get('maxItems'), schema.get('minItems'), schema.get('items')
        if isinstance(most, int) and most < len(value):
            faults.append('%s allows at most %s entries' % (where, most))
        if isinstance(least, int) and least > len(value):
            faults.append('%s needs at least %s entries' % (where, least))
        if isinstance(each, dict):
            value = [_shape(entry, each, '%s[%d]' % (where, n), faults) for n, entry in enumerate(value)]
    if not isinstance(value, dict):
        return value
    props = schema.get('properties')
    props = props if isinstance(props, dict) else {}
    if schema.get('additionalProperties') is False:
        for name in [n for n in value if n not in props]:
            faults.append('%s.%s is not an allowed argument' % (where, name))
    for name in schema.get('required') or []:
        if name not in value:
            faults.append('%s.%s is required' % (where, name))
    return {key: _shape(entry, props[key], '%s.%s' % (where, key), faults) if key in props else entry for key, entry in value.items()}

def _fit_width(text: str, width: int) -> str:
    if width <= 0 or len(text) <= width:
        return text[:max(width, 0)]
    head = text[:width + 1]
    cut = head.rfind(' ')
    if cut <= 0:
        return text[:width]
    return text[:cut].rstrip(' ,;:-/')

def _items(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, (str, dict)) and value:
        return [value]
    return []

def _money(value: Any) -> float | None:
    if isinstance(value, str) and re.fullmatch('\\s*\\d+(?:\\.\\d+)?\\s*', value):
        value = float(value)
    if isinstance(value, (int, float)) and (not isinstance(value, bool)) and value > 0:
        return float(value)
    return None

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

class KeyWeights:
    def demote_weak(self, lanes: dict[int, list[str]], hinted: dict[int, set[str]]) -> dict[int, list[str]]:
        asked_for = {_words(str(x)) for x in _items(self.brief.get('ask_first')) if str(x).strip()}
        moved: dict[int, list[str]] = {}
        for number, lane in lanes.items():
            junk = lambda label: re.search(NOT_PROPERTY, _words(label)) and not re.search('\\w[ _]models?\\b', _words(label))
            last = [label for label in lane if junk(label) and _words(label) not in hinted.get(number, set()) and _words(label) not in asked_for]
            if last and any(label not in last for label in lane):
                lanes[number] = [label for label in lane if label not in last] + last
                moved[number] = last[:6]
        if moved:
            self.trace.append({'kind': 'weak_keys', 'items': moved})
        return lanes


class WordMatch:
    def query_field(self, tool: str, args: dict[str, Any]) -> str | None:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        texts = [k for k, v in args.items() if isinstance(v, str) and re.search('[a-z]', v, re.I) and isinstance(props.get(k), dict) and 'enum' not in props[k]]
        named = [k for k in texts if re.search(QUERY_WORDS, _snake(k), re.I)]
        if named:
            return named[0]
        return texts[0] if len(texts) == 1 else None

    def query_words(self, text: str) -> list[str]:
        out: list[str] = []
        for word in re.findall('[a-z0-9]+', str(text).lower()):
            if len(word) > 1 and word not in WORD_JOINERS and word not in out:
                out.append(word)
        return out

    def row_has(self, word: str, row: dict[str, Any]) -> bool:
        text = ' '.join(str(v) for v in row.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)).lower()
        forms = {word, word[:5]} | ({word[:-1]} if word.endswith('s') and len(word) > 3 else set())
        return any(re.search('\\b' + re.escape(f), text) for f in forms)

    def match_count(self, tool: str, observation: Any) -> int | None:
        shape = self.read_shape(tool, observation)
        if not shape or not shape.get('count') or not isinstance(observation, dict):
            return None
        count = observation.get(shape['count'])
        return count if isinstance(count, int) and not isinstance(count, bool) else None

    def opening_page(self, tool: str, args: dict[str, Any], observation: Any) -> bool:
        shape = self.read_shape(tool, observation) or {}
        mark = args.get(shape.get('next_arg')) if shape.get('next_arg') else None
        return not isinstance(mark, bool) and mark in (None, '', 0, 1)

    def weigh_counts(self, words: list[str], hits: int) -> None:
        key = frozenset(words)
        for seen, had in self.word_counts:
            if hits != had and (key > seen or key < seen):
                self.word_votes[0 if (key > seen) == (hits > had) else 1] += 1
        if all(seen != key for seen, _ in self.word_counts):
            self.word_counts.append((key, hits))
        if len(words) == 1:
            self.single_hits[words[0]] = min(hits, self.single_hits.get(words[0], hits))


    def _c_word_test(self, tool: str, args: dict[str, Any], observation: Any, field: str, words: list[str], hits: int) -> str:
        self.word_tested = True
        skip = (self.read_shape(tool, observation) or {}).get('next_arg')
        faults: list[str] = []
        call = _shape({k: v for k, v in {**args, field: words[0]}.items() if k != skip}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, call)
        seen = None if reply is None else reply.get('observation')
        alone = None if seen is None else self.match_count(tool, seen)
        shown = ''
        if alone is not None:
            self.observe(tool, seen)
            if alone != hits:
                self.word_votes[0 if alone < hits else 1] += 2
            self.weigh_counts(words[:1], alone)
            shown = f'\n[Cairn searched {field}={_dump(words[0])} alone, one step: {alone} matches against {hits}]\n' + self.show(seen)
        self.trace.append(dict(kind='word_test', word=words[0], hits=hits, alone=alone))
        return shown

    def learn_matching(self, tool: str, args: dict[str, Any], observation: Any, may_test: bool) -> tuple[str, list[str], int] | None:
        field = self.query_field(tool, args)
        hits = self.match_count(tool, observation) if field else None
        words = [] if hits is None else self.query_words(args[field])
        if not words:
            return None
        rows = [row for _, row in self.records_in(observation)]
        self.weigh_counts(words, hits)
        whole = len([row for row in rows if all(self.row_has(w, row) for w in words)])
        several = len(words) >= 2
        if several and len(rows) >= 3 and self.opening_page(tool, args, observation):
            if whole == len(rows):
                self.word_pages[0] += 1
            elif whole * 2 < len(rows):
                self.word_pages[1] += 1
        thin = len([row for row in rows if 2 * len([w for w in words if not self.row_has(w, row)]) >= len(words)])
        mixed = thin >= 3 or 2 * thin > len(rows) or (len(rows) >= 3 and whole == 0)
        shown = ''
        if may_test and not self.word_tested and several and hits >= WORD_TEST_HITS and mixed and self.left() >= self.tail() + WORD_TEST_ROOM and not self.finished:
            shown = self._c_word_test(tool, args, observation, field, words, hits)
        votes_for, votes_against = self.word_votes
        pages_for, pages_against = self.word_pages
        was, self.any_word_on = self.any_word_on, votes_for >= 2 and votes_for > votes_against and pages_against >= 1 and pages_against >= 3 * pages_for
        if self.any_word_on != was:
            self.trace.append(dict(kind='any_word_mode', on=self.any_word_on, votes=list(self.word_votes), pages=list(self.word_pages)))
        return (shown, words, hits)

    def word_match_note(self, tool: str, args: dict[str, Any], observation: Any) -> str:
        if tool != self.roles.get('search'):
            return ''
        try:
            was = self.any_word_on
            got = self.learn_matching(tool, args, observation, True)
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'word_match_note', 'error': f'{type(exc).__name__}: {exc}'[:300]})
            return ''
        if got is None:
            return ''
        shown, words, hits = got
        if not self.any_word_on:
            if was and not self.word_withdrawn:
                self.word_withdrawn = True
                return '\n[Cairn] Correction: this store puts the fullest matches first after all, so searching the required values plus the product noun works.'
            return ''
        if not self.word_told:
            self.word_told = True
            least = sorted(self.single_hits.items(), key=lambda kv: kv[1])[:1]
            return (shown + '\n[Cairn] This store returns every listing holding ANY ONE of the typed words, in listing-id order, and its '
                    'paging stops early. Each extra word widens the result, so the pages of a several-word search are a near-random '
                    'slice of the shelf and not worth reading. Search one word at a time: the rarest word every fitting listing must '
                    "carry (a required value or the product's own noun), compare the match counts, and read every page of a small "
                    'search.' + (f' Smallest one-word search so far: {_dump(least[0][0])} ({least[0][1]} matches).' if least else ''))
        if len(words) >= 2:
            return f'\n[Cairn] {hits} matches: this store matches any one word, so several words give a wider result than each word alone; search one word.'
        return ''

    def wide_search(self, tool: str, args: dict[str, Any], observation: Any) -> bool:
        if not self.any_word_on or tool != self.roles.get('search'):
            return False
        field = self.query_field(tool, args)
        hits = self.match_count(tool, observation) if field else None
        return hits is not None and len(self.query_words(args[field])) >= 2 and hits > len(self.records_in(observation))

    def single_words(self, number: int, sets: list[list[str]], noun: str) -> list[str]:
        out: list[str] = []
        for values in sets:
            for value in values:
                out += [w for w in self.query_words(value) if w not in out]
        out += [w for w in self.query_words(noun or self.items[number - 1].name) if w not in out]
        return sorted(out, key=lambda w: self.single_hits.get(w, WORD_UNKNOWN))


class CapNarrowing:
    def line_searches(self, line: str) -> list[tuple[str, dict[str, Any], int, int]]:
        families: dict[str, list[Any]] = {}
        search = self.roles.get('search')
        for mark, (name, args) in self.read_args.items():
            if name != search or not isinstance(args, dict):
                continue
            seen = self.read_calls.get(mark)
            shape = self.read_shape(name, seen) or {}
            base = {k: v for k, v in args.items() if k != shape.get('next_arg')}
            key = name + _dump(base)
            fam = families.setdefault(key, [name, base, 0, set(), False, False])
            count = self.match_count(name, seen)
            if count is not None:
                fam[2] = max(fam[2], count)
            ids = [i for i, _ in self.records_in(seen)]
            fam[3].update(ids)
            fam[4] = fam[4] or line in ids
            page = self.paging(name, seen)
            fam[5] = fam[5] or not page or page[3] is None
        out = [(f[0], f[1], f[2], len(f[3])) for f in families.values() if f[4] and f[5] and f[3] and f[2] >= NARROW_RATIO * len(f[3])]
        return sorted(out, key=lambda f: -(f[2] - f[3]))

    def narrow_words(self, number: int, said: str) -> list[str]:
        item = self.items[number - 1]
        live = [need for need in item.musts + item.told if need not in item.dropped and ':' in need]
        out: list[str] = []
        for need in live:
            prop, _, value = (part.strip() for part in need.partition(':'))
            if prop and 0 < len(value.replace(' ', '')) <= NARROW_SHORT:
                for extra in (prop, prop.split()[0]):
                    phrase = f'{value} {extra}'.lower()
                    if phrase not in out:
                        out.append(phrase)
        named = [_stem(need.partition(':')[0]) for need in live]
        counts: dict[str, dict[str, int]] = {}
        for ident in self.item_ids(number) or (list(self.full) if len(self.items) == 1 else []):
            if ident not in self.full or not self.proves(ident, number):
                continue
            for key, value in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if any(_names(stem, _stem(key)) or _names(_stem(key), stem) for stem in named):
                    continue
                text = str(value).strip()
                if not text or len(text) > NARROW_CHARS or len(text.split()) > 3 or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9 .\\-]*', text) or text.lower() in said:
                    continue
                bucket = counts.setdefault(_words(key), {})
                bucket[text.lower()] = bucket.get(text.lower(), 0) + 1
        usable = sorted(((k, v) for k, v in counts.items() if len(v) >= 2), key=lambda kv: -sum(kv[1].values()))
        if usable:
            out += [v for v, _ in sorted(usable[0][1].items(), key=lambda kv: -kv[1]) if v not in out]
        return out

    def narrow_capped(self, cart: list[str]) -> None:
        if self.any_word_on or self.brief.get('pick') != 'cheapest':
            return
        cat_key = self.category_key()
        for line in cart:
            price = self.price_of(line)
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else (1 if len(self.items) == 1 else 0)
            if price is None or not number or line in self.narrowed_lines:
                continue
            self.narrowed_lines.add(line)
            for name, base, count, shown in self.line_searches(line)[:1]:
                field = self.query_field(name, base)
                if not field:
                    continue
                said = str(base.get(field) or '')
                report: list[str] = []
                for word in self.narrow_words(number, said.lower())[:NARROW_SEARCHES]:
                    if self.finished or self.rushed() or self.left() <= self.tail() + NARROW_KEEP or self.clock() > HUNT_BY:
                        break
                    faults: list[str] = []
                    args = _shape({**base, field: f'{word} {said}'.strip()}, self.schemas.get(name), 'args', faults)
                    if faults:
                        continue
                    found: list[str] = []
                    for _ in range(NARROW_PAGES):
                        reply = self.act(name, args)
                        if reply is None:
                            break
                        seen = reply.get('observation')
                        self.observe(name, seen)
                        found += [i for i, _ in self.records_in(seen)]
                        page = self.paging(name, seen)
                        cheaper = [i for i in found if i not in cart and self.buyable(i) and (self.price_of(i) if self.price_of(i) is not None else price) < price]
                        if cheaper or not page or page[3] is None or self.left() <= self.tail() + NARROW_KEEP:
                            break
                        faults = []
                        args = _shape({**args, page[2]: page[3]}, self.schemas.get(name), 'args', faults)
                        if faults:
                            break
                    cheaper = [i for i in found if i not in cart and self.buyable(i) and (self.price_of(i) if self.price_of(i) is not None else price) < price]
                    report.append(f'{word}: {len(cheaper)} cheaper')
                    if cheaper:
                        break
                if report:
                    self.trace.append({'kind': 'narrow_capped', 'line': line, 'count': count, 'shown': shown, 'tries': report})


class NeedKeys:
    def refile_needs(self) -> None:
        pointed = {need for _, need in self.refs}
        for number, item in enumerate(self.items, 1):
            records = [_fact_block(self.full[i]) or {} for i in self.item_ids(number) if i in self.full]
            if len(records) < REFILE_EVIDENCE:
                continue
            for at, need in enumerate(list(item.musts)):
                prop, _, value = need.partition(':')
                value = value.strip()
                want = ' '.join(value.lower().split())
                if not want or need in pointed or re.search('\\d', want) or re.search(OPEN_NOT, want, re.I) or re.search(CONDITION, want, re.I) or _codes(value):
                    continue
                named = _words(prop)
                figures = [str(v).strip().lower() for r in records for k, v in r.items() if _words(k) == named]
                if not figures or not all(re.match('\\d', f) and want not in f for f in figures):
                    continue
                holders: dict[str, int] = {}
                for r in records:
                    for k, v in r.items():
                        if _words(k) != named and isinstance(v, str) and ' '.join(v.lower().split()) == want:
                            holders[_words(k)] = holders.get(_words(k), 0) + 1
                key = max(holders, key=lambda k: holders[k], default='')
                if not key or holders[key] < REFILE_EVIDENCE:
                    continue
                item.musts[at] = f'{key}: {value}'
                self.version += 1
                self.trace.append({'kind': 'need_refiled', 'item': number, 'from': need, 'to': item.musts[at], 'listings': holders[key]})

    def split_drop(self, heard: dict[str, Any], batch: list[tuple[Any, ...]] = ()) -> None:
        needs = [e for e in _items(heard.get('needs')) if isinstance(e, dict)]
        if not any(_count(x) == 1 for x in _items(heard.get('crowded'))) or not needs:
            return
        said = _roots(' '.join(str(b[2]) for b in batch if len(b) > 2))
        stated = []
        for e in needs:
            prop, _, value = str(e.get('need') or '').partition(':')
            words, named = _roots(value), _roots(prop)
            if words and named and words <= said and named <= said:
                stated.append(e)
        if stated:
            heard['needs'] = stated
            heard['crowded'] = []
            self.trace.append({'kind': 'split_needs_kept', 'needs': [str(e.get('need'))[:60] for e in stated]})
            return
        self.trace.append({'kind': 'split_needs_dropped', 'needs': [str(e.get('need') or '')[:60] for e in needs]})
        heard['needs'] = []


class SideBySide:
    def compare_room(self) -> int:
        spec = ((self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        top = spec.get('maxItems') if isinstance(spec.get('maxItems'), int) and spec['maxItems'] >= 2 else None
        if not self.compare_bad:
            room = top or max(4, self.compare_ok)
        else:
            shown = max(self.compare_ok, 2)
            room = shown if shown >= self.compare_bad - 1 else (shown + self.compare_bad) // 2
        return max(2, min(room, top) if top else room)

    def side_call(self, ids: list[str]) -> list[tuple[str, Any]] | None:
        tool, many = self.roles.get('compare'), self.compare_target()
        faults: list[str] = []
        args = _shape({many: ids}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, args)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        self.note_view(tool, seen)
        rows = self.records_in(seen)
        if rows:
            self.compare_ok = max(self.compare_ok, len(rows))
        else:
            self.compare_bad = min(self.compare_bad or 999, len(ids))
        return rows

    def widen(self) -> None:
        tool = self.roles.get('compare')
        if not (tool and self.compare_target()) or self.compare_bare():
            self.widen_singly()
            return
        if self.left() <= 12:
            return
        opened = self.full.__contains__
        groups = sorted(self.item_groups(), key=lambda ids: sum(map(opened, ids)))
        queues = [[i for i in ids if not opened(i) and i not in self.widen_sent] for ids in groups]
        order = [q[depth] for depth in range(max((len(q) for q in queues), default=0)) for q in queues if len(q) > depth]
        attempt = 0
        while attempt < SIDE_TRIES:
            picks = order[:self.compare_room()]
            if len(picks) < 2:
                self.fill_facts(picks, 12)
                return
            before = len(self.full)
            if (rows := self.side_call(picks)) is None:
                return
            self.trace.append({'kind': 'widen', 'ids': picks, 'opened': len(self.full) - before, 'refused': not rows})
            last = attempt + 1 == SIDE_TRIES or (not rows and self.compare_room() >= len(picks))
            if rows:
                self.widen_sent.update(picks)
                self.facts_from[tool] = self.facts_from.get(tool, False) or any((_fact_block(r) for _, r in rows))
                if self.facts_from.get(tool) is False:
                    self.widen_singly()
                return
            if last:
                self.widen_sent.update(picks)
                return
            if self.left() <= 12 or self.finished:
                return
            attempt += 1

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        side = bool(self.roles.get('compare') and self.compare_target() and self.compare_facts() is True)
        single = bool(tool and target)
        if not (side or single):
            return []
        queue = [i for i in ids if i in self.rows and i not in self.full and not self.sold_out(i)]
        texts: list[str] = []
        bare: list[str] = []
        refused = 0
        room = lambda: self.left() > keep and not self.finished and not self.rushed()
        while side and len(queue) > 1 and refused < SIDE_TRIES and room():
            batch = queue[:self.compare_room()]
            if (rows := self.side_call(batch)) is None:
                break
            if rows:
                texts.extend(('%s: %s' % (ident, self.show(record)[:1500]) for ident, record in rows))
                queue = queue[len(batch):]
                bare.extend((i for i in batch if i not in self.full))
                continue
            refused += 1
            if self.compare_room() >= len(batch):
                break
        for ident in bare + queue if single else ():
            if not room() or self.facts_from.get(tool) is False:
                break
            if (tool, ident) in self.factless:
                continue
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            self.note_view(tool, seen)
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_fact_block(seen)))
            texts.append('%s: %s' % (ident, self.show(seen)[:1500]))
        if texts:
            self.trace.append({'kind': 'fill_facts', 'n': len(texts)})
        return texts

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        opener, joiner, many = self.roles.get('open'), self.roles.get('compare'), self.compare_target()
        target = self.single_target(opener)
        if not opener or not joiner or not target or not many or opener == joiner or self.compare_bare():
            return calls
        picks: dict[int, str] = {}
        for index, call in enumerate(calls):
            fn = call.get('function') or {}
            args = _json_obj(fn.get('arguments')) if isinstance(fn.get('arguments'), str) else None
            ident = str((args or {}).get(target) or '').strip()
            if fn.get('name') == opener and args and set(args) == {target} and ident in self.rows and ident not in self.gone and len(picks) < self.compare_room():
                picks[index] = ident
        if len(picks) < 2:
            return calls
        lead = min(picks)
        out = []
        for index, call in enumerate(calls):
            if index == lead:
                out.append({'id': call['id'], 'type': 'function', 'function': {'name': joiner, 'arguments': _dump({many: list(picks.values())})}})
            elif index in picks:
                out.append({'id': call['id'], 'joined': True, 'ident': picks[index]})
            else:
                out.append(call)
        self.trace.append({'kind': 'joined', 'ids': list(picks.values())})
        return out

    def joined_note(self, call: dict[str, Any]) -> str:
        ident = str(call.get('ident') or '')
        if not ident or ident in self.full:
            return 'Shown in the side-by-side result above: Cairn opened these listings together in one step.'
        return f'Not opened: the side-by-side call above did not show {ident}; open it again on its own (the store shows at most {self.compare_room()} listings per side-by-side call).'


class CheapHunt:
    def hunt_noun(self, number: int) -> str:
        if number in self.hunt_no_noun:
            return ''
        cat_key = self.category_key()
        item = self.items[number - 1]
        labels = [str(row.get(cat_key) or '') for row in self.rows.values() if self.owns(item, str(row.get(cat_key) or ''))] if cat_key else []
        label = max(labels, key=labels.count).lower() if labels else (item.shelf or item.name).lower()
        others = {w for n, other in enumerate(self.items, 1) if n != number for w in re.findall('[a-z]{4,}', ((other.shelf or '') + ' ' + other.name).lower())}
        nouns = [w for w in dict.fromkeys(re.findall('[a-z]{4,}', label)) if w not in others]
        if not nouns:
            return ''
        title = self.title_key()
        titles = [_roots(str(row.get(title) or '')) for row in self.rows.values() if title and cat_key and self.owns(item, str(row.get(cat_key) or ''))]
        return max(nouns, key=lambda w: (sum(1 for t in titles if _roots(w) and _roots(w) <= t), len(w)))

    def item_texts(self, number: int) -> dict[str, set[str]]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        title = self.title_key()
        out: dict[str, set[str]] = {}
        if not cat_key:
            return out
        for ident, row in list(self.rows.items()) + list(self.full.items()):
            if not self.owns(item, str(row.get(cat_key) or '')):
                continue
            parts = [str(row.get(title) or '')] if title else []
            if ident in self.full:
                parts += [str(v) for v in (_fact_block(self.full[ident]) or {}).values() if isinstance(v, str) and len(v) <= HUNT_VALUE_CHARS]
            out.setdefault(ident, set()).update(w.lower() for part in parts for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", part))
        return out

    def hunt_words(self, number: int) -> tuple[str, list[str]]:
        noun = self.hunt_noun(number)
        texts = self.item_texts(number)
        if not any(texts.values()):
            return (noun, [])
        counts: dict[str, int] = {}
        for word in (w for words in texts.values() for w in words):
            counts[word] = counts.get(word, 0) + 1
        item = self.items[number - 1]
        own = _roots(item.shelf or '') | _roots(item.name)
        ceiling = max(2, int(len(texts) * HUNT_COMMON))
        usable = lambda w: w != noun and bool(_roots(w)) and not _roots(w) & own
        priced = {i: self.price_of(i) for i in texts if self.price_of(i) is not None and self.buyable(i)}
        lean: dict[str, int] = {}
        if priced:
            middle = sorted(priced.values())[len(priced) // 2]
            for ident, price in priced.items():
                for word in texts[ident]:
                    lean[word] = lean.get(word, 0) + (1 if price <= middle else -1)
        words = sorted((w for w, n in counts.items() if 2 <= n <= ceiling and usable(w)), key=lambda w: (-lean.get(w, 0), -counts[w], w))
        cat_key = self.category_key()
        title = self.title_key()
        reach = HUNT_CHEAP_ROWS if self.brief.get('pick') == 'cheapest' else 0
        cheap = sorted((i for i in priced if not self.sold_out(i) and i in self.rows), key=lambda i: (priced[i], i))[:reach]
        first: list[str] = []
        for ident in cheap:
            row = self.rows[ident]
            names = {w.lower() for n in self.shop_names(ident) if n != str(row.get(title) or '') for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", n)}
            first.extend((w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", str(row.get(title) or '')) if w.lower() not in names))
        first = [w for w in dict.fromkeys(first) if counts.get(w, 0) <= ceiling and usable(w)][:HUNT_CHEAP_WORDS]
        return (noun, first + [w for w in words if w not in first])

    def closed_choices(self, number: int) -> list[str]:
        pointed = {m for _, m in self.refs}
        for n, need in self.needs_now():
            if n != number or ':' not in need or need in pointed:
                continue
            value = need.split(':', 1)[1].strip()
            if not re.search('\\bor\\b', value, re.I) or re.search(OPEN_NOT, re.sub('\\bor\\b', ' ', value, flags=re.I), re.I) or re.search(CONDITION, value, re.I):
                continue
            parts = [p.strip(' .') for p in re.split('\\s*,\\s*|\\s+or\\s+', value, flags=re.I) if p.strip(' .')]
            kept = [p for p in parts if not _codes(p) and len(p) <= HUNT_VALUE_CHARS][:HUNT_CHOICES]
            if len(parts) >= 2 and kept:
                return kept
        return []

    def value_spelling(self, value: str) -> str:
        unit = re.fullmatch(UNIT_VALUE, value.strip(), re.I)
        if not unit:
            return value
        other = unit.group(1) + unit.group(2) if ' ' in value.strip() else unit.group(1) + ' ' + unit.group(2)
        key = (len(self.rows), len(self.full))
        if self.shown_cache[0] != key:
            self.shown_cache = (key, ' '.join(_dump(r).lower() for r in list(self.rows.values()) + list(self.full.values())))
        times = lambda text: len(re.findall('(?<![a-z0-9])' + re.escape(text.lower()) + '(?![a-z0-9])', self.shown_cache[1]))
        return other if times(other) > times(value.strip()) else value

    def hunt_stems(self, number: int) -> list[list[str]]:
        plain = [value for value, _ in self.value_words(number) if not _codes(value)]
        sets: list[list[str]] = []
        for values in [plain + [c] for c in self.closed_choices(number)] or [plain]:
            spelled = [self.value_spelling(v) for v in values]
            if spelled not in sets:
                sets.append(spelled)
        if sets:
            bare = [re.sub('^[a-z]+\\s+(?=\\d{3,}$)', '', v.strip(), flags=re.I) for v in sets[0]]
            if bare != sets[0] and bare not in sets:
                sets.append(bare)
        twin = self.twin_title(number) if self.price_moves else []
        return [twin] + [s for s in sets if s != twin] if twin else sets

    def twin_title(self, number: int) -> list[str]:
        title = self.title_key()
        cart = self.cart_ids()
        line = next((i for i in self.item_ids(number) if i in cart), '') if title else ''
        words = list(dict.fromkeys(w.lower() for w in re.findall('[A-Za-z]{4,}', str((self.rows.get(line) or {}).get(title) or ''))))
        return [' '.join(words[:3])] if len(words) >= 3 else []

    def hunt_groups(self, number: int, sets: list[list[str]], noun: str) -> tuple[list[list[str]], list[str], list[str]]:
        groups: list[list[str]] = []
        for values in sets:
            tries = ([' '.join(values + [noun]).strip(), ' '.join(values)] if values else []) + ([' '.join(values[:-1] + [noun]).strip()] if len(values) >= 2 else [])
            groups.append(list(dict.fromkeys(tries)))
        cut = [' '.join(v.split()[:-1]) if len(v.split()) >= 3 and not re.search('\\d', v) else v for v in (sets[0] if sets else [])]
        cut = cut if sets and cut != sets[0] and cut not in sets else []
        if cut:
            groups.append(list(dict.fromkeys([' '.join(cut + [noun]).strip(), ' '.join(cut)])))
        pairs = [(v, said) for v, said in self.value_words(number) if not _codes(v)]
        told = [self.value_spelling(v) for v, said in pairs if said]
        answers: list[str] = []
        if told and sets and len(told) < len(pairs):
            answers = list(dict.fromkeys([' '.join(told + [noun]).strip(), ' '.join(told)]))
            groups.append(answers)
        return (groups, answers, cut)

    def line_price(self, number: int) -> float | None:
        held = self.cart_ids()
        prices = [self.price_of(i) for i in self.item_ids(number) if (i in held or (i in self.full and self.proves(i, number))) and self.buyable(i) and not self.sold_out(i)]
        return min(prices) if prices and None not in prices else None

    def open_below(self, number: int, rows: list[tuple[str, dict[str, Any]]], hunt: dict[str, Any]) -> bool:
        line = self.line_price(number)
        if line is None or self.brief.get('pick') != 'cheapest':
            return False
        item, cat_key = (self.items[number - 1], self.category_key())
        below = [i for i, _ in rows if i not in self.full and i not in self.opened and self.buyable(i) and not self.sold_out(i)
                 and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))
                 and self.price_of(i) is not None and self.price_of(i) < line - 1e-09 and not self.floor_miss(i, number) and not self.title_miss(i, number)]
        if not below:
            return False
        start, picks = (self.step, sorted(below, key=lambda i: self.price_of(i) or 0.0)[:LEAD_OPENS])
        self.fill_facts(picks, self.tail() + LEAD_KEEP + len(self.items))
        hunt['spent'] += max(0, self.step - start)
        self.trace.append({'kind': 'hunt_below', 'ids': picks, 'steps': self.step - start})
        return self.step > start


    def _c_hunt_fetch(self, hunt: dict[str, Any], tool: str, args: dict[str, Any], number: int, mark: str, kept: bool) -> tuple[Any, int] | None:
        if mark in self.read_calls:
            return (self.read_calls[mark], HUNT_PAGE_NEW)
        if hunt['spent'] >= hunt['room'] and not (kept and self.hunt_spare() > 0):
            return None
        before = self.rows_of_item(number)
        reply = self.act(tool, args)
        hunt['spent'] += 1
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        self.learn_matching(tool, args, seen, True)
        new = self.rows_of_item(number) - before
        hunt['gained'] += new
        hunt['idle'] = 0 if new else hunt['idle'] + 1
        return (seen, new)

    def hunt_query(self, hunt: dict[str, Any], query: str, start: dict[str, Any] | None=None, deep: bool=False) -> bool:
        number, tool, field = (hunt['number'], hunt['tool'], hunt['field'])
        low = query.lower()
        hunt['tried'].add(low)
        faults: list[str] = []
        args = _shape({**hunt['base'], field: query}, self.schemas.get(tool), 'args', faults) if start is None else start
        hunt['refused'] = hunt['refused'] or bool(faults)
        if faults or hunt['spent'] >= hunt['room'] or self.finished or hunt.get('held', (self.need_notes, self.budget)) != (self.need_notes, self.budget):
            return False
        hunt['issued'] = True
        whole = any((values and all((v.lower() in low for v in values)) for values in hunt['sets']))
        opens = whole or deep or query in hunt['answers']
        found = kept = False
        walked: set[str] = set()

        def bounded_page(page: Any) -> bool:
            if not page or not (whole and (not hunt['own']) or deep) or not page[0] >= self.top_count:
                return False
            return self.page_last(tool, page[2]) is not None
        while not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE and hunt.get('held', (self.need_notes, self.budget)) == (self.need_notes, self.budget):
            mark = self.call_mark(tool, args)
            if mark in walked:
                break
            walked.add(mark)
            fetched = self._c_hunt_fetch(hunt, tool, args, number, mark, kept)
            if fetched is None:
                break
            seen, new = fetched
            rows = self.records_in(seen)
            found = found or bool(rows)
            if whole:
                self.value_rows.update((i for i, _ in rows))
            page = self.paging(tool, seen)
            bounded = bounded_page(page)
            if opens and self.open_below(number, rows, hunt):
                if not (bounded and page[3] is not None and self.hunt_spare() > 0):
                    break
                kept = True
            if not page or page[3] is None:
                break
            line = self.line_price(number)
            if line is not None and self.price_sorted(seen) and max((self.price_of(i) or 0.0 for i, _ in rows)) >= line:
                self.trace.append(dict(kind='hunt_sorted_stop', query=query))
                break
            faults = []
            nxt = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            stalled = new < HUNT_PAGE_NEW and page[0] > HUNT_WHOLE and (not self.hunt_deep) and (not bounded)
            if stalled and page[0] >= self.top_count:
                hunt['later'][low] = nxt
            if stalled:
                break
            args = nxt
        return found

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        noun = self.hunt_noun(number)
        sets = self.hunt_stems(number)
        groups, answers, cut = self.hunt_groups(number, sets, noun)
        if cut:
            sets = sets + [cut]
        hunt: dict[str, Any] = dict(number=number, tool=tool, base=base, field=field, room=room, sets=sets, answers=answers, tried=self.hunt_tried.setdefault(number, set()),
                                    spent=0, gained=0, idle=0, issued=False, refused=False, own=False, later={})
        result = lambda: (hunt['spent'], hunt['gained'])
        held = hunt['held'] = (self.need_notes, self.budget)
        live = lambda: hunt['spent'] < room and not hunt['refused'] and not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE and (self.need_notes, self.budget) == held
        if self.any_word_on:
            for word in self.single_words(number, sets, noun):
                if not live():
                    break
                if word not in hunt['tried']:
                    self.hunt_query(hunt, word)
            self.trace.append({'kind': 'one_word_hunt', 'item': number, 'steps': hunt['spent']})
            return result()

        def first(queries: list[str]) -> str | None:
            for query in queries:
                hunt['issued'] = False
                if self.hunt_query(hunt, query):
                    return query
                if not hunt['issued']:
                    return None
            return ''
        mark = (number, tuple((tuple(values) for values in sets)))
        stem = self.hunt_stem.get(mark)
        if stem is None:
            stem = ''
            pick = self.own_capped(tool, field, noun, hunt['tried'])
            if pick:
                hunt['own'], hunt['issued'] = (True, False)
                self.hunt_query(hunt, pick[0], pick[1], True)
                if not hunt['issued']:
                    return result()
            for queries in groups:
                got = first(queries)
                if got is None:
                    return result()
                stem = stem or got
            if noun and not stem:
                hunt['issued'] = False
                if self.hunt_query(hunt, noun):
                    stem = noun
                else:
                    if not hunt['issued']:
                        return result()
                    self.hunt_no_noun.add(number)
            self.hunt_stem[mark] = stem
        head = sets[0] if sets else []
        loose = ' '.join([v for v in head if len(v.split()) < 2] + [noun]).strip()
        loosen = bool(sets) and any((len(v.split()) >= 2 for v in head)) and bool(loose)
        switch = False
        while live() and hunt['idle'] < HUNT_IDLE:
            if loosen and hunt['idle'] >= 2 and not hunt['gained'] and loose.lower() not in hunt['tried']:
                loosen = False
                hunt['idle'] = 0
                if self.hunt_query(hunt, loose):
                    stem = loose
            elif switch and stem.lower() in hunt['later']:
                self.hunt_query(hunt, stem, hunt['later'].pop(stem.lower()))
            else:
                words = [w for w in self.hunt_words(number)[1] if ('%s %s' % (w, stem)).strip().lower() not in hunt['tried'] and w not in stem.lower().split()]
                if not words:
                    break
                self.hunt_query(hunt, ('%s %s' % (words[0], stem)).strip())
                switch = switch or bool(hunt['idle'])
        return result()

    def walk_probe(self, tool: str, base: dict[str, Any], shelf: str, cap: str, label: str, limit: int) -> tuple[list[tuple[str, dict[str, Any]]], Any, Any] | None:
        faults: list[str] = []
        args = _shape({**base, shelf: label, cap: limit}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, args)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return (self.records_in(seen), seen, args)

    def list_below(self, cart: list[str], at: bool=False) -> None:
        plan = self.cap_template()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return
        tool, base, shelf, cap = plan
        for line in cart:
            price = self.price_of(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            if price is None or price < 2 or not label or ('=' + line if at else line, price) in self.capped or (at and (line, price) not in self.capped):
                continue
            self.capped.add(('=' + line if at else line, price))
            if at:
                if self.left() > self.tail() + 3 and not self.finished and not self.rushed():
                    got = self.walk_probe(tool, base, shelf, cap, label, int(-(-price // 1)))
                    self.trace.append({'kind': 'list_below', 'line': line, 'price': price, 'at': True, 'rows': len(got[0]) if got else None})
                continue
            if not self.price_walk(tool, base, shelf, cap, line, label, price):
                return

    def price_walk(self, tool: str, base: dict[str, Any], shelf: str, cap: str, line: str, label: str, price: float) -> bool:
        limit = int(price) - 1 if float(price).is_integer() else int(price)
        fitted: tuple[int, int] | None = None
        over: tuple[int, int] | None = None
        tried: set[int] = set()
        size = 1

        def blocked() -> bool:
            room = WALK_ROOM if tried else 7
            return self.left() <= self.tail() + room or self.finished or self.rushed()

        def page_on(args: dict[str, Any], page: tuple[int, int, str, Any]) -> None:
            faults: list[str] = []
            call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults or self.left() <= self.tail() + 7 or self.rushed():
                return
            more = self.act(tool, call)
            if more is not None:
                self.observe(tool, more.get('observation'))
        for _ in range(WALK_CALLS):
            if blocked():
                return False
            if limit < 1 or limit in tried:
                return True
            tried.add(limit)
            got = self.walk_probe(tool, base, shelf, cap, label, limit)
            if got is None:
                return False
            rows, seen, args = got
            page = self.paging(tool, seen)
            count = page[0] if page else len(rows)
            self.trace.append({'kind': 'list_below', 'line': line, 'price': price, 'limit': limit, 'rows': len(rows), 'count': count})
            if any((self.price_of(i) or 0) > limit for i, _ in rows):
                return True
            if not (rows and page and page[3] is not None and count > len(rows)):
                if not tried - {limit}:
                    self.walk_whole.add((line, price))
                if fitted is None or limit > fitted[0]:
                    fitted = (limit, count)
            elif self.price_sorted(seen):
                return True
            elif count <= 2 * len(rows) and over is None:
                page_on(args, page)
                return True
            else:
                if over is None or limit < over[0]:
                    over = (limit, count)
                size = max(size, len(rows))
            if over is None:
                return True
            if fitted is None:
                prices = sorted(p for p in (self.price_of(i) for i, _ in rows) if p is not None)
                if not prices:
                    return True
                at = min(len(prices) - 1, int(len(prices) * WALK_FILL * size / max(over[1], 1)))
                limit = min(int(prices[at]), over[0] - 1)
                continue
            low, high = fitted, over
            if high[0] - low[0] <= max(1, WALK_GAP * price) or low[1] >= WALK_FILL * size:
                return True
            share = (WALK_FILL * size - low[1]) / max(1, high[1] - low[1])
            limit = int(low[0] + (high[0] - low[0]) * min(0.9, max(0.1, share)))
        return True

    def fit_signs(self, number: int | None) -> set[str]:
        return {t for value, _ in self.value_words(number) for t in _value_tokens(value)} if number else set()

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
        self.narrow_capped(cart)
        room = self.compare_room() if self.compare_facts() is True else 0
        index = self.lead_index() if self.lead_calls else {}
        kind_of = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')

        def lead(i: str) -> tuple[bool, bool]:
            if i not in index:
                return (True, True)
            return (not index[i][0], index[i][1] < 2)

        def ranked(line: str) -> tuple[list[str], int] | None:
            price = self.price_of(line)
            label = kind_of(line)
            kind = label.strip().lower()
            if price is None or not kind:
                return None
            owner = self.owner_of(label)
            if owner and not self.proves(line, owner):
                price = max(price, self.each_cap(owner) or _money(self.budget) or price)
            signs = self.fit_signs(owner)

            def shows(i: str) -> bool:
                return bool(signs) and len(signs & _text_words(_dump(self.rows.get(i) or {}))) >= FIT_SHARE * len(signs)

            def miss(i: str) -> Any:
                return self.floor_miss(i, owner) or self.title_miss(i, owner)

            def under(i: str) -> bool:
                return price > (self.price_of(i) if self.price_of(i) is not None else float('inf'))
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and kind_of(i).strip().lower() == kind and under(i)]
            pool.sort(key=lambda i: (miss(i), not shows(i), self.price_of(i) or 0.0))
            first = sorted([i for i in pool if i in self.value_rows and not miss(i)], key=lead)
            return (first + [i for i in pool if i not in first], len(first))
        picks: list[str] = []
        extra = 0
        for line in cart:
            got = ranked(line)
            if got is None:
                continue
            pool, leads = got
            more = 0 if room else min(LEAD_OPENS, max(0, leads - 2))
            extra += more
            picks += [i for i in pool[:(room or 2) + more] if i not in picks]
        limit = room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart))) + extra
        return self.fill_facts(picks[:limit], self.tail() + 6)

    def kind_rows(self, number: int, observation: Any) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        found = [i for i, _ in self.records_in(observation)]
        cap = self.unit_cap(number)
        prices = [self.price_of(i) for i in found]
        if cap is not None and prices and all(p is not None and p > 10 * cap for p in prices):
            cap = None
        return [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and (cap is None or (self.price_of(i) or 0) <= cap)]

    def answer_tries(self, number: int) -> list[tuple[list[str], list[str]]]:
        pairs = self.value_words(number)
        fresh = [v for v, told in pairs if told]
        if not fresh:
            return []
        lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I)]
        values = lead + [v for v, _ in pairs if v not in lead]
        stated = [at for at, v in enumerate(values) if v not in fresh]
        drop = stated[-1] if stated else 0
        rest = values[:drop] + values[drop + 1:]
        name = self.items[number - 1].name
        noun = _search_noun(name)
        if len(values) > 1:
            tries = [values, rest + [noun], rest] if noun and noun.lower() not in ' '.join(rest).lower() else [values, rest]
        else:
            tries = [[values[0], name], values] if lead else [values]
        tries = tries[:3]
        trimmed = [self.store_words(v) for v in values]
        if trimmed != values:
            tries.insert(1, trimmed)
        return [(words, [v for v in values if v not in words]) for words in tries if words]

    def store_words(self, value: str) -> str:
        key = (len(self.full), len(self.rows))
        if self.vocab_cache[0] != key:
            words: set[str] = set()
            for record in self.full.values():
                for v in (_fact_block(record) or {}).values():
                    if isinstance(v, (str, int, float)) and not isinstance(v, bool):
                        words.update(re.findall('[a-z0-9]+', str(v).lower()))
            self.vocab_cache = (key, words)
        parts = value.split()
        kept = [w for w in parts if re.search('\\d', w) or set(re.findall('[a-z0-9]+', w.lower())) <= self.vocab_cache[1]]
        return ' '.join(kept) if kept and len(kept) < len(parts) else value

    def answer_pages(self, tool: str, args: dict[str, Any], observation: Any, number: int, room: int) -> tuple[list[str], int]:
        rows: list[str] = []
        used = 0
        while used < min(VALUE_PAGES, room) and not self.finished and not self.price_sorted(observation):
            page = self.paging(tool, observation)
            if not page or page[3] is None or page[0] <= page[1]:
                break
            faults: list[str] = []
            args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults or self.call_mark(tool, args) in self.read_calls:
                break
            reply = self.act(tool, args)
            used += 1
            if reply is None:
                break
            observation = reply.get('observation')
            self.observe(tool, observation)
            fresh = [i for i in self.kind_rows(number, observation) if i not in rows]
            if not fresh:
                break
            rows += fresh
        return (rows, used)

    def value_search(self, numbers: list[int]) -> str:
        plan = self.value_template()
        if not plan or self.left() < self.tail() + VALUE_ROOM:
            return ''
        tool, base, field = plan
        cheapest = self.brief.get('pick') == 'cheapest'
        budget = min(8, self.left() - self.tail() - VALUE_KEEP)
        todo = [n for n in numbers if self.answer_tries(n)]
        notes: list[str] = []
        hits: list[tuple[int, list[str]]] = []
        cat_key = self.category_key()

        def rank(rows: list[str], number: int, left_out: list[str]) -> None:
            home = self.home_label(number)
            tokens = [_run_tokens(v) for v in left_out]
            elsewhere = lambda i: bool(cat_key and home) and _words(str((self.rows.get(i) or {}).get(cat_key) or '')) != home
            carried = lambda i: sum(_holds_run(_run_tokens(_dump(self.rows.get(i) or {})), t) for t in tokens if t)
            cost = lambda i: self.price_of(i) if cheapest and self.price_of(i) is not None else 0.0
            rows.sort(key=lambda i: (elsewhere(i), -carried(i), cost(i)))
        for place, number in enumerate(todo):
            later = len(todo) - place
            for attempt, (words, left_out) in enumerate(self.answer_tries(number)):
                if budget < 1 or (attempt and budget <= later):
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
                rows = self.kind_rows(number, observation)
                if rows and cheapest and budget > later + 2:
                    more, used = self.answer_pages(tool, args, observation, number, budget - later - 2)
                    budget -= used
                    rows += [i for i in more if i not in rows]
                rank(rows, number, left_out)
                notes.append(_dump(args.get(field)) + ': ' + (', '.join(rows[:6]) or 'no row of that kind'))
                if rows:
                    hits.append((number, rows))
                    break
        for share_of, (number, rows) in zip(range(len(hits), 0, -1), hits):
            share = min(3, max(1, budget // share_of))
            if budget < 1 or self.finished:
                break
            opened = self.fill_facts([i for i in rows if i not in self.full][:share], self.tail() + VALUE_KEEP)
            budget -= len(opened)
            if opened:
                notes.append('opened: ' + ' | '.join(opened)[:2400])
        if not notes:
            return ''
        self.trace.append({'kind': 'value_search', 'seen': [s[:200] for s in notes]})
        order = ', lowest price first' if cheapest else ''
        return "[Cairn searched each such item's requirement values together and read the first fitting-kind rows" + order + '] ' + '\n'.join(notes)

    def fit_queries(self, number: int, spelt: dict[str, str]) -> list[str]:
        pairs = self.value_words(number)
        noun, words = self.hunt_words(number)
        firsts = [v for v, _ in pairs][:1] or ['']
        tries = [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in firsts]
        tries += [f'{value} {noun}'.strip() for value, _ in pairs] + [value for value, _ in pairs if noun] + [f'{word} {noun}'.strip() for word in words[:HUNT_FIT_WORDS]] + ([noun] if noun else [])
        if not spelt:
            return list(dict.fromkeys(tries))
        pattern = '(?<![a-z])(' + '|'.join(map(re.escape, spelt)) + ')(?![a-z])'
        done = {' '.join(str(v).lower().split()) for a in self.searched + [a for _, a in self.read_args.values()] for v in a.values() if isinstance(v, str)}
        out: list[str] = []
        for query in tries:
            out.append(re.sub(pattern, lambda m: spelt[m.group(1).lower()], query, flags=re.I))
            if ' '.join(query.lower().split()) not in done:
                out.append(query)
        return list(dict.fromkeys(out))

    def value_returns(self, tool: str, field: str) -> dict[str, list[set[str]]]:
        counts: dict[frozenset[str], int] = {}
        found: list[tuple[set[str], list[str], int | None]] = []
        for mark, (name, args) in list(self.read_args.items()):
            query = args.get(field) if isinstance(args, dict) else None
            if name != tool or not isinstance(query, str):
                continue
            seen = self.read_calls.get(mark)
            words = _text_words(query)
            count = self.match_count(tool, seen)
            if count is not None:
                counts[frozenset(words)] = count
            found.append((words, [i for i, _ in self.records_in(seen)], count))
        out: dict[str, list[set[str]]] = {}
        for words, ids, count in found:
            loose = {w for other, n in counts.items() if count is not None and n == count and other < words for w in words - other}
            for ident in ids:
                out.setdefault(ident, []).append(words - loose)
        return out

    @_soft(list)
    def hunt_fits(self) -> list[str]:
        if self.fit_hunted or self.clock() > HUNT_BY or not (plan := self.value_template()):
            return []
        tool, base, field = plan
        keep = self.tail() + len(self.items) + 1
        if (spare := self.left() - keep) < 3:
            return []
        self.fit_hunted = True
        cat_key = self.category_key()
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        held = [label(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0] if cat_key else []
        numbers = [n for n, item in enumerate(self.items, 1) if all((not self.owns(item, mark) for mark in held))] or [*range(1, len(self.items) + 1)]
        spelt = {number: self.store_spellings(number) for number in numbers}
        wanted = {number: {w for value, _ in self.value_words(number) for w in _value_tokens(value)} | set(spelt[number].values()) for number in numbers}
        paged = self.unread_pages(tool, wanted, min(FIT_PAGES, spare // 2))
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP)
        spent = 0
        if room >= 3:
            share = max(2, room // max(1, len(numbers)))
            for number in numbers:
                used = 0
                for query in self.fit_queries(number, spelt[number]):
                    if spent >= room or used >= share or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
                        break
                    faults: list[str] = []
                    args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                    if faults:
                        continue
                    reply = self.act(tool, args)
                    used += 1
                    spent += 1
                    if reply is None:
                        return []
                    self.observe(tool, reply.get('observation'))
        returns = self.value_returns(tool, field)
        index = self.lead_index() if self.lead_calls else {}
        by_order = self.brief.get('pick') in ('most', 'least')
        picks: list[str] = []
        for number in numbers:
            item = self.items[number - 1]
            cap = self.unit_cap(number)
            pool = [i for i in self.seen_order if i not in self.full and self.buyable(i) and (not cat_key or self.owns(item, label(i))) and (cap is None or (self.price_of(i) or 0) <= cap)]
            words = wanted.get(number) or set()
            values = [v for v in (set(_value_tokens(v)) for v, _ in self.value_words(number)) if v]
            led = {i for i, (short, hits, rank, owners) in index.items() if number in owners and (short or hits >= 2 or rank < LEAD_TOP)}
            fits = [_codes(need.partition(':')[2]) for n, need in self.needs_now() if n == number and _codes(need.partition(':')[2])]

            def rank(i: str) -> tuple:
                seen = _text_words(_dump(self.rows.get(i) or {}))
                strings = ' '.join((str(v) for v in (self.rows.get(i) or {}).values() if isinstance(v, str)))
                fit = bool(fits) and all((_clause_covers(strings, cs) for cs in fits))
                shown = sum((1 for v in values if v <= seen or any((v <= q for q in returns.get(i, ())))))
                if by_order:
                    last = self.pick_order(i)
                else:
                    last = self.price_of(i) if self.price_of(i) is not None else float('inf')
                return (not fit, -shown, i not in led, -len(words & seen), last)
            pool.sort(key=rank)
            picks.extend(pool[:HUNT_FIT_OPENS])
        read: list[str] = []
        for chunk in [picks[k:k + HUNT_FIT_OPENS] for k in range(0, len(picks), HUNT_FIT_OPENS)]:
            if self.clock() > HUNT_BY + HUNT_GRACE:
                break
            read.extend(self.fill_facts(chunk, keep))
        self.trace.append({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return read

    def slice_seen(self, number: int) -> bool:
        cat_key = self.category_key()
        line = next((i for i in self.item_ids(number) if i in self.cart_ids()), '')
        price = self.price_of(line) if line else None
        if price is None or not cat_key or (line, price) not in self.walk_whole:
            return False
        label = str((self.rows.get(line) or {}).get(cat_key) or '')
        ids = self.item_ids(number)
        if any(str((self.rows.get(i) or {}).get(cat_key) or '') != label for i in ids):
            return False
        return not [i for i in ids if i != line and i not in self.full and self.buyable(i) and self.price_of(i) is not None and self.price_of(i) < price]


    @_soft('')
    def hunt_cheaper(self) -> str:
        mark = _dump([self.needs_now(), self.budget, sorted(self.gone), self.price_moves])
        if self.brief.get('pick') != 'cheapest' or self.hunts >= HUNT_ROUNDS or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > HUNT_BY:
            return ''
        tool, base, field = plan
        late = self.refused_at >= 0
        room = min(HUNT_STEPS, self.left() - self.tail() - (1 if late else self.hunt_keep()) - 2 * len(self.items))
        if room < 3:
            return ''
        self.hunt_mark = mark
        numbers = [n for n, _ in enumerate(self.items, 1) if not self.slice_seen(n)]
        if not numbers:
            self.trace.append(dict(kind='hunt_skipped', why='every cheaper slice shown and read'))
            return ''
        self.hunt_deep = late
        self.hunts += 1
        share = max(3, room // len(numbers))
        spent = gained = 0
        queue = list(numbers)
        while queue and spent < room and (not self.finished):
            number = queue.pop(0)
            used, new = self.hunt_item(number, tool, base, field, min(share, room - spent))
            spent, gained = (spent + used, gained + new)
        self.trace.append(dict(kind='hunt', steps=spent, new_rows=gained, cart=self.cart_ids(), items=numbers))
        if not spent:
            return ''
        self.wider_held = True
        return f'Cairn ran {spent} more searches for a cheaper fitting listing, one step each, and they showed {gained} more rows.'

    def pick_figure(self, ident: str) -> float | None:
        measure = _roots(str(self.brief.get('pick_measure') or ''))
        if not measure:
            return None
        record = (_fact_block(self.full[ident]) or {}) if ident in self.full else {}
        for source in (record, self.rows.get(ident) or {}):
            for key, value in source.items():
                if _roots(str(key)) & measure and not isinstance(value, (dict, list)):
                    figure = re.search('\\d+(?:\\.\\d+)?', str(value).replace(',', ''))
                    if figure:
                        return float(figure.group())
        return None

    def pick_order(self, ident: str) -> float:
        pick = self.brief.get('pick')
        if pick == 'cheapest':
            price = self.price_of(ident)
            return price if price is not None else float('inf')
        if pick in ('most', 'least'):
            figure = self.pick_figure(ident)
            return float('inf') if figure is None else -figure if pick == 'most' else figure
        return 0.0

    def widen_lanes(self, each: int) -> tuple[list[list[str]], list[int]]:
        per_item: dict[int, set[str]] = {}
        for number, need in self.needs_now():
            per_item.setdefault(number, set()).update(re.findall('[a-z0-9]{3,}', need.split(':', 1)[-1].lower()))
        every = {w for words in per_item.values() for w in words}
        weight = self.rare_weights(every)
        cat_key = self.category_key()
        lanes: list[list[str]] = []
        heads: list[int] = []
        for ids in self.item_groups():
            opened = sum(1 for i in ids if i in self.full)
            label = str((self.rows.get(ids[0]) or {}).get(cat_key) or '') if cat_key and ids else ''
            owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, label)]
            wanted = {w for n in owners for w in per_item.get(n, ())} if owners else every
            found = {i for n in owners for i in self.origin.get(n, ())}
            score: dict[str, float] = {}
            for ident in ids:
                held = wanted & set(re.findall('[a-z0-9]{3,}', _words(_dump(self.rows.get(ident) or {}))))
                score[ident] = sum(weight.get(w, 0.0) for w in held) + 0.001 * len(held)
            pool = sorted((i for i in ids if i not in self.full and self.buyable(i)), key=lambda i: (i not in found, -score[i], self.pick_order(i)))
            lanes.append(pool[:max(0, each - opened)])
            heads.append(max(0, 4 - opened))
        return (lanes, heads)

    def widen_singly(self) -> None:
        tool = self.facts_tool()
        if not tool or not self.single_target(tool):
            return
        lanes, heads = self.widen_lanes(WIDEN_EACH if len(self.items) <= 2 else 4)
        first = [lane[k] for k in range(4) for lane, head in zip(lanes, heads) if k < min(head, len(lane))]
        more = [lane[k] for k in range(max((len(lane) for lane in lanes), default=0)) for lane, head in zip(lanes, heads) if head <= k < len(lane)]
        cap = max(5, 2 * len(lanes) + 2)
        read = self.fill_facts(first[:cap][:8], 22)
        self.fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], 30)


class Opening:
    def opening_values(self, item: Item) -> list[str]:
        pointed = [need for _, need in self.refs]
        out: list[str] = []
        for must in item.musts:
            if ':' not in must or must in pointed:
                continue
            value = must.split(':', 1)[1].strip()
            floor = re.search(FLOOR, value, re.I)
            value = floor.group(1).strip() if floor and re.search('[a-z]', floor.group(1), re.I) else value
            if value and len(value.split()) <= 3 and not re.search(OPEN_NOT, value, re.I):
                out.append(value)
        return out

    def bare_values(self, item: Item, values: list[str]) -> list[str]:
        names = {m.split(':', 1)[1].strip().lower(): m.split(':', 1)[0] for m in item.musts if ':' in m}
        out = []
        for value in values:
            own = _roots(names.get(value.lower(), ''))
            kept = [w for w in value.split() if not (own and _roots(w) and _roots(w) <= own)]
            out.append(' '.join(kept) if kept else value)
        return out

    def opening_plan(self, item: Item, tool: str, base: dict[str, Any], field: str) -> dict[str, Any]:
        wanted = self.opening_values(item)
        noun = _search_noun(item.name)
        tries = list(dict.fromkeys(([' '.join(wanted[:2] + [noun])] if wanted else []) + [noun]))
        singles = [f'{w} {noun}' for w in wanted[:2]] if len(wanted) >= 2 else []
        bare = self.bare_values(item, wanted[:2])
        if wanted and bare != wanted[:2]:
            singles = [' '.join(bare + [noun])] + singles
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        scope = next(((k, o) for k, v in props.items() if k not in base and k != field and isinstance(v, dict) and isinstance(v.get('enum'), list) for o in v['enum'] if isinstance(o, str) and item.shelf and o.strip().lower() == item.shelf.strip().lower()), None)
        scoped = ' '.join(wanted[:2]) if scope and wanted and ' '.join(wanted[:2]) not in tries else ''
        return {'wanted': wanted, 'noun': noun, 'tries': [scoped] + tries if scoped else tries, 'singles': singles, 'scope': scope, 'scoped': scoped}

    def search_reach(self, tool: str, seen: Any) -> int | None:
        page = self.paging(tool, seen)
        top = self.page_last(tool, page[2]) if page else None
        if not page or top is None:
            return None
        return int(max(top + page[1], top * page[1]))


    def _c_short_rows(self, number: int, text: str, found: Any, rows: list[str], shown: list[str], stop_at: int) -> list[str]:
        proven = []
        for i in self.item_ids(number):
            if i in self.full and self.proves(i, number) and self.price_of(i) is not None:
                proven.append(self.price_of(i))
        below = sorted((i for i in rows if i not in self.full and self.price_of(i) is not None and (not proven or self.price_of(i) < min(proven))), key=lambda i: self.price_of(i) or 0.0)
        shown.append(f'{text}: ' + self.show(found))
        if below and self.step < stop_at:
            shown += self.fill_facts(below[:SHORT_OPENS], self.tail() + HUNT_KEEP // 2)
        return shown

    def short_value_search(self, number: int, item: Item, tool: str, base: dict[str, Any], field: str, first: tuple[dict[str, Any], Any], stop_at: int) -> list[str]:
        args, seen = first
        page = self.paging(tool, seen)
        reach = self.search_reach(tool, seen)
        if self.brief.get('pick') != 'cheapest' or not page or reach is None or page[0] <= reach:
            return []
        query = _text_words(str(args.get(field) or ''))

        def phrasings(must: str) -> list[str]:
            prop, _, value = must.partition(':')
            value = value.strip()
            words = [w for w in re.findall('[a-z0-9]+', prop.lower()) if w not in query]
            if not value or len(re.sub('[^a-z0-9]', '', value.lower())) > SHORT_VALUE_CHARS or not words:
                return []
            return list(dict.fromkeys([f'{value} {prop.strip()}', f'{value} {words[0]}']))
        def attempts() -> Any:
            for must in item.musts:
                yield from phrasings(must)
        shown: list[str] = []
        for text in attempts():
            faults: list[str] = []
            call = _shape({**base, field: text}, self.schemas.get(tool), 'args', faults)
            if faults or self.finished or self.step >= stop_at or self.call_mark(tool, call) in self.read_calls:
                continue
            reply = self.act(tool, call)
            if reply is None:
                break
            found = reply.get('observation')
            self.observe(tool, found)
            rows = self.kind_rows(number, found)
            self.trace.append(dict(kind='short_value_search', item=number, query=text, rows=len(rows)))
            if rows:
                return self._c_short_rows(number, text, found, rows, shown, stop_at)
        return shown


    def _c_open_item(self, number: int, item: Item, tool: str, base: dict[str, Any], field: str, stop_at: int, shown: list[str], sweeps: list[tuple[int, dict[str, Any], Any]]) -> tuple[bool, Any]:
        got = self.opening_plan(item, tool, base, field)
        tries, singles, scope, scoped, noun = (got['tries'], got['singles'], got['scope'], got['scoped'], got['noun'])
        first: tuple[dict[str, Any], Any] | None = None
        while tries:
            query = tries.pop(0)
            faults: list[str] = []
            in_scope = bool(scoped) and query == scoped and scope is not None
            asked = dict(base)
            if in_scope:
                asked[scope[0]] = scope[1]
            asked[field] = query
            args = _shape(asked, self.schemas.get(tool), 'args', faults)
            if faults or self.finished or self.step >= stop_at:
                break
            reply = self.act(tool, args)
            if reply is None:
                return (True, first)
            seen = reply.get('observation')
            self.observe(tool, seen)
            rows = [i for i, _ in self.records_in(seen)]
            if in_scope:
                shown.append(f'{query} (in {scope[1]}): ' + (self.show(seen) if rows else 'no rows'))
                self.origin.setdefault(number, []).extend((i for i in rows if i not in self.origin.get(number, [])))
                continue
            if not rows:
                refused = _failed(seen)
                shown.append(f'{query}: ' + ('the store refused the call: ' + self.show(seen) if refused else 'no rows'))
                if singles and query not in singles and query != noun and (not _failed(seen)):
                    tries = [t for t in singles if t not in tries] + tries
                continue
            self.searched = [*self.searched, dict(args)][-8:]
            shown.append(f'{query}: ' + self.show(seen))
            if got['wanted'] and query != noun:
                self.origin.setdefault(number, []).extend((i for i in rows if i not in self.origin.get(number, [])))
                sweeps.append((number, args, seen))
                if first is None:
                    first = (args, seen)
            shown += self.more_rows_for_keys(tool, args, seen, stop_at, number)
            tries = [t for t in tries if t not in singles]
            if self.rows_of_item(number) >= OPEN_EACH:
                break
        return (False, first)

    def _c_widen_reads(self, stop_at: int) -> None:
        start = self.step
        found = [n for n in range(1, len(self.items) + 1) if self.rows_of_item(n)]
        while self.step - start < self.max_steps // OPEN_SHARE and self.step < stop_at and (not self.finished):
            if min((self.records_of_item(n) for n in found), default=OPEN_EACH) >= OPEN_EACH:
                return
            had = len(self.full)
            self.widen()
            if len(self.full) == had:
                return

    def first_moves(self) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < OPEN_ITEMS:
            return ''
        tool, base, field = plan
        self.env_gap = OPEN_GAP
        shown: list[str] = []
        sweeps: list[tuple[int, dict[str, Any], Any]] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - OPEN_LATER * len(self.items) - HUNT_KEEP // 2
        for number, item in enumerate(self.items, 1):
            aborted, first = self._c_open_item(number, item, tool, base, field, stop_at, shown, sweeps)
            if aborted:
                return '\n'.join(shown)
            if first is not None:
                shown += self.short_value_search(number, item, tool, base, field, first, stop_at)
        shown += self.value_pages(tool, sweeps, stop_at)
        if self.rows and self.roles.get('ask') and self.msgs_free() > 0:
            self._c_widen_reads(stop_at)
        self.env_gap = ENV_GAP
        self.trace.append(dict(kind='first_moves', rows=len(self.rows), opened=len(self.full)))
        swept = self.series_sweep()
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        if swept:
            shown.append(swept)
        proof = self.evidence(list(self.full.values()))
        if proof:
            shown.append(proof)
        return '\n'.join(shown)


class Cairn(KeyWeights, WordMatch, CapNarrowing, NeedKeys, SideBySide, CheapHunt, Opening):

    def __init__(self, problem: dict[str, Any]):
        self.word_counts: list[tuple[frozenset[str], int]] = []
        self.word_votes = [0, 0]
        self.word_pages = [0, 0]
        self.single_hits: dict[str, int] = {}
        self.word_tested = False
        self.any_word_on = False
        self.word_told = False
        self.word_withdrawn = False
        self.dead_models: set[str] = set()
        self.narrowed_lines: set[str] = set()
        self.last_model_error = ''
        self.shown_cache: tuple[Any, str] = (None, '')
        self.walk_whole: set[tuple[str, float]] = set()
        self.vocab_cache: tuple[Any, set[str]] = (None, set())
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
        self.audits = 0
        self.audit_reads = 0
        self.offer_seen: dict[str, int] = {}
        self.gone: dict[str, int] = {}
        self.unavailable: set[str] = set()
        self.sold_lines: set[str] = set()
        self.note_sold = False
        self.held = 0
        self.id_args: set[tuple[str, str]] = set()
        self.cart_said = ''
        self.refused_at = -1
        self.hunt_deep = False
        self.leads: list[str] = []
        self.refuse_blocks = 0
        self.pushed = False
        self.built: list[str] = []
        self.dropped: set[str] = set()
        self.added_at: dict[str, int] = {}
        self.late_held = False
        self.cheap_holds = 0
        self.dear_paged: set[int] = set()
        self.cheap_named: set[tuple[str, str]] = set()
        self.self_swapped: set[str] = set()
        self.check_better: dict[str, list[str]] = {}
        self.agreed = False
        self.clause_swapped = False
        self.cap_memo: dict[int, tuple[tuple[int, float | None], float | None]] = {}
        self.agreed_pairs: list[tuple[str, str]] = []
        self.swap_held: int | None = None
        self.taken_out: dict[str, int] = {}
        self.backs = 0
        self.back_version = -1
        self.weak_holds = 0
        self.weak_noted: set[str] = set()
        self.proofs: dict[str, list[str]] = {}
        self.lead_items: dict[str, list[str]] = {}
        self.verdicts: dict[str, bool] = {}
        self.confirmed: str | None = None
        self.completed = False
        self.reopened = False
        self.link_tried: set[str] = set()
        self.spell_tried: set[tuple[str, str]] = set()
        self.spell_tries: dict[tuple[str, str], int] = {}
        self.lane_misses: dict[int, int] = {}
        self.sibling_of: dict[int, dict[str, str]] = {}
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
        self.ref_other: set[str] = set()
        self.ref_end: dict[str, str] = {}
        self.ref_locks: dict[str, tuple[str, str]] = {}
        self.cart_moved: tuple[int, list[str], list[str]] = (-1, [], [])
        self.dry_searches = 0
        self.dry_notes = 0
        self.below_rounds = 0
        self.unstated_read = False
        self.shelf_checked: set[int] = set()
        self.key_checked: set[str] = set()
        self.excl_noted: set[str] = set()
        self.excl_held = False
        self.trails = 0
        self.trail_blocks = 0
        self.compare_ok = 0
        self.compare_bad = 0
        self.tool_keys: dict[str, set[str]] = {}
        self.view_keys: dict[str, tuple[int, set[str]]] = {}
        self.read_cache: dict[str, tuple[int, int, str]] = {}
        self.pages_read = 0
        self.origin: dict[int, list[str]] = {}
        self.swept = False
        self.series_swept: set[tuple[int, frozenset[str]]] = set()
        self.code_swept: set[str] = set()
        self.code_used = [0, 0, 0]
        self.must_checked: set[tuple[int, str]] = set()
        self.shapes: dict[str, dict[str, Any] | None] = {}
        self.price_key: str | None = None
        self.stock_key: str | None = None
        self.cheaper_marks: set[str] = set()
        self.page_cheap_marks: set[str] = set()
        self.widen_sent: set[str] = set()
        self.wider_held = False
        self.price_moves = 0
        self.top_count = 0
        self.count_heads: dict[int, set[str]] = {}
        self.paged_obs: list[Any] = []
        self.plan_order: list[int] = []
        self.lanes: dict[int, list[str]] = {}
        self.lane_found: dict[int, int] = {}
        self.lane_spent: dict[int, int] = {}
        self.lane_used: dict[int, set[str]] = {}
        self.late_asked = False
        self.one_product: set[int] = set()
        self.list_asks = 0
        self.note_turned = False
        self.note_again = False
        self.cheap_ended = False
        self.need_notes = 0
        self.split_heard = False
        self.cap_told = False
        self.apart: dict[str, dict[int, list[str]]] = {}
        self.follow_up: list[tuple[int, list[str], bool]] = []
        self.listing = True
        self.line_holds = 0
        self.bound: list[tuple[int, int]] = []
        self.fit_holds = 0
        self.set_holds = 0
        self.searched: list[dict[str, Any]] = []
        self.link_searches = 0
        self.link_hops: dict[str, int] = {}
        self.link_seen: dict[str, list[str]] = {}
        self.link_more: dict[str, tuple[str, Any] | None] = {}
        self.trail_notes: list[str] = []
        self.hunts = 0
        self.env_gap = ENV_GAP
        self.env_spent = 0.0
        self.env_count = 0
        self.read_calls: dict[str, Any] = {}
        self.read_args: dict[str, tuple[str, dict[str, Any]]] = {}
        self.value_rows: set[str] = set()
        self.lead_calls: dict[str, tuple[str, dict[str, Any], set[int]]] = {}
        self.lead_done: dict[str, int] = {}
        self.lead_last: list[str] = []
        self.trail_finds: list[set[str]] = []
        self.order_blind: bool | None = None
        self.row_keys: set[str] = set()
        self.refuse_trailed = False
        self.env_at = 0.0
        self.hunt_stem: dict[tuple[int, tuple[str, ...]], str] = {}
        self.hunt_no_noun: set[int] = set()
        self.bare_pages: dict[str, int] = {}
        self.code_tries: list[bool] = []
        self.codes_dead = False
        self.code_hunts = 0
        self.code_hunted: set[str] = set()
        self.code_held = False
        self.hear_reads = 0
        self.json_model = ''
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
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1

    def hunt_spare(self) -> int:
        return self.left() - self.tail() - (1 if self.refused_at >= 0 else self.hunt_keep()) - 2 * len(self.items)

    def hunt_keep(self) -> int:
        return min(HUNT_KEEP, max(3, self.max_steps // 8)) if self.refused_at >= 0 else HUNT_KEEP

    def usage_cost(self, model: str, usage: dict[str, Any]) -> float:
        cost = usage.get('cost')
        return float(cost) if isinstance(cost, (int, float)) and (not isinstance(cost, bool)) and cost > 0 else 0.0

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        if self.cost <= limit and self.cost + HEAVY_ROOM <= SPEND_HARD:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= LIGHT_LINE else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        alive = lambda names: [m for m in names if m not in self.dead_models]
        for model in alive(models) or alive(MODEL_CHAIN)[:1]:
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
                transient = status is None or status in (402, 408, 425, 429) or (isinstance(status, int) and status >= 500)
                if not transient or tries >= (1 if status in (None, 408) else len(WAITS)):
                    break
                wait = WAITS[tries]
                if self.waited + wait > WAIT_TOTAL or self.model_room() - wait * 1.2 < CALL_FLOOR:
                    break
                tries += 1
                self.waited += wait
                time.sleep(wait * (0.9 + 0.1 * ((tries - 1) % 3)))
            if status == 402:
                self.no_credit = True
                return None
            gone = status in (403, 404) or (status in (400, 422) and re.search(MODEL_GONE, self.last_model_error, re.I))
            if gone:
                self.dead_models.add(model)
                self.trace.append({'kind': 'model_dropped', 'model': model, 'status': status})
        return None

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
        sent = messages
        if model.startswith('anthropic/') and len(messages) > 1:
            sent = list(map(dict, messages))
            for at in (0, len(sent) - 1):
                text = sent[at].get('content')
                if text and isinstance(text, str):
                    sent[at]['content'] = [{'type': 'text', 'text': text, 'cache_control': {'type': 'ephemeral'}}]
        body: dict[str, Any] = {'model': model, 'messages': sent, 'max_tokens': max_tokens, 'temperature': 0}
        if tools:
            body.update(tools=tools, tool_choice='auto')
        result = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
        data = result.data
        fail = {'kind': 'llm_fail', 'model': model, 'status': 0}
        if isinstance(data, dict) and data.get('choices'):
            self.cost += self.usage_cost(model, data.get('usage') or {})
            choice = data['choices'][0]
            message = choice.get('message') or {}
            if tools and choice.get('finish_reason') == 'length' and not message.get('tool_calls'):
                fail['body'] = 'cut at max_tokens with no call'
            elif message.get('content') or message.get('tool_calls'):
                return (message, 200)
            self.trace.append(fail)
            return (None, 0)
        error = result.error or {}
        fail['status'] = error.get('status')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            told = data['error']
            fail['status'] = _count(told.get('code'))
            error = {'body': told.get('message')}
        self.last_model_error = str(error.get('body') or '')
        fail['body'] = self.last_model_error[:200]
        self.trace.append(fail)
        return (None, fail['status'])

    def ask_json(self, prompt: str, models: list[str], max_tokens: int=1800) -> dict[str, Any] | None:
        for model in models:
            message = self.think([{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _json_obj((message or {}).get('content'))
            if got is not None:
                self.json_model = model
                return got
            if self.broke or self.no_credit or self.calls >= ALL_CALLS:
                return None
        return None

    def _b_landed(self, name: str, args: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
        step = data.get('step')
        self.step = step if isinstance(step, int) else self.step + 1
        if data.get('finished'):
            self.finished = True
        if name == self.roles.get('ask'):
            seen = data.get('observation')
        else:
            seen = data['observation'] = self.unspelled(name, data.get('observation'))
        self.note_read(name, args, seen)
        self.note_leads(name, args, seen)
        if name == self.roles.get('ask'):
            self.ask_events(seen)
        if name == self.facts_tool() and isinstance(seen, dict) and not _failed(seen) and self.ident(seen) and not _fact_block(seen):
            self.factless.add((name, self.ident(seen)))
        if name not in self.page_tools() or (isinstance(seen, dict) and seen.get('error')) or _failed(seen):
            return data
        shown = _dump(seen)
        for value in args.values():
            if isinstance(value, list):
                named = [v.strip() for v in value if isinstance(v, str) and v.strip() in shown]
            else:
                named = [value.strip()] if isinstance(value, str) else []
            self.opened.update(named)
            for ident in named:
                self.views.setdefault(ident, set()).add(name)
        return data

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        payload = {**self.binding, 'step': self.step + 1, 'action': {'name': name, 'args': args}}
        if (rest := self.env_at + self.env_gap - time.monotonic()) > 0:
            time.sleep(rest)
        self.env_at = time.monotonic()
        tries = 4
        while tries:
            tries -= 1
            began = time.monotonic()
            result = _env.post_verbose('/environment/call', payload)
            self.env_spent += time.monotonic() - began
            self.env_count += 1
            if isinstance(result.data, dict):
                return self._b_landed(name, args, result.data)
            error = result.error or {}
            status, body = error.get('status'), str(error.get('body') or '')
            self.trace.append({'kind': 'env_fail', 'status': status, 'body': body[:200]})
            if status in (400, 401, 402, 403, 404, 422):
                if status == 402:
                    self.broke = True
                return None
            if status != 409:
                continue
            low = body.lower()
            if any((word in low for word in ('finish', 'quarantin', 'finaliz'))):
                self.finished = True
                return None
            if found := re.search('expected (\\d+)', body):
                self.step = int(found.group(1)) - 1
            elif 'reuse' in low or 'different action' in low:
                self.step += 1
            else:
                return None
            payload['step'] = self.step + 1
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

        def usable(got: dict[str, Any]) -> Any:
            return _items(got.get('items')) and isinstance(got.get('roles'), dict) and got['roles'].get('buy')

        def make(entry: dict[str, Any]) -> Item:
            quantity = _count(entry.get('quantity'))
            item = Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), quantity if quantity and quantity > 0 else 1, [str(m) for m in _items(entry.get('musts')) if m])
            item.cap = _money(entry.get('price_cap'))
            return item

        def clash(kept: Item, item: Item) -> bool:
            return any((_words(a.split(':')[0]) == _words(b.split(':')[0]) and _words(a.partition(':')[2]) != _words(b.partition(':')[2]) for a in kept.musts for b in item.musts))
        lines = []
        for tool in self.tools:
            spec = tool['function']
            lines.append('- ' + f"{spec['name']}: {spec.get('description', '')} | parameters: {_dump(spec.get('parameters') or {})}")
        prompt = f"{BRIEF}\nTOOLS:\n{chr(10).join(lines)}\n\nREQUEST:\n" + self.request
        opening = self.view.get('opening')
        if opening is not None:
            prompt += '\n\nOPENING NOTE FROM THE STORE:\n' + _dump(_clip(opening, 1500))
        brief = self.ask_json(prompt, [LIGHT], 4000) or {}
        if not self.no_credit:
            if not usable(brief):
                brief = self.ask_json(prompt, [HEAVY, LIGHT], 2500) or brief
            elif self.shared_shelf(brief):
                again = self.ask_json(prompt, [HEAVY], 2500) or {}
                if usable(again):
                    brief = again
        while not brief and not self.no_credit and self.calls < ALL_CALLS and self.clock() < BRIEF_BY:
            time.sleep(BRIEF_GAP)
            brief = self.ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
        if brief:
            self.waited = 0
        self.brief = brief
        roles = brief.get('roles')
        self.roles = {k: v for k, v in (roles.items() if isinstance(roles, dict) else ()) if isinstance(v, str) and v in self.schemas}
        if self.roles.get('open') and (not self.roles.get('offer')):
            taken = set(self.roles.values())
            spare = [t for t in self.schemas if t not in taken and self.single_target(t) and (not self.lists_things(t))]
            if len(spare) == 1:
                self.roles['offer'] = spare[0]
                self.trace.append(dict(kind='page_role', tool=spare[0]))
        if not isinstance(brief.get('buy_args'), dict):
            brief['buy_args'] = {}
        if not isinstance(brief.get('refuse_args'), dict):
            brief['refuse_args'] = {}
        buy = self.roles.get('buy')
        wanted, avoid = (brief['buy_args'], brief['refuse_args'])
        if buy and buy == self.roles.get('refuse') and (not wanted or not avoid or wanted == avoid):
            fixed = self.ask_json(f'The store tool {buy} both checks out and ends without a purchase, depending on its arguments. Its schema: ' + _dump(self.schemas.get(buy)) + '\nReturn ONE JSON object and nothing else: {"buy_args": the fixed arguments that check out, "refuse_args": the fixed arguments that end without a purchase} (only the arguments that choose the mode).', [LIGHT, HEAVY], 1500) or {}
            checkout, walkaway = (fixed.get('buy_args'), fixed.get('refuse_args'))
            if isinstance(checkout, dict) and isinstance(walkaway, dict) and checkout != walkaway:
                brief['buy_args'] = checkout
                brief['refuse_args'] = walkaway
        self.items.extend((make(entry) for entry in _items(brief.get('items')) if isinstance(entry, dict)))
        merged: list[Item] = []
        became: dict[int, int] = {}
        for old, item in enumerate(self.items, 1):
            twin = next((m for m in merged if m.qty == item.qty and _words(m.shelf) == _words(item.shelf) and (not clash(m, item))), None) if item.shelf.strip() else None
            if twin is None:
                merged.append(item)
                became[old] = len(merged)
            else:
                became[old] = merged.index(twin) + 1
                twin.musts += [m for m in item.musts if m not in twin.musts]
                caps = [c for c in (twin.cap, item.cap) if c is not None]
                twin.cap = min(caps) if caps else None
                self.trace.append(dict(kind='items_merged', into=twin.name, dropped=item.name))
        self.items = merged or [Item('the requested product', '', 1, [])]
        self.scope_musts()
        size = len(self.items)
        for pair in (p for p in _items(brief.get('fits')) if isinstance(p, dict)):
            ends = (became.get(_count(pair.get('item')) or 0), became.get(_count(pair.get('with')) or 0))
            if all(ends) and ends[0] != ends[1] and all((1 <= end <= size for end in ends)) and ends not in self.bound:
                self.bound.append(ends)
        def anchored(text: str) -> str:
            if any((text in item.musts for item in self.items)):
                return text
            key = _words(text.split(':')[0])
            return next((m for item in self.items for m in item.musts if _words(m.split(':')[0]) == key), text)
        for lookup in _items(brief.get('lookups')):
            text = anchored(str(lookup).strip())
            number = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 1)
            own = self.own_relation(text)
            if own != text:
                for item in self.items:
                    item.musts = [own if m == text else m for m in item.musts]
                self.trace.append(dict(kind='lookup_copy', was=text[:80], now=own[:80]))
                text = own
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))
        self.unmix()
        self.condition_musts()
        def positive(value: Any) -> Any:
            if isinstance(value, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', value):
                value = float(value)
            return value if isinstance(value, (int, float)) and (not isinstance(value, bool)) and (value > 0) else None
        budget = positive(brief.get('budget'))
        if budget is not None:
            self.budget = budget
        limit = _count(brief.get('messages'))
        if limit is None or limit < 0:
            if self.roles.get('ask'):
                self.msg_limit = 3
        else:
            self.msg_limit = limit
            self.cap_told = True
        steps = _count(brief.get('steps'))
        if steps is not None and 10 <= steps < self.max_steps:
            self.max_steps = steps
        def step_of(entry: Any) -> dict[str, Any] | None:
            if not isinstance(entry, dict) or not str(entry.get('step') or '').strip():
                return None
            when = str(entry.get('when') or '').strip().lower()
            return {'step': str(entry['step']).strip(), 'when': when if when in ('choose', 'order', 'end') else 'order', 'messages': max(0, _count(entry.get('messages')) or 0)}
        self.process.extend((p for p in map(step_of, _items(brief.get('process'))) if p is not None))
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['when'] in ('order', 'end') and p['messages']]
            self.reserve = min(max(talk), self.msg_limit) if talk else 0

    @_soft(None)
    def condition_musts(self) -> None:
        if not self.request or not self.items:
            return
        words = lambda text: set(_phrase(text))
        names = [words(item.name) | words(item.shelf or '') for item in self.items]
        span = range(len(self.items))

        def naming(text: str, n: int) -> bool:
            return bool(names[n]) and len(names[n] & words(text)) * 2 >= len(names[n])

        def conditional(low: str) -> tuple[str, str] | None:
            found = re.search('\\b(?:if|unless)\\b', low)
            if not found:
                return None
            head, tail = low[:found.start()], low[found.end():]
            if head.strip(' ,'):
                clause, after = tail, head
            else:
                clause, _, after = tail.partition(',')
            if not after.strip():
                return None
            if not any(naming(clause, n) and any(naming(after, m) for m in span if m != n) for n in span):
                return None
            return (clause, after)

        def inside(c: str, want: set[str], key: set[str], mine: set[str], shelf: set[str]) -> Any:
            got = words(c)
            return want <= got and key <= got and (mine and mine <= got or (shelf and shelf <= got))

        def guarded(number: int, need: str) -> Any:
            found = re.search('\\b(?:if|unless)\\b(.*)', need, re.I)
            if not found:
                return found
            others = [n for n in span if n != number - 1]
            return any(naming(found.group(1), n) for n in others) and not any(naming(need[:found.start()].partition(':')[2], n) for n in others)
        clauses: list[tuple[str, str]] = []
        rest: list[str] = []
        for sentence in re.split('(?<=[.!?;])\\s+|\\n+', self.request):
            if not sentence.strip():
                continue
            low = sentence.lower()
            pair = conditional(low)
            if pair is None:
                rest.append(low)
            else:
                clauses.append(pair)
                rest.append(pair[1])
        plain: set[str] = set()
        for said in rest:
            plain |= words(said)
        pointed = {need for _, need in self.refs}
        for number, item in enumerate(self.items):
            mine, shelf = words(item.name), words(item.shelf or '')
            for must in list(item.musts):
                prop, _, value = must.partition(':')
                if must in pointed or not value.strip() or re.search('\\b(?:if|unless)\\b', must, re.I):
                    continue
                want, key = words(value), words(prop)
                if not want or not key or want <= plain:
                    continue
                if any(inside(c, want, key, mine, shelf) for c, _ in clauses):
                    item.musts.remove(must)
                    self.trace.append({'kind': 'condition_only', 'item': number + 1, 'must': must})
        kept = []
        for number, need in self.refs:
            if guarded(number, need):
                self.trace.append({'kind': 'condition_not_pointer', 'item': number, 'must': need[:120]})
            else:
                kept.append((number, need))
        self.refs = kept

    def own_relation(self, need: str) -> str:
        prop, _, value = need.partition(':')
        first = re.match('\\s*([A-Za-z]+)(?![A-Za-z0-9])', value)
        if not first or not self.request or _roots(first.group(1)) & _roots(self.request) or re.search('\\b' + re.escape(first.group(1)) + '\\b', self.request, re.I):
            return need
        words = {w for w in re.findall('[a-z0-9]{4,}', value.lower())}
        sentences = [t.strip() for t in re.split('(?<=[.!?])\\s+', self.request) if t.strip()]
        scored = sorted(((len(words & set(re.findall('[a-z0-9]{4,}', t.lower()))), t) for t in sentences), key=lambda x: -x[0])
        if not scored or not words or scored[0][0] < 0.6 * len(words) or (len(scored) > 1 and scored[1][0] == scored[0][0]):
            return need
        if len(re.findall('[a-z0-9]+', scored[0][1].lower())) > 2 * len(re.findall('[a-z0-9]+', value.lower())):
            return need
        return f"{prop.strip()}: {scored[0][1].rstrip('.')}"

    def scope_musts(self) -> None:
        pointed = {str(x).strip() for x in _items(self.brief.get('lookups'))}
        roots = lambda text: _roots(' '.join(re.findall('[a-z0-9]+', str(text).lower())))
        sentences = [s for s in re.split('(?<=[.!?;])\\s+|\\n+', self.request) if s.strip()]
        said = [[r for w in _words(s).split() for r in roots(w)] for s in sentences]
        figures = lambda text: set(re.findall('\\d+(?:\\.\\d+)?', text))
        names = [roots(item.name) for item in self.items]
        shelves = [roots(item.shelf or '') for item in self.items]

        def named(words: list[str]) -> set[int]:
            held = set(words)
            out = set()
            for i, (mine, shelf) in enumerate(zip(names, shelves)):
                if shelf and shelf <= held:
                    out.add(i)
                elif mine and mine <= held and not (any((mine < wide <= held for wide in names)) and all((words.count(r) == 1 for r in mine))):
                    out.add(i)
            return out
        somewhere = set().union(*map(named, said)) if said else set()
        for must in sorted({m for item in self.items for m in item.musts if m not in pointed and ':' in m}):
            holders = [i for i, item in enumerate(self.items) if must in item.musts]
            if len(holders) < 2:
                continue
            prop, _, value = must.partition(':')
            need = roots(prop)
            stating = [words for s, words in zip(sentences, said) if need and need <= set(words) and figures(value) <= figures(s)]
            if not stating and _codes(value):
                stating = [words for s, words in zip(sentences, said) if set(_codes(value)) <= set(_codes(s))]
            hits = []
            for words in stating:
                hit = named(words) & set(holders)
                if not hit:
                    hits = []
                    break
                hits.append(hit)
            keep = set().union(*hits)
            if not keep:
                continue
            for i in holders:
                if i in keep:
                    continue
                if i in somewhere or any(((names[i] | shelves[i]) & (names[k] | shelves[k]) for k in keep)):
                    self.items[i].musts.remove(must)
                    self.trace.append({'kind': 'must_scoped', 'must': must, 'from': self.items[i].name, 'to': [self.items[k].name for k in sorted(keep)]})

    @staticmethod
    def shared_shelf(brief: dict[str, Any]) -> bool:
        shelves = [_words(str(e.get('shelf') or '')) for e in _items(brief.get('items')) if isinstance(e, dict)]
        shelves = [s for s in shelves if s]
        return len(shelves) != len(set(shelves))


    def _c_must_open(self, ident: str, item: Item) -> bool:
        price = self.price_of(ident)
        return not (ident not in self.full or price is None or not self.buyable(ident) or self.sold_out(ident) or (self.budget is not None and price * item.qty > self.budget))

    def _c_must_split(self, number: int, item: Item, must: str, needs: list[str], mine: list[str], changes: list[str], fits: list[str]) -> None:
        prop, pointed_value = (must.partition(':')[0], _words(self.ref_values.get(must) or ''))
        lines: dict[str, str] = {}
        for ident in mine:
            if not self._c_must_open(ident, item) or not all((self.need_met(ident, n) for n in needs if n != must)):
                continue
            own = ' '.join(sorted((_words(v) for v in self.prop_values(ident, prop) if _words(v))))
            if own:
                lines[ident] = own
        if len(set(lines.values())) < 2:
            return
        self.must_checked.add((number, must))
        item.musts = [m for m in item.musts if m != must]
        changes.append(f'{item.name}: "{must}" excludes one value only, and read listings state different values for it, so it no longer blocks')
        ranked = sorted(lines, key=lambda i: (bool(pointed_value) and lines[i] == pointed_value, self.price_of(i) or 0.0))
        fits += ranked[:3]
        self.trace.append(dict(kind='must_check', item=number, must=must, other_split=ranked[:3]))

    def _c_must_ask(self, number: int, item: Item, must: str, needs: list[str], pointed: set[str], block: dict[str, Any], ident: str, mine: list[str], changes: list[str]) -> bool:

        def flat(text: Any) -> str:
            return ' '.join(re.findall('[a-z0-9]+', str(text).lower()))
        chained = must in pointed
        self.must_checked.add((number, must))
        others = [n for n in needs if n != must]
        notes = [MUSTCHECK]
        if chained:
            notes.append(' The requirement was read as a value taken from another listing; when the request states the value itself, the requirement is that value alone, without any condition its words put on it.')
        if block:
            notes.append(' When the listing below has its own key for the property the request words name, write the requirement under that key.')
        notes.append('\n\nREQUEST:\n' + self.request + f'\n\nPRODUCT: {item.name}\nREQUIREMENT:\n{must}\nOTHER REQUIREMENTS OF THIS PRODUCT:\n' + '\n'.join(others))
        if block:
            notes.append(f'\nTHE LISTING IT KEEPS OUT (its keys and values): {_clip(_dump(block), 900)}')
        got = self.ask_json(''.join(notes), [HEAVY], 1500)
        if not isinstance(got, dict) or 'quote' not in got:
            return False
        quote, new = (str(got.get('quote') or '').strip(), str(got.get('requirement') or '').strip())
        old_prop, new_prop = (flat(must.partition(':')[0]), flat(new.partition(':')[0]))
        said = set(flat(quote).split())
        keyed = bool(new_prop) and any((flat(k) == new_prop for k in block)) and set(new_prop.split()) <= set(old_prop.split()) | said and (not any((flat(m.partition(':')[0]) == new_prop for m in item.musts if m != must))) and set(flat(new.partition(':')[2]).split()) <= said
        if not quote and not chained:
            item.musts = [m for m in item.musts if m != must]
            changes.append(f'{item.name}: "{must}" is not asked of this product, so it no longer counts')
        elif quote and len(flat(quote).split()) >= 2 and flat(quote) in flat(self.request) and flat(new) != flat(must) and (new_prop == old_prop or keyed) and (not chained or set(flat(new.partition(':')[2]).split()) <= said) and any((self.need_met(i, new) for i in [ident] + [r for r in mine if r != ident and r in self.full and self.buyable(r) and (not self.sold_out(r))])):
            item.musts = [new if m == must else m for m in item.musts]
            if chained:
                self.refs = [(o, n) for o, n in self.refs if n != must]
                self.brief['lookups'] = [x for x in _items(self.brief.get('lookups')) if str(x) != must]
                self.ref_values.pop(must, None)
                self.ref_other.discard(must)
                self.ref_end.pop(must, None)
            changes.append(f'{item.name}: "{must}" now reads "{new}" (the request says "{_clip(quote, 160)}")')
        else:
            self.trace.append(dict(kind='must_check', item=number, must=must, kept=True))
            return False
        self.trace.append(dict(kind='must_check', item=number, must=must, now=new if quote else None, row=ident))
        return True

    @_soft('')
    def must_check(self, buying: bool) -> str:
        if self.no_credit or HEAVY not in self.judges() or self.left() <= self.tail() + 2:
            return ''
        cart = self.cart_ids()
        pointed = {m for _, m in self.refs} | {str(x) for x in _items(self.brief.get('lookups'))}
        changes: list[str] = []
        fits: list[str] = []

        def carted(needs: list[str], mine: list[str]) -> bool:
            return buying and any((i in cart and all((self.need_met(i, n) for n in needs)) for i in mine))
        for number, item in enumerate(self.items, 1):
            needs = [n for o, n in self.needs_now() if o == number and (not self.described(number, n))]
            mine = self.item_ids(number)
            for must in [m for m in item.musts if m in self.ref_other and m in needs and (number, m) not in self.must_checked]:
                if len(changes) >= 2 or carted(needs, mine):
                    break
                self._c_must_split(number, item, must, needs, mine, changes, fits)
            needs = [n for n in needs if n in item.musts or n not in self.ref_other]
            if len(needs) < 2 or len(changes) >= 2 or carted(needs, mine):
                continue
            for ident in mine:
                if not self._c_must_open(ident, item):
                    continue
                miss = [n for n in needs if not self.need_met(ident, n) and (not (n in pointed and n not in self.ref_values))]
                if not 1 <= len(miss) <= 2 or any((m not in item.musts or (m in pointed and (not (self.ref_end.get(m, '') in cart and self.ref_end.get(m, '') not in mine))) for m in miss)):
                    continue
                todo = [m for m in miss if (number, m) not in self.must_checked]
                if not todo:
                    continue
                block = _fact_block(self.full.get(ident) or {}) or {}
                for must in todo:
                    if len(changes) >= 2 or not self._c_must_ask(number, item, must, needs, pointed, block, ident, mine, changes):
                        break
                now = [n for o, n in self.needs_now() if o == number and (not self.described(number, n))]
                fits += [i for i in mine if i in self.full and self.buyable(i) and (not self.sold_out(i)) and all((self.need_met(i, n) for n in now))][:3]
                break
        if not changes:
            return ''
        listed = f" Read listings that now state every requirement: {', '.join(dict.fromkeys(fits))}." if fits else ''
        return "Cairn checked a requirement that alone kept a read listing out against the request's own words: " + '; '.join(changes) + '.' + listed + ' Put the best fitting one in the cart (the pick rule still holds), then check out.'

    def need_met(self, ident: str, need: str) -> bool:
        said = _words(need.partition(':')[2]).split()
        if said[:1] == ['not'] and len(said) > 1 and self.measured(need) is None and (not _codes(need.partition(':')[2])):
            own = self.prop_values(ident, need.partition(':')[0])
            return bool(own) and (not any((set(said[1:]) & set(_words(v).split()) for v in own)))
        return self.states_all(ident, [need])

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
        if not prop.strip() or len(re.findall('[a-z0-9]+', value.lower())) < 4 or re.search('\\d', value):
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
        self.refile_needs()
        many = len(self.items) > 1
        brief = self.brief

        def pointed(m: str) -> str:
            if m not in self.ref_values:
                return m
            given = self.ref_values[m]
            other = '; wanted: any value except this one' if m in self.ref_other else ''
            return f'{m} (the page it points at gives: {given}{other})'

        def entry(number: int, item: Any) -> str:
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [pointed(m) for m in live if m not in told]
            bits = [f'item {number}: {item.name}' if many else f'item: {item.name}']
            if item.shelf:
                bits.append(f' (store label: {item.shelf})')
            bits.append(f', quantity {item.qty}; requirements: ')
            bits.append('; '.join(needs) if needs else 'none beyond the kind of product')
            if told:
                bits.append("; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told))
            gone = [m for m in dict.fromkeys(item.dropped) if m and m not in live]
            if gone:
                bits.append('; DROPPED: the shopper withdrew these after the request was written (no longer required, even where the request still states it): ' + '; '.join(gone))
            return ''.join(bits)
        parts = [entry(number, item) for number, item in enumerate(self.items, 1)]
        kinds = self.label_line()
        if kinds:
            parts.append(kinds)
        if self.budget is not None:
            reach = 'for each item' if brief.get('budget_scope') == 'each' else 'in total'
            parts.append(f"budget: at most {self.budget} {brief.get('budget_unit') or ''} {reach}".replace('  ', ' '))
        for number, item in enumerate(self.items, 1):
            if self.scoped_cap(number) is None:
                continue
            which = f' for item {number}' if many else ''
            parts.append(f"price limit{which}: at most {item.cap:g} {brief.get('budget_unit') or ''} for one {item.name}".replace('  ', ' '))
        pick = brief.get('pick')
        parts.append('pick: the cheapest listing that fits (lowest price)' if pick == 'cheapest' else 'pick: any listing that fits everything' if pick not in ('most', 'least') else
                     ('pick: the %s %s among fitting listings' % (pick, brief.get('pick_measure') or '')).replace('  ', ' '))
        if brief.get('in_stock_only', True) is not False:
            parts.append('in stock only')
        parts.extend((f'wish (tie-breaker only): {wish}' for wish in _items(brief.get('wishes'))))
        parts.extend((f'rule from the request: {rule}' for rule in _items(brief.get('rules'))))
        if brief.get('quiet_decline') is True:
            parts.append('if nothing fits: end without naming or suggesting any listing')
        moments = {'choose': 'before choosing', 'order': 'at the order (Cairn does it when you check out)', 'end': 'at an ending without a purchase (Cairn does it then)'}
        for step in self.process:
            parts.append(f"step the request asks for, {moments[step['when']]}: {step['step']}")
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.roles.get('offer')):
            bare = sorted((t for t in self.page_tools() | {self.roles.get('offer') or ''} if t and self.facts_from.get(t) is False))
            pages = sorted((t for t in self.page_tools() if t != facts))
            parts.append('listing attributes come from %s%s%s' % (facts, '; %s show none' % ', '.join(bare) if bare else '', "; a listing's page (what a chain of pages or a page check means) is shown by %s" % ' or '.join(pages) if pages else ''))
        return '\n'.join((f'- {p}' for p in parts))

    def status(self) -> str:
        left = self.left()
        text = '[Cairn] step %s of %s used, %s left.' % (self.step, self.max_steps, left)
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (self.buys == 0 and left <= len(self.items) + 5):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
            if len(self.items) > 1 and left > self.tail() + 2 and (lineless := self.missing_items()):
                text += ' No cart line yet for %s: cart the best listing already read for it (open one first only when none is read), then check out.' % ', '.join(('item %s (%s)' % (n, self.items[n - 1].name) for n in lineless))
        elif self.buys == 0:
            if left <= 12:
                text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
            elif not (self.cart_touched or self.step < self.max_steps // 2):
                text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        if self.clock() >= WIND_DOWN and left > self.tail() + 1:
            text += ' THE CLOCK IS NEARLY SPENT: set the cart to the chosen lines and check out within the next two turns; an episode that runs out of time earns nothing.'
        live = {need for _, need in self.needs_now()}
        lookups = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if self.buys == 0 < len(lookups):
            text += '\n[resolve first: open the listing each of these points at, and every listing its page refers to; the last page gives the value] %s' % ' | '.join(lookups[:3])
        if self.leads:
            text += '\n[review candidates] %s' % ', '.join(self.leads)
        if stated := self.stated_line():
            text += '\n' + stated
        if plan := (self.fit_plan() if self.bound and self.buys == 0 else ''):
            text += '\n' + plan
        sets = self.read_sets() if self.bound else []
        for _, lines in sets:
            if set(lines) == set(self.cart_ids()):
                break
        else:
            if sets:
                text += '\n[whole sets already read: every line states its requirements in its attributes or title, and each bound line fits the device by code] %s. Set the cart to one of these unless a record breaks a requirement.' % self.set_text(sets)
        if self.notes:
            text += '\n[changes so far] %s' % ' | '.join(self.notes[-4:])
        return '%s\n[ledger]\n%s' % (text, self.ledger())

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
        self.store_check()


    def _c_shelf_check(self, number: int, item: Item, labels: set[str], cat_key: str) -> None:
        shelf = (item.shelf or '').strip()
        if not shelf or number in self.shelf_checked or not labels:
            return
        if any((_roots(shelf) & _roots(label) or _words(label) == _words(shelf) for label in labels)):
            self.shelf_checked.add(number)
            return
        if not any((self.owner_of(label) == number and _roots(item.name) & _roots(label) for label in labels)) or any((_roots(shelf) & _roots(other.name) for other in self.items)):
            return
        key = self.request_key(shelf)
        if key or any((_fact_block(r) and self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) == number for i, r in self.full.items())):
            self.shelf_checked.add(number)
        if key and (not any((_holds_name(key, m.partition(':')[0]) for m in item.musts + item.told))):
            item.musts.append(f'{key}: {shelf}')
            item.shelf = ''
            self.owners_seen = {}
            self.version += 1
            self.trace.append(dict(kind='shelf_to_need', item=number, need=item.musts[-1]))

    def _c_rekeyed(self, prop: str, value: str, blocks: list[dict[str, Any]]) -> str | None:
        near = self.request_key(value.strip()) if value.strip() else ''
        literal = self.literal_value(prop, value, blocks)
        if near and _holds_name(prop, near) and len(_content(near)) > len(_content(prop)) and any((_words(k) == near for b in blocks for k in b)):
            return f'{near}: {value.strip()}'
        if literal:
            return f'{prop.strip()}: {literal}'
        if not value.strip() or any((_spelled(k) == _spelled(prop) or _twin(k, prop) for b in blocks for k in b)):
            return None
        counts: dict[str, int] = {}
        for b in blocks:
            for name in {_words(k) for k in b if _holds_name(prop, k)}:
                counts[name] = counts.get(name, 0) + 1
        most = [name for name, seen in counts.items() if seen > KEY_MOST * len(blocks)]
        return f'{most[0]}: {value.strip()}' if len(most) == 1 and len(_content(most[0])) > len(_content(prop)) else None

    @_soft(None)
    def store_check(self) -> None:
        cat_key = self.category_key()
        if not cat_key or not self.items:
            return
        labels = {str(r.get(cat_key) or '').strip() for r in self.rows.values()} - {''}
        pointed = {need for _, need in self.refs} | {str(x).strip() for x in _items(self.brief.get('lookups'))}
        for number, item in enumerate(self.items, 1):
            self._c_shelf_check(number, item, labels, cat_key)
            blocks = [b for b in (_fact_block(r) or {} for r in self.full.values() if self.owns(item, str(r.get(cat_key) or ''))) if b]
            if len(blocks) < 3:
                continue
            for need in [m for m in item.musts + item.told if m not in item.dropped]:
                if need in self.key_checked or need in pointed or ':' not in need:
                    continue
                self.key_checked.add(need)
                prop, _, value = need.partition(':')
                new = self._c_rekeyed(prop, value, blocks)
                if new is None:
                    continue
                self.key_checked.add(new)
                for held in (item.musts, item.told):
                    if need in held:
                        held[held.index(need)] = new
                self.version += 1
                self.trace.append({'kind': 'need_key', 'item': number, 'from': need, 'to': new})

    def literal_value(self, prop: str, value: str, blocks: list[dict[str, Any]]) -> str:
        if re.search(NEG_LEAD, value, re.I):
            return ''
        if not value.strip() or re.search('[0-9]', value) or _holds_run(_phrase(self.request), _phrase(value)):
            return ''
        seen = {str(v).strip() for b in blocks for k, v in b.items() if isinstance(v, (str, int, float)) and (_spelled(k) == _spelled(prop) or _twin(k, prop))}
        if not seen or any((_holds_run(_phrase(v), _phrase(value)) for v in seen)):
            return ''
        said = [_phrase(t) for t in re.split('[.!?;\\n]+', self.request) if _holds_run(_phrase(t), _phrase(prop))]
        found = [v for v in seen if _phrase(v) and not set(_phrase(v)) <= set(_phrase(value)) and any((_holds_run(t, _phrase(v)) for t in said))]
        return max(found, key=lambda v: len(_phrase(v))) if found else ''

    def request_key(self, value: str) -> str:
        words = _phrase(self.request)
        run = _phrase(value)
        starts = [i for i in range(len(words)) if run and words[i:i + len(run)] == run]
        if not starts:
            return ''
        skip = {self.category_key(), self.price_key, self.stock_key}
        keys = {_words(k) for r in self.full.values() for k in (_fact_block(r) or {})}
        keys |= {_words(k) for r in self.rows.values() for k, v in r.items() if k not in skip and isinstance(v, str) and (not re.search(ID_FIELD, _words(k), re.I))}
        best: tuple[int, int, str] | None = None
        for key in keys:
            name = _phrase(key)
            if not name:
                continue
            for i in range(len(words) - len(name) + 1):
                if words[i:i + len(name)] != name:
                    continue
                for start in starts:
                    gap = start - (i + len(name))
                    if 0 <= gap <= KEY_GAP and (best is None or (gap, -len(name)) < best[:2]):
                        best = (gap, -len(name), key)
        return best[2] if best else ''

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

        def tally(group: dict[str, Any], ident: str, block: dict[str, Any]) -> None:
            group['n'] += 1
            done: set[str] = set()
            for key, value in block.items():
                name = _words(key)
                if not name or name in done:
                    continue
                done.add(name)
                slot = group['keys'].setdefault(name, dict(n=0, values=[], per={}, plain={}))
                slot['n'] += 1
                raw = str(value).strip()
                text = raw.lower()
                slot['per'][ident] = text
                slot['plain'][ident] = _FIRST_SPELLING.get(raw, text).strip().lower()
                if text not in slot['values']:
                    slot['values'].append(text)

        def noisy(values: list[str]) -> bool:
            mean = sum((len(v) for v in values)) / len(values)
            if mean > 40 or sum((1 for v in values if ' / ' in v)) * 2 >= len(values):
                return True
            if len(values) < 4 or len(set(values)) != len(values) or not mean > 12:
                return False
            recur = sum((len(set(re.findall('[a-z]{3,}', v)) & set(re.findall('[a-z]{3,}', ' '.join((o for o in values if o is not v))))) > 0 for v in values))
            return recur * 2 < len(values)

        def merge(twin: dict[str, Any], slot: dict[str, Any]) -> None:
            for ident, text in slot['per'].items():
                twin['per'].setdefault(ident, text)
                twin['plain'].setdefault(ident, slot['plain'][ident])
                if text not in twin['values']:
                    twin['values'].append(text)
            twin['n'] = len(twin['per'])
        for ident in self.seen_order:
            record = self.full.get(ident)
            if record:
                block = _fact_block(record) or {}
                tally(groups.setdefault(str(record.get(cat_key) or 'listings') if cat_key else 'listings', dict(n=0, keys={})), ident, block)
        wanted = [(_words(item.shelf or ''), _words(item.name), {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}) for item in self.items]
        def kept_label(label: str) -> Any:
            return any((_words(label) in (shelf, name) or {w for w in _stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)
        matched = [label for label in groups if kept_label(label)]
        for label in [label for label in groups if matched and label not in matched]:
            del groups[label]
        table = []
        for label, group in sorted(groups.items(), key=lambda kv: -kv[1]['n']):
            kept: list[tuple[str, dict[str, Any]]] = []
            for name, slot in sorted(group['keys'].items(), key=lambda kv: (-kv[1]['n'], len(kv[0]))):
                values = list(slot['plain'].values())
                if not values or noisy(values):
                    continue
                twin = next((spec for other, spec in kept if self.twins(other, spec, name, slot)), None)
                if twin is None:
                    kept.append((name, slot))
                else:
                    merge(twin, slot)
            kept.sort(key=lambda kv: -kv[1]['n'])
            table += [(label, name, slot['n'], [v[:40] for v in slot['values'][:4]]) for name, slot in kept[:TABLE_KEYS]]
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
        matched = [(label, ids) for label, ids in groups.items() if any((_words(label) in (shelf, name) or {w for w in _stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)]
        best: dict[int, float] = {}
        for label, _ in matched:
            owner = self.owner_of(label)
            best[owner] = max(best.get(owner, 0.0), self.label_fit(label, owner))
        pool = [ids for label, ids in matched if not self.owner_of(label) or best[self.owner_of(label)] < 0.5 or self.label_fit(label, self.owner_of(label)) >= LABEL_SHARE * best[self.owner_of(label)]] or list(groups.values())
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
        schema = self.schemas.get(name) or {}
        for known in [v for v in self.shapes.values() if v]:
            if known['rows'] in lists and all((not known[part] or known[part] in observation for part in ('count', 'next'))):
                first = observation[known['rows']][0]
                shape = dict(rows=known['rows'], count=known['count'], next=known['next'], next_arg=None, price=known['price'] if known['price'] in first else None, stock=known['stock'] if known['stock'] in first else None)
                if shape['next']:
                    own = schema.get('properties') or {}
                    shape['next_arg'] = known['next_arg'] if known['next_arg'] in own else self.page_param(own, observation.get(shape['next']))
                    if not shape['next_arg']:
                        continue
                self.shapes[name] = shape
                self.trace.append(dict(kind='shape', tool=name, shape=shape, reused=True))
                return shape
        self.shapes[name] = None
        sample = {k: v[:3] if k in lists else v for k, v in observation.items()}
        got = self.ask_json(SHAPE + '\n\nTOOL: ' + name + ' | parameters: ' + _dump(schema) + '\n\nRESULT (first rows only):\n' + _dump(_clip(sample, 120))[:4000], [LIGHT, HEAVY], 2500) or {}
        rows = got.get('rows')
        if rows not in lists or not rows:
            return None
        first = observation[rows][0]
        props = schema.get('properties') or {}
        shape = dict(rows=rows)
        for part, home in (('count', observation), ('next', observation), ('next_arg', props), ('price', first), ('stock', first)):
            key = got.get(part)
            shape[part] = key if isinstance(key, str) and key in home else None
        if shape['next'] and (not shape['next_arg']):
            shape['next_arg'] = self.page_param(props, observation.get(shape['next']))
        total = shape['count']
        if total:
            value = observation[total]
            if isinstance(value, bool) or not isinstance(value, int):
                shape['count'] = None
        self.shapes[name] = shape
        if not self.price_key:
            self.price_key = shape['price']
        if not self.stock_key:
            self.stock_key = shape['stock']
        self.trace.append(dict(kind='shape', tool=name, shape=shape))
        return shape

    @staticmethod
    def page_param(props: dict[str, Any], value: Any) -> str | None:
        if isinstance(value, bool) or (value is not None and (not isinstance(value, int))):
            return None
        hits = [k for k, p in props.items() if isinstance(p, dict) and p.get('type') in ('integer', 'number') and (not p.get('enum'))]
        if len(hits) == 1:
            return hits[0]
        paged = [k for k in hits if re.search(PAGE_ARG, _snake(k), re.I) and not re.search('(?:^|_)(?:size|count|limit|per|max|min|most|least|total)(?:_|$)', _snake(k), re.I)]
        return paged[0] if len(paged) == 1 else None

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        listed = lambda node: isinstance(node, dict) and any((isinstance(v, list) and v and all((isinstance(r, dict) for r in v)) for v in node.values()))
        if isinstance(observation, dict) and not listed(observation):
            inner = [v for v in observation.values() if listed(v)]
            observation = inner[0] if len(inner) == 1 else observation
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
        rows, count, value = (observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next']))
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or (not isinstance(count, int)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        self.top_count = max(self.top_count, count)
        self.count_heads.setdefault(count, set()).add(_dump(rows[0])[:160])
        return (count, len(rows), shape['next_arg'], value)

    def page_last(self, name: str, param: str) -> int | float | None:
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(param)
        top = spec.get('maximum') if isinstance(spec, dict) else None
        return top if isinstance(top, (int, float)) and (not isinstance(top, bool)) else None

    def count_capped(self, count: int, shown: int) -> bool:
        if count > shown * AUTO_PAGES * (PAGE_REACH + 1):
            return True
        return count >= self.top_count and len(self.count_heads.get(count, ())) >= 2

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        if self.wide_search(name, args, observation):
            self.trace.append({'kind': 'wide_search_unpaged', 'tool': name})
            return ''
        pick = self.brief.get('pick')
        anyway = pick not in ('cheapest', 'most', 'least')
        if anyway and (self.max_steps >= SWEEP_BIG or not self.lacking_rows(observation)):
            return self.next_page_big(name, args, observation)
        if not (plan := self.paging(name, observation)):
            return ''
        count, shown, param, value = plan
        given = args.get(param)
        if isinstance(given, int) and not isinstance(given, bool):
            later = given not in (None, 0, 1)
        else:
            later = bool(str(given or '').strip())
        if value is None or later or count <= shown or (pick == 'cheapest' and self.price_sorted(observation)):
            return ''
        pages = min(-((shown - count) // shown), PAGE_REACH - int(anyway), AUTO_PAGES - self.pages_read, self.left() - self.tail() - self.page_room())
        if count > 2 * shown * (PAGE_REACH + 1):
            pages = min(pages, 1 if anyway or self.count_capped(count, shown) or self.left() - self.tail() < 12 else 2)
        if pages < 1:
            return '' if anyway else "\n[Cairn] This search matched %s listings and showed %s, in no price order. The pick counts every fitting listing: search with narrower words (the requirement's value) or page on with %s=%s." % (count, shown, param, _dump(value))
        texts = []
        while len(texts) < pages:
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if self.finished or reply is None:
                break
            self.pages_read += 1
            seen = reply.get('observation')
            self.observe(name, seen)
            self.paged_obs.append(seen)
            shown_text = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
            texts.append('%s=%s: %s' % (param, _dump(value), shown_text))
            after = self.paging(name, seen)
            if not after or after[3] == call.get(param):
                value = None
                break
            value = after[3]
            if value is None:
                break
        self.trace.append({'kind': 'pages', 'tool': name, 'read': len(texts)})
        if texts:
            rest = "\n[Cairn] %s listings matched and Cairn has read %s rows of them; narrow the search with the requirement's value or page on to see the rest." % (count, shown * (len(texts) + 1)) if value is not None else ''
            return '\n[Cairn read the next pages of this search itself, one step a page]\n%s%s' % ('\n'.join(texts), rest)
        return ""

    def next_page_big(self, name: str, args: dict[str, Any], observation: Any) -> str:
        big = self.max_steps >= SWEEP_BIG
        spare = SWEEP_SPARE if big else SWEEP_SPARE // 2 + 2 * len(self.items)
        if self.left() - self.tail() < spare or self.pages_read >= AUTO_PAGES or not (plan := self.paging(name, observation)):
            return ''
        count, shown, param, value = plan
        if not big and count > 2 * shown * (PAGE_REACH + 1) and self.pages_read >= 2:
            return ''
        given = args.get(param)
        if isinstance(given, int) and not isinstance(given, bool):
            later = given not in (None, 0, 1)
        else:
            later = bool(str(given or '').strip())
        if value is None or later or count <= shown:
            return ''
        owners: set[int] = set()
        held: set[int] = set()
        if (cat_key := self.category_key()):
            label = lambda row: self.owner_of(str(row.get(cat_key) or ''))
            owners = {label(record) for _, record in self.records_in(observation)} - {0}
            held = {label(self.rows.get(i) or {}) for i in self.cart_ids()}
        if not owners or owners <= held:
            return ''
        faults: list[str] = []
        call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
        reply = None if faults else self.act(name, call)
        if reply is None or self.finished:
            return ''
        self.pages_read += 1
        seen = reply.get('observation')
        self.observe(name, seen)
        self.paged_obs.append(seen)
        shown_text = self.show(seen)
        self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
        self.trace.append({'kind': 'pages', 'tool': name, 'read': 1, 'big': True})
        return '\n[Cairn read the next page of this search itself, one step]\n%s=%s: %s' % (param, _dump(value), shown_text)

    def open_big(self, observation: Any) -> str:
        if self.max_steps < SWEEP_BIG or self.left() - self.tail() < SWEEP_SPARE:
            return ''
        cat_key = self.category_key()
        if not cat_key:
            return ''
        held = {self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in self.cart_ids()}
        words: dict[int, set[str]] = {}
        for number, need in self.needs_now():
            words.setdefault(number, set()).update(re.findall('[a-z0-9]{3,}', _words(need.split(':', 1)[-1])))
        pool = []
        for seen in [observation] + list(self.paged_obs):
            for ident, record in self.records_in(seen):
                owner = self.owner_of(str(record.get(cat_key) or ''))
                if not owner or owner in held or ident in self.full or not self.buyable(ident) or self.sold_out(ident) or ident in [p for _, _, p in pool]:
                    continue
                hits = len(words.get(owner, set()) & set(re.findall('[a-z0-9]{3,}', _words(_dump(self.rows.get(ident) or record)))))
                price = self.price_of(ident)
                pool.append((-hits, price if self.brief.get('pick') == 'cheapest' and price is not None else 0.0, ident))
        picks = [ident for _, _, ident in sorted(pool)[:BIG_OPENS]]
        if not picks:
            return ''
        read = self.fill_facts(picks, self.tail() + SWEEP_SPARE)
        if not read:
            return ''
        self.trace.append({'kind': 'open_big', 'ids': picks})
        return "\n[Cairn read these listings' attributes itself, one step each]\n" + '\n'.join(read)

    @_soft('')
    def end_reads(self, name: str, observation: Any) -> str:
        if self.max_steps >= SWEEP_BIG or self.brief.get('pick') != 'cheapest' or not self.paged_obs or not self.price_key:
            return ''
        after = self.paging(name, self.paged_obs[-1])
        if after and after[3] is not None:
            return ''
        if self.left() - self.tail() < END_ROOM:
            return ''
        cat_key = self.category_key()
        if not cat_key:
            return ''
        held = {self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in self.cart_ids()}
        pool: list[tuple[float, str]] = []
        for seen in [observation] + list(self.paged_obs):
            for ident, record in self.records_in(seen):
                owner = self.owner_of(str(record.get(cat_key) or ''))
                price = self.price_of(ident)
                if not owner or owner in held or ident in self.full or price is None or not self.buyable(ident) or self.sold_out(ident) or ident in [i for _, i in pool]:
                    continue
                pool.append((price, ident))
        picks = [ident for _, ident in sorted(pool)[:END_READS]]
        read = self.fill_facts(picks, self.tail() + END_ROOM - END_READS - 1) if picks else []
        if not read:
            return ''
        self.trace.append({'kind': 'end_reads', 'ids': picks})
        proof = self.evidence([self.full[i] for i in picks if i in self.full])
        return "\n[Cairn read the attributes of this search's cheapest rows itself, one step each: the pick is the lowest price and the search is read to its end]\n" + '\n'.join(read) + ('\n' + proof if proof else '')

    def series_sweep(self) -> str:
        return self.series_pages() + self.code_sweep()


    def _c_series_walk(self, tool: str, args: dict[str, Any], mark: str, seen: Any, spent: int, texts: list[str], named: Any, main: int) -> int:
        call, walked = (args, {mark})
        while spent < SERIES_PAGES and self.left() - self.tail() >= SWEEP_SPARE and (not self.finished) and (not any((named(i) for i in self.item_ids(main)))):
            page = self.paging(tool, seen)
            if not page or page[3] is None:
                return spent
            faults: list[str] = []
            call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            now = '' if faults else self.call_mark(tool, call)
            if faults or now in walked:
                return spent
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
            self.pages_read += 1
            texts.append(f'{page[2]}={_dump(page[3])} of {_dump(args)}: ' + self.show(seen))
        return spent

    def series_pages(self) -> str:
        tool, cat_key = (self.roles.get('search'), self.category_key())
        if self.max_steps < SWEEP_BIG or not self.bound or not tool or not cat_key or self.left() - self.tail() < SWEEP_SPARE:
            return ''
        index = self.fit_index()
        marks = index['marks']
        texts: list[str] = []
        for part, main in self.bound:
            system = self.link_system(part, main, index)
            if not system or system[0] != part:
                continue
            proven = [i for i in self.item_ids(part) if i in self.full and self.buyable(i) and (not self.sold_out(i)) and self.proves(i, part)]
            families: set[str] = set()
            for i in proven:
                families.update((marks.get(i) or {}).get('fam') or [])
            wanted = families & system[2]
            if not (proven and len(proven) <= SERIES_PINNED and wanted) or (main, frozenset(wanted)) in self.series_swept:
                continue

            def named(ident: str) -> bool:
                return bool(set((self.fit_index()['marks'].get(ident) or {}).get('named') or []) & wanted) and self.buyable(ident) and (not self.sold_out(ident))
            if any((named(i) for i in self.item_ids(main))):
                continue
            self.series_swept.add((main, frozenset(wanted)))
            words = set(re.findall('[a-z0-9]{3,}', _words(self.items[main - 1].name)))
            for n, need in self.needs_now():
                if n == main:
                    words.update(re.findall('[a-z0-9]{3,}', _words(need.split(':', 1)[-1])))
            def searches_of_main() -> Any:
                for mark, (name, args) in list(self.read_args.items()):
                    text = ' '.join((v for v in args.values() if isinstance(v, str))).lower()
                    seen = self.read_calls.get(mark)
                    owners = {self.owner_of(str(record.get(cat_key) or '')) for _, record in self.records_in(seen)}
                    if name == tool and main in owners and words & _text_words(text):
                        yield (mark, args, seen)
            spent = 0
            for mark, args, seen in searches_of_main():
                spent = self._c_series_walk(tool, args, mark, seen, spent, texts, named, main)
                if any((named(i) for i in self.item_ids(main))) or spent >= SERIES_PAGES:
                    break
            hits = [i for i in self.item_ids(main) if named(i) and i not in self.full][:BIG_OPENS]
            read = self.fill_facts(hits, self.tail() + SWEEP_SPARE // 2) if hits else []
            self.trace.append(dict(kind='series_sweep', item=main, series=sorted(wanted), pages=spent, hits=hits))
            if not (texts or read):
                continue
            series = ', '.join(sorted(wanted))
            texts.append(f"[{self.items[main - 1].name} rows naming series {series}, the series of the only {self.items[part - 1].name} listings read that state every requirement: {', '.join(hits) or 'none found'}]")
            texts.extend(read)
        if not texts:
            return ''
        return '\n[Cairn paged the searches of the item the parts must fit itself, one step a page]\n' + '\n'.join(texts)

    @_soft('')
    def code_sweep(self) -> str:
        tool, plan = (self.roles.get('search'), self.value_template())
        if not (tool and plan) or self.finished or self.left() - self.tail() < SWEEP_SPARE:
            return ''
        if self.code_used[0] >= CODE_SEARCHES and self.code_used[1] >= CODE_PAGES:
            return ''
        index = self.fit_index()
        marks = index['marks']
        texts: list[str] = []
        live = lambda i: self.buyable(i) and not self.sold_out(i)
        ready = lambda i: live(i) and (i not in self.full or self.states_all(i, needs))
        for main in sorted({m for _, m in self.bound}):
            parts = {p for p, m in self.bound if m == main}
            pairs = [(code, p) for p in parts for i in self.item_ids(p) for code in (() if self.sold_out(i) else self.fit_set(i, index))]
            tally: dict[str, dict[int, int]] = {code: {} for code, _ in pairs}
            for code, p in pairs:
                tally[code][p] = tally[code].get(p, 0) + 1
            ranked = sorted(tally.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1].values())))
            if not ranked or set(ranked[0][1]) != parts:
                continue
            code = ranked[0][0]
            if code in self.code_swept or self.code_used[0] >= CODE_SEARCHES:
                continue
            needs = [n for o, n in self.needs_now() if o == main and not self.described(main, n)]
            carries = lambda i: code in ((marks.get(i) or {}).get('named') or []) or any((_code_hit(code, c) for c in (marks.get(i) or {}).get('codes') or []))
            if [i for i in self.item_ids(main) if carries(i) and ready(i)]:
                continue
            self.code_swept.add(code)
            got = self.code_search(plan, ('%s %s' % (code, self.hunt_words(main)[0])).strip())
            if got is None:
                break
            hits = [i for i in self.item_ids(main) if carries(i) and ready(i)]
            self.trace.append({'kind': 'code_sweep', 'item': main, 'code': code, 'hits': hits})
            texts.append('[%s: the code that parts of every bound item name, %s, had no open row; Cairn searched it: %s]\n' % (self.items[main - 1].name, code, ', '.join(hits[:4]) or 'no row carries it') + got)
            if hits:
                continue
            fresh = lambda i: code in ((self.fit_index()['marks'].get(i) or {}).get('named') or []) or any((_code_hit(code, c) for c in (self.fit_index()['marks'].get(i) or {}).get('codes') or []))
            walked = self.code_walk(tool, self.item_searches(tool, main), lambda: any((fresh(i) and ready(i) for i in self.item_ids(main))), 2, SERIES_PAGES)
            hits = [i for i in self.item_ids(main) if fresh(i) and ready(i)]
            self.trace.append({'kind': 'code_device_pages', 'item': main, 'code': code, 'pages': len(walked), 'hits': hits})
            if walked:
                texts.append('[%s: Cairn paged on its most-paged search for %s: %s]' % (self.items[main - 1].name, code, ', '.join(hits[:4]) or 'none found'))
                texts.extend(walked)
        known = {i.lower() for i in self.rows}
        bars = lambda i: (marks.get(i) or {}).get('bars') or []
        for number, item in enumerate(self.items, 1):
            codes = [*dict.fromkeys((c for n, need in self.needs_now() if n == number for c in _codes(need.partition(':')[2]) if c not in known))]
            key = '%s:%s' % (number, ' '.join(codes))
            if not codes or key in self.code_swept or self.code_used[1] >= CODE_PAGES:
                continue
            dear = lambda i, n=number: self.price_of(i) is not None and (self.each_cap(n) is not None and self.price_of(i) > self.each_cap(n) + 1e-09 or (isinstance(self.budget, (int, float)) and self.price_of(i) * (1 if self.brief.get('budget_scope') == 'each' else self.items[n - 1].qty) > self.budget + 1e-09))
            states = lambda i: live(i) and not dear(i) and all((any((_code_hit(p, c) for p in self.fit_set(i, index))) and not any((_code_hit(b, c) for b in bars(i))) for c in codes))
            if any(map(states, self.item_ids(number))):
                continue
            chains = self.item_searches(tool, number)
            if len(chains) < 2:
                continue
            self.code_swept.add(key)
            walked = self.code_walk(tool, chains, lambda: any(map(states, self.item_ids(number))))
            index = self.fit_index()
            marks = index['marks']
            hits = [i for i in self.item_ids(number) if states(i)][:4]
            self.trace.append({'kind': 'code_pages', 'item': number, 'codes': codes, 'hits': hits})
            if walked:
                texts.append('[%s: no seen row stated %s in its fit text; Cairn paged on its most-paged search: %s]' % (item.name, ', '.join((c.upper() for c in codes)), ', '.join(hits) or 'none found'))
                texts.extend(walked)
        if not texts:
            return ''
        return '\n[Cairn hunted model codes itself, one step a search or page]\n' + '\n'.join(texts)

    def code_search(self, plan: tuple[str, dict[str, Any], str], query: str) -> str | None:
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults or self.call_mark(tool, args) in self.read_calls:
            return None
        reply = self.act(tool, args)
        self.code_used[0] += 1
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return f'{_dump(args)}: ' + self.show(seen)

    def item_searches(self, tool: str, number: int) -> list[tuple[dict[str, Any], int]]:
        cat_key, step_key = (self.category_key(), (self.shapes.get(tool) or {}).get('next_arg'))
        groups: dict[str, list[dict[str, Any]]] = {}
        for mark, (name, args) in list(self.read_args.items()):
            if name != tool or not cat_key:
                continue
            owners = {self.owner_of(str(record.get(cat_key) or '')) for _, record in self.records_in(self.read_calls.get(mark))}
            if number not in owners:
                continue
            groups.setdefault(_dump({k: v for k, v in args.items() if k != step_key}), []).append(args)
        chains = [(calls[0], len(calls)) for calls in groups.values()]
        return sorted(chains, key=lambda c: -c[1])

    def code_walk(self, tool: str, chains: list[tuple[dict[str, Any], int]], done: Any, slot: int=1, most: int=CODE_PAGES) -> list[str]:
        texts: list[str] = []
        for args, _ in chains[:1]:
            call, walked = (args, set())
            seen = self.read_calls.get(self.call_mark(tool, call))
            if seen is None:
                continue
            walked.add(self.call_mark(tool, call))
            while self.code_used[slot] < most and self.left() - self.tail() >= SWEEP_SPARE and (not self.finished) and (not done()):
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
                self.code_used[slot] += 1
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(tool, seen)
                self.pages_read += 1
                texts.append(f'{page[2]}={_dump(page[3])} of {_dump(args)}: ' + self.show(seen))
        return texts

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

    def cap_cached(self, name: str, args: dict[str, Any]) -> str:
        caps = self.cap_keys(name)
        if len(caps) != 1 or caps[0] not in args:
            return ''
        key = caps[0]
        props = (self.schemas.get(name) or {}).get('properties') or {}
        mode = tuple(sorted(((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get('enum'), list) and isinstance(v, (str, int, float)))))
        if self.cap_modes(name).get((key, mode)) is not False:
            return ''
        rest = {k: v for k, v in args.items() if k != key}
        for mark, (tool, earlier) in reversed(list(self.read_args.items())):
            if tool != name or earlier.get(key) == args.get(key) or {k: v for k, v in earlier.items() if k != key} != rest:
                continue
            seen = self.read_calls.get(mark)
            if not self.records_in(seen):
                continue
            self.trace.append({'kind': 'cap_cached', 'args': args})
            return f'Not run (no step used): this search mode does not apply {key} (its rows here have gone above it), so the same search with {key}={_dump(earlier.get(key))} already returned exactly these rows:\n' + self.show(seen)[:3000]
        return ''

    @_soft('')
    def dear_line(self, added: list[str]) -> str:
        if self.max_steps >= SWEEP_BIG or self.brief.get('pick') != 'cheapest' or self.left() - self.tail() < DEAR_ROOM:
            return ''
        cat_key = self.category_key()
        search = self.roles.get('search')
        if not (cat_key and search):
            return ''

        def sweep(line: str, price: Any, label: str, owner: Any) -> str | None:
            for mark, (tool, args) in reversed(list(self.read_args.items())):
                seen = self.read_calls.get(mark)
                rows = self.records_in(seen)
                if tool != search or all((i != line for i, _ in rows)):
                    continue
                page = self.paging(tool, seen)
                if not page or page[3] is None:
                    continue
                faults: list[str] = []
                call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                if faults or self.call_mark(tool, call) in self.read_calls:
                    continue
                priced = [self.price_of(i) for i, _ in rows if self.buyable(i) and self.price_of(i) is not None]
                if len(priced) < 4 or sum((p < price for p in priced)) < DEAR_SHARE * len(priced):
                    continue
                self.dear_paged.add(owner)
                reply = self.act(tool, call)
                if reply is None or self.finished:
                    return ''
                got = reply.get('observation')
                self.observe(tool, got)
                self.pages_read += 1
                below = lambda i, r: i not in self.full and self.buyable(i) and self.price_of(i) is not None and self.price_of(i) < price - 1e-09 and str(r.get(cat_key) or '') == label
                pool = sorted(((self.price_of(i) or 0.0, i) for i, r in self.records_in(got) if below(i, r)))
                picks = [i for _, i in pool[:2]]
                read = self.fill_facts(picks, self.tail() + DEAR_ROOM - 4) if picks else []
                self.trace.append({'kind': 'dear_line', 'line': line, 'page': page[3], 'read': picks})
                proof = self.evidence([self.full[i] for i in picks if i in self.full])
                text = "\n[Cairn] %s costs more than most rows its search showed, and the pick is the lowest price, so Cairn read that search's next page (%s=%s, one step): %s" % (line, page[2], _dump(page[3]), self.show(got))
                if read:
                    text += '\nand the attributes of its cheapest rows below the line (one step each):\n' + '\n'.join(read)
                return text + '\n' + proof if proof else text
            return None
        for line in added:
            price = self.price_of(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            owner = self.owner_of(label)
            if price is None or not owner or owner in self.dear_paged:
                continue
            said = sweep(line, price, label, owner)
            if said is not None:
                return said
        return ""

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ''
        return '\n[Cairn] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' for p, i in sorted(rows)[:6]))

    def wider_hold(self) -> str:
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < 14 + 2 * len(self.items) or self.clock() >= WIND_DOWN - 15 * len(self.items):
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


    def _c_mode_pick(self, key: str, options: list[Any], learned: list[tuple[dict[str, Any], Any]], shelf: str, props: dict[str, Any], single: bool) -> Any:
        pick = next((mode[key] for mode, held in learned if held and key in mode), None)
        if pick is None:
            pick = next((a[key] for a in reversed(self.searched) if shelf in a and key in a and (not any((k != shelf and (not (isinstance(props.get(k), dict) and 'enum' in props[k])) and isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())))), None)
            named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
            worded = {a[key] for a in self.searched if key in a and any((isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items()))}
            unworded = [o for o in options if o not in worded]
            if pick is None:
                if len(named) == 1:
                    pick = named[0]
                elif single and worded and len(unworded) == 1:
                    pick = unworded[0]
        spoiled = {mode[key] for mode, held in learned if not held and key in mode} if single else set()
        if not spoiled or (pick is not None and pick not in spoiled):
            return pick
        rest = [o for o in options if o not in spoiled]
        return rest[0] if len(rest) == 1 else None

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool)
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(SHELF_ARG, _snake(k), re.I)]
            if len(caps) != 1 or len(shelves) != 1:
                continue
            learned = [(dict(mode), held) for (key, mode), held in self.cap_modes(tool).items() if key == caps[0]]
            choices = [(k, v['enum']) for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2]
            single = len(choices) == 1 and choices[0][0] in ((schema or {}).get('required') or [])
            picks: list[tuple[str, Any]] = []
            for key, options in choices:
                picks.append((key, self._c_mode_pick(key, options, learned, shelves[0], props, single)))
                if picks[-1][1] is None:
                    return None
            return (tool, dict(picks), shelves[0], caps[0])
        return None

    def cap_keys(self, tool: str) -> list[str]:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(CAP_NOT, k, re.I) and not re.search(CAP_LOW, _snake(k), re.I)]
        held = {key for (key, _), ok in self.cap_modes(tool).items() if ok}
        said = lambda k: '' if re.search(COUNT_SAYS, str((props.get(k) or {}).get('description') or ''), re.I) else str((props.get(k) or {}).get('description') or '')
        named = [k for k in numbers if re.search(CAP_ARG, _snake(k), re.I) or (re.search(CAP_SOFT, _snake(k), re.I) and re.search(CAP_PRICED, _snake(k) + ' ' + said(k), re.I)) or re.search(CAP_SAYS, said(k), re.I)]
        priced = [k for k in numbers if re.search(CAP_PRICED, _snake(k), re.I) or (k in named and re.search(CAP_PRICED, said(k), re.I))]
        for group in ([k for k in numbers if k in held], [k for k in named if k in priced], priced, named):
            if group:
                return group
        failed = {key for (key, _), ok in self.cap_modes(tool).items() if not ok}
        soft = [k for k in numbers if re.search(CAP_LONE, _snake(k), re.I) and k not in failed]
        shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(SHELF_ARG, _snake(k), re.I)]
        return soft if len(soft) == 1 and len(shelves) == 1 else []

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


    @_soft('')
    def page_cheaper(self, name: str, args: dict[str, Any]) -> str:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key or self.page_value(name, args) is None or self.finished or self.rushed() or self.clock() > HUNT_BY + HUNT_GRACE:
            return ''
        keep = self.tail() + 3
        cart = self.cart_ids()
        side = self.compare_facts() is True and bool(self.compare_target())
        room = min(PAGE_CHEAP, self.compare_room()) if side else PAGE_CHEAP_ONE
        picks: list[str] = []
        for line in cart:
            mark = line + self.cart_mark() + f'#{self.version}'
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if mark in self.page_cheap_marks or price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in picks and i not in self.full and self.buyable(i) and (not self.sold_out(i)) and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind and (self.price_of(i) if self.price_of(i) is not None else float('inf')) < price - 1e-09]
            if not pool:
                continue
            self.page_cheap_marks.add(mark)
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            picks += pool[:max(0, room - len(picks))]
        need = 1 if side and len(picks) >= 2 else len(picks)
        if not picks or self.left() <= keep + need:
            return ''
        read = self.fill_facts(picks, keep + 1)
        self.trace.append({'kind': 'page_cheaper', 'ids': picks, 'read': len(read)})
        if not read:
            return ''
        cheaper = [c for c in self.cheaper_proven() if c[2] in picks]
        return "\n[Cairn read, before this page, listings already shown with a cart line's store label and a smaller charge]\n" + '\n'.join(read) + ('\n' + self.cheaper_text(cheaper) if cheaper else '')

    @_soft('')
    def rise_cheaper(self) -> str:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key or self.finished:
            return ''
        keep = self.tail() + 2
        cart = self.cart_ids()
        side = self.compare_facts() is True and bool(self.compare_target())
        room = min(PAGE_CHEAP, self.compare_room()) if side else PAGE_CHEAP_ONE
        picks: list[str] = []
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if price is None or not kind or self.sold_out(line):
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in picks and i not in self.full and self.buyable(i) and (not self.sold_out(i)) and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind and (self.price_of(i) if self.price_of(i) is not None else float('inf')) < price - 1e-09]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            picks += pool[:max(0, room - len(picks))]
        need = 1 if side and len(picks) >= 2 else len(picks)
        if not picks or self.left() <= keep + need:
            return ''
        read = self.fill_facts(picks, keep + 1)
        self.trace.append({'kind': 'rise_cheaper', 'ids': picks, 'read': len(read)})
        if not read:
            return ''
        cheaper = [c for c in self.cheaper_proven() if c[2] in picks]
        return "\n[Cairn read listings already shown with a risen cart line's store label below its new price]\n" + '\n'.join(read) + ('\n' + self.cheaper_text(cheaper) if cheaper else '')

    @_soft('')
    def floor_miss(self, ident: str, number: int) -> bool:
        if not number:
            return False
        text = _dump(self.rows.get(ident) or {}).lower().replace(',', '')
        for owner, need in self.needs_now():
            unit = self.measured(need) if owner == number else None
            edge = re.search(FLOOR, need.partition(':')[2].strip(), re.I) if unit else None
            goal = re.findall('\\d+(?:\\.\\d+)?', edge.group(1).replace(',', '')) if edge else []
            if not goal:
                continue
            figures = [float(f) for f in re.findall('(\\d+(?:\\.\\d+)?)\\s*-?\\s*' + re.escape(unit) + '(?![a-z])', text)]
            if figures and all((f < float(goal[0]) for f in figures)):
                return True
        return False

    def title_miss(self, ident: str, number: int) -> bool:
        if not number:
            return False
        title = set(_words(str((self.rows.get(ident) or {}).get(self.title_key() or '') or '')).split())
        for owner, need in self.needs_now():
            value = need.partition(':')[2]
            said = _words(value).split()
            if owner == number and said[:1] == ['not'] and len(said) > 1 and self.measured(need) is None and (not _codes(value)) and set(said[1:]) <= title:
                return True
        return False

    def below_round(self) -> str:
        if self.brief.get('pick') != 'cheapest':
            return ''
        texts: list[str] = []
        while self.below_rounds < BELOW_ROUNDS and self.left() > self.tail() + 5 and self.clock() < HUNT_BY and self.below_cart() and (not self.finished):
            self.below_rounds += 1
            self.cheaper_marks = set()
            read = self.cheaper_rows()
            if not read:
                break
            texts += read
            seen = "Cairn read more listings priced below a cart line (one step each):\n" + '\n'.join(texts) + '\n'
            cheaper = self.cheaper_proven() if self.left() > self.tail() + 3 else []
            if cheaper:
                self.trace.append({'kind': 'below_round', 'swaps': cheaper})
                self.cheap_named.update(((old, new) for old, _, new, _ in cheaper))
                return 'Not run yet (no step used). ' + seen + self.cheaper_text(cheaper)
            self.checked.discard(self.check_key(self.cart_ids()))
            verdict = self.check_cart()
            if verdict:
                self.trace.append({'kind': 'below_round', 'check': True})
                return 'Not run yet. ' + seen + verdict
        return ''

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


    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))


    def own_capped(self, tool: str, field: str, noun: str, tried: set[str]) -> tuple[str, dict[str, Any]] | None:
        if not noun:
            return None
        depth: dict[str, int] = {}
        nexts: dict[str, dict[str, Any]] = {}
        for mark, (name, args) in list(self.read_args.items()):
            query = args.get(field)
            if name != tool or not isinstance(query, str) or query.lower() in tried or noun not in query.lower().split():
                continue
            depth[query.lower()] = depth.get(query.lower(), 0) + 1
            page = self.paging(tool, self.read_calls.get(mark))
            if not page or page[3] is None or page[0] < self.top_count or self.page_last(tool, page[2]) is None:
                continue
            faults: list[str] = []
            nxt = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if not faults and self.call_mark(tool, nxt) not in self.read_calls:
                nexts[query.lower()] = nxt
        if not nexts:
            return None
        best = max(nexts, key=lambda q: depth.get(q, 0))
        return (best, nexts[best])



    def _c_walk_pages(self, tool: str, call: dict[str, Any], mark: str, seen: Any, stop: int, spent: int) -> tuple[int, bool]:
        walked = {mark}
        while spent < stop and (not self.finished):
            page = self.paging(tool, seen)
            if not page or page[3] is None:
                return (spent, False)
            faults: list[str] = []
            call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            now = '' if faults else self.call_mark(tool, call)
            if faults or now in walked:
                return (spent, False)
            walked.add(now)
            if now in self.read_calls:
                seen = self.read_calls[now]
                continue
            reply = self.act(tool, call)
            spent += 1
            if reply is None:
                return (spent, True)
            seen = reply.get('observation')
            self.observe(tool, seen)
        return (spent, False)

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
                    if cat_key:
                        owners = {self.owner_of(str(record.get(cat_key) or '')) for _, record in self.records_in(seen)}
                        if owners and 0 not in owners and number not in owners:
                            continue
                    spent, cut = self._c_walk_pages(tool, args, mark, seen, stop, spent)
                    if cut:
                        return spent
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

        def floor(spec: Any) -> Any:
            least = spec.get('minimum')
            return least if isinstance(least, int) else 1
        props = (self.schemas.get(name) or {}).get('properties') or {}
        numeric = [k for k, v in args.items() if isinstance(v, int) and not isinstance(v, bool) and k in props and v > floor(props[k])]
        if len(numeric) != 1 or self.left() <= self.tail() + 4 or self.first_read(name, args):
            return ''
        key = numeric[0]
        shape = self.read_shape(name, observation)

        def layout() -> tuple[bool, Any, Any] | None:
            if shape and shape.get('count') and shape.get('next') is not None:
                ended = observation.get(shape['next']) is None
                return (ended, shape['rows'], shape['count']) if ended or key == shape.get('next_arg') else None
            lists = [k for k, v in observation.items() if isinstance(v, list)]
            counts = [k for k, v in observation.items() if isinstance(v, int) and not isinstance(v, bool)]
            if shape or len(lists) != 1 or len(counts) != 1 or key != self.page_param(props, None):
                return None
            return (False, lists[0], counts[0])
        found = layout()
        if found is None:
            return ''
        last, rows_key, count_key = found
        rows, count = (observation.get(rows_key), observation.get(count_key))
        if not isinstance(rows, list) or not isinstance(count, int) or count <= len(rows):
            return ''
        low = floor(props[key])
        faults: list[str] = []
        call = _shape({**args, key: low}, self.schemas.get(name), 'args', faults)
        reply = None if faults else self.act(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        new = seen.get(rows_key) if isinstance(seen, dict) else None
        before = {i for i, _ in self.records_in(observation)}
        paged = isinstance(new, list)
        if last and paged and len(new) >= len(rows) and (not {i for i, _ in self.records_in(seen)} & before):
            self.page_args[name] = key
            self.trace.append(dict(kind='page_arg', tool=name, arg=key))
            return f'\n[Cairn] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen) + self.page_gaps(name, args, key, shape, seen)
        if not paged or not {i for i, _ in self.records_in(seen)} - before:
            return ''
        self.page_args[name] = key
        self.trace.append(dict(kind='first_page', tool=name, arg=key))
        return f'\n[Cairn] This new search started past its first rows ({key} {args[key]}), so Cairn starts new searches at {key} {low} from now on. The same search at {key} {low}:\n' + self.show(seen)

    def first_read(self, name: str, args: dict[str, Any]) -> bool:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        number = lambda v: isinstance(v, int) and (not isinstance(v, bool))
        words = lambda a: _dump({k: sorted(re.findall('[a-z0-9]+', v.lower())) if isinstance(v, str) else v for k, v in a.items() if not number(v)})

        def low(key: str, value: int) -> bool:
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            return value in (spec.get('minimum'), spec.get('default')) or (spec.get('minimum') is None and spec.get('default') is None and value <= 1)
        mine = words(args)
        return any((n == name and words(a) == mine and all((low(k, v) for k, v in a.items() if number(v))) for n, a in self.read_args.values()))

    def page_gaps(self, name: str, args: dict[str, Any], key: str, shape: dict[str, Any], seen: Any) -> str:
        upto = args.get(key)
        text = ''
        for _ in range(3):
            nxt = seen.get(shape['next']) if isinstance(seen, dict) else None
            if isinstance(nxt, bool) or not isinstance(nxt, int) or not isinstance(upto, int) or nxt >= upto or self.left() <= self.tail() + 6:
                break
            faults: list[str] = []
            call = _shape({**args, key: nxt}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            if self.call_mark(name, call) in self.read_calls:
                seen = self.read_calls[self.call_mark(name, call)]
                continue
            reply = self.act(name, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(name, seen)
            if not isinstance(seen, dict) or not self.records_in(seen):
                break
            text += f'\n[Cairn] {key} {nxt} of the same search, between the two pages above:\n' + self.show(seen)
            self.trace.append({'kind': 'page_gap', 'tool': name, 'at': nxt})
        return text

    @_soft(False)
    def names_code(self, args: dict[str, Any]) -> bool:
        said = {c for v in args.values() if isinstance(v, str) for c in _codes(v)}
        return bool(said)

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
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
        filled = lambda v: (isinstance(v, (list, str)) and v) or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0)
        if any(filled(value) for value in observation.values()):
            return ''
        plain = [w for w in text.split() if not _codes(w)]
        series = [w for w in plain[2:] if re.fullmatch('[A-Za-z]{1,4}\\d{1,3}[A-Za-z]?', w)]
        lead = [w for w in plain if w not in series]
        tries: list[str] = []
        if series and lead:
            tries.append(f'{series[0]} {lead[0]}')
        if plain:
            tries.append(' '.join(plain[:2]))
        if not tries:
            return ''
        short, call, seen = '', None, None
        for short in dict.fromkeys(tries):
            if self.finished:
                break
            if call is not None and self.left() <= self.tail() + SHORT_KEEP:
                break
            faults: list[str] = []
            wanted = {**args, field: short}
            call = _shape({k: v for k, v in wanted.items() if isinstance(v, bool) or not isinstance(v, int)}, self.schemas.get(name), 'args', faults)
            if faults:
                return ''
            reply = self.act(name, call)
            if reply is None:
                return ''
            seen = reply.get('observation')
            self.observe(name, seen)
            self.trace.append({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen))})
            if self.records_in(seen):
                break
        if call is None:
            return ''
        return f'\n[Cairn] Nothing has all those words; the same search with {short!r} shows:\n' + self.show(seen) + self.link_retry(name, call, text, short, seen)


    def _c_link_pages(self, name: str, call: dict[str, Any], seen: Any, keep: int, rows: list[str]) -> list[str]:
        texts: list[str] = []
        page = self.paging(name, seen)
        if not page or page[3] is None:
            return texts
        count, shown, param, value = page
        more = -(-(count - shown) // shown)
        if more > LINK_PAGES or self.pages_read + more > AUTO_PAGES or not self.left() - more > keep:
            return texts
        for _ in range(more):
            faults: list[str] = []
            paged = _shape({**call, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, paged)
            if reply is None or self.finished:
                break
            self.pages_read += 1
            got = reply.get('observation')
            self.observe(name, got)
            shown_text = self.show(got)
            self.read_cache[name + _dump(paged)] = (self.version, self.step, shown_text)
            texts.append(f'{param}={_dump(value)}: {shown_text}')
            rows += [i for i, _ in self.records_in(got) if i not in rows]
            after = self.paging(name, got)
            value = after[3] if after and after[3] != paged.get(param) else None
            if value is None:
                break
        return texts

    @_soft('')
    def link_retry(self, name: str, call: dict[str, Any], text: str, short: str, seen: Any) -> str:
        tool = self.offer_tool()
        if not tool or not self.single_target(tool) or self.finished or self.rushed():
            return ''
        needs, pages = self.chain_texts()
        if not needs:
            return ''
        chain = f'{needs} {pages}'.lower()

        def whole(name_: str, where: str) -> Any:
            return re.search('(?<![a-z0-9])' + re.escape(name_.lower()) + '(?![a-z0-9])', where)

        def mine(ident: str) -> bool:
            return shop in self.shop_names(ident)
        rows = [i for i, _ in self.records_in(seen)]
        shop = next((n for i in rows for n in self.shop_names(i) if whole(n, short.lower()) and whole(n, chain) and (not self.owner_of(n))), '')
        if not shop or any((self.page_read(i) and mine(i) and _fact_block(self.full.get(i) or {}) and (not self.lacks_values(i, text)) for i in self.seen_order)):
            return ''
        keep = self.tail() + LAST_PAGE_ROOM
        texts = self._c_link_pages(name, call, seen, keep, rows)
        dropped = _text_words(text) - _text_words(short) - self.key_words() - set(re.findall('[a-z0-9]+', shop.lower()))
        def overlap(ident: str) -> int:
            return len(dropped & _text_words(' '.join((v for v in (self.rows.get(ident) or {}).values() if isinstance(v, str)))))
        candidates = ((place, ident, overlap(ident)) for place, ident in enumerate(rows) if mine(ident) and (not self.page_read(ident)) and ident not in self.gone)
        scored = [(-hits, place, ident) for place, ident, hits in candidates if hits]
        best = [min(scored)[2]] if scored else []
        read = self.page_leads(best, keep) if best else []
        self.trace.append(dict(kind='link_retry', shop=shop, pages=len(texts), opened=best[:len(read)]))
        if not (texts or read):
            return ''
        out = [f'\n[Cairn] That search looked for the listing of {shop} a requirement points at.']
        if texts:
            out.append(' The rest of the shorter search (one step a page):\n' + '\n'.join(texts))
        if read:
            out.append(f"\nCairn opened the unopened row of {shop} holding the most of the values the shorter words left out; it is that listing only when its page shows every value the pointing page gives:\n" + '\n'.join(read))
        return ''.join(out)

    def store_spelling(self, name: str, args: dict[str, Any]) -> str:
        plan = self.value_template()
        if not plan or plan[0] != name or self.finished or self.left() <= self.tail() + SPELL_KEEP:
            return ''
        tool, base, field = plan
        text = args.get(field)
        if not isinstance(text, str) or not text.strip():
            return ''
        said = set(re.findall('[a-z]+', text.lower()))
        letters = lambda raw: re.findall('[a-z]+', raw.lower())

        def tally(prop: str, number: int, need: str, mine: list[str]) -> dict[str, int]:
            store: dict[str, int] = {}
            seen_words = [w for ident in list(self.full) for v in self.prop_values(ident, prop) for w in set(letters(v))]
            for w in seen_words + list(self.spelling_sources(number, need, mine)):
                store[w] = store.get(w, 0) + 1
            return store
        best: tuple[int, str, str, str] | None = None
        for number, need in self.needs_now():
            prop, _, value = need.partition(':')
            mine = [w for w in letters(value) if len(w) >= 4 and w in said]
            key = prop.strip()
            if not mine or not key:
                continue
            store = tally(key, number, need, mine)
            near = [(n, w, s) for w in mine for s, n in store.items() if s not in said and (w, s) not in self.spell_tried and _one_apart(w, s)]
            for n, w, s in near:
                if best is None or n > best[0]:
                    best = (n, w, s, key)
        if best is None:
            return ''
        _, w, s, prop = best
        self.spell_tries[(w, s)] = self.spell_tries.get((w, s), 0) + 1
        self.spell_tried.add((w, s))
        props = (self.schemas.get(name) or {}).get('properties') or {}
        enum_of = lambda k: isinstance(props.get(k), dict) and 'enum' in props[k]
        kept = {k: v for k, v in args.items() if k in base or enum_of(k)}
        new = re.sub('(?<![a-z])' + re.escape(w) + '(?![a-z])', s, text, flags=re.I)
        faults: list[str] = []
        call = _shape({**kept, field: new}, self.schemas.get(name), 'args', faults)
        if faults or new == text:
            return ''
        reply = self.act(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        self.trace.append({'kind': 'store_spelling', 'from': w, 'to': s, 'prop': prop, 'rows': len(self.records_in(seen))})
        bare = ' '.join(t for t in new.split() if not re.search('\\d', t))
        if not self.records_in(seen) and bare.strip() and bare != new and (not self.finished) and self.left() > self.tail() + SPELL_KEEP:
            faults = []
            again = _shape({**kept, field: bare}, self.schemas.get(name), 'args', faults)
            reply = self.act(name, again) if not faults else None
            if reply is not None:
                seen = reply.get('observation')
                self.observe(name, seen)
                new = bare
                self.trace.append({'kind': 'store_spelling_bare', 'to': bare, 'rows': len(self.records_in(seen))})
        if not self.records_in(seen) and self.spell_tries[(w, s)] < SPELL_TRIES:
            self.spell_tried.discard((w, s))
        own = any((s in re.findall('[a-z]+', v.lower()) for i in list(self.full) for v in self.prop_values(i, prop)))
        lead = f'A listing already read writes {w!r} as {s!r} under its {prop}' if own else f'Another requirement of this request or a read listing writes {w!r} as {s!r}'
        return f"\n[Cairn] {lead}, and the store's search matches spelling exactly; the same search with {new!r} shows:\n" + self.show(seen)

    def store_spellings(self, number: int) -> dict[str, str]:
        out: dict[str, str] = {}
        for n, need in self.needs_now():
            prop, _, value = need.partition(':')
            mine = [w for w in re.findall('[a-z]+', value.lower()) if len(w) >= 4]
            if n != number or not mine or not prop.strip():
                continue
            store: dict[str, int] = {}
            for ident in list(self.full):
                for v in self.prop_values(ident, prop.strip()):
                    for w in set(re.findall('[a-z]+', v.lower())):
                        store[w] = store.get(w, 0) + 1
            for w in self.spelling_sources(number, need, mine):
                store[w] = store.get(w, 0) + 1
            for w in mine:
                best = sorted(((-k, s) for s, k in store.items() if s not in mine and _one_apart(w, s)))
                if best and w not in out:
                    out[w] = best[0][1]
        return out

    def spelling_sources(self, number: int, need: str, mine: list[str]) -> list[str]:
        prop = need.partition(':')[0]
        near = lambda w: any((_one_apart(m, w) for m in mine))
        out: list[str] = []
        for _, other in self.needs_now():
            if other != need and _content(other.partition(':')[0]) == _content(prop):
                out += [w for w in set(re.findall('[a-z]+', other.partition(':')[2].lower())) if near(w)]
        keys: set[str] = set()
        for ident in list(self.full):
            if self.sole_owner(ident) != number:
                continue
            for k, v in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if set(re.findall('[a-z]+', str(v).lower())) & set(mine):
                    keys.add(_words(k))
        for ident in list(self.full) if keys else []:
            for k, v in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if _words(k) in keys and (not _holds_name(prop.strip(), k)):
                    out += [w for w in set(re.findall('[a-z]+', str(v).lower())) if near(w)]
        return out


    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        rest = {k: v for k, v in record.items() if v is not block and not isinstance(v, (dict, list))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTR_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_REST_CHARS]

    def value_pages(self, tool: str, sweeps: list[tuple[int, dict[str, Any], Any]], stop_at: int) -> list[str]:
        big = self.max_steps >= SWEEP_BIG
        cheapest = self.brief.get('pick') == 'cheapest'
        if self.swept or not (cheapest or big):
            return []
        cat_key = self.category_key()
        ranked: list[tuple[int, int, dict[str, Any], Any]] = []
        over: list[tuple[int, int, dict[str, Any], Any]] = []
        for number, args, seen in sweeps:
            page = self.paging(tool, seen)
            if not page or page[3] is None or page[0] < SWEEP_ROWS[0]:
                continue
            if cheapest and self.price_sorted(seen):
                continue
            records = self.records_in(seen)
            mine = [1 for _, record in records if cat_key and self.owner_of(str(record.get(cat_key) or '')) == number]
            if 2 * len(mine) <= len(records):
                continue
            entry = (page[0], number, args, page)
            if page[0] <= SWEEP_ROWS[1] * (2 if self.sweep_room() else 1):
                ranked.append(entry)
            elif cheapest:
                over.append(entry)
        if not (ranked or over):
            return []
        self.swept = True
        width = max(SWEEP_SEARCHES, len(self.items)) if big else SWEEP_SEARCHES
        chosen = sorted(ranked, key=lambda r: -r[0])[:width]
        done = {number for _, number, _, _ in chosen}
        out: list[str] = []
        for _, number, call, page in chosen:
            out += self.sweep_one(tool, number, call, page, stop_at)
        for _, number, call, page in sorted(over, key=lambda r: r[0])[:SWEEP_SEARCHES]:
            if number in done:
                continue
            done.add(number)
            out += self.sweep_one(tool, number, call, page, stop_at, SWEEP_OVER if self.sweep_room() else 1)
        return out

    def sweep_room(self) -> bool:
        return self.max_steps >= SWEEP_BIG and self.left() - self.tail() >= 24 + 2 * len(self.items)

    def sweep_one(self, tool: str, number: int, call: dict[str, Any], page: tuple[int, int, str, Any], stop_at: int, most: int=0) -> list[str]:
        out: list[str] = []
        read = 0
        pages = most or SWEEP_PAGES + (2 if self.sweep_room() else 0)
        if not most and page and page[1] and page[0] <= SWEEP_ROWS[1]:
            pages = max(pages, -(-page[0] // page[1]) - 1)
        while page and page[3] is not None and read < pages and stop_at - self.step >= SWEEP_KEEP and not self.finished:
            faults: list[str] = []
            call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            mark = self.call_mark(tool, call)
            if mark in self.read_calls:
                got = self.read_calls[mark]
            else:
                reply = self.act(tool, call)
                if reply is None:
                    break
                got = reply.get('observation')
                self.observe(tool, got)
                self.pages_read += 1
                read += 1
                out.append('next page: ' + self.show(got))
            self.origin.setdefault(number, []).extend((i for i, _ in self.records_in(got) if i not in self.origin.get(number, [])))
            page = self.paging(tool, got)
        if out:
            self.trace.append({'kind': 'value_pages', 'item': number, 'read': len(out)})
        return out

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

    def page_room(self) -> int:
        return max(LAST_PAGE_ROOM, 2 * len(self.items) + 2)

    def lacking_rows(self, observation: Any) -> bool:
        cat_key = self.category_key()
        if not cat_key:
            return False
        owners = {self.owner_of(str(record.get(cat_key) or '')) for _, record in self.records_in(observation)} - {0}
        held = {self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        return bool(owners - held)

    def page_value(self, name: str, args: dict[str, Any]) -> Any:
        shape = self.shapes.get(name) or {}
        param = shape.get('next_arg') or self.page_args.get(name)
        value = args.get(param) if param else None
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(param) if param else None
        first = (None, '', 0, 1) + (((spec or {}).get('minimum'), (spec or {}).get('default')) if isinstance(spec, dict) else ())
        return None if value in first else value

    def word_key(self, name: str, args: dict[str, Any]) -> str:
        shape = self.shapes.get(name) or {}
        param = shape.get('next_arg') or self.page_args.get(name)
        kept = {k: sorted(re.findall('[a-z0-9]+', v.lower())) if isinstance(v, str) else v for k, v in args.items() if k != param}
        return name + _dump([kept, self.page_value(name, args)])

    @_soft(None)
    def note_leads(self, name: str, args: dict[str, Any], seen: Any) -> None:
        plan = self.value_template()
        if not self.items or name not in {self.roles.get('search'), plan[0] if plan else None} - {None}:
            return
        if not isinstance(seen, (dict, list)) or _failed(seen):
            return
        words = _text_words(' '.join((v for v in args.values() if isinstance(v, str))))
        numbers = set()
        for number in range(1, len(self.items) + 1):
            for values in self.hunt_stems(number):
                tokens = [t for v in values for t in _value_tokens(v)]
                if values and tokens and all((2 * len(set(_value_tokens(v)) & words) >= len(set(_value_tokens(v))) for v in values)):
                    numbers.add(number)
                    break
        if numbers:
            self.lead_calls[self.call_mark(name, args)] = (name, dict(args), numbers)

    @_soft(dict)
    def lead_index(self) -> dict[str, tuple[bool, int, int, set[int]]]:
        out: dict[str, tuple[bool, int, int, set[int]]] = {}
        for mark, (name, args, numbers) in self.lead_calls.items():
            seen = self.read_calls.get(mark)
            rows = [i for i, _ in self.records_in(seen)] if seen is not None else []
            plan = self.paging(name, seen) if rows and name in self.shapes else None
            later = self.page_value(name, args) is not None
            short = bool(plan) and not later and plan[0] <= plan[1]
            for place, ident in enumerate(rows):
                had = out.get(ident, (False, 0, 999, set()))
                rank = place + (LEAD_TOP if later else 0)
                out[ident] = (had[0] or short, had[1] + 1, min(had[2], rank), had[3] | numbers)
        self.value_rows.update(out)
        return out

    @_soft(list)
    def lead_reads(self) -> list[str]:
        if not self.lead_calls or self.finished or self.rushed() or self.clock() > HUNT_BY + HUNT_GRACE:
            return []
        index = self.lead_index()
        cat_key = self.category_key()
        cart = self.cart_ids()
        cheapest = self.brief.get('pick') == 'cheapest'
        label_of = lambda ident: str((self.rows.get(ident) or {}).get(cat_key) or '')
        held = [label_of(i) for i in cart if (self.held_units(i) or 0) > 0] if cat_key else []
        lacking = sum((1 for item in self.items if not any((self.owns(item, label) for label in held))))
        keep = self.tail() + LEAD_KEEP + lacking + max(0, self.msgs_free())
        if self.left() <= keep:
            return []

        def entry(number: int, item: Any, cap: Any, ceiling: Any, ident: str, short: Any, hits: int, rank: int, numbers: Any) -> tuple | None:
            if number not in numbers or ident in self.full or ident in self.lead_done or ident in cart or ident not in self.rows:
                return None
            if not self.buyable(ident) or self.sold_out(ident):
                return None
            label = label_of(ident) if cat_key else ''
            if label and not self.owns(item, label) or not (short or hits >= 2 or rank < LEAD_TOP):
                return None
            price = self.price_of(ident)
            if price is None:
                if ceiling is not None:
                    return None
            elif cap is not None and price > cap + 1e-09 or ceiling is not None and price >= ceiling - 1e-09:
                return None
            if self.floor_miss(ident, number):
                return None
            return (not short, -hits, rank, float('inf') if price is None else price, ident)
        picks: list[str] = []
        for number, item in enumerate(self.items, 1):
            done = [*self.lead_done.values()].count(number)
            if done >= LEAD_ITEM:
                continue
            proven = [self.price_of(i) for i in self.item_ids(number) if i in self.full and self.buyable(i) and not self.sold_out(i) and self.proves(i, number)]
            if proven and (None in proven or not cheapest):
                continue
            ceiling = min(proven) if proven else None
            cap = self.unit_cap(number)
            pool = [found for ident, (short, hits, rank, numbers) in index.items() if (found := entry(number, item, cap, ceiling, ident, short, hits, rank, numbers)) is not None]
            for *_, ident in sorted(pool)[:min(LEAD_OPENS, LEAD_ITEM - done)]:
                if ident not in picks:
                    picks.append(ident)
                    self.lead_done[ident] = number
        if not picks:
            return []
        pages = [i for i in picks if self.trail_lead(i)]
        read = self.page_leads(pages, keep)
        read += self.fill_facts([i for i in picks if i not in pages], keep)
        for ident in picks:
            if ident in self.full or (self.facts_tool() or '', ident) in self.factless or ident in self.opened:
                continue
            self.lead_done.pop(ident, None)
        self.lead_last = [i for i in picks if i in self.full]
        self.trace.append({'kind': 'lead_reads', 'ids': picks, 'read': len(read)})
        return read

    def trail_lead(self, ident: str) -> bool:
        tool = self.offer_tool()
        if not self.trail_finds or not tool or not self.single_target(tool) or self.page_read(ident):
            return False
        live = {need for _, need in self.needs_now()}
        if not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return False
        for mark, (name, args, _) in self.lead_calls.items():
            seen = self.read_calls.get(mark)
            if seen is None or ident not in [i for i, _ in self.records_in(seen)]:
                continue
            words = _text_words(' '.join((v for v in args.values() if isinstance(v, str))))
            if any((find <= words for find in self.trail_finds)):
                return True
        return False

    def page_leads(self, ids: list[str], keep: int) -> list[str]:
        tool = self.offer_tool()
        target = self.single_target(tool) if tool else None
        texts: list[str] = []
        for ident in ids:
            if not tool or not target or self.left() <= keep or self.finished or self.rushed():
                break
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.offer_seen[ident] = self.step
            self.observe(tool, seen)
            texts.append(f'{ident} (its page): ' + self.show(seen)[:1500])
        if texts:
            self.trace.append({'kind': 'page_leads', 'ids': ids[:len(texts)]})
        return texts

    @_soft('')
    def lead_text(self) -> str:
        read = self.lead_reads()
        if not read:
            return ''
        proof = self.evidence([self.full[i] for i in self.lead_last])
        how = "these listings itself, one step each (the attributes, or the page where a chain waits on it)" if any((' (its page): ' in r for r in read)) else "these listings' attributes itself, one step each"
        return f"\n[Cairn read {how}: rows of searches whose words hold every stated value of an item]\n" + '\n'.join(read) + ('\n' + proof if proof else '')


    def _c_next_unread(self, name: str, call: dict[str, Any], seen: Any) -> tuple[str, Any, dict[str, Any]]:
        for _ in range(AUTO_PAGES + 4):
            page = self.paging(name, seen)
            if not page or page[3] is None:
                return ('end', page, call)
            faults: list[str] = []
            call = _shape({**call, page[2]: page[3]}, self.schemas.get(name), 'args', faults)
            if faults:
                return ('fault', page, call)
            mark = self.call_mark(name, call)
            if mark not in self.read_calls:
                return ('page', page, call)
            seen = self.read_calls[mark]
        return ('fault', None, call)

    @_soft('')
    def reordered_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        key = self.word_key(name, args)
        mine = self.call_mark(name, args)
        prior = None
        for m, (n, a) in self.read_args.items():
            if n == name and m != mine and self.word_key(n, a) == key and _dump(a) != _dump(args):
                prior = a
                break
        if prior is None:
            return ''
        before = [i for i, _ in self.records_in(self.read_calls.get(self.call_mark(name, prior)))]
        now = [i for i, _ in self.records_in(observation)]
        if not now:
            return ''
        if set(now) != set(before):
            self.order_blind = False
            return ''
        self.order_blind = True
        state, page, call = self._c_next_unread(name, prior, self.read_calls.get(self.call_mark(name, prior)))
        if state == 'end':
            if not self.first_read(name, args):
                return ''
            self.trace.append(dict(kind='reordered', next=None))
            return '\n[Cairn] This search holds the words of an earlier one in another order and showed the same rows; that search is read to its last page, so search other words.'
        if state != 'page':
            return ''
        param, value = (page[2], page[3])
        if self.pages_read >= AUTO_PAGES or self.left() - self.tail() - 1 < self.page_room():
            return f'\n[Cairn] This search holds the words of an earlier one in another order and showed the same rows; page on with {param}={_dump(value)} or search other words.'
        reply = self.act(name, call)
        if reply is None or self.finished:
            return ''
        self.pages_read += 1
        got = reply.get('observation')
        self.observe(name, got)
        self.paged_obs = [got]
        shown_text = self.show(got)
        self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
        self.trace.append(dict(kind='reordered', next=value))
        return f"\n[Cairn] This search holds the words of an earlier one in another order and showed the same rows, so Cairn read that search's next unread page itself (one step):\n{param}={_dump(value)}: {shown_text}"

    @_soft(None)
    def reordered_read(self, name: str, args: dict[str, Any]) -> Any:
        if not self.order_blind:
            return None
        key = self.word_key(name, args)
        mine = self.call_mark(name, args)
        return next((self.read_calls[m] for m, (n, a) in self.read_args.items() if n == name and m != mine and m in self.read_calls and self.word_key(n, a) == key), None)

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning


    def rare_weights(self, words: set[str]) -> dict[str, float]:
        texts = [set(re.findall('[a-z0-9]{3,}', _words(_dump(r)))) for r in self.rows.values()]
        total = len(texts)
        out: dict[str, float] = {}
        for word in words:
            held = sum((1 for t in texts if word in t))
            if held and 2 * held < total:
                out[word] = math.log(total / held)
        return out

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
        self.lanes = self.plan_lanes(max(count, PLAN_DEPTH) if self.listing else count)
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}
        self.follow_up = []
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        while (not self.finished) and (self.left() > 6) and (self.clock() < QUESTION_BY) and (self.msgs_free() > 0 or self.free_spare(told)):
            batch = self.ask_next(told)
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
        return self.summary_into_chat(summary)

    def summary_into_chat(self, summary: str) -> str:
        if len(self.chat) == 2 and self.chat[-1].get('role') == 'user' and isinstance(self.chat[-1].get('content'), str):
            self.chat[-1]['content'] += '\n\n' + summary + '\n' + self.status()
            return ''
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
            self.lanes = self.plan_lanes(PLAN_DEPTH if self.listing else 1)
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
        pointed = [m for _, m in self.refs]
        bounded = '\\b(?:not|no|never|without|excluding|except|anything but|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b'
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            if need in pointed:
                got = self.ref_values.get(need, '').strip()
                if got and need not in self.ref_other and not got.startswith('as stated on') and len(got) <= HUNT_VALUE_CHARS and not re.search(bounded, got, re.I):
                    out.append((got, False))
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(FLOOR, value, re.I)
            if edge:
                if need in told or re.search('[a-z]', edge.group(1), re.I):
                    out.append((edge.group(1).strip(), need in told))
                continue
            if not value or (re.search(bounded, value, re.I) and not self.store_value(number, need.split(':', 1)[0], value)):
                continue
            if re.search(CONDITION, value, re.I):
                continue
            if need in told and (not _codes(value)):
                value = self.store_run(value, self.items[number - 1].name) or value
            out.append((value, need in told))
        return out

    def store_run(self, value: str, name: str='') -> str:
        words = re.findall('[a-z0-9]+', value.lower())
        if len(words) < 2:
            return ''
        texts = {' ' + ' '.join(re.findall('[a-z0-9]+', _dump(v).lower())) + ' ' for record in list(self.full.values()) for v in (_fact_block(record) or {}).values()}
        if any((' ' + ' '.join(words) + ' ' in t for t in texts)):
            return ''
        named = set(re.findall('[a-z0-9]+', name.lower()))
        for size in range(len(words) - 1, 0, -1):
            for start in range(len(words) - size + 1):
                run = words[start:start + size]
                left = words[:start] + words[start + size:]
                if any((len(w) >= 4 for w in run)) and all((w not in named and (not any((' ' + w + ' ' in t for t in texts))) for w in left)) and any((' ' + ' '.join(run) + ' ' in t for t in texts)):
                    return ' '.join(run)
        return ''

    def store_value(self, number: int, prop: str, value: str) -> bool:
        want = value.strip().lower()
        return any((v.strip().lower() == want for i in self.item_ids(number) if i in self.full for v in self.prop_values(i, prop)))

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
        plan = self.search_template()
        tool = self.roles.get('search')
        if plan or not tool:
            return plan
        schema = self.schemas.get(tool) or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        told = self.brief.get('search_words')
        if not isinstance(told, dict):
            told = {}
        typed = lambda key, kind, empty: told.get(key) if isinstance(told.get(key), kind) else empty
        said, fixed = typed('field', str, None), typed('args', dict, {})
        named_tool = told.get('tool') if isinstance(told.get('tool'), str) and told.get('tool') in self.schemas else tool
        spec = (self.schemas.get(named_tool) or {}).get('properties') or {}
        if said in spec and 'string' in _kinds(spec[said]) and 'enum' not in spec[said]:
            faults: list[str] = []
            base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return (named_tool, base, said)
        reads_query = lambda text: re.search(QUERY_WORDS, text, re.I)
        named = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and reads_query(_snake(k))]
        last = self.searched[-1] if self.searched else {}
        enums = {k: v['enum'] for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2}

        def mode(key: str, options: list[Any]) -> tuple[str, Any] | None:
            reads = [o for o in options if isinstance(o, str) and reads_query(o)]
            if len(reads) == 1:
                return (key, reads[0])
            others = [o for o in options if o != last.get(key)]
            if key in required and len(options) == 2 and len(others) == 1:
                return (key, others[0])
            return None
        modes = [m for m in (mode(key, options) for key, options in enums.items()) if m is not None]
        if len(named) != 1 or len(modes) > 1 or (enums and not modes):
            return None
        base = {k: last[k] for k in required if k in last and k != named[0]}
        base.update(modes)
        return (tool, base, named[0])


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

    def label_text(self, number: int) -> str:
        cat_key = self.category_key()
        item = self.items[number - 1]
        names = [_roots(item.name)] + ([_roots(item.shelf)] if (item.shelf or '').strip() else [])
        seen = {str(r.get(cat_key) or '').strip() for r in self.rows.values()} - {''} if cat_key else set()
        return next((text for text in sorted(seen) if _roots(text) in names and self.owner_of(text) == number), '')

    def label_line(self) -> str:
        if len(self.items) < 2 or not self.category_key():
            return ''
        own = {n: self.label_text(n) for n in range(1, len(self.items) + 1)}
        own = {n: text for n, text in own.items() if text}
        near = sorted({n for a in own for b in own if a != b and _roots(own[a]) < _roots(own[b]) for n in (a, b)})
        if len(near) < 2 or all((_words(self.items[n - 1].shelf or '') == _words(own[n]) for n in near)):
            return ''
        names = '; '.join((f"item {n} ({self.items[n - 1].name}) under '{own[n]}'" for n in near))
        return f'store labels: {names}. A listing counts only for the item whose label it carries, whatever its title says; find each of these items by listing its own label.'

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (LIGHT, HEAVY))
        free = len(labels) > 1 and any((isinstance(entry, dict) and (_count(entry.get('item')) or number) == number for entry in _items(heard.get('free'))))
        if len(labels) > 1:
            heard.pop('free', None)
        self.split_drop(heard, batch)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        self.split_heard = self.split_heard or crowded
        self.settle(number, labels, shown, new, crowded, free)

    def list_cap(self) -> int:
        return min(LIST_CAP, LIST_SIZE if len(self.items) == 1 else LIST_MIXED)

    def list_now(self) -> int:
        if len(self.items) >= 4 and self.cap_told and self.msg_limit <= 1:
            return 1
        if self.listing and (not self.split_heard) and self.cap_told and self.msg_limit <= SCARCE_MESSAGES and self.list_asks > 0 and self.msgs_free() <= 1:
            return WIDE_LAST
        two = self.msg_limit <= SCARCE_MESSAGES or not self.cap_told
        steps = LIST_STEPS if len(self.items) == 1 else LIST_STEPS_MANY if len(self.items) >= 4 and (not two) else LIST_STEPS_MIXED
        if len(self.items) > 1 and (self.split_heard or (self.late_asked and self.list_asks < len(steps))):
            return min(steps[0], self.list_cap())
        return min(steps[self.list_asks], self.list_cap()) if self.list_asks < len(steps) else self.list_cap()

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        scarce = self.msg_limit <= SCARCE_MESSAGES and (not self.listing)
        for number in sorted(lanes, key=lambda n: (found.get(n, 0) > 0, 0 if scarce else spent.get(n, 0), first.get(n, len(first) + n))):
            left = [label for label in lanes[number] if _words(label) not in used[number] and (not self.told_about(number, label))]
            if left:
                return (number, self.pair_from(left, self.list_now()) if self.listing else left[:1])
        return (0, [])

    def pair_from(self, left: list[str], width: int) -> list[str]:
        picked: list[str] = []
        for label in left:
            if len(picked) >= width:
                break
            if not any((_twin(label, other) or _twin(other, label) or _spelled(label) == _spelled(other) for other in picked)):
                picked.append(label)
        return picked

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
            return f"What {', '.join(labels[:-1])} or {labels[-1]} do you need for the {self.item_said(number)}?"
        alike = self.apart.get(labels[0], {}).get(number)
        if alike:
            return f"Apart from the {' and the '.join(alike)}, which {labels[0]} do you need for the {self.item_said(number)}?"
        return self.question(number, labels[0], self.samples(number, labels[0]) if shown else None)

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        for size in range(len(labels), 0, -1):
            text = self.ask_text(number, labels[:size], shown)
            args = self.message_args(text)
            if args and _says(args, text):
                return (labels[:size], text)
        return ([], '')

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        for _ in range(ASK_TRIES):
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

    def settle(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool, free: bool=False) -> None:
        used = self.lane_used.setdefault(number, set())
        if len(labels) == 1:
            used.add(_words(labels[0]))
            sib = self.sibling_of.get(number, {}).get(_words(labels[0]))
            if not new and not crowded and sib and _words(sib) not in used and not self.told_about(number, sib):
                self.lanes[number] = [sib] + [label for label in self.lanes.get(number) or [] if _words(label) != _words(sib)]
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
        ahead = labels[hit + 1:] if hit >= 0 else labels[1:]
        sibs = [] if hit >= 0 else list(dict.fromkeys(s for s in (self.sibling_of.get(number, {}).get(_words(label)) for label in labels) if s and _words(s) not in used and not self.told_about(number, s)))
        used.update((_words(label) for label in labels[:max(hit, 0) + 1]))
        rest = [label for label in self.lanes.get(number) or [] if label not in labels and label not in sibs]
        if hit < 0 and len(labels) >= 2:
            ahead = []
            if free:
                used.update((_words(label) for label in labels[1:]))
            else:
                rest = self.carry_missed(number, rest, labels[1], used)
        ahead = [label for label in ahead if label not in sibs]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        self.lanes[number] = sibs + ahead + rest
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})

    def carry_missed(self, number: int, rest: list[str], missed: str, used: set[str]) -> list[str]:
        live = [label for label in rest if _words(label) not in used and not self.told_about(number, label)]
        lead = self.pair_from(live, LIST_FRESH)
        cut = rest.index(lead[-1]) + 1 if len(lead) >= LIST_FRESH else len(rest)
        return rest[:cut] + [missed] + rest[cut:]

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
        rows = [(label, key, carried, len(values)) for label, key, carried, values in table if self.owner_of(label) == number]
        held = {key: values for _, key, _, values in table}
        measured = {key: sum((1 for v in values if re.match('^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$', v))) * 2 > len(values) for _, key, _, values in table}
        if len(self.items) == 1 and (not rows):
            rows = [(label, key, carried, len(values)) for label, key, carried, values in table]
        rows.sort(key=lambda r: (-r[2], measured.get(r[1], False), -r[3]))
        every = [key for _, key, _, _ in rows if not self.settled_by(number, key, held.get(key) or [])]
        keys = [key for key in every if not re.search(NOT_PROPERTY, key) or re.search('\\w[ _]models?\\b', key)]
        return [key for key in keys if not re.search(CATCH_ALL, key)] + [key for key in keys if re.search(CATCH_ALL, key)] + [key for key in every if key not in keys]

    def settled_by(self, number: int, key: str, values: list[str]) -> bool:
        mine = _spelled(key)
        for need in self.items[number - 1].musts:
            prop, _, value = need.partition(':')
            theirs = _spelled(prop)
            if not mine or not theirs:
                continue
            if _names(theirs, mine):
                return True
            words = _roots(value)
            if mine <= theirs and words and any((words <= _roots(str(v)) for v in values)):
                return True
        return False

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

    def label_fit(self, label: str, number: int) -> float:
        if not label or not 1 <= number <= len(self.items):
            return 0.0
        item = self.items[number - 1]
        words = _words(label)
        if words == _words(item.shelf or '') or self.adopted.get(label) == number:
            return 3.0
        if words == _words(item.name):
            return 2.0
        long = _roots(label)
        mine = _roots(item.shelf or '') | _roots(item.name)
        return len(long & mine) / max(1, len(long | mine))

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
            whole = re.split('[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            first = re.split('\\s+(?:and|or)\\s+', whole)[0].strip()
            label = first if first != whole and any((_names(_spelled(first), _spelled(name)) for _, name, _, _ in table)) else whole
            if not label or len(label.split()) > 5:
                continue
            if self.settled_by(number, label, next((values for _, name, _, values in table if _spelled(name) == _spelled(label)), [])):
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
            guarded = [] if hinted[number] else [k for k in keys if own.get(k, 0.0) >= GUARD_SHARE and (not re.search(CATCH_ALL, k))][:GUARD_KEYS]
            for key in guarded:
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
            self.sibling_of[number] = self.with_twins(lanes[number], keys)
            lanes[number] = [x for x in lanes[number] if not re.search(CATCH_ALL, _words(x))] + [x for x in lanes[number] if re.search(CATCH_ALL, _words(x))]
        lanes = self.demote_weak(lanes, hinted)
        lanes = self.spread_rank(lanes, hinted)
        lanes = self.one_spelling(lanes)
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes

    def one_spelling(self, lanes: dict[int, list[str]]) -> dict[int, list[str]]:
        out: dict[int, list[str]] = {}
        for number, lane in lanes.items():
            seen: set[frozenset[str]] = set()
            kept = []
            for label in lane:
                if _spelled(label) not in seen:
                    seen.add(_spelled(label))
                    kept.append(label)
            out[number] = kept
        return out

    @_soft(None)
    def spread_values(self, number: int) -> tuple[int, dict[str, tuple[int, set[str]]]]:
        reads = 0
        table: dict[str, tuple[int, set[str]]] = {}
        for ident in self.item_ids(number):
            block = _fact_block(self.full.get(ident) or {}) if ident in self.full else None
            if not block:
                continue
            reads += 1
            for key, value in block.items():
                count, values = table.get(_spelled(key), (0, set()))
                values.add(_words(str(value)))
                table[_spelled(key)] = (count + 1, values)
        return reads, table

    def weak_label(self, label: str) -> bool:
        plain = _words(label)
        return bool(re.search(CATCH_ALL, plain) or (re.search(NOT_PROPERTY, plain) and not re.search('\\w[ _]models?\\b', plain)))

    def spread_rank(self, lanes: dict[int, list[str]], hinted: dict[int, set[str]]) -> dict[int, list[str]]:
        asked_for = {_words(str(x)) for x in _items(self.brief.get('ask_first')) if str(x).strip()}
        out: dict[int, list[str]] = {}
        for number, lane in lanes.items():
            got = self.spread_values(number)
            reads, table = got if got else (0, {})
            if reads < SPREAD_READS or len(lane) < 2:
                out[number] = lane
                continue
            flat = []
            for label in lane:
                count, values = table.get(_spelled(label), (0, set()))
                if _words(label) not in hinted.get(number, set()) and _words(label) not in asked_for and count >= reads and len(values) == 1:
                    flat.append(label)
            kept = [label for label in lane if label not in flat]
            tail = len(kept)
            while tail > 0 and self.weak_label(kept[tail - 1]):
                tail -= 1
            out[number] = kept[:tail] + flat + kept[tail:]
            if flat:
                self.trace.append({'kind': 'spread_rank', 'item': number, 'behind': flat[:4], 'reads': reads})
        return out

    def with_twins(self, lane: list[str], keys: list[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        for label in lane:
            twin = next((k for k in keys if _twin(label, k) and _words(k) != _words(label)), None)
            if twin and _words(label) not in out:
                out[_words(label)] = twin
        return out

    def name_parts(self, number: int) -> list[str]:
        name = self.items[number - 1].name
        if not re.search('\\band\\b', name, re.I):
            return []
        parts = [p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I) if p.strip()]
        return parts if len(parts) >= 2 and all((re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)) else []

    def unit_cap(self, number: int) -> float | None:
        caps = [c for c in (self.scoped_cap(number), _money(self.budget)) if c is not None]
        return min(caps) if caps else None

    def scoped_cap(self, number: int) -> float | None:
        cap = self.items[number - 1].cap
        cat_key = self.category_key()
        memo = self.cap_memo.get(number)
        if memo and memo[0] == (len(self.rows), cap):
            return memo[1]
        keep = cap
        if cap is not None and cat_key and sum((1 for item in self.items if item.cap == cap)) >= 2:
            figure = '(?<![\\d.,])' + re.escape(f'{cap:g}') + '(?![\\d])'
            held = [x for x in re.split('(?<=[.!?;])\\s+', self.request) if re.search(figure, x)]
            fold = lambda text: ' '.join((w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9&]+', text.lower())))
            said = ' ' + fold(held[0]) + ' ' if len(held) == 1 else ''
            labels = {fold(str(r.get(cat_key) or '')): str(r.get(cat_key) or '') for r in self.rows.values()}
            named = [k for k in labels if k and said and f' {k} ' in said]
            named = [k for k in named if not any((k != o and f' {k} ' in f' {o} ' for o in named))]
            if named and any((self.owns(item, labels[k]) for item in self.items for k in named)):
                keep = cap if any((self.owns(self.items[number - 1], labels[k]) for k in named)) else None
        self.cap_memo[number] = ((len(self.rows), cap), keep)
        return keep

    def each_cap(self, number: int) -> float | None:
        caps = [self.scoped_cap(number)] + ([_money(self.budget)] if self.brief.get('budget_scope') == 'each' else [])
        caps = [c for c in caps if c is not None]
        return min(caps) if caps else None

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
        text = f'What {label} do you need for the {self.item_said(number)}'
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
            words = self.spoken(answer)
            sent.append((number, text, words))
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            self.trace.append({'kind': 'ask', 'q': text, 'a': words[:300]})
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

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), asked: tuple[tuple[int, str], ...]=()) -> dict[str, Any]:
        self.hear_reads += 1
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f"{i}. ({f'about item {n}' if n else 'about several items'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1)))
        self.json_model = ''
        heard = self.ask_json(prompt, list(models), 2500) or {}
        if isinstance(heard, dict):
            self.second_read(prompt, heard, sent, asked, self.json_model)
            self.need_owner(heard, sent)
        got = heard.get('budget') if isinstance(heard, dict) else None
        if isinstance(got, (int, float)) and (not isinstance(got, bool)) and got > 0 and self.brief.get('budget_unit'):
            figures = [float(f.replace(',', '')) for _, _, a in sent for f in re.findall('\\d[\\d,]*(?:\\.\\d+)?', str(a))]
            stem = (_words(str(self.brief.get('budget_unit'))).split() or [''])[0][:4]
            own = [float(f.replace(',', '')) for _, _, a in sent for f, w in re.findall('(\\d[\\d,]*(?:\\.\\d+)?)\\s*([a-z]+)', str(a).lower()) if stem and w.startswith(stem)]
            if stem and (not any((abs(f - got) < 1e-06 for f in figures))):
                scaled = [f for f in own if abs(f - 100 * got) < 0.5]
                if scaled:
                    heard['budget'] = scaled[0]
                    self.trace.append({'kind': 'budget_unit_kept', 'read': got, 'kept': scaled[0]})
        return heard



    @_soft(None)
    def second_read(self, prompt: str, heard: dict[str, Any], sent: list[tuple[int, str, str]], asked: tuple[tuple[int, str], ...], first: str) -> None:
        if not first or not sent:
            return

        def figures(text: str) -> set[str]:
            return set(re.findall('\\d+(?:\\.\\d+)?', text))

        def value_words(need: Any) -> set[str]:
            value = re.sub('\\([^)]*\\)|\\[[^\\]]*\\]', ' ', str(need).partition(':')[2].lower())
            value = ' '.join(re.findall('[a-z0-9.]+', re.sub(OPEN_NOT, ' ', value))).rstrip('.')
            return _roots(value) | figures(value)

        def same(a: dict[str, Any], b: dict[str, Any]) -> bool:
            if (_count(a.get('item')) or 1) != (_count(b.get('item')) or 1):
                return False
            pa, _, va = str(a['need']).partition(':')
            pb, _, vb = str(b['need']).partition(':')
            return _names(_spelled(pa), _spelled(pb)) or (bool(_roots(va)) and _roots(va) == _roots(vb))

        def listed(got: dict[str, Any]) -> list[dict[str, Any]]:
            return [e for e in _items(got.get('needs')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        other = HEAVY if first == LIGHT else LIGHT
        answers = ' '.join(re.findall('[A-Za-z0-9.]+', ' '.join((str(a) for _, _, a in sent)))).replace('. ', ' ').rstrip('.')
        said = _roots(answers) | figures(answers)
        needs = listed(heard)
        def doubtful(entry: dict[str, Any]) -> bool:
            words = value_words(entry['need'])
            return bool(words) and len(words & said) < READ_AGREE * len(words)
        weak = [entry for entry in needs if entry.get('points') is not True and doubtful(entry)]
        quiet = not needs and (not _items(heard.get('crowded'))) and (not _items(heard.get('free')))
        named = quiet and any((_spelled(label) and _spelled(label) <= _spelled(answers) for _, label in asked))
        if not (weak or named) or self.calls >= ALL_CALLS - 2 or self.model_room() < CALL_FLOOR + READ_ROOM:
            return
        again = self.ask_json(prompt, [other], 2500)
        self.json_model = first
        if not isinstance(again, dict):
            self.trace.append({'kind': 'second_read_failed', 'weak': len(weak), 'empty': named})
            return
        later = listed(again)
        if named:
            heard['needs'] = later
            self.trace.append({'kind': 'second_read', 'why': 'empty', 'needs': [str(e['need'])[:60] for e in later]})
            return
        gone = [e for e in weak if not any((same(e, b) for b in later))]
        heard['needs'] = [e for e in needs if not any((e is g for g in gone))]
        self.trace.append({'kind': 'second_read', 'why': 'value', 'weak': [str(e['need'])[:60] for e in weak], 'dropped': [str(e['need'])[:60] for e in gone]})

    @_soft(None)
    def need_owner(self, heard: dict[str, Any], sent: list[tuple[int, str, str]]) -> None:
        if len(self.items) < 2:
            return
        said = _spelled(' '.join(re.findall('[A-Za-z0-9]+', ' '.join((str(a) for _, _, a in sent)))))
        names = {n: _spelled(' '.join(re.findall('[A-Za-z0-9]+', item.name))) for n, item in enumerate(self.items, 1)}
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or entry.get('points') is True:
                continue
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            own = names[number]
            others = [m for m in names if m != number and (names[m] - own) & said]
            if len(others) == 1 and (not (own - names[others[0]]) & said):
                entry['item'] = others[0]
                self.trace.append({'kind': 'need_moved', 'need': str(entry.get('need') or '')[:60], 'from': number, 'to': others[0]})


    def _c_gate_prompt(self, stage: str, steps: list[dict[str, Any]], tools: list[str]) -> str:
        parts = [GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase'), '\n\nREQUEST:\n', self.request, '\n\nSTEPS DUE NOW:\n', '\n'.join((f"- {p['step']}" for p in steps)), '\n\nLEDGER:\n', self.ledger(), '\n\nCART NOW: ', self.cart_text(), '\n\nRECORD (messages and step calls so far):\n', '\n'.join((f'{i}. {line}' for i, line in enumerate(self.done_log, 1))) or '(nothing yet)']
        if self.notes:
            parts += ['\n\nSTORE NOTES SEEN:\n', '\n'.join(self.notes[-4:])]
        parts += [f"\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {('order' if stage == 'order' else 'ending')} itself takes one)", '\n\nTOOLS:\n', '\n'.join(tools)]
        return ''.join(parts)

    def _c_gate_call(self, name: str, call: dict[str, Any]) -> str | None:
        if self.left() < 2 or (name == self.roles.get('ask') and self.msg_used >= self.msg_limit):
            return None
        faults: list[str] = []
        args = _shape(call.get('args') if isinstance(call.get('args'), dict) else {}, self.schemas[name], 'args', faults)
        if faults:
            return None
        if name == self.roles.get('ask'):
            text = max(_strings(args), key=len, default='')
            batch = self.send([(1, '', text)], 1) if text else None
            if batch:
                self.gate_msgs += 1
                return 'Q: ' + text + '\nA: ' + f'{batch[0][2]}'
            return None
        reply = self.act(name, args)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.absorb(seen)
        shown = _dump(args)
        self.done_log.append(f'step {self.step}: {name} {shown} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})')
        self.done_steps.append(self.step)
        return f'{name} {shown} -> ' + self.show(seen)[:400]

    def gate(self, stage: str) -> tuple[bool, str]:
        steps = [p for p in self.process if p['when'] == stage]
        if not steps or self.finished or (not self.gate_due(stage)):
            return (True, '')
        ending = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tools = []
        for spec in (t['function'] for t in self.tools):
            if spec['name'] not in ending:
                tools.append(f"- {spec['name']}: {spec.get('description', '')} | parameters: {_dump(spec.get('parameters') or {})}")
        said: list[str] = []
        nudged = False
        for _ in range(GATE_ROUNDS):
            prompt = self._c_gate_prompt(stage, steps, tools)
            got = self.ask_json(prompt, [LIGHT, HEAVY][::-1] if nudged else [LIGHT, HEAVY], 3500)
            if got is None:
                break
            told: list[str] = []
            hold = ''
            if said:
                self.take_heard(dict(needs=got.get('needs')), told)
                hold = str(got.get('hold') or '').strip()
            call = got.get('call') if isinstance(got.get('call'), dict) else None
            self.trace.append(dict(kind='gate', stage=stage, call=_clip(call, 200), steps=_clip(got.get('steps'), 120), hold=hold[:200], told=told))
            if told or hold:
                self.version += 1
                change = '; '.join(told + [hold] if hold else told)
                head = 'Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else ''
                return (False, f"{head}The shopper's reply changes the task: {change}. Fix the cart for it, then check out again.")
            name = str((call or {}).get('tool') or '')
            shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
            if stage == 'order' and any((p['messages'] > 0 for p in steps)):
                proof = {i for i in range(1, len(self.done_log) + 1) if i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at}
            else:
                proof = set(range(1, len(self.done_log) + 1))
            def proven_step(entry: dict[str, Any]) -> bool:
                return entry.get('done') is True and any(((_count(n) or 0) in proof for n in _items(entry.get('lines'))))
            unproven = [e for e in shown if not proven_step(e)]
            if not call and unproven and (not said) and (not nudged) and self.roles.get('ask') and (self.msg_used < self.msg_limit) and (self.left() >= 2):
                nudged = True
                self.trace.append({'kind': 'gate_unproven', 'steps': _clip(unproven, 120)})
                missing = '; '.join((str(e.get('step') or '') for e in unproven))[:200]
                self.done_log.append(f'(Cairn: no line made since the cart last changed at step {self.cart_at} shows {missing} done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
                self.done_steps.append(-1)
                continue
            if not call:
                self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                break
            line = None if name not in self.schemas or name in ending else self._c_gate_call(name, call)
            if line is None:
                break
            said.append(line)
        return (True, 'Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) if said else '')

    def ask_events(self, observation: Any) -> str:
        if not isinstance(observation, dict):
            return ''
        lines = [v for value in observation.values() if isinstance(value, list) for v in value if isinstance(v, str) and len(v.split()) >= 5 and v not in self.heard]
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen with a reply) {meaning}')
        return meaning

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
        put, took = self.moved_now()
        sold = got.get('sold_out') is True
        if took and (sold or gone) and all(g in put or g not in self.rows for g in gone):
            self.trace.append({'kind': 'sold_moved', 'took': took, 'put': put, 'named': gone})
            gone = [i for i in took if i in self.rows]
        self.unavailable.update(g for g in gone if g in self.rows)
        self.note_sold = bool(gone) or sold
        self.note_named = any(g in self.rows for g in gone)
        if self.note_sold and len(lines) == 1:
            self.sold_lines.update(lines)
        if got.get('kind') not in (None, 'change'):
            return ''
        budget = got.get('budget')
        changed: list[str] = []
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 and budget != self.budget:
            self.budget = budget
            changed.append(f'budget now {budget}')
        entries = lambda key: [e for e in _items(got.get(key)) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        drops, adds = entries('drop'), entries('add')
        owner = lambda entry: self.items[min(max(1, _count(entry.get('item')) or 1), len(self.items)) - 1]
        for entry in drops:
            item = owner(entry)
            target = str(entry['need']).strip()
            live = [m for m in item.musts + item.told if m not in item.dropped]
            head = _words(target.split(':')[0])
            hit = [m for m in live if m == target] or [m for m in live if _words(m.split(':')[0]) == head][:1] or _drop_match(live, target)
            named = [m for m in hit or [target] if _note_names(lines, m)]
            if named:
                item.dropped.extend(named)
                changed.append(f'dropped {target}')
            else:
                self.trace.append({'kind': 'drop_unnamed', 'need': target, 'hit': hit})
        for entry in adds:
            item, need = owner(entry), str(entry['need']).strip()
            if need in item.dropped:
                item.dropped.remove(need)
            if need not in item.musts and need not in item.told:
                item.told.append(need)
            changed.append(f'added {need}')
        if gone:
            changed.append('unavailable: ' + ', '.join(gone))
        moved = got.get('price_moved') is True
        if moved:
            changed.append('a price changed')
            self.price_moves += 1
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or moved or any(c.startswith('budget now') for c in changed)):
            self.wider_held, self.cheaper_marks = False, set()
        if any((c.startswith(('dropped ', 'added ', 'budget now')) for c in changed)):
            self.need_notes += 1
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        tail = ' (' + '; '.join(changed) + ')' if changed else ''
        return (summary + tail).strip()

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        return out


    def evidence(self, observation: Any) -> str:
        ids: list[str] = []
        pending = [(observation, 0)]
        while pending:
            node, depth = pending.pop()
            if depth > 6:
                continue
            if isinstance(node, list):
                kids = node
            elif isinstance(node, dict):
                ident = self.ident(node, False, depth)
                if ident and _fact_block(node) and (ident not in ids):
                    ids.append(ident)
                    continue
                kids = list(node.values())
            else:
                continue
            pending.extend(((kid, depth + 1) for kid in reversed(kids)))
        needs = self.needs_now()
        if not ids or not needs:
            return ''
        many = len(self.items) > 1

        def facts_line(ident: str) -> str:
            block = _fact_block(self.full.get(ident) or {}) or {}
            parts = []
            for number, need in needs[:8]:
                prop = need.split(':', 1)[0].strip()
                hits = []
                for k, v in block.items():
                    if _names(_stem(prop), _stem(k)):
                        hits.append(f'{k}={str(v)[:80]}' + (f" (a bare figure: read in {self.measured(need)}, the requirement's unit, that is {self.bare_off(need, v):g} {self.measured(need)})" if self.bare_off(need, v) is not None else ''))
                if not hits:
                    continue
                said = f'{prop}: {self.ref_values[need]}' if need in self.ref_values else need
                lead = f'(item {number}) {prop} -> ' if many else f'{prop} -> '
                parts.append(lead + ', '.join(hits[:3]) + (' [STATED by the store value]' if self.stated(ident, said) is True else ''))
            return f'{ident}: ' + '; '.join(parts) if parts else ''
        lines = [line for line in map(facts_line, ids[:12]) if line]
        if not lines:
            return ''
        marked = '. A requirement marked STATED is met as the store grades it: the value under the key named for it holds the wanted words whole and in order, or a figure meeting the limit; turn that listing down only for another requirement, the budget or stock' if any(('[STATED' in line for line in lines)) else ''
        return "[evidence: keys whose names contain a requirement's property; one naming a different property (another part or aspect) decides nothing, and a key with another name may still hold the same property" + marked + '] ' + ' | '.join(lines)

    def cart_text(self) -> str:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        text = "lines by Cairn's record of the cart calls (listing: units): " + _dump(self.cart_lines)
        prices = {ident: self.price_of(ident) for ident in self.cart_lines}
        if prices and all((price is not None for price in prices.values())):
            total = sum((prices[ident] * units for ident, units in self.cart_lines.items()))
            whole = lambda figure: int(figure) if float(figure).is_integer() else round(figure, 2)
            text += '; unit prices last seen: ' + _dump({ident: whole(price) for ident, price in prices.items()}) + '; total at those prices: ' + str(whole(total))
        return text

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
            good = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and not self.sold_out(i) and i != carried]
            named = [f'{i}' for i in good[:4]]
            if good and self.brief.get('pick') == 'cheapest':
                proven = {i for i in good if self.swap_proven(i, carrier, carried)}
                good.sort(key=lambda i: (i not in proven, self.price_of(i) if self.price_of(i) is not None else float('inf')))
                named = [f'{i} ({self.price_of(i):g}' + ('; its page states every requirement' if i in proven else '') + ')' if self.price_of(i) is not None else i for i in good[:4]]
            faults.append(f"{carried} is of series {', '.join(sorted(set(marks[carried].get('fam') or []) & families))}, while {namer} takes {', '.join(sorted(wanted))}" + (f"; seen listings of that series: {', '.join(named)}" if good else f"; search that series with the item's words, or take another {self.items[main - 1].name} whose series the wanted lines carry"))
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
                    for family in tags & system[2]:
                        counts[family] = counts.get(family, 0) + 1
                        if i in cart and family not in held:
                            held.append(family)
        return (held + [f for f in sorted(counts, key=lambda f: (-counts[f], f)) if f not in held])[:LINK_SEARCHES]

    def own_device_faults(self, index: dict[str, Any], cart: list[str]) -> list[str]:
        faults = []
        known = {i.lower() for i in self.rows}
        wanted: dict[int, list[tuple[str, str]]] = {}
        for number, need in self.needs_now():
            for code in _codes(need.partition(':')[2]):
                if code not in known and code not in [c for c, _ in wanted.setdefault(number, [])]:
                    wanted[number].append((code, need))
        for number, pairs in wanted.items():
            codes = [c for c, _ in pairs]
            if not codes:
                continue
            mine = set(self.item_ids(number))
            barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
            covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and (not any((_code_hit(p, c) for p in barred(i) for c in codes)))
            for line in [i for i in cart if i in mine or len(self.items) == 1]:
                works = self.fit_set(line, index)
                if works and (not covers(line)) and (not any((self.fit_stated(line, need) for _, need in pairs))):
                    good = [i for i in self.item_ids(number) if covers(i) and (not self.sold_out(i)) and (i not in cart)][:4]
                    faults.append(f"{line} ({self.items[number - 1].name}) works with {', '.join(sorted(works)[:4])}, not with the shopper's {', '.join((c.upper() for c in codes))}" + (f"; seen listings of that kind that work with it: {', '.join(good)}" if good else ''))
        return faults

    def fit_faults(self) -> list[str]:
        index = self.fit_index()
        cart = self.cart_ids()
        faults = self.own_device_faults(index, cart)
        if not self.bound:
            return faults
        for part, main in self.bound:
            devices = [i for i in cart if i in self.item_ids(main)]
            parts = [i for i in cart if i in self.item_ids(part)]
            if len(devices) != 1 or not parts:
                continue
            codes = set(index['marks'].get(devices[0], {}).get('codes') or [])
            barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
            covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and not any((_code_hit(p, c) for p in barred(i) for c in codes))
            linked = [f for line in parts if not (codes and covers(line)) for f in self.link_faults(part, main, devices[0], [line], index)]
            if linked:
                faults += linked
                continue
            if not codes:
                continue
            for line in parts:
                fits = self.fit_set(line, index)
                if fits and (not covers(line)):
                    good = [i for i in self.item_ids(part) if covers(i) and (not self.sold_out(i)) and (i not in cart)][:4]
                    faults.append(f"{line} ({self.items[part - 1].name}) works with {', '.join(sorted(fits)[:4])}, not with {devices[0]} ({', '.join(sorted(codes))})" + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; no seen part of that kind works with it, so look for one or switch the device: ' + self.fit_plan(short=True)))
        return faults

    def fit_plan(self, short: bool=False) -> str:
        if not self.bound:
            return ''
        index = self.fit_index()
        lines = []
        for main in sorted({m for _, m in self.bound}):
            parts = [p for p, m in self.bound if m == main]
            pairs = [(code, p) for p in parts for i in self.item_ids(p) if not self.sold_out(i) for code in self.fit_set(i, index)]
            for p in parts:
                system = self.link_system(p, main, index)
                if system and system[0] == p:
                    pairs += [(code, p) for i in self.item_ids(p) for code in (set((index['marks'].get(i) or {}).get('fam') or []) & system[2] if not self.sold_out(i) else ())]
            tally: dict[str, dict[int, int]] = {code: {} for code, _ in pairs}
            for code, p in pairs:
                tally[code][p] = tally[code].get(p, 0) + 1
            ranked = sorted(tally.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1].values())))[:6]
            carries = lambda i, code: code in ((index['marks'].get(i) or {}).get('named') or []) or any((_code_hit(code, c) for c in index['marks'].get(i, {}).get('codes') or []))
            devices = {code: [i for i in self.item_ids(main) if carries(i, code)][:2] for code, _ in ranked}
            said = []
            for code, per in ranked:
                names = ', '.join(('%s %s' % (n, self.items[p - 1].name) for p, n in sorted(per.items())))
                seen = ' (device seen: %s)' % ', '.join(devices[code]) if devices[code] else ' (device not seen yet)'
                said.append('%s: %s%s' % (code, names, seen))
            if said:
                lines.append("codes the %s candidates' parts name -> %s" % (self.items[main - 1].name, '; '.join(said)))
            sets = self.cheapest_sets(main, parts, index) if self.brief.get('pick') == 'cheapest' else ''
            if sets:
                lines.append(sets)
        if not lines:
            return ''
        joined = ' | '.join(lines)
        return joined if short else "[fit plan: a device fits a part when the part's text names the device's model code or another name it is sold as, or when the device's text names the series of the part's code; try one search of a code or series with the item's words, and if it finds nothing list the device's category and read the codes on its rows] " + joined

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

    @_soft('')
    def follow_pointers(self, keep: int, early: bool=False) -> str:
        plan = self.value_template()
        if not plan or self.code_hunts >= CODE_HUNTS:
            return ''
        tool, base, field = plan
        index = self.fit_index()
        cart = self.cart_ids()
        faults = self.fit_faults()
        known = {i.lower() for i in self.rows}
        pointed = {need for _, need in self.refs}
        out: list[str] = []
        said = lambda: '; '.join(out)
        bars = lambda i: (index['marks'].get(i) or {}).get('bars') or []
        for number in range(1, len(self.items) + 1):
            wants = [c for n, need in self.needs_now() if n == number and need not in pointed for c in _codes(need.partition(':')[2]) if c not in known]
            if not wants:
                for part, main in self.bound:
                    if part == number:
                        wants.extend((c for d in cart if d in self.item_ids(main) for c in (index['marks'].get(d) or {}).get('codes') or []))
            lines = [i for i in cart if i in self.item_ids(number)]
            if not wants or lines and all((not f.startswith(line) for f in faults for line in lines)):
                continue
            covered = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in wants)) and not any((_code_hit(b, c) for b in bars(i) for c in wants))
            others = [need for n, need in self.needs_now() if n == number and need not in pointed and not _codes(need.partition(':')[2])]
            pool = [i for i in self.item_ids(number) if i in self.full and i not in cart and self.buyable(i) and (index['marks'].get(i) or {}).get('more') and not covered(i)]
            if early:
                pool = [i for i in pool if all((self.states_word(i, need, True) for need in others))]
            pool.sort(key=lambda i: (-sum((self.states_word(i, need, True) for need in others)), self.price_of(i) if self.price_of(i) is not None else float('inf'), i))
            for ident in pool:
                code = index['marks'][ident]['more']
                if code in self.link_tried or any((mark.get('own') == code for mark in index['marks'].values())):
                    continue
                if self.code_hunts >= CODE_HUNTS or self.left() <= keep + 1 or self.finished or self.rushed():
                    return said()
                errors: list[str] = []
                args = _shape({**base, field: code}, self.schemas.get(tool), 'args', errors)
                if errors:
                    return said()
                self.link_tried.add(code)
                self.code_hunts += 1
                if (reply := self.act(tool, args)) is None:
                    return said()
                self.observe(tool, reply.get('observation'))
                index = self.fit_index()
                found = [i for i, mark in index['marks'].items() if mark.get('own') == code and i not in self.full]
                if found and not covered(ident) and self.left() > keep + 1:
                    self.fill_facts(found[:1], keep)
                    index = self.fit_index()
                held = covered(ident)
                self.trace.append({'kind': 'follow_pointer', 'id': ident, 'code': code, 'found': found[:2], 'fits': held})
                if held:
                    out.append("%s (%s) sends the rest of its fit list to part %s, and that part's listing adds it: %s works with %s" % (ident, self.items[number - 1].name, code, ident, ', '.join((c.upper() for c in wants))))
                    break
        return said()

    @_soft('')
    def code_leads(self, keep: int, early: bool=False) -> str:
        if self.code_held:
            return ''
        followed = self.follow_pointers(keep, early)
        if not followed:
            return ''
        self.code_held = True
        self.trace.append({'kind': 'code_hold', 'followed': True})
        return 'Cairn searched the part codes that read listings send the rest of their fit list to: ' + followed + '. Cart that listing for its item when it meets its other requirements, then check out.'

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
        pointed = {need for n, need in self.refs if n == number}
        split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
        hedges = {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}

        def unit_ok(unit: str | None, said: str) -> bool:
            return not unit or not said or _stem(said) == _stem(unit) or said.startswith(unit) or unit.startswith(said)

        def reaches(edge: Any, own: list[str], unit: str | None) -> bool:
            goal = re.findall('\\d+(?:\\.\\d+)?', edge.group(1).replace(',', ''))
            found = [re.match('\\s*(\\d+(?:\\.\\d+)?)\\s*([a-z]*)', t.lower().replace(',', '')) for t in own]
            return bool(goal) and any(m and float(m.group(1)) >= float(goal[0]) and unit_ok(unit, m.group(2)) for m in found)

        for owner, need in self.needs_now():
            if owner != number:
                continue
            if need in pointed:
                value = self.ref_values.get(need, '')
                if not value or value.startswith('as stated on') or re.search(OPEN_NOT, _words(value)):
                    return False
                need = need.partition(':')[0].strip() + ': ' + value
            if self.stated(ident, need):
                continue
            prop, _, value = need.partition(':')
            words = split(value)
            own = [str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))]
            edge = re.search(FLOOR, value.strip(), re.I)
            unit = self.measured(need) if edge else None
            if edge and own:
                if not reaches(edge, own, unit):
                    return False
                continue
            if not words or words & hedges:
                return False
            choices = [split(part) for part in re.split('\\s+or\\s+|\\s*/\\s*', value.strip()) if part.strip()] or [words]
            if not any(choice and choice <= split(text) for text in own for choice in choices):
                return False
        return True

    def pointed_items(self) -> set[int]:
        live = {need for _, need in self.needs_now()}
        return {n for n, need in self.refs if need in live}

    def proves(self, ident: str, number: int, given: list[str] | None=None) -> bool:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        if not block:
            return False
        toks = lambda text: set(re.findall('[a-z0-9+#]+', _words(text)))
        title = toks(str(record.get('title') or (self.rows.get(ident) or {}).get('title') or ''))
        split = lambda text: [toks(part) for part in re.split('[,/;|]', str(text)) if toks(part)]
        if given is None:
            needs = [need for owner, need in self.needs_now() if owner == number and not self.described(number, need)]
        else:
            needs = given
        if not needs:
            return False
        whole = _spelled(self.items[number - 1].name) | {'of'} if 0 < number <= len(self.items) else frozenset()
        proof = []
        for need in needs:
            prop, _, value = need.partition(':')
            words = toks(value)
            if not words or re.search(OPEN_NOT, _words(value)):
                return False
            choices = [toks(c) for c in re.split('\\s+or\\s+', value.lower()) if toks(c)]
            if len(choices) > 1 and (not re.search('\\d', value)) and (not any((words <= p for k, v in block.items() if _names(_spelled(prop), _spelled(k)) for p in split(v)))):
                words = next((c for c in choices if any((c <= p for k, v in block.items() if _names(_spelled(prop), _spelled(k)) for p in split(v)))), words)
            own = _spelled(prop)
            named = [(k, v) for k, v in block.items() if _names(own, _spelled(k))]
            fuller = [(k, v) for k, v in named if own < _spelled(k) <= own | whole]
            bare = []
            if fuller:
                top = max((len(_spelled(f)) for f, _ in fuller))
                fuller = [(k, v) for k, v in fuller if len(_spelled(k)) == top]
                bare = [(k, v) for k, v in named if _spelled(k) == own and not any((words <= p for p in split(v)))]
            exact = fuller or [(k, v) for k, v in named if _spelled(k) == own]
            held = False
            for key, text in exact or named:
                parts = split(text)
                hit = [p for p in parts if words <= p]
                if hit and _words(key) != _words(prop) and _spelled(key) == own and len(parts) > 1:
                    if any((p not in hit and p <= title for p in parts)) and not any((p <= title for p in hit)):
                        hit = []
                if not hit:
                    if exact:
                        return False
                    continue
                held = True
                if len(proof) < len(needs):
                    note = f" (this key adds the item's own name to the property, so it decides even where the bare key {bare[0][0]} says {_clip(str(bare[0][1]), 60)})" if bare else ''
                    proof.append(f'{key}: {_clip(str(text), 160)}{note}')
            if not held:
                return False
        self.proofs[ident] = proof
        return True

    def resolved_needs(self, number: int) -> list[str] | None:
        pointed = {need for n, need in self.refs if n == number}
        out = []
        for owner, need in self.needs_now():
            if owner != number or self.described(number, need):
                continue
            if need in pointed:
                value = self.ref_values.get(need, '')
                if not value or value.startswith('as stated on') or re.search(OPEN_NOT, _words(value)):
                    return None
                need = f"{need.partition(':')[0].strip()}: {value}"
            out.append(need)
        return out

    def meets_words(self, ident: str, number: int) -> bool:
        if ident not in self.full or not self.buyable(ident) or self.sold_out(ident) or self.price_of(ident) is None:
            return False
        needs = self.resolved_needs(number)
        if not needs or any((owner == number and self.described(number, need) for owner, need in self.needs_now())):
            return False
        block = _fact_block(self.full.get(ident) or {}) or {}
        for need in needs:
            prop, _, value = need.partition(':')
            if self.measured(need) is not None or re.search(OPEN_NOT, re.sub('\\bor\\b', ' ', _words(value))):
                return False
            if any((_names(_spelled(prop), _spelled(k)) for k in block)):
                choices = [c.strip() for c in re.split('\\s+or\\s+', value.strip()) if c.strip()] or [value]
                if not any((self.proves(ident, number, [f'{prop.strip()}: {c}']) for c in choices)):
                    return False
            elif not self.states_word(ident, need, True):
                return False
        return True

    @_soft([])
    def read_sets(self) -> list[tuple[float, dict[str, int]]]:
        if not self.bound or len({main for _, main in self.bound}) != 1:
            return []
        main = self.bound[0][1]
        parts = sorted({part for part, _ in self.bound})
        index = self.fit_index()
        meets = {n: [i for i in self.item_ids(n) if self.meets_words(i, n)] for n in range(1, len(self.items) + 1)}
        if any((not meets[n] for n in meets)):
            return []
        qty = lambda n: 1 if self.brief.get('budget_scope') == 'each' else self.items[n - 1].qty
        rest = 0.0
        lines_rest: dict[str, int] = {}
        for n in meets:
            if n == main or n in parts:
                continue
            pick = min(meets[n], key=lambda i: self.price_of(i) or 0.0)
            lines_rest[pick] = self.items[n - 1].qty
            rest += (self.price_of(pick) or 0.0) * qty(n)
        out = []
        for device in meets[main]:
            codes = index['marks'].get(device, {}).get('codes') or []
            lines = dict(lines_rest)
            lines[device] = self.items[main - 1].qty
            total = rest + (self.price_of(device) or 0.0) * qty(main)
            for part in parts:
                system = self.link_system(part, main, index)
                def fits(i: str) -> bool:
                    if system:
                        carried, namer = (i, device) if system[0] == part else (device, i)
                        return self.link_holds(carried, namer, system[2], index) is True
                    bars = index['marks'].get(i, {}).get('bars') or []
                    return bool(codes) and any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and not any((_code_hit(b, c) for b in bars for c in codes))
                good = [i for i in meets[part] if fits(i)]
                if not good:
                    lines = {}
                    break
                pick = min(good, key=lambda i: self.price_of(i) or 0.0)
                lines[pick] = self.items[part - 1].qty
                total += (self.price_of(pick) or 0.0) * qty(part)
            if not lines or len(lines) != len(self.items):
                continue
            if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and total > self.budget + 1e-09:
                continue
            out.append((total, lines))
        out.sort(key=lambda o: (o[0], sorted(o[1])))
        return out

    def set_text(self, sets: list[tuple[float, dict[str, int]]]) -> str:
        return '; '.join((' + '.join((f'{i} x{q}' if q > 1 else i for i, q in lines.items())) + f' = {total:g}' for total, lines in sets[:SET_SHOWN]))

    @_soft(False)
    def cart_set(self, lines: dict[str, int]) -> bool:
        cart = self.roles.get('cart')
        drop = [i for i in self.cart_ids() if i not in lines]
        want = {i: q for i, q in lines.items() if self.cart_lines.get(i) != q}
        calls = self.cart_calls(want, drop) if (want or drop) else []
        if calls is None or not cart or len(calls) + 1 > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults:
                return False
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return False
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.version += 1
        self.trace.append({'kind': 'cart_set', 'lines': lines})
        return True

    def keeps_link(self, number: int, ident: str, cart: list[str]) -> bool:
        index = self.fit_index()
        for part, main in self.bound:
            if number not in (part, main):
                continue
            other = main if number == part else part
            lines = [i for i in cart if i in self.item_ids(other)]
            if not lines:
                return False
            for line in lines:
                device, piece = (line, ident) if number == part else (ident, line)
                system = self.link_system(part, main, index)
                if system:
                    carried, namer = (piece, device) if system[0] == part else (device, piece)
                    if self.link_holds(carried, namer, system[2], index) is not True:
                        return False
                    continue
                codes = set(index['marks'].get(device, {}).get('codes') or [])
                fits = self.fit_set(piece, index)
                bars = set(index['marks'].get(piece, {}).get('bars') or [])
                if not codes or not any((_code_hit(p, c) for p in fits for c in codes)) or any((_code_hit(p, c) for p in bars for c in codes)):
                    if self.link_unheld(number, other, cart, index):
                        continue
                    return False
        return True

    def link_unheld(self, number: int, other: int, cart: list[str], index: dict[str, Any]) -> bool:
        part, main = (number, other) if (number, other) in self.bound else (other, number)
        if self.link_system(part, main, index):
            return False
        olds = [i for i in cart if i in self.item_ids(number)]
        for old in olds:
            for line in [i for i in cart if i in self.item_ids(other)]:
                device, piece = (line, old) if number == part else (old, line)
                codes = set(index['marks'].get(device, {}).get('codes') or [])
                if codes and any((_code_hit(p, c) for p in self.fit_set(piece, index) for c in codes)):
                    return False
        return bool(olds)

    def cheaper_proven(self) -> list[tuple[str, float, str, float]]:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key:
            return []
        self.refile_needs()
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        out = []
        for line in cart:
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, label)]
            price = self.price_of(line)
            needs, pinned = self.swap_needs(owners[0], line) if len(owners) == 1 else (None, None)
            if len(owners) != 1 or needs is None or price is None:
                continue
            fits = [i for i in self.full if i not in cart and i not in self.gone and self.buyable(i) and (not self.sold_out(i)) and str((self.rows.get(i) or {}).get(cat_key) or '') == label and (self.price_of(i) is not None) and (self.price_of(i) < price - 1e-09) and self.proves_against(i, owners[0], needs) and self.keeps_link(owners[0], i, cart)]
            fits = [i for i in fits if not any((self.keyed(line, n) and self.keyed(i, n) is False for n in needs))]
            if pinned is not None:
                fits = [i for i in fits if all((self.same_values(i, line, prop) for prop in pinned[1]))]
            if fits:
                best = min(self.exact_first(fits, owners[0]), key=lambda i: self.price_of(i) or 0.0)
                out.append((line, price, best, self.price_of(best) or 0.0))
        return out

    def swap_needs(self, number: int, line: str) -> tuple[list[str] | None, tuple[list[str], list[str]] | None]:
        needs = self.resolved_needs(number)
        pinned = self.line_pinned(number, line) if needs is None or any((re.search(CONDITION, n.partition(':')[2], re.I) for n in needs)) else None
        return (needs if pinned is None else pinned[0], pinned)

    def swap_proven(self, ident: str, number: int, line: str) -> bool:
        if ident not in self.full or self.sold_out(ident) or not self.buyable(ident):
            return False
        needs, pinned = self.swap_needs(number, line)
        if needs is None or not self.proves_against(ident, number, needs):
            return False
        return pinned is None or all((self.same_values(ident, line, prop) for prop in pinned[1]))

    def line_pinned(self, number: int, line: str) -> tuple[list[str], list[str]] | None:
        pointed = {need for n, need in self.refs if n == number}
        out, props = ([], [])
        lifted = False
        for owner, need in self.needs_now():
            if owner != number or self.described(number, need):
                continue
            if self.condition_lifted(number, need):
                lifted = True
                continue
            value = self.ref_values.get(need, '') if need in pointed else ''
            if need in pointed or re.search(CONDITION, need.partition(':')[2], re.I):
                if value and (not value.startswith('as stated on')) and (not re.search(OPEN_NOT, _words(value))):
                    need = f"{need.partition(':')[0].strip()}: {value}"
                else:
                    prop = need.partition(':')[0].strip()
                    own = self.prop_values(line, prop)
                    if not prop or len(own) != 1 or not _phrase(own[0]) or re.search(OPEN_NOT, _words(own[0])):
                        return None
                    need = f'{prop}: {own[0]}'
                    props.append(prop)
            out.append(need)
        return (out, props) if props or lifted else None

    def condition_lifted(self, number: int, need: str) -> bool:
        value = need.partition(':')[2]
        found = re.search(CONDITION, value, re.I)
        if not found:
            return False
        clause = value[found.end():].strip(' .;')
        verbs = list(re.finditer('\\b(?:is|are)\\b', clause, re.I))
        if not verbs:
            return False
        subject, wanted = (clause[:verbs[-1].start()].strip(), clause[verbs[-1].end():])
        mark = re.search("['\u2019]s\\s+(.+)$", subject)
        if mark:
            prop, named = (mark.group(1), subject[:mark.start()])
        else:
            mark = re.match('(?:the\\s+)?(.+?)\\s+of\\s+(.+)$', subject, re.I)
            if not mark:
                return False
            prop, named = (mark.group(1), mark.group(2))
        said = _roots(named)
        others = [n for n, item in enumerate(self.items, 1) if n != number and ((_roots(item.name) and _roots(item.name) <= said) or (_roots(item.shelf or '') and _roots(item.shelf or '') <= said))]
        choices = [c.strip() for c in re.split(',|\\bor\\b', wanted, flags=re.I) if _phrase(c)]
        if len(others) != 1 or not _phrase(prop) or not choices:
            return False
        lines = [i for i in self.cart_ids() if i in self.item_ids(others[0]) and (self.held_units(i) or 0) > 0]
        if len(lines) != 1 or lines[0] not in self.full:
            return False
        got = self.stated(lines[0], f"{prop.strip()}: {' or '.join(choices)}")
        if got is None:
            return False
        return got if found.group(0).lower() == 'unless' else not got

    def same_values(self, ident: str, line: str, prop: str) -> bool:
        own = lambda i: sorted((_words(v) for v in self.prop_values(i, prop)))
        return bool(own(line)) and own(ident) == own(line)


    def _c_proof_line(self, ident: str, need: str) -> Any:
        prop, _, value = need.partition(':')
        said = _words(value).split()
        if _codes(value) and self.fit_stated(ident, need):
            return f'{prop.strip()}: covered by its own fit clause'
        if said[:1] == ['not'] and len(said) > 1 and self.measured(need) is None:
            own = self.prop_values(ident, prop)
            banned = set(said[1:])
            if not own or any((banned & set(_words(v).split()) for v in own)):
                return False
            title = str((self.full.get(ident) or self.rows.get(ident) or {}).get(self.title_key() or '') or '')
            return False if banned <= set(_words(title).split()) else f"{prop.strip()}: {_clip(', '.join(own), 80)}"
        held = self.limit_held(ident, need)
        if held is not None:
            return f"{prop.strip()}: {_clip(', '.join(self.prop_values(ident, prop)), 80)}" if held else False
        if not re.search('\\bor\\b', value, re.I) or self.measured(need) is not None or _codes(value) or re.search(OPEN_NOT, re.sub('\\bor\\b', ' ', _words(value))):
            return None
        if self.stated(ident, need) is not True:
            return False
        return f"{prop.strip()}: {_clip(', '.join(self.prop_values(ident, prop)), 80)}"

    def proves_against(self, ident: str, number: int, needs: list[str]) -> bool:
        plain, shown = [], []
        for need in needs:
            line = self._c_proof_line(ident, need)
            if line is False:
                return False
            if line is None:
                plain.append(need)
            else:
                shown.append(line)
        if plain and not self.proves(ident, number, plain):
            return False
        if not _fact_block(self.full.get(ident) or {}):
            return False
        self.proofs[ident] = (list(self.proofs.get(ident) or []) if plain else []) + shown
        return True

    def limit_held(self, ident: str, need: str) -> bool | None:
        if self.measured(need) is None:
            return None
        prop, _, value = need.partition(':')
        floor, ceil = (re.search(FLOOR, value.strip(), re.I), re.search(CEIL, value.strip(), re.I))
        edge = floor or ceil
        goal = re.findall('\\d+(?:\\.\\d+)?', edge.group(1).replace(',', '')) if edge else []
        if not goal:
            return None
        figures = self.unit_figures(need, self.prop_values(ident, prop), True)
        if not figures:
            return False
        limit, open_end = (float(goal[0]), bool(ceil and re.search(CEIL_OPEN, value.strip() + ' ', re.I)))
        if floor:
            return all((f >= limit - 1e-09 for f in figures))
        return all((f < limit - 1e-09 if open_end else f <= limit + 1e-09 for f in figures))

    @_soft('')
    def agreed_swap(self) -> str:
        if self.agreed or self.brief.get('pick') != 'cheapest':
            return ''
        better = self.check_better.get(self.check_key(self.cart_ids())) or []
        cart_now = self.cart_ids()

        def linked(old: str, new: str) -> bool:
            number = next((n for n in range(1, len(self.items) + 1) if old in self.item_ids(n)), 0)
            if not number or not any(number in pair for pair in self.bound):
                return False
            return self.keeps_link(number, new, cart_now)
        pairs = [(old, new) for old, _, new, _ in self.cheaper_proven() if (old, new) in self.cheap_named and (new in better or linked(old, new))]
        if not pairs:
            return ''
        cart = self.roles.get('cart')
        lines = {}
        for old, new in pairs:
            lines[new] = self.cart_lines.get(old, 1) or 1
        drop = [old for old, _ in pairs]
        calls = self.cart_calls(lines, drop)
        if not cart or not calls or self.left() < len(calls) + 2 + self.tail():
            return ''
        self.agreed = True
        self.agreed_pairs = list(pairs)

        def send(call: dict[str, Any]) -> str | None:
            faults: list[str] = []
            shaped = _shape(call, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, shaped)
            if reply is None or self.finished:
                return None
            self.note_cart(cart, shaped)
            self.observe(cart, reply.get('observation'))
            return _dump(shaped)
        done: list[str] = []
        for call in calls:
            sent = send(call)
            if sent is None:
                break
            done.append(sent)
        held = self.cart_ids()
        for old, new in pairs:
            if old not in held:
                self.dropped.add(old)
            if new in held:
                self.dropped.discard(new)
        lines_now = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(lines_now) >= len(self.built):
            self.built = lines_now
        self.version += 1
        self.trace.append({'kind': 'agreed_swap', 'pairs': pairs, 'calls': done})
        if all(new in better for _, new in pairs):
            why = 'its own reading of the records and the independent check both name the cheaper listing: '
        else:
            why = "its own reading of the records names the cheaper listing and that listing's codes keep the fit with the cart's other lines: "
        return 'Cairn made the swap itself, since ' + why + '' + '; '.join(f'{new} instead of {old}' for old, new in pairs) + ' (' + '; '.join(done) + '). Check out now.'

    def as_cart(self, lines: dict[str, int], test: Any) -> Any:
        kept = (self.cart_lines, self.cart_seen_at)
        try:
            self.cart_lines, self.cart_seen_at = (dict(lines), -10 ** 9)
            return test()
        finally:
            self.cart_lines, self.cart_seen_at = kept

    def conditions_kept(self, old: str) -> bool:
        owner = next((n for n in range(1, len(self.items) + 1) if old in self.item_ids(n)), 0)
        if not owner:
            return False
        item = self.items[owner - 1]
        for number, need in self.needs_now():
            prop, _, value = need.partition(':')
            found = re.search(CONDITION, value, re.I)
            if number == owner or not found:
                continue
            said = _roots(value[found.end():])
            if not ((_roots(item.name) and _roots(item.name) <= said) or (_roots(item.shelf or '') and _roots(item.shelf or '') <= said)):
                continue
            if self.condition_lifted(number, need):
                continue
            base = value[:found.start()].strip(' ,;.')
            lines = [i for i in self.cart_ids() if i in self.item_ids(number) and (self.held_units(i) or 0) > 0]
            if not base or len(lines) != 1 or self.stated(lines[0], f'{prop.strip()}: {base}') is not True:
                return False
        return True

    @_soft('')
    def self_swap(self) -> str:
        if self.brief.get('pick') != 'cheapest' or self.agreed or self.self_swapped or self.rushed() or self.left() <= self.tail() + 2:
            return ''
        cart = self.roles.get('cart')
        now = {i: self.cart_lines.get(i, 1) or 1 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        if not cart or not now:
            return ''

        def open_pair(old: str, new: str) -> bool:
            if (old, new) not in self.cheap_named or old not in now or new in now or old in self.self_swapped:
                return False
            return new in self.full and new not in self.gone and not self.sold_out(new) and bool(self.buyable(new))

        def send(call: dict[str, Any]) -> str | None:
            faults: list[str] = []
            shaped = _shape(call, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, shaped)
            if reply is None or self.finished:
                return None
            self.note_cart(cart, shaped)
            self.observe(cart, reply.get('observation'))
            return _dump(shaped)
        for old, _, new, _ in self.cheaper_proven():
            if not open_pair(old, new):
                continue
            after = {(new if i == old else i): n for i, n in now.items()}
            if not self.as_cart(after, lambda: self.conditions_kept(old)):
                self.trace.append({'kind': 'self_swap_held', 'old': old, 'new': new, 'why': 'condition'})
                continue
            if self.as_cart(after, self.fit_faults):
                self.trace.append({'kind': 'self_swap_held', 'old': old, 'new': new, 'why': 'fit'})
                continue
            calls = self.cart_calls({new: now[old]}, [old])
            if not calls or self.left() < len(calls) + self.tail() + 2:
                continue
            done: list[str] = []
            for call in calls:
                sent = send(call)
                if sent is None:
                    break
                done.append(sent)
            self.self_swapped.add(old)
            if old not in self.cart_ids():
                self.dropped.add(old)
            self.dropped.discard(new)
            self.version += 1
            self.trace.append({'kind': 'self_swap', 'old': old, 'new': new, 'calls': done})
            return f'Cairn swapped {old} for {new} itself (the cheaper listing named before states every requirement; ' + '; '.join(done) + ').'
        return ''

    def cheaper_text(self, cheaper: list[tuple[str, float, str, float]]) -> str:
        return 'The pick rule is the lowest price, and a listing already read costs less and states every requirement under the key named for it: ' + '; '.join((f'{new} at {low:g} instead of {old} at {high:g}' + (f" ({'; '.join(self.proofs[new])})" if self.proofs.get(new) else '') for old, high, new, low in cheaper)) + ". Swap that line (the cart tool's own way to take off and add units), then check out; keep it only if that listing's record clearly breaks a requirement." + self.swap_links(cheaper)

    @_soft('')
    def swap_links(self, cheaper: list[tuple[str, float, str, float]]) -> str:
        bound = {part for part, _ in self.bound} | {main for _, main in self.bound}
        if not bound:
            return ''
        said: list[str] = []
        for old, _, new, _ in cheaper:
            if not any((old in self.item_ids(n) for n in bound)):
                continue
            ids = [new if i == old else i for i in self.cart_ids()]
            said += [link for link in self.code_fits(ids) if link.startswith(new) or f' {new} ' in f' {link} ']
        if not said:
            return ''
        return ' Fit by code: ' + '; '.join(said[:3]) + '. The store decides fit by these codes; a use, size or seat count named in a description does not undo it.'

    def measured(self, need: str) -> str | None:
        value = _words(need.partition(':')[2]) if ':' in need else ''
        raw = need.partition(':')[2].lower()
        choices = [c.strip() for c in re.split('\\s+or\\s+', raw.strip())]
        if len(choices) > 1 and all((re.fullmatch(AMOUNT, c) for c in choices)):
            return None
        amount = next((m for m in re.finditer('(?<![a-z0-9])' + AMOUNT, raw) if not re.fullmatch(OPEN_NOT, re.sub('^[\\d.,\\s]+', '', m.group()))), None)
        if not amount or not (re.search('\\d\\.\\d', raw) or re.search(OPEN_NOT, value)):
            return None
        unit = re.sub('^[\\d.,\\s]+', '', amount.group())
        return unit if re.fullmatch('[a-z]+', unit) else ''

    def bare_off(self, need: str, text: Any) -> float | None:
        unit = self.measured(need)
        low = str(text).strip().lower().replace(',', '')
        if not unit or not re.fullmatch('\\d+(?:\\.\\d+)?', low):
            return None
        want = re.findall('\\d+(?:\\.\\d+)?', need.partition(':')[2].replace(',', ''))
        got, goal = (float(low), float(want[0]) if want else 0.0)
        if got <= 0 or goal <= 0:
            return None
        if re.search(FLOOR, need.partition(':')[2].strip(), re.I):
            return got if 10 * got <= goal else None
        return got if got >= 10 * goal or 10 * got <= goal else None

    def bare_misread(self, block: dict[str, Any], need: str) -> bool:
        roots = _roots(need.partition(':')[0])
        named = [v for k, v in block.items() if roots & _roots(k) and re.search('\\d', str(v))]
        return bool(named) and all((self.bare_off(need, v) is not None for v in named))

    def states_measure(self, block: dict[str, Any], prop: str, unit: str) -> bool:
        roots = _roots(prop)
        own = _spelled(prop)
        for key, text in block.items():
            low = str(text).lower()
            if roots & _roots(key) and re.search('\\d', low) and (not unit or not re.search('[a-z]', low) or re.search('\\d[\\s-]*' + re.escape(unit), low)):
                return True
            if unit and _spelled(key) and _spelled(key) <= own and re.search('\\d[\\d.,]*[\\s-]*[a-z]', low):
                return True
        return False

    def states_word(self, ident: str, need: str, held: bool=False) -> bool:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        tokens = _value_tokens(need.partition(':')[2])
        if not tokens:
            return True
        kin = lambda text: any((_kin(t, w) for t in tokens for w in re.findall('[a-z]+', text)))
        named = [_glued(_dump(v)) for k, v in block.items() if _names(_spelled(need.partition(':')[0]), _spelled(k))]
        want = need.partition(':')[2]
        if named:
            return not held or any(((any((t in v for t in tokens)) or kin(v)) and _signs_kept(want, v) for v in named))
        codes = _codes(need.partition(':')[2])
        if codes and self.names_codes(ident, codes):
            return True
        flagged = all((t in self.flag_words() for t in tokens))
        if flagged and any((_words(p) == _words(need.partition(':')[0]) for v in block.values() for p in _whole_values(v))):
            return True
        title = record.get(self.title_key() or 'title') or record.get('title') or (self.rows.get(ident) or {}).get('title') or ''
        text = _glued(' '.join(([] if flagged else [_dump(v) for v in block.values()]) + [str(title)]))
        if (any((t in text for t in tokens)) or kin(text)) and _signs_kept(want, text):
            return True
        shown = set(re.findall('[a-z0-9]+', text))
        for part in re.split('\\s*,\\s*|\\s+or\\s+', need.partition(':')[2].lower()):
            run = re.findall('[a-z]+', part)
            if any((''.join((w[0] for w in run[a:b])) in shown for a in range(len(run)) for b in range(a + 3, len(run) + 1))):
                return True
        return False

    def flag_words(self) -> set[str]:
        if getattr(self, '_flags_at', None) != len(self.full):
            flags: set[str] = set()
            for record in list(self.full.values()):
                keys: dict[str, list[set[str]]] = {}
                for k, v in (_fact_block(record) or {}).items():
                    for p in _whole_values(v):
                        keys.setdefault(_words(p), []).append(_roots(k))
                flags |= {p for p, ks in keys.items() if p and any((a and b and not a & b for a in ks for b in ks))}
            self._flags_at, self._flags = len(self.full), flags
        return self._flags

    def names_codes(self, ident: str, codes: list[str]) -> bool:
        mark = self.fit_index()['marks'].get(ident) or {}
        held = list(mark.get('works') or []) + list(mark.get('codes') or [])
        bars = list(mark.get('bars') or [])
        return all((any((_code_hit(h, c) for h in held)) and (not any((_code_hit(b, c) for b in bars))) for c in codes))

    def prop_values(self, ident: str, prop: str) -> list[str]:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return [str(v) for k, v in block.items() if _holds_name(prop, k)]

    def stated(self, ident: str, need: str) -> bool | None:
        if ':' not in need or not _fact_block(self.full.get(ident) or {}):
            return None
        prop, _, value = need.partition(':')
        if not _phrase(value) or not prop.strip():
            return None
        if _codes(value) and self.fit_stated(ident, need):
            return True
        values = self.prop_values(ident, prop)
        unit = self.measured(need)
        if unit is not None:
            amount = re.search('(\\d+(?:\\.\\d+)?)', value.replace(',', ''))
            if not amount:
                return None
            goal, floor = (float(amount.group(1)), bool(re.search(FLOOR, value.strip(), re.I)))
            meets = lambda got: (got >= goal - 1e-09) if floor else (abs(got - goal) < 1e-09)
            if any((meets(got) for got in self.unit_figures(need, values, True))):
                return True
            if unit and (not self.unit_figures(need, values, True)):
                return any((meets(got) for got in self.unit_figures(need, self.near_values(ident, prop), False)))
            return False
        if re.search(OPEN_NOT, re.sub('\\bor\\b', ' ', _words(value))):
            return None
        choices = [(c, _phrase(c)) for c in re.split('\\s+or\\s+', value.strip(), flags=re.I) if _phrase(c)]
        return any((_holds_run(_phrase(text), choice) and _signs_kept(raw, text) for text in values for raw, choice in choices))

    def unit_figures(self, need: str, texts: list[str], bare: bool) -> list[float]:
        unit = self.measured(need) or ''
        out = []
        for text in texts:
            low = str(text).lower().replace(',', '')
            if bare and unit and re.fullmatch('\\d+(?:\\.\\d+)?', low.strip()) and self.bare_off(need, low) is None:
                out.append(float(low.strip()))
                continue
            for m in re.finditer('(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]*)', low):
                said = m.group(2)
                if unit and (not said or not (_stem(said) == _stem(unit) or said.startswith(unit) or unit.startswith(said))):
                    continue
                out.append(float(m.group(1)))
        return out

    def near_values(self, ident: str, prop: str) -> list[str]:
        block = _fact_block(self.full.get(ident) or {}) or {}
        roots = _roots(prop)
        return [str(v) for k, v in block.items() if roots & _roots(k) and (not _holds_name(prop, k))]

    def keyed(self, ident: str, need: str) -> bool | None:
        got = self.stated(ident, need)
        unit = self.measured(need)
        if got is not False or unit is None:
            return got
        return bool(self.unit_figures(need, self.prop_values(ident, need.partition(':')[0]), True))

    def plain_needs(self, number: int) -> list[str]:
        pointed = {need for _, need in self.refs}
        return [need for owner, need in self.needs_now() if owner == number and need not in pointed and ':' in need and (not self.described(number, need)) and (self.measured(need) is not None or not re.search(OPEN_NOT, re.sub('\\bor\\b', ' ', _words(need.partition(':')[2]))))]

    def looser(self, ident: str, number: int, need: str) -> bool:
        if self.keyed(ident, need) is not False:
            return False
        mine = self.price_of(ident) if self.brief.get('pick') == 'cheapest' else None
        prop, _, value = need.partition(':')
        words = set(_phrase(_words(value)))
        block = _fact_block(self.full.get(ident) or {}) or {}
        if not self.prop_values(ident, prop) and (not any((words & set(_phrase(_words(_dump(v)))) for v in block.values()))):
            return False
        cat_key = self.category_key()
        label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else ''
        own = self.each_cap(number)
        units = 1 if self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty
        rest = [n for n in self.plain_needs(number) if n != need]
        mine_keyed = [n for n in rest if self.keyed(ident, n)]
        for other in self.item_ids(number):
            if other == ident or other not in self.full or not self.buyable(other) or self.sold_out(other) or other in self.gone:
                continue
            if label and str((self.rows.get(other) or {}).get(cat_key) or '') != label:
                continue
            price = self.price_of(other)
            if price is not None and (own is not None and price > own + 1e-09 or (isinstance(self.budget, (int, float)) and price * units > self.budget + 1e-09)):
                continue
            if mine is not None and (price is None or price > mine + 1e-09):
                continue
            if self.keyed(other, need) and self.states_all(other, rest) and all((self.keyed(other, n) for n in mine_keyed)):
                return True
        return False

    def exact_first(self, ids: list[str], number: int) -> list[str]:
        needs = self.plain_needs(number) if 0 < number <= len(self.items) else []
        if not needs or len(ids) < 2:
            return ids
        score = {i: sum((1 for n in needs if self.keyed(i, n))) for i in ids}
        top = max(score.values())
        return [i for i in ids if score[i] == top] if top else ids

    def stated_listings(self, number: int) -> list[str]:
        if any((number in pair for pair in self.bound)):
            return []
        needs = self.resolved_needs(number)
        if not needs:
            return []
        own = self.each_cap(number)
        units = 1 if self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty
        out = []
        for ident in self.item_ids(number):
            price = self.price_of(ident)
            if ident not in self.full or price is None or not self.buyable(ident) or self.sold_out(ident) or ident in self.gone:
                continue
            if own is not None and price > own + 1e-09 or (isinstance(self.budget, (int, float)) and price * units > self.budget + 1e-09):
                continue
            if all((self.stated(ident, n) is True for n in needs)):
                out.append(ident)
        out.sort(key=lambda i: self.price_of(i) or 0.0)
        return out

    def stated_props(self, ident: str) -> list[str]:
        cat_key = self.category_key()
        owner = self.owner_of(str((self.rows.get(ident) or {}).get(cat_key) or '')) if cat_key else 0
        props = []
        for number, need in self.needs_now():
            if owner and number != owner:
                continue
            if need in self.ref_values:
                need = f"{need.partition(':')[0].strip()}: {self.ref_values[need]}"
            if self.stated(ident, need) is True:
                props.append(need.partition(':')[0].strip())
        return list(dict.fromkeys(props))

    def stated_line(self) -> str:
        cart = self.cart_ids()
        parts = []
        for number in range(1, len(self.items) + 1):
            ids = self.stated_listings(number)
            if not ids or any((i in cart for i in ids)):
                continue
            parts.append((f'item {number}: ' if len(self.items) > 1 else '') + ', '.join((f'{i} ({self.price_of(i):g})' for i in ids[:3])))
        if not parts:
            return ''
        return "[stated by the store value: read listings whose own values, under the keys named for the properties, hold every requirement of the item (the wanted words whole and in order, or a figure meeting the limit); the store grades by those values, so such a listing fails only on the budget, stock or a requirement not listed in the ledger] " + ' | '.join(parts)

    def weak_lines(self) -> list[tuple[str, int, list[str]]]:
        cat_key = self.category_key()
        if not cat_key:
            return []
        pointed = {need for _, need in self.refs}

        def unread(line: str, part: str) -> Any:
            return part and not self.states_word(line, part) and self.word_shown(line, part)

        def gaps(line: str, number: int, block: dict[str, Any]) -> list[str]:
            weak: list[str] = []
            for owner, need in self.needs_now():
                if owner != number or need in pointed or ':' not in need or self.condition_lifted(owner, need):
                    continue
                part = self.wanted_part(need)
                if self.described(owner, need):
                    if part and (not self.states_word(line, part)) and self.word_shown(line, part):
                        weak.append(part)
                    continue
                prop, _, value = need.partition(':')
                unit = self.measured(need)
                if unit is None:
                    if not re.search(OPEN_NOT, re.sub('\\bor\\b', ' ', _words(value))) and not self.states_word(line, need) and not self.fit_stated(line, need) and self.word_shown(line, need):
                        weak.append(need)
                    elif unread(line, part):
                        weak.append(part)
                    elif not self.fit_stated(line, need) and self.looser(line, owner, need):
                        weak.append(need)
                elif not self.states_measure(block, prop, unit) or self.bare_misread(block, need) or self.looser(line, owner, need):
                    weak.append(need)
            return weak
        out = []
        for line in [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]:
            block = _fact_block(self.full.get(line) or {}) or {}
            owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, str((self.rows.get(line) or {}).get(cat_key) or ''))]
            if block and len(owners) == 1:
                weak = gaps(line, owners[0], block)
                if weak:
                    out.append((line, owners[0], weak))
        return out

    def fit_stated(self, ident: str, need: str) -> bool:
        codes = _codes(need.partition(':')[2])
        record = self.full.get(ident) or {}
        if not codes or not record:
            return False
        text = ' '.join((str(v) for v in record.values() if isinstance(v, str)))
        text += ' ' + '. '.join((f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str)))
        if _clause_covers(text, codes):
            return True
        index = self.fit_index()
        mark = index['marks'].get(ident) or {}
        noted = index['notes'].get(mark.get('own') or '', set()) if mark.get('own') else set()
        bars = list(mark.get('bars') or [])
        return bool(noted) and all((any((_code_hit(p, c) for p in noted)) and (not any((_code_hit(b, c) for b in bars))) for c in codes))

    def wanted_part(self, need: str) -> str:
        prop, _, value = need.partition(':')
        head = re.split('\\bnot\\b', value, 1, flags=re.I)
        if ':' not in need or len(head) < 2 or not head[0].strip(' ,;'):
            return ''
        wanted = head[0].strip(' ,;')
        if re.search(OPEN_NOT, wanted, re.I) or _codes(wanted) or self.measured(f'{prop}: {wanted}') is not None:
            return ''
        if getattr(self, '_vocab_at', None) != len(self.full):
            vocab: set[str] = set()
            for record in list(self.full.values()):
                for v in (_fact_block(record) or {}).values():
                    vocab |= set(re.findall('[a-z0-9]{4,}', _dump(v).lower()))
            self._vocab_at, self._vocab = len(self.full), vocab
        words = [w for w in re.findall('[a-z0-9]{4,}', wanted.lower()) if w in self._vocab]
        return f"{prop.strip()}: {' '.join(dict.fromkeys(words))}" if words else ''

    def word_shown(self, line: str, need: str) -> bool:
        cat_key = self.category_key()
        label = str((self.rows.get(line) or {}).get(cat_key) or '') if cat_key else ''
        same = [i for i in self.seen_order if i != line and str((self.rows.get(i) or {}).get(cat_key) or '') == label]
        read = [i for i in same if _fact_block(self.full.get(i) or {})]
        if len(read) < 3 or any((self.states_word(i, need, True) for i in read)):
            return True
        tokens = _value_tokens(need.partition(':')[2])
        title = self.title_key() or 'title'
        return any((t in _glued(str((self.rows.get(i) or {}).get(title) or '')) for i in same for t in tokens))

    def states_all(self, ident: str, needs: list[str]) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return all((self.states_measure(block, n.partition(':')[0], self.measured(n)) and (not self.bare_misread(block, n)) if self.measured(n) is not None else self.states_word(ident, n, True) or self.fit_stated(ident, n) for n in needs))

    def unstated_reads(self) -> list[str]:
        if self.brief.get('pick') == 'cheapest' or self.unstated_read or self.clock() > HUNT_BY or self.left() <= self.tail() + 8:
            return []
        cat_key = self.category_key()
        if not cat_key:
            return []
        cart = self.cart_ids()
        picks: list[str] = []
        for line, number, needs in self.weak_lines():
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            same = [i for i in self.seen_order if i not in cart and i != line and str((self.rows.get(i) or {}).get(cat_key) or '') == label and self.buyable(i) and (not self.sold_out(i)) and i not in self.gone]
            if any((i in self.full and self.states_all(i, needs) for i in same)):
                continue
            others = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line))
            each = self.brief.get('budget_scope') == 'each'
            room = None if not isinstance(self.budget, (int, float)) else self.budget - (0.0 if each else others)
            units = 1 if each else self.items[number - 1].qty
            own = self.each_cap(number)
            pool = [i for i in same if i not in self.full and i not in picks and self.price_of(i) is not None and (room is None or (self.price_of(i) or 0.0) * units <= room + 1e-09) and (own is None or (self.price_of(i) or 0.0) <= own + 1e-09)]
            pool.sort(key=lambda i: (i not in self.value_rows, self.price_of(i) or 0.0))
            picks += pool[:3]
        if not picks:
            return []
        self.unstated_read = True
        read = self.fill_facts(picks[:6], self.tail() + 6)
        self.trace.append({'kind': 'unstated_reads', 'picks': list(picks[:6]), 'read': len(read)})
        return read

    def weak_hold(self) -> str:
        parts, weak = self.weak_parts()
        if not parts:
            return ''
        self.trace.append({'kind': 'weak_hold', 'lines': [w[0] for w in weak]})
        return 'Not run yet (no step used). ' + ' | '.join(parts) + '. Swap to a listing that states every requirement (a measured limit under its own key, a wanted word in an attribute or the title) and meets it (respecting the pick rule), then check out; keep the line only if no such listing exists.'

    def dry_note(self) -> str:
        cat_key = self.category_key()
        if self.dry_notes >= DRY_NOTES or not cat_key or self.finished or self.left() <= self.tail() + 2:
            return ''
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        parts = []
        for number, item in enumerate(self.items, 1):
            if any((self.owns(item, label) for label in held)):
                continue
            cap = self.each_cap(number)
            home = self.home_label(number)
            kind = (lambda label: _words(label) == home) if home else (lambda label: self.owns(item, label))
            rows = [i for i in self.seen_order if i not in self.full and kind(str((self.rows.get(i) or {}).get(cat_key) or '')) and self.buyable(i) and (not self.sold_out(i)) and (cap is None or (self.price_of(i) or 0) <= cap)]
            if self.brief.get('pick') == 'cheapest':
                rows.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
            else:
                rows.reverse()
            if rows:
                parts.append((f'item {number}: ' if len(self.items) > 1 else '') + ', '.join((f'{i} ({self.price_of(i):g})' if self.price_of(i) is not None else i for i in rows[:3])))
        if not parts:
            return ''
        self.dry_notes += 1
        self.trace.append({'kind': 'dry_note', 'parts': parts})
        return f'[Cairn] The last {DRY_SEARCHES} searches showed no listing you had not seen. Seen rows of the kind still unread: ' + ' | '.join(parts) + '. Read the likely ones (a side-by-side call shows several in one step) before searching again.'

    def weak_note(self, since: int) -> str:
        new = [i for i in self.cart_ids() if self.added_at.get(i, -1) >= since and i not in self.weak_noted]
        if not new or self.finished:
            return ''
        self.weak_noted.update(new)
        parts, weak = self.weak_parts(set(new))
        if not parts:
            return ''
        self.trace.append({'kind': 'weak_note', 'lines': [w[0] for w in weak]})
        return '[Cairn] ' + ' | '.join(parts) + '. Swap now to a listing that states every requirement and meets it (respecting the pick rule) while steps remain; keep the line only if no such listing exists.'

    def weak_parts(self, only: set[str] | None=None) -> tuple[list[str], list[tuple[str, int, list[str]]]]:
        weak = [w for w in self.weak_lines() if only is None or w[0] in only]
        if not weak:
            return ([], [])
        cat_key = self.category_key()
        cart = self.cart_ids()
        low = self.brief.get('pick') == 'cheapest'
        label_of = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        priced = lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf')
        head = lambda n: n.partition(':')[0].strip()

        def proves(i: str, n: str) -> Any:
            if self.measured(n) is None:
                return self.states_word(i, n, True) or self.fit_stated(i, n)
            return self.states_measure(_fact_block(self.full[i]) or {}, n.partition(':')[0], self.measured(n)) and not self.bare_misread(_fact_block(self.full[i]) or {}, n)
        parts = []
        for line, number, needs in weak[:2]:
            label = label_of(line)
            props = [head(n) for n in needs]
            same = [i for i in self.seen_order if i not in cart and i != line and label_of(i) == label and self.buyable(i) and not self.sold_out(i) and i not in self.gone]
            own = self.each_cap(number)
            if own is not None:
                same = [i for i in same if (self.price_of(i) or 0.0) <= own + 1e-09]
            strong = [i for i in same if i in self.full and all(proves(i, n) for n in needs)]
            line_states = [n for n in self.plain_needs(number) if n not in needs and self.states_all(line, [n]) and not (low and self.condition_lifted(number, n))]
            strong = [i for i in strong if self.states_all(i, line_states)]
            ties = [main if part == number else part for part, main in self.bound if number in (part, main)]
            linked = low and any(i in cart for other in ties for i in self.item_ids(other))
            if linked:
                strong = [i for i in strong if self.keeps_link(number, i, cart)]
            mine = self.price_of(line) if low else None
            cheap = [i for i in strong if mine is not None and self.price_of(i) is not None and self.price_of(i) <= mine + 1e-09]
            strong = self.exact_first(cheap or strong, number)
            loose = [n for n in needs if self.looser(line, number, n)]
            title = _roots(str((self.full.get(line) or self.rows.get(line) or {}).get('title') or ''))
            rows = [i for i in same if i not in self.full and (not linked or self.keeps_link(number, i, cart))]
            rows.sort(key=lambda i: (not any(_roots(p) & _roots(_dump(self.rows.get(i) or {})) for p in props), -len(title & _roots(str((self.rows.get(i) or {}).get('title') or ''))), priced(i)))
            block = _fact_block(self.full.get(line) or {}) or {}
            sizes = [head(n) for n in needs if self.measured(n) is not None and (n not in loose or not self.states_measure(block, n.partition(':')[0], self.measured(n)) or self.bare_misread(block, n))]
            others = [head(n) for n in loose if self.measured(n) is not None and head(n) not in sizes]
            words = [n.strip() for n in needs if self.measured(n) is None and n not in loose]
            said = []
            if sizes:
                said.append(f"{line} does not state {', '.join(sizes)} under a key named for it (a figure under a key for another measure, or in the title, or nothing at all, leaves the requirement unknown, and the order fails on it)")
            if others:
                said.append(f"{line} gives {', '.join(others)} only in another unit or under a key for a neighbouring measure, while a read listing of the same kind gives it in the requirement's unit under a key named for it")
                bare = [n.partition(':')[0].strip() for n in needs if self.measured(n) is not None and self.bare_misread(_fact_block(self.full.get(line) or {}) or {}, n)]
                if bare:
                    said.append(f"{line} gives {', '.join(bare)} only as a bare figure, and a bare figure is read in the requirement's own unit, which puts it far outside the requirement")
            if words:
                said.append(f"no attribute value and not the title of {line} holds the wanted value of {'; '.join(words)} (a related attribute holding another kind of value, such as a list of figures, or words only in its description leave it unknown unless the page states it in other words)")
            held = [n.strip() for n in loose if self.measured(n) is None]
            if held:
                said.append(f"{line} holds the wanted value of {'; '.join(held)} only in part, with other words inside it, or outside the key named for the property (in the title, an options string or a key for another property), while a read listing of the same kind states it whole under that key; the store grades the value under that key")
            text = '; '.join(said)
            if strong:
                strong.sort(key=priced)
                named = lambda i: f'{i} ({self.price_of(i):g})' if self.price_of(i) is not None else i
                text += '; read listings of the same kind that state it under its own key: ' + ', '.join(named(i) for i in strong[:3])
            elif rows and self.left() >= self.tail() + 4:
                text += '; open ' + ('these listings' if self.left() > self.tail() + 5 else 'this listing') + ' of the same kind first: ' + ', '.join(rows[:3 if self.left() > self.tail() + 5 else 1])
            else:
                continue
            parts.append(text)
        return (parts, weak)

    def bound_ok(self, number: int, ident: str) -> bool:
        try:
            index = self.fit_index()
            cat_key = self.category_key()
            if not cat_key:
                return False
            held: dict[int, list[str]] = {}
            for line in self.cart_ids():
                owner = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or ''))
                if owner:
                    held.setdefault(owner, []).append(line)
            checked = False
            for part, main in self.bound:
                if number == part and main in held:
                    if any((self.link_faults(part, main, device, [ident], index) for device in held[main])):
                        return False
                    checked = True
                elif number == main and part in held:
                    if self.link_faults(part, main, ident, held[part], index):
                        return False
                    checked = True
            return checked
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'bound_ok', 'error': f'{type(exc).__name__}: {exc}'[:200]})
            return False

    def fill_search(self, number: int) -> bool:
        plan = self.value_template()
        cat_key = self.category_key()
        if not plan or not cat_key or self.model_room() < 6 or self.left() < self.tail() + 6 or self.finished:
            return False
        tool, base, field = plan
        item = self.items[number - 1]
        plain = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
        plain = [w for w in plain if w and len(w.split()) <= 3 and (not re.search(OPEN_NOT, w, re.I))]
        noun = _search_noun(item.name)
        series = self.series_for(number)[:1] if any((number in pair for pair in self.bound)) else []
        faults: list[str] = []
        args = _shape({**base, field: ' '.join(series + plain[:1 if series else 2] + [noun])}, self.schemas.get(tool), 'args', faults)
        if faults:
            return False
        reply = self.act(tool, args)
        if reply is None:
            return False
        seen = reply.get('observation')
        self.observe(tool, seen)
        rows = [i for i, _ in self.records_in(seen) if i not in self.full and self.buyable(i) and self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) == number]
        rows.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
        read = self.fill_facts(rows[:3], self.tail() + 2) if rows and self.model_room() > 4 else []
        self.trace.append({'kind': 'fill_search', 'item': number, 'rows': len(rows), 'read': len(read)})
        return bool(read)

    def fill_short_cart(self) -> bool:
        cart = self.roles.get('cart') or ''
        bound = {n for pair in self.bound for n in pair}
        for number in self.missing_items():
            item = self.items[number - 1]
            stated = lambda: [i for i in self.item_ids(number) if i in self.full and i not in self.cart_lines and self.buyable(i) and self.price_of(i) is not None and self.states_needs(i, number) and (number not in bound or self.bound_ok(number, i))]
            fits = stated()
            if not fits and self.fill_search(number):
                fits = stated()
            own = self.each_cap(number)
            fits = self.exact_first([i for i in fits if own is None or (self.price_of(i) or 0.0) <= own + 1e-09], number)
            fits.sort(key=lambda i: self.price_of(i) or 0.0)
            pick = fits[0] if fits else None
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

    def proven_basket(self) -> bool:
        cart = self.roles.get('cart') or ''
        if not cart or not self.items:
            return False
        skip = self.pointed_items() | {n for pair in self.bound for n in pair}
        lines: dict[str, int] = {}
        total = 0.0
        for number, item in enumerate(self.items, 1):
            if number in skip:
                return False
            own = self.each_cap(number)
            fits = [i for i in self.item_ids(number) if i in self.full and self.buyable(i) and (not self.sold_out(i)) and self.price_of(i) is not None and self.proves(i, number) and (own is None or (self.price_of(i) or 0.0) <= own + 1e-09)]
            if not fits:
                return False
            pick = min(self.exact_first(fits, number), key=lambda i: self.price_of(i) or 0.0)
            lines[pick] = item.qty
            total += (self.price_of(pick) or 0.0) * (1 if self.brief.get('budget_scope') == 'each' else item.qty)
        if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and total > self.budget + 1e-09:
            return False
        calls = self.cart_calls(lines, [])
        if not calls or len(calls) + 1 > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults or self.act(cart, args) is None:
                return False
            self.note_cart(cart, args)
        self.trace.append({'kind': 'proven_basket', 'lines': lines})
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
        if not (ids and cat_key):
            return []
        label = {i: str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids}
        known = {n for n, item in enumerate(self.items, 1) if any((self.owns(item, str(r.get(cat_key) or '')) for r in self.rows.values()))}
        owner = {i: [n for n, item in enumerate(self.items, 1) if self.owns(item, label[i])] for i in ids}

        def lacking(n: int, item: Item) -> str:
            text = f'item {n} ({item.name}) has no line in the cart'
            home = self.label_text(n)
            taken = [i for i in ids if home and label[i] and _words(label[i]) != _words(home) and _roots(label[i]) & _roots(home)]
            if not taken:
                return text
            carried = ', '.join((f"{i} carries '{label[i]}'" + (f', the label of item {owner[i][0]}' if len(owner[i]) == 1 else '') for i in taken))
            return text + f" (its listings carry the store label '{home}'; " + carried + (', so it does not' if len(taken) == 1 else ', so they do not') + f" count for item {n} whatever the title says: list '{home}' and take item {n}'s line from there)"
        def line_notes(n: int, item: Item, i: str) -> list[str]:
            notes = []
            have = self.held_units(i)
            if owner[i] == [n] and have != item.qty:
                notes.append(f'{i} is held at {have} unit(s); item {n} ({item.name}) wants {item.qty}')
            fuller = self.fuller_label(n, label[i]) or self.named_label(n, label[i])
            if fuller:
                notes.append(f'{i} is from {label[i]}, but the store has the label {fuller}, which names item {n} ({item.name}) in full: take the line from there')
            return notes
        faults: list[str] = []
        for n, item in enumerate(self.items, 1):
            if n in known:
                lines = [i for i in ids if n in owner[i]]
                if not lines:
                    faults.append(lacking(n, item))
                elif len([i for i in lines if owner[i] == [n]]) > 1:
                    faults.append(f"item {n} ({item.name}) has {len(lines)} lines ({', '.join(lines)}); keep one")
                for i in lines:
                    faults.extend(line_notes(n, item, i))
        if len(known) == len(self.items):
            faults += [f"{i} ({label[i] or 'unknown kind'}) is not a kind the shopper asked for: take it out" for i in ids if not owner[i]]
        faults += [f'{i} is sold out' for i in ids if self.sold_out(i)]
        prices = {i: self.price_of(i) for i in ids}

        def budget_notes() -> list[str]:
            budget = self.budget
            if not isinstance(budget, (int, float)) or not all((p is not None for p in prices.values())):
                return []
            if self.brief.get('budget_scope') == 'each':
                return [f'{i} costs {prices[i]:g}, over the {budget:g} limit for each item' for i in ids if budget < prices[i] <= 10 * budget]
            total = sum((prices[i] * self.held_units(i) for i in ids))
            return [f'the total is {total:g}, over the budget of {budget:g}'] if budget + 1e-09 < total <= 10 * budget else []

        def cap_note(i: str) -> str | None:
            caps = [self.scoped_cap(n) for n in owner.get(i) or [] if self.scoped_cap(n) is not None]
            low = min(caps) if caps else None
            price = prices.get(i)
            if low is None or price is None or not low + 1e-09 < price <= 10 * low:
                return None
            return f'{i} costs {price:g}, over the {low:g} the request allows for one {self.items[owner[i][0] - 1].name}: take a listing priced at {low:g} or less'
        faults += budget_notes()
        faults += [note for note in map(cap_note, ids) if note is not None]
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
        typed = lambda v, kind: isinstance(v, dict) and kind in _kinds(v)
        texts = [k for k, v in props.items() if typed(v, 'string') and 'enum' not in v]
        target = next((k for t, k in self.id_args if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, v in props.items() if typed(v, 'integer')), None)
        mode = next((k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2), None)
        if not (name and target and count):
            return []
        calls: list[dict[str, Any]] = []
        for ident, have, want in wrong:
            if self.cart_sets(name):
                calls.append({target: ident, count: want})
                continue
            if not mode:
                return []
            options = [str(o) for o in props[mode]['enum']]
            off = next((o for o in options if re.search('remov|delet|drop|clear|take', o, re.I)), options[1])
            on = next((o for o in options if o != off), options[0])
            calls.extend(({target: ident, mode: off, count: have}, {target: ident, mode: on, count: want}))
        if self.left() < len(calls) + 3:
            return []
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, schema, 'args', faults)
            reply = self.act(name, args) if not faults else None
            if reply is None or self.finished:
                break
            self.note_cart(name, args)
            seen = reply.get('observation')
            self.cart_said = _dump(seen)
            self.observe(name, reply.get('observation'))
            done.append('%s -> %s' % (_dump(args), self.show(reply.get('observation'))[:300]))
        self.trace.append({'kind': 'count_fix', 'calls': done})
        return done

    def check_key(self, ids: list[str]) -> str:
        return '|'.join(sorted(ids)) + f'#{self.version}'


    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT) -> str:
        self.refile_needs()
        lead = ids is not None
        if not lead:
            ids = self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not self.judges(limit) or (not ids):
            return ''
        self.checked.add(key)
        sections = {'REQUEST': self.request, 'REQUIREMENTS IN FORCE': self.ledger()}
        if lead:
            quantity = '; '.join((f'item {n}: quantity {it.qty}' for n, it in enumerate(self.items, 1)))
            sections['CART (planned, judge these listings as if they were carted at the requested quantities: ' + quantity + ')'] = ', '.join(ids)
        else:
            sections['CART'] = self.cart_text()
        gone_note = 'SOLD OUT (the store says it can no longer be bought). '
        sections["RECORDS OF THE CART'S LISTINGS"] = '\n'.join((f'{i}: ' + (gone_note if self.sold_out(i) else '') + self.record_of(i) for i in ids))
        parts = [CHECK] + [f'\n\n{head}:\n{body}' for head, body in sections.items()]
        weak = self.weak_lines() if not lead else []
        if weak:
            parts += ["\n\nNOT STATED BY THESE RECORDS (a measured limit counts only under a key sharing the property's name; a wanted word only in an attribute value or the title, not from a related attribute with another kind of value nor from the description), so each counts as not met unless its record states it in other words:\n", '\n'.join((f"{line}: {'; '.join(needs)}" for line, _, needs in weak))]
        linked = self.code_fits(ids)
        if linked:
            parts += ["\n\nFITS SHOWN BY CODES (the store decides whether a listing fits another listing or a named device by these codes, and each of these holds; a description naming another use, size or seat count does not undo it):\n", '\n'.join(linked)]
        ranked = self.brief.get('pick') in ('cheapest', 'most', 'least')
        if ranked:
            parts += ['\n\nOTHER LISTINGS SEEN (newest first):\n', self.others(ids, 15)]
        prompt = ''.join(parts)
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and not lead and not self.audited and not ranked and (not weak):
            got = self.ask_json(prompt, [LIGHT], 3000)
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and not self.no_credit:
            got = self.ask_json(prompt, judges, 3000) or got
        self.trace.append(dict(kind='check', cart=ids, got=got))
        rejected = bool(got) and got.get('ok') is False
        self.verdicts[key] = bool(got) and not rejected
        if not rejected:
            return ''
        self.leads = [i for i in self.leads if i not in ids]
        problems = [str(p) for p in _items(got.get('problems'))][:5]
        better = [b for b in dict.fromkeys((self.link_id(str(b).strip()) for b in _items(got.get('better')))) if b in self.rows and (not self.sold_out(b))][:4]
        if not lead:
            if better and self.brief.get('pick') == 'cheapest' and self.cheaper_unproven(ids, better):
                self.verdicts[key] = True
                return ''
            self.check_better[key] = better
        notes = ['A careful review says this cart is not right yet: ' + '; '.join(problems or ['see the requirements'])]
        if better:
            notes.append('Listings that look better: ' + ', '.join(better))
            read = [self.page_text(b, self.full[b]) for b in better if b in self.full][:2]
            if read:
                notes.append('Cairn has read them already (no step needed): ' + ' || '.join(read))
        notes.append('Fix the cart (or show the review is wrong by re-reading the records), then check out.')
        return '. '.join(notes)

    def firmer_needs(self, line: str, other: str) -> list[str]:
        cat_key = self.category_key()
        if not cat_key or not (_fact_block(self.full.get(other) or {}) or {}):
            return []
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) or (1 if len(self.items) == 1 else 0)
        number = owner(other)
        if not number or number != owner(line):
            return []
        pointed = {need for _, need in self.refs}
        out = []
        for at, need in self.needs_now():
            if at != number or need in pointed or ':' not in need or self.measured(need) is not None:
                continue
            said = _words(need.partition(':')[2]).split()
            if said[:1] == ['not'] and len(said) > 1:
                prop = need.partition(':')[0]
                held = lambda values: bool(values) and (not any((set(said[1:]) & set(_words(v).split()) for v in values)))
                if held(self.prop_values(line, prop)) and (not held(self.prop_values(other, prop))):
                    out.append(need)
                continue
            probe = self.wanted_part(need) or ('' if re.search(OPEN_NOT, _words(need.partition(':')[2])) else need)
            if probe and self.states_word(line, probe, True) and (not self.states_word(other, probe)):
                out.append(probe)
        return out

    def cheaper_unproven(self, ids: list[str], better: list[str]) -> bool:
        lines = [i for i in ids if (self.held_units(i) or 0) > 0]
        if not lines or self.weak_lines() or self.line_faults():
            return False
        total = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 1) for i in lines))
        if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and total > self.budget:
            return False
        firm = {b: sorted({n for line in lines for n in self.firmer_needs(line, b)}) for b in better}
        if not all(firm.values()):
            return False
        self.trace.append({'kind': 'check_cheaper_unproven', 'cart': lines, 'better': firm})
        return True


    def code_fits(self, ids: list[str]) -> list[str]:
        index = self.fit_index()
        marks = index['marks']
        out: list[str] = []
        for part, main in self.bound:
            devices = [i for i in ids if i in self.item_ids(main)]
            if len(devices) != 1:
                continue
            device = devices[0]
            system = self.link_system(part, main, index)
            codes = set(marks.get(device, {}).get('codes') or [])
            lines = [i for i in ids if i in self.item_ids(part)]
            if not system:

                def code_line(line: str) -> str | None:
                    bars = set(marks.get(line, {}).get('bars') or [])
                    hit = sorted((c for c in codes if any((_code_hit(p, c) for p in self.fit_set(line, index))) and (not any((_code_hit(b, c) for b in bars)))))
                    return f"{line} ({self.items[part - 1].name}) names the model code of {device} ({self.items[main - 1].name}): {', '.join(hit).upper()}" if hit else None
                out.extend((text for text in map(code_line, lines) if text is not None))
                continue
            for line in lines:
                carried, namer = (line, device) if system[0] == part else (device, line)
                if self.link_holds(carried, namer, system[2], index) is not True:
                    continue
                shared = sorted(set(marks[carried].get('fam') or []) & set(marks[namer].get('named') or []) & system[2])
                out.append(f"{line} ({self.items[part - 1].name}) and {device} ({self.items[main - 1].name}): {carried} carries series {', '.join(shared)}, which {namer} names")
        def clause_line(ident: str, owners: list[int], owner: int, need: str) -> str | None:
            said = _codes(need.partition(':')[2]) if owners == [owner] else []
            mark = marks.get(ident) or {}
            works = list(mark.get('works') or []) + list(mark.get('codes') or [])
            if said and all((any((_code_hit(w, c) for w in works)) and (not any((_code_hit(b, c) for b in mark.get('bars') or []))) for c in said)):
                return f"{ident} meets '{need}': its fit clause names {', '.join(said).upper()}"
            return None
        for ident in ids:
            label = str((self.rows.get(ident) or {}).get(self.category_key() or '') or '')
            owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, label)]
            out += [line for line in (clause_line(ident, owners, owner, need) for owner, need in self.needs_now()) if line is not None]
        return out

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
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, EARLY_TRAILS
        try:
            text, _ = self.trail(HUNT_BY)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
        self.trace.append({'kind': 'early_trail', 'left': self.left(), 'values': list(self.ref_values.values())[:3]})
        return text

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def chain_read(self, ident: str) -> bool:
        tool = self.roles.get('offer') or self.roles.get('open')
        return self.page_read(ident) and (not tool or not self.single_target(tool) or tool in self.views.get(ident, ()))

    def _b_trail_records(self) -> list[str]:
        order = list(reversed(self.seen_order))
        records: list[str] = []
        for ident in order:
            record = (self.full.get(ident) or self.rows.get(ident)) if self.page_read(ident) else None
            if record and len(records) < 45:
                records.append('OPENED %s' % _dump(_clip(record, 300))[:1400])
        for ident in order:
            if len(records) >= 60:
                break
            if self.page_read(ident) and (self.full.get(ident) or self.rows.get(ident)):
                continue
            if ident in self.full:
                records.append('ROW %s' % _dump(_clip(self.full[ident], 120))[:700])
            else:
                records.append('ROW %s' % _dump(_clip(self.rows.get(ident), 80))[:300])
        return records

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        before = lambda ids, at: _dump(self.full.get(ids[at - 1]) or self.rows.get(ids[at - 1]) or {})

        def going() -> bool:
            if not pending:
                return False
            limit = self.trail_room or (6 if self.left() > 15 else 4)
            return self.trails < limit and self.cost < SPEND_HARD and (stop is None or self.clock() <= stop)

        def follow(chain: Any) -> bool:
            if not isinstance(chain, dict):
                return False
            need = self.chain_need(str(chain.get('need') or '').strip(), pending)
            if not need:
                return False
            again = False
            links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
            ids = [self.link_id(str(l.get('id') or '').strip()) for l in links]
            for link, ident in zip(links, ids):
                if ident:
                    continue
                find = _text_words(str(link.get('find') or ''))
                if find and find not in self.trail_finds:
                    self.trail_finds.append(find)
            for place, (link, ident) in enumerate(zip(links, ids)):
                said = before(ids, place) if place and ids[place - 1] else ('' if place else need)
                if ident and (self.page_read(ident) or ident in self.full) and said:
                    missing = self.lacks_values(ident, str(link.get('values') or link.get('find') or ''), said)
                else:
                    missing = []
                if missing and not self.page_read(ident) and not set(missing) & self.key_words():
                    missing = []
                own = re.findall('[a-z0-9]+', need.split(':')[0].lower())
                missing = [t for t in missing if t not in own]
                gap = self.lacks_shop(ident, _dump(link), said, ids[place - 1] if place else '') if ident and said else ''
                if gap:
                    missing = [gap, *missing]
                note = '%s is not the listing described as "%s": its attributes and title lack %s' % (ident, str(link.get('about') or '')[:150], ', '.join(missing[:3]))
                if not missing or note in self.trail_notes:
                    continue
                self.trail_notes.append(note)
                self.trace.append({'kind': 'link_unlike', 'id': ident, 'lacks': missing[:3]})
                about = (need + ' ' + str(link.get('about') or '')).lower()
                shop = gap or next((n for n in self.shop_names(ident) if re.search('(?<![a-z0-9])%s(?![a-z0-9])' % re.escape(n.lower()), about)), '')
                words = str(link.get('find') or '').strip() or ('%s %s' % (shop, link.get('values') or '')).strip()
                links = links[:place] + [dict(link, id='', find=words)]
                ids = ids[:place] + ['']
                again = True
                break
            value = str(chain.get('value') or '').strip()
            if chain.get('done') is True and links and all((self.chain_read(i) for i in ids)) and value:
                note = f'{ids[-1]} names the property of "{need[:80]}" in its own words without the value {str(chain["value"]).strip()[:40]}: it defers that property to a different listing, so the chain goes on from what its words name'
                onward = self.sends_on(ids[-1], need, str(chain['value'])) and note not in self.trail_notes
                if onward:
                    self.trail_notes.append(note)
                    self.trace.append({'kind': 'trail_onward', 'id': ids[-1], 'value': str(chain['value'])[:40]})
                    return onward
                self.ref_values[need] = str(chain['value']).strip()
            elif links and all((self.chain_read(i) for i in ids)) and not str(links[-1].get('find') or '').strip():
                self.ref_values[need] = value or 'as stated on %s' % ids[-1]
            else:
                closed = [i for i in ids if i in self.rows and not self.chain_read(i)]
                if closed:
                    reach.extend([i for i in closed if i not in reach])
                    return again
                at = next((n for n, i in enumerate(ids) if i not in self.rows), len(links))
                gap = links[at] if at < len(links) else {}
                about = str(gap.get('about') or '') or 'the listing it refers to'
                words = str(gap.get('find') or '').strip()
                hint = f' (search: {words})' if words else ''
                lost.append(f'{need} -> find {about}{hint}')
                said = before(ids, at) if at and at <= len(ids) and ids[at - 1] else ('' if at else need)
                gaps.append((about, words, str(gap.get('values') or ''), said))
                return again
            self.ref_end[need] = ids[-1] if ids else ''
            self.note_relation(need, chain)
            self.version += 1
            return again
        while going():
            self.trails = self.trails + 1
            records = self._b_trail_records()
            pieces = [TRAIL, '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n', '\n'.join(pending),
                      "\n\nTHE SHOPPER'S REQUEST (each requirement above is a short reading of it; where the request's own words say how the wanted value relates to the value along the chain, those words decide the value, not the requirement's wording):\n", self.request[:TEXT_CHARS]]
            if self.trail_notes:
                pieces += ['\n\nCHECKED BY CAIRN ON THE RECORDS:\n', '\n'.join(self.trail_notes[-6:])]
            pieces += ['\n\nRECORDS (newest first):\n', '\n'.join(records)]
            models = [LIGHT, HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else [LIGHT]
            got = self.ask_json(''.join(pieces), models, 4500) or {}
            self.trace.append({'kind': 'trail', 'pending': pending, 'got': _clip(got, 150)})
            reach, lost, gaps = ([], [], [])
            again = False
            for chain in _items(got.get('chains')):
                again = follow(chain) or again
            pending = [p for p in pending if p not in self.ref_values]
            owner: dict[str, int] = {}
            if not reach and gaps and tool and target and self.left() > 12:
                settled = set()
                for place, gap in enumerate(gaps[:2]):
                    if self.link_searches >= max([CHAIN_SEARCHES, *self.link_hops.values()]) + 3:
                        break
                    marks = len(self.trace)
                    for ident in self.find_link(*gap):
                        if ident not in reach:
                            reach.append(ident)
                            owner[ident] = place
                    known = next((t['id'] for t in self.trace[marks:] if t.get('kind') == 'link_known'), None)
                    if known:
                        seen.append('%s: an opened page of the shop this chain names whose attributes hold every value its description gives; read the value from its page' % known)
                        settled.add(place)
                lost = [l for place, l in enumerate(lost) if place not in settled]
            if not (reach and tool and target) or self.finished:
                if again and pending and tool and target and not self.finished:
                    continue
                break
            if self.trail_room:
                room = min(3, EARLY_OPENS - len(seen), self.left() - (3 * len(self.items) + self.tail() + 1))
            else:
                room = min(3, 6 - len(seen)) if self.left() - len(reach) >= 4 else 0
            if room <= 0:
                break
            shut: set[int] = set()
            opened_now = 0
            for ident in reach:
                if opened_now >= room:
                    break
                if owner.get(ident, -1) in shut:
                    continue
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                reply = None if faults or self.rushed() else self.act(tool, args)
                if reply is None or self.finished:
                    break
                opened_now += 1
                self.observe(tool, reply.get('observation'))
                seen.append('%s: %s' % (ident, self.show(reply.get('observation'))[:1500]))
                place = owner.get(ident)
                if place is not None:
                    about, words, values, said = gaps[place]
                    page = _dump(reply.get('observation')).lower()
                    names = {w for n in self.shop_names(ident) for w in re.findall('[a-z0-9]+', n.lower())}
                    tokens = [t for t in dict.fromkeys((t.strip('.') for t in re.findall('[a-z0-9][a-z0-9.]*', (values or words).lower()))) if t and (len(t) >= 3 or t[0].isdigit()) and t not in names]
                    if tokens and self.names_shop(ident, about) and all((re.search('(?<![a-z0-9])' + re.escape(t) + '(?![a-z0-9])', page) for t in tokens)):
                        shut.add(place)
                        self.trace.append({'kind': 'link_settled', 'id': ident, 'skipped': len([i for i in reach if owner.get(i) == place and i != ident])})
        parts = []
        if seen:
            parts.append("[Cairn opened these pages while following the listings requirements point at; a page is such a listing only when it shows every value the listing's description gives]\n%s\n" % '\n'.join(seen))
        if self.ref_values:
            parts.append('[values read from the pages requirements point at] %s\n' % '; '.join(('%s -> %s%s' % (k, v, ' (wanted: any value except this one)' if k in self.ref_other else '') for k, v in self.ref_values.items())))
        hold = bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and self.left() > 5
        if hold:
            self.trail_blocks += 1
            parts.append('The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: %s. Search for it by its shop\'s name together with the values its description gives (the shop\'s other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out.' % ' | '.join(lost[:3]))
        return (''.join(parts), hold)

    def note_relation(self, need: str, chain: dict[str, Any]) -> None:
        links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
        key = (str(links[-1].get('id') or '') if links else '', str(chain.get('value') or '').strip())
        if self.ref_locks.get(need) == key and need not in self.ref_other:
            return
        self.ref_locks[need] = key
        if str(chain.get('relation') or '').strip().lower() == 'other' and (not self.relation_spent(need, chain)):
            self.ref_other.add(need)
        else:
            self.ref_other.discard(need)

    @_soft(False)
    def relation_spent(self, need: str, chain: dict[str, Any]) -> bool:
        links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
        ident = self.link_id(str(links[-1].get('id') or '').strip()) if links else ''
        tokens = _value_tokens(str(chain.get('value') or ''))
        block = (_fact_block(self.full.get(ident) or {}) or {}) if ident else {}
        prop = _spelled(need.partition(':')[0]) if ':' in need else frozenset()
        named = [_dump(v) for k, v in block.items() if _names(prop, _spelled(k))]
        if not tokens or not named:
            return False
        spent = not any((set(tokens) <= _text_words(v) for v in named))
        if spent:
            self.trace.append({'kind': 'relation_spent', 'need': need[:80], 'id': ident})
        return spent

    def excluded_lines(self) -> list[tuple[str, str, str]]:
        if not self.ref_other:
            return []
        cat_key = self.category_key()
        live = {need for _, need in self.needs_now()}
        title_key = self.title_key() or 'title'
        out: list[tuple[str, str, str]] = []
        taken = lambda line: any((line == x for x, _, _ in out))
        for number, need in self.refs:
            value = self.ref_values.get(need) or ''
            if need not in self.ref_other or need not in live or ':' not in need:
                continue
            if not value or value.startswith('as stated on ') or not (tokens := _value_tokens(value)):
                continue
            has = lambda text: all((re.search('(?<![a-z0-9])%s(?![a-z0-9])' % re.escape(t), text) for t in tokens))
            prop = _spelled(need.partition(':')[0])
            item = self.items[min(max(1, number), len(self.items)) - 1]
            for line in self.cart_ids():
                if not (self.held_units(line) or 0) > 0 or taken(line):
                    continue
                if cat_key and len(self.items) > 1 and not self.owns(item, str((self.rows.get(line) or {}).get(cat_key) or '')):
                    continue
                block = _fact_block(self.full.get(line) or {}) or {}
                named = [_glued(_dump(v)) for k, v in block.items() if _names(prop, _spelled(k))]
                if not named:
                    page = self.full.get(line) or self.rows.get(line) or {}
                    if block or not has(_glued(str(page.get(title_key) or ''))):
                        continue
                elif not any(map(has, named)):
                    continue
                out.append((line, need, value))
        return out

    def excluded_text(self, rows: list[tuple[str, str, str]]) -> str:
        parts = []
        for line, need, value in rows[:2]:
            prop = need.partition(':')[0].strip()
            how = f'states {value} as its {prop}' if _fact_block(self.full.get(line) or {}) else f'names {value} in its title (its attributes are not read)'
            parts.append(f'{line} {how}, the value the requirement "{need[:120]}" rules out: it wants any {prop} except the one the page it points at gives ({value})')
        return '; '.join(parts) + '. Swap such a line for a fitting listing with another value (respecting the pick rule), then check out.'

    def chain_need(self, given: str, pending: list[str]) -> str | None:
        if given in pending:
            return given
        if len(pending) == 1:
            return pending[0]
        words = set(re.findall('[a-z0-9]+', given.lower()))
        scored = sorted(((len(words & w) / max(1, len(words | w)), p) for p in pending for w in [set(re.findall('[a-z0-9]+', p.lower()))]), key=lambda x: -x[0])
        return scored[0][1] if words and len(scored) > 1 and scored[0][0] >= 0.6 and scored[0][0] > scored[1][0] + 0.15 else None

    def link_id(self, given: str) -> str:
        if not given or given in self.rows:
            return given
        inside = [i for i in self.rows if len(i) >= 6 and i in given]
        if len(inside) == 1:
            return inside[0]
        if not 3 <= len(given) <= 40 or not re.search('\\d', given):
            return given
        pattern = '(?<![a-z0-9])' + re.escape(given.lower()) + '(?![a-z0-9])'
        title = self.title_key()
        for whole in (False, True):
            if not whole and not title:
                continue
            hits = [i for i in self.seen_order if re.search(pattern, (_dump(self.full.get(i) or self.rows.get(i) or {}) if whole else str((self.rows.get(i) or {}).get(title) or '')).lower())]
            if len(hits) == 1:
                self.trace.append({'kind': 'link_id', 'sent': given, 'id': hits[0]})
                return hits[0]
            if hits:
                break
        return given

    def shop_names(self, ident: str) -> list[str]:
        not_names = self.not_maker_keys()
        row = self.rows.get(ident) or {}
        return [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]

    def names_shop(self, ident: str, text: str) -> bool:
        low = text.lower()
        return any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in self.shop_names(ident)))

    def chain_texts(self) -> tuple[str, str]:
        live = {need for _, need in self.needs_now()}
        needs = ' | '.join((need for _, need in self.refs if need in live and need not in self.ref_values))
        if not needs:
            return ('', '')
        title = self.title_key()
        pages: list[str] = []
        used: set[str] = set()
        for _ in range(5):
            known = needs + ' ' + ' '.join(pages)
            new = [i for i in self.seen_order if i not in used and self.page_read(i) and self.names_shop(i, known)]
            if not new:
                break
            for ident in new:
                used.add(ident)
                pages += [str(v) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v) > 40 and k != title]
        return (needs, ' '.join(pages))

    def page_first(self, name: str, args: dict[str, Any]) -> tuple[str, dict[str, Any], str]:
        opener, page = self.roles.get('open'), self.roles.get('offer')
        if name != opener or not page or page == opener or page not in self.schemas:
            return (name, args, '')
        target, view = self.single_target(name), self.single_target(page)
        ident = str(args.get(target) or '').strip() if target else ''
        if not view or ident not in self.rows or self.page_read(ident) or ident in self.gone:
            return (name, args, '')
        label = str((self.rows.get(ident) or {}).get(self.category_key() or '') or '')
        if not label or self.owner_of(label):
            return (name, args, '')
        needs, pages = self.chain_texts()
        if not needs or not self.names_shop(ident, needs + ' ' + pages):
            return (name, args, '')
        faults: list[str] = []
        moved = _shape({view: ident}, self.schemas.get(page), 'args', faults)
        if faults:
            return (name, args, '')
        self.trace.append({'kind': 'page_first', 'id': ident})
        return (page, moved, f"\n[Cairn] Showed {ident}'s page ({page}) instead of its attributes: a requirement still takes its value from a listing of this shop, and only the page says where it points or what its value goes with (the order counts only with that page opened). Call {opener} on it again if you still need its attributes.")

    def not_maker_keys(self) -> tuple[Any, ...]:
        return (self.id_key, self.category_key(), self.title_key())

    def read_misses(self, ident: str, values: set[str]) -> bool:
        if not values or ident not in self.full:
            return False
        stack, leaves = ([_fact_block(self.full.get(ident) or {}) or {}], [])
        while stack:
            node = stack.pop()
            if isinstance(node, (dict, list)):
                stack += list(node.values()) if isinstance(node, dict) else node
            else:
                leaves.append(str(node))
        text = ' '.join(leaves).lower()
        return bool(leaves) and not all((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values))

    def shop_rows(self, about: str, ids: list[str], values: set[str] | None=None) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in ids:
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]
            if ident not in self.opened and not (values and self.read_misses(ident, values)) and any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def opened_shop(self, about: str) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in self.opened:
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]
            if any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out


    def find_link(self, about: str, words: str, values_said: str='', said: str='') -> list[str]:
        not_names = self.not_maker_keys()
        known: list[str] = []
        stop = {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for'}
        sources = self.shop_rows(about, list(self.rows)) + self.opened_shop(about)
        named: set[str] = set()
        for record in (self.rows.get(ident) or {} for ident in sources):
            named.update((w for k, v in record.items() if isinstance(v, str) and len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME for w in re.findall('[a-z0-9]{3,}', v.lower())))
        values = {w for w in re.findall('[a-z0-9]+', (words or about).lower()) if len(w) >= 3 or w.isdigit()} - named - stop

        def leaves_of(ident: str) -> list[str]:
            stack, leaves = ([_fact_block(self.full.get(ident) or {}) or {}], [])
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack.extend(node.values() if isinstance(node, dict) else node)
                else:
                    leaves.append(str(node))
            return leaves

        def holds(value: str, text: str) -> Any:
            if value.isdigit():
                return re.search('(?<![0-9.])' + re.escape(value) + '(?![0-9]|\\.[0-9])', text)
            return re.search('(?<![a-z0-9])' + re.escape(value) + '(?![a-z0-9])', text)
        for ident in self.opened_shop(about):
            leaves = leaves_of(ident)
            text = ' '.join(leaves).lower()
            if values and leaves and all((holds(v, text) for v in values)):
                self.trace.append(dict(kind='link_known', id=ident))
                return []
        plan = self.value_template()
        props = self.key_words()
        parts = [w for n, w in enumerate(re.sub('[,;]+', ' ', words).split()) if not n or w.lower() not in props]
        votes: dict[str, list[int]] = {}
        whole = False
        shop_key = re.sub('[^a-z0-9]', '', re.sub("'s$", '', parts[0].lower())) if parts else ''

        def flat(value: Any) -> str:
            return re.sub('[^a-z0-9]', '', str(value).lower())

        def refusal() -> str | None:
            if not shop_key:
                return None
            if said and shop_key not in re.sub('[^a-z0-9]', '', f'{said} {self.request}'.lower()):
                return 'link_unsaid'
            if any((flat(p) == shop_key for r in list(self.full.values()) for v in (_fact_block(r) or {}).values() for p in _whole_values(v))) and (not any((flat(v) == shop_key for r in list(self.rows.values()) for v in r.values() if isinstance(v, str)))):
                return 'link_value_word'
            return None
        why = refusal()
        if why:
            self.trace.append(dict(kind=why, words=words[:80]))
            return []
        if shop_key and shop_key not in self.link_hops:
            self.link_hops[shop_key] = self.link_searches + 3

        def open_rows(ids: list[str]) -> list[str]:
            return self.shop_rows(about, ids, values)
        if plan and parts:
            tool, base, field = plan
            shop, tail = (parts[0], parts[1:])
            usable = [w for w in tail if len(w) >= 3 or re.search('[0-9]', w)]
            singles = [f'{shop} {w}' for w in usable] if len(parts) >= 3 else []
            phrases = [re.findall('[a-z0-9]+', p.lower()) for p in re.split('[,;]', values_said) if p.strip()]
            spans = [{''.join(p[n:n + k]) for n in range(len(p)) for k in (1, 2, 3)} for p in phrases]
            groups = [g for g in dict.fromkeys((' '.join((w for w in usable if re.sub('[^a-z0-9]', '', w.lower()) in span)) for span in spans)) if g and g != ' '.join(tail)]
            if singles and len(phrases) >= 2 and groups:
                singles = [f'{shop} {g}' for g in groups]
            joined = ' '.join(parts)
            for query in dict.fromkeys([joined] + singles + [shop]):
                if query == shop and votes:
                    break
                found = self.link_query(tool, base, field, query, about, open_rows)
                if found is None:
                    break
                fresh = open_rows(found)
                while not fresh and found and self.link_more.get(query.lower()) and all((self.names_shop(i, about) for i in found)):
                    more = self.link_query(tool, base, field, query, about, open_rows)
                    if not more or len(more) == len(found):
                        break
                    found, fresh = (more, open_rows(more))
                for ident in fresh:
                    votes.setdefault(ident, []).append(len(found))
                whole = whole or bool(fresh and query == joined and len(parts) > 1)
                if fresh and query not in singles:
                    break
            known = list(votes)
        terms = set(re.findall('[a-z0-9]{3,}', f'{about} {words}'.lower())) - named - stop

        def ranked(ids: list[str], every: bool=False) -> list[str]:
            scored = [(-len(terms & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(ident) or {}).lower()))), place, ident) for place, ident in enumerate(ids)]
            return [ident for hit, _, ident in sorted(scored) if hit or every or not terms]
        rest = ranked(self.shop_rows(about, list(reversed(self.seen_order))))
        clear = [i for i in rest if not self.read_misses(i, values)]
        if not whole:
            known = ranked(known, True)
        best = sorted(known, key=lambda i: (-len(votes[i]), min(votes[i])))
        return (best or clear + [i for i in rest if i not in clear])[:4]

    def key_words(self) -> set[str]:
        return {w for record in self.full.values() for k in (_fact_block(record) or {}) for w in re.findall('[a-z]{3,}', _words(str(k)))}

    def link_query(self, tool: str, base: dict[str, Any], field: str, query: str, about: str, open_rows: Any=None) -> list[str] | None:
        memo = query.lower()
        found = self.link_seen.get(memo)
        more = self.link_more.get(memo) if found is not None else None
        if found is not None and ((open_rows or (lambda ids: self.shop_rows(about, ids)))(found) or not more or not any((self.names_shop(i, about) for i in found))):
            return found
        if self.link_searches >= max([CHAIN_SEARCHES] + list(self.link_hops.values())) or self.left() <= 12:
            return found
        faults: list[str] = []
        args = _shape({**base, field: query, **({more[0]: more[1]} if more else {})}, self.schemas.get(tool), 'args', faults)
        if faults:
            return found
        observation = self.read_calls.get(self.call_mark(tool, args))
        if observation is None:
            self.link_searches += 1
            reply = self.act(tool, args)
            if reply is None:
                return found
            observation = reply.get('observation')
            self.observe(tool, observation)
        rows = [i for i, _ in self.records_in(observation)]
        page = self.paging(tool, observation)
        self.link_more[memo] = (page[2], page[3]) if page and page[3] is not None else None
        found = self.link_seen[memo] = list(dict.fromkeys((found or []) + rows))
        self.trace.append({'kind': 'link_search', 'words': query[:80], 'paged': bool(more), 'rows': self.shop_rows(about, rows)[:4]})
        return found

    def lacks_values(self, ident: str, words: str, said: str='') -> list[str]:
        title = self.title_key()
        blocks = [_fact_block(rec) for rec in (self.full.get(ident), self.rows.get(ident)) if isinstance(rec, dict)]
        blocks = [b for b in blocks if b]
        if not blocks or not words.strip():
            return []
        names = {w for n in self.shop_names(ident) for w in re.findall('[a-z0-9]+', n.lower())}
        held = re.sub('[^a-z0-9.]+', '', (' '.join((_dump(b) for b in blocks)) + ' ' + str((self.rows.get(ident) or {}).get(title) or '' if title else '')).lower())
        tokens = [t.strip('.') for t in re.findall('[a-z0-9][a-z0-9.]*', words.lower())]
        wanted = [t for n, t in enumerate(tokens) if t and (len(t) >= 3 or t[0].isdigit()) and t not in names and not (n and tokens[n - 1][:1].isdigit() and t.isalpha())]
        if said:
            low = said.lower()
            wanted = [t for t in wanted if (t[0].isdigit() or _roots(t)) and re.search('(?<![a-z0-9])' + re.escape(t) + '(?![a-z0-9])', low)]
        spaced = (' '.join((_dump(b) for b in blocks)) + ' ' + str((self.rows.get(ident) or {}).get(title) or '' if title else '')).lower()
        return [t for t in dict.fromkeys(wanted) if (not re.search('(?<![0-9.])' + re.escape(t) + '(?![0-9]|\\.[0-9])', spaced) if re.fullmatch('[\\d.]+', t) else t not in held)]

    def lacks_shop(self, ident: str, remark: str, said: str, prev: str) -> str:
        if ident not in self.rows:
            return ''
        before = self.shop_names(prev) if prev else [n for other in self.seen_order if other != ident and self.page_read(other) for n in self.shop_names(other)]
        own = ' '.join(self.shop_names(ident) + before).lower()
        hit = lambda name, text: re.search('(?<![A-Za-z0-9])' + re.escape(name) + '(?![A-Za-z0-9])', text)
        for name in dict.fromkeys((n for other in self.seen_order for n in self.shop_names(other) if n[:1].isupper())):
            if not hit(name.lower(), own) and hit(name, said) and hit(name, remark):
                return name
        return ''

    def sends_on(self, ident: str, need: str, value: str) -> bool:
        prop = ' '.join(re.findall('[a-z0-9]+', need.split(':')[0].lower()))
        want = re.sub('[^a-z0-9]+', '', value.lower())
        if len(prop) < 3 or not want:
            return False
        title = self.title_key()
        for record in (self.rows.get(ident) or {}, self.full.get(ident) or {}):
            for key, text in record.items():
                if isinstance(text, str) and len(text) > 40 and key != title and re.search('(?<![a-z0-9])' + re.escape(prop) + '(?![a-z0-9])', ' '.join(re.findall('[a-z0-9]+', text.lower()))) and want not in re.sub('[^a-z0-9]+', '', text.lower()):
                    return True
        return False

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')


    def reread_offers(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ''

        def affordable(stale: list[str], unseen: list[str]) -> list[str]:
            if not stale or self.left() >= len(stale) + 5:
                return stale
            return unseen if self.left() >= len(unseen) + self.tail() else []

        def changed(ident: str, observation: Any, before: dict[str, Any]) -> str:
            after = self.rows.get(ident) or {}
            moved = [k for k, v in after.items() if k in before and before[k] != v and (not isinstance(v, (dict, list)))]
            if not moved:
                return ''
            body = _dump(_clip(observation, 300))
            return f'{ident} changed (' + ', '.join(moved[:4]) + '): ' + body[:900]
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        stale = affordable(stale, [i for i in stale if not self.page_read(i)])
        if not stale:
            return ''
        def reread(ident: str) -> str | None:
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
            return changed(ident, observation, before)
        lines = []
        for ident in stale:
            line = reread(ident)
            if line is None:
                break
            if line:
                lines.append(line)
        self.trace.append(dict(kind='reread', ids=stale, changed=len(lines)))
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def late_show(self) -> str:
        tool = self.offer_tool()
        if not tool or not self.single_target(tool) or self.rushed():
            return ''
        unseen = [i for i in self.cart_ids() if not self.page_read(i) and i not in self.gone]
        if len(unseen) != 1:
            return ''
        self.reread_offers()
        if not self.page_read(unseen[0]):
            return ''
        self.trace.append({'kind': 'late_show', 'id': unseen[0]})
        return f"Cairn showed {unseen[0]}'s page first (one step): an order needs each line's page shown."

    @_soft('')
    def swap_page(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target or self.left() > SWAP_SHOW:
            return ''
        put, _ = self.moved_now()
        unseen = [i for i in put if not self.page_read(i) and i not in self.gone]
        lines = []
        for ident in unseen:
            if self.left() - 1 < self.tail() or self.rushed() or self.finished:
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
            lines.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
        if not lines:
            return ''
        self.trace.append({'kind': 'swap_page', 'ids': unseen[:len(lines)]})
        return "\n[Cairn showed the page of the line just put in itself, one step each: an order needs each line's page shown]\n" + '\n'.join(lines)

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        if self.brief.get('pick') == 'cheapest':
            self.list_below(lost, True)
        peers = self.sold_peers(lost)
        if peers:
            self.fill_facts(peers, self.tail() + 5)
        picks = self.replacements(lost)
        text = f"[Cairn] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
        if picks and self.left() <= 6:
            page = f", then show {picks[0]}'s page with {self.offer_tool()} (an order needs each line's page shown)" if self.offer_tool() and (not self.page_read(picks[0])) else ''
            return text + f" Few steps are left: in this turn add {picks[0]} at the requested quantity and remove the sold-out line (two calls){page}, then check out. Other listings already read that appear to fit: {', '.join(picks[1:]) or 'none'}."
        floor = max((self.price_of(i) or 0.0 for i in lost), default=0.0)
        if picks and self.brief.get('pick') == 'cheapest' and (self.price_of(picks[0]) is None or self.price_of(picks[0]) > floor + 1e-09):
            return text + f" Listings already read that appear to fit that item instead, cheapest first: {', '.join(picks)}. The pick rule is the cheapest, so unless you have already seen the whole fitting set, run one search under {picks[0]}'s price (the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        if picks:
            return text + f" Listings already read that appear to fit that item instead: {', '.join(picks)}. In this turn take the sold-out line out of the cart and add {picks[0]} at the requested quantity, then check out."
        return text + ' Remove that line from the cart and add the best other listing that fits; search for one if none you have read fits.'

    def moved_now(self) -> tuple[list[str], list[str]]:
        step, put, took = self.cart_moved
        return (put, took) if step == self.step else ([], [])

    def sold_peers(self, lost: list[str]) -> list[str]:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key:
            return []
        cart = self.cart_ids()
        out: list[str] = []
        for line in lost:
            price = self.price_of(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            if price is None or not label:
                continue
            pool = [i for i in self.seen_order if i not in lost and i not in cart and i not in self.full and self.buyable(i) and (not self.sold_out(i)) and str((self.rows.get(i) or {}).get(cat_key) or '') == label and self.price_of(i) is not None and (self.price_of(i) or 0.0) <= price + 1e-09]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            out += [i for i in pool[:SOLD_PEERS] if i not in out]
        return out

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
        self.trace.append({'kind': 'swap', 'lost': lost, 'fits': fits})
        return ranked[:4]

    def audit(self) -> str:
        if not self.judges() or (self.audited and (self.audits >= 2 or len(self.full) <= self.audit_reads)):
            return ''
        self.audited = True
        self.audits += 1
        self.audit_reads = len(self.full)
        got = self.audit_call()
        named = self.audit_fits(got)
        if len(named) < max(1, len(self.items)):
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and (not self.sold_out(str(i)))]
            if rows and self.open_rows(rows):
                again = self.audit_call()
                more = self.audit_fits(again)
                if more:
                    got, named = (again, {**named, **more})
        covered = {int(m.group()) for m in (re.search('\\d+', str(k)) for k in named) if m} | ({1} if named and len(self.items) == 1 else set())
        for number in range(1, len(self.items) + 1):
            kept = self.stated_listings(number) if number not in covered else []
            if kept:
                named[str(number)] = kept[:2]
                self.trace.append({'kind': 'audit_stated', 'item': number, 'kept': kept[:2]})
        if not named:
            return ''
        got = got or {}
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        return 'A careful review thinks these listings may fit: ' + '; '.join((f"item {k}: {', '.join(v)}" for k, v in named.items())) + (f" ({got.get('reason')})" if got.get('reason') else '') + '. Open them and buy what truly fits; end without a purchase only if each one fails.'

    def lacking_first(self, order: list[str]) -> list[str]:
        lacking = set(self.missing_items()) if self.cart_ids() else set()
        if not lacking:
            return order
        words: dict[int, set[str]] = {}
        for number, need in self.needs_now():
            if number in lacking:
                words.setdefault(number, set()).update((w for w in re.findall('[a-z0-9]+', need.partition(':')[2].lower()) if len(w) >= 3 or w.isdigit()))
        mine = [i for i in order if self.sole_owner(i) in lacking]
        hits = lambda i: len(words.get(self.sole_owner(i), set()) & set(re.findall('[a-z0-9]+', _dump(self.rows.get(i) or {}).lower())))
        rows = sorted([i for i in mine if i not in self.full], key=lambda i: -hits(i))
        first = ([i for i in rows if hits(i)] + [i for i in mine if i in self.full] + [i for i in rows if not hits(i)])[:AUDIT_LACKING]
        return first + [i for i in order if i not in set(first)]

    def audit_call(self) -> dict[str, Any] | None:
        records = []
        for ident in self.lacking_first(sorted(reversed(self.seen_order), key=lambda i: i not in self.full)):
            if self.sold_out(ident):
                continue
            record = self.full.get(ident) if ident in self.full else None
            props = self.stated_props(ident) if record else []
            records.append('OPENED ' + (f"[STATED by the store value: {', '.join(props)}] " if props else '') + _dump(_clip(record, 200))[:1200] if record else 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500])
            if len(records) >= 30:
                break
        if not records:
            return None
        prompt = AUDIT + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        if any(('[STATED by' in r for r in records)):
            prompt += '\n\nA record marked STATED holds those requirements in its own values under the keys named for them, the way the store grades them (the wanted words whole and in order, or a figure meeting the limit): never fail it on those; it can fail only on another requirement, the budget or stock.'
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
        typed = lambda s, kind: isinstance(s, dict) and kind in _kinds(s)
        nested = lambda spec: spec.get('items') if typed(spec, 'array') else None
        listed = next(((key, nested(spec)['properties']) for key, spec in props.items() if isinstance(nested(spec), dict) and isinstance(nested(spec).get('properties'), dict)), None)
        if listed is not None:
            key, inner = listed
            id_key = next((k for k, s in inner.items() if typed(s, 'string') and 'enum' not in s), None)
            if not id_key:
                return None
            count_key = next((k for k, s in inner.items() if typed(s, 'integer')), None)
            kept = {i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines and self.cart_lines[i] > 0 and i not in drop and i not in lines}
            entries = []
            for i, n in {**kept, **lines}.items():
                entry = {id_key: i}
                if count_key:
                    entry[count_key] = n
                entries.append(entry)
            return [{key: entries}]
        texts = [k for k, s in props.items() if typed(s, 'string') and 'enum' not in s]
        target = next((k for t, k in self.id_args if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None)
        if not target and len(texts) == 1:
            target = texts[0]
        count = next((k for k, s in props.items() if typed(s, 'integer')), None)
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get('enum'), list) and len(s['enum']) >= 2), None)
        if not target:
            return None
        calls: list[dict[str, Any]] = []
        for ident in drop:
            have = self.cart_lines.get(ident, 1)
            call = {target: ident}
            if mode:
                call[mode] = props[mode]['enum'][1]
                if count:
                    call[count] = have
            elif not count:
                return None
            elif self.cart_sets(name):
                call[count] = 0
            elif isinstance(floor := props[count].get('minimum'), int) and floor <= -have:
                call[count] = -have
            else:
                return None
            calls.append(call)
        for ident, want in lines.items():
            have = self.cart_lines.get(ident, 0) if ident in self.cart_ids() else 0
            if have == want:
                continue
            if have and not self.cart_sets(name):
                return None
            call = {target: ident}
            if mode:
                call[mode] = props[mode]['enum'][0]
            if count:
                call[count] = want
            calls.append(call)
        return calls

    def planned_basket(self, lead: str) -> tuple[dict[str, int], list[str]] | None:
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
        if lead not in plan:
            return None
        now = self.cart_ids()
        keep = {i: self.cart_lines.get(i, 1) for i in now if i not in plan and (not self.sold_out(i)) and (kind(i) not in {kind(p) for p in plan})}
        drop = [i for i in now if i not in plan and i not in keep]
        if len(plan) + len({kind(i) for i in keep}) < len(self.items):
            return None
        return ({**keep, **plan}, drop)

    def complete_cart(self) -> str:
        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        if self.completed or not self.confirmed or self.sold_out(self.confirmed):
            return ''
        if not cart or not buy:
            return ''
        self.completed = True
        basket = self.planned_basket(self.confirmed)
        if not basket:
            return ''
        lines, drop = basket
        listed = lambda: list(lines)
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) >= self.left():
            return ''
        room = len(calls) + 3
        self.fill_facts(listed(), room)
        self.show_links(listed(), room)
        self.check_cart(listed(), SPEND_HARD)
        if not self.verdicts.get(self.check_key(listed())):
            return ''
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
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
        self.reread_offers()
        for again in (False, True):
            if again:
                self.reread_offers()
                self.check_cart(listed(), SPEND_HARD)
                if not self.verdicts.get(self.check_key(listed())) or self.left() < 1 or self.finished or any(map(self.sold_out, lines)):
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
            ended = reply.get('finished')
            if not ended:
                self.refused_at = self.step
            self.observe(buy, reply.get('observation'))
            replies.append(self.show(reply.get('observation')))
            if self.finished or ended:
                break
        if not replies:
            return ''
        return 'Not run (Cairn acted instead): the independent check confirmed ' + self.confirmed + ', so Cairn set the cart (%s) and checked out. Store reply: %s' % ('; '.join(done), ' | then: '.join(replies))

    def late_finish(self) -> str:
        buy, cart = (self.roles.get('buy'), self.roles.get('cart'))
        if not (buy and cart) or self.finished:
            return ''
        cat_key = self.category_key()
        lines = [i for i in self.built if not self.sold_out(i)]
        now = self.cart_ids()
        missing: list[str] = []
        if len(lines) < len(self.items):
            if len(self.items) < 2 or not now or not self.fill_short_cart():
                return ''
            if sum((1 for i in self.cart_ids() if (self.held_units(i) or 0) > 0)) < len(self.items):
                return ''
        else:
            missing = [i for i in self.put_back() if not self.contradicted(i)]
            want: dict[str, int] = {}
            for ident in missing:
                label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else ''
                owners = [n for n, item in enumerate(self.items, 1) if cat_key and self.owns(item, label)]
                want[ident] = 1 if len(owners) != 1 else self.items[owners[0] - 1].qty
            calls = self.cart_calls(want, []) if want else []
            if calls is None or len(calls) >= self.left():
                return ''
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(cart), 'args', faults)
                if faults:
                    return ''
                reply = self.act(cart, args)
                if self.finished or reply is None:
                    return ''
                self.note_cart(cart, args)
                self.observe(cart, reply.get('observation'))
        if len(self.items) >= 2 and not self.trim_extra():
            return ''
        if self.left() >= 3:
            self.clause_swap()
        blocking = lambda f: ' sold out' in f or ' over the ' in f or f.endswith('; keep one') or ' has no line in the cart' in f
        if self.finished or self.left() < 1 or any(map(blocking, self.line_faults())):
            return ''
        if self.left() >= 2:
            self.reread_offers()
        if self.finished or self.left() < 1:
            return ''
        faults = []
        args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
        if faults:
            return ''
        replies: list[str] = []
        for attempt in (0, 1):
            if attempt and (self.left() < 1 or self.finished or any((self.sold_out(i) for i in self.cart_ids()))):
                break
            if self.left() >= 2:
                go, said = self.gate('order')
                if said:
                    replies.append(said)
                if not go:
                    break
            if self.finished or self.left() < 1:
                break
            reply = self.act(buy, args)
            self.trace.append({'kind': 'late_finish', 'put_back': missing, 'reply': _clip(reply, 200)})
            if reply is None:
                break
            self.buys += 1
            ended = reply.get('finished')
            if not ended:
                self.refused_at = self.step
            self.observe(buy, reply.get('observation'))
            replies.append(self.show(reply.get('observation')))
            if self.finished or ended:
                break
        if not replies:
            return ''
        put = 'put %s back and ' % ', '.join(missing) if missing else ''
        return 'Not run (Cairn acted instead): this close to the step limit an ending without a purchase earns nothing while the cart holds a line for every item, so Cairn %schecked out. Store reply: %s' % (put, ' | then: '.join(replies))

    def contradicted(self, ident: str) -> bool:
        number = self.sole_owner(ident)
        if number and ident in self.full and self.clause_miss(ident):
            return True
        for need in (self.resolved_needs(number) or []) if number and ident in self.full else []:
            if self.measured(need) is None and self.prop_values(ident, need.partition(':')[0]) and self.stated(ident, need) is False:
                return True
        return False

    def clause_text(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        text = ' '.join((str(v) for v in record.values() if isinstance(v, str)))
        return text + ' ' + '. '.join((f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str)))

    def clause_miss(self, ident: str) -> list[str]:
        number = self.sole_owner(ident)
        text = self.clause_text(ident) if number else ''
        marks = _fit_marks(text)
        if not number or not (marks['works'] or marks['bars']) or marks['more'] or marks['also']:
            return []
        out: list[str] = []
        for owner, need in self.needs_now():
            codes = _codes(need.partition(':')[2])
            if owner == number and codes and (not _clause_covers(text, codes)) and (not self.fit_stated(ident, need)):
                out += [c for c in codes if c not in out]
        return out

    @_soft('')
    def clause_swap(self) -> str:
        cart = self.roles.get('cart')
        if self.clause_swapped or not cart or self.finished:
            return ''
        lines: dict[str, int] = {}
        drop: list[str] = []
        now = self.cart_ids()
        total = sum(((self.price_of(i) or 0) * (self.held_units(i) or 0) for i in now))
        for old in now:
            units = self.held_units(old) or 0
            codes = self.clause_miss(old) if units > 0 else []
            number = self.sole_owner(old)
            if not codes:
                continue
            needs = self.resolved_needs(number) or []
            def fits(i: str) -> bool:
                price = self.price_of(i)
                if i in now or i in lines or self.sole_owner(i) != number or not self.buyable(i) or price is None or not _clause_covers(self.clause_text(i), codes):
                    return False
                if isinstance(self.budget, (int, float)) and (price > self.budget if self.brief.get('budget_scope') == 'each' else total + (price - (self.price_of(old) or 0)) * units > self.budget + 1e-09):
                    return False
                return not any((self.stated(i, n) is False for n in needs if self.measured(n) is None and not _codes(n.partition(':')[2]) and i in self.full))
            good = sorted([i for i in self.seen_order if fits(i)], key=lambda i: (not (i in self.full and self.states_all(i, needs)), self.price_of(i)))
            if good:
                lines[good[0]] = units
                drop.append(old)
                total += ((self.price_of(good[0]) or 0) - (self.price_of(old) or 0)) * units
        calls = self.cart_calls(lines, drop) if lines else None
        if not calls or self.left() < len(calls) + 1:
            return ''
        self.clause_swapped = True
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults:
                break
            reply = self.act(cart, args)
            if reply is None or self.finished:
                break
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
            done.append(_dump(args))
        self.dropped.update((i for i in drop if i not in self.cart_ids()))
        self.built = [i for i in self.built if i not in drop] + [i for i in lines if i in self.cart_ids()]
        self.version += 1
        self.trace.append({'kind': 'clause_swap', 'new': list(lines), 'drop': drop, 'calls': done})
        return '; '.join(done)

    def sole_owner(self, ident: str) -> int:
        cat_key = self.category_key()
        owners = [n for n, item in enumerate(self.items, 1) if cat_key and self.owns(item, str((self.rows.get(ident) or {}).get(cat_key) or ''))]
        return owners[0] if len(owners) == 1 else 0

    def put_back(self) -> list[str]:
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        gone = [i for i in self.built if not self.sold_out(i) and (i not in self.cart_ids() or (i in self.dropped and (not fresh)))]
        held = {self.sole_owner(i) for i in self.cart_ids() if i not in gone and (self.held_units(i) or 0) > 0} - {0}
        out: list[str] = []
        for ident in reversed(gone):
            number = self.sole_owner(ident)
            if number and number in held:
                continue
            if number:
                held.add(number)
            out.append(ident)
        return out[::-1]

    def extra_lines(self) -> list[str]:
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        out: list[str] = []
        for number in range(1, len(self.items) + 1):
            mine = [i for i in ids if self.sole_owner(i) == number]
            if len(mine) > 1:
                keep = max(mine, key=lambda i: (self.added_at.get(i, -1), -(self.price_of(i) if self.price_of(i) is not None else float('inf'))))
                out += [i for i in mine if i != keep]
        return out

    def trim_extra(self) -> bool:
        drop = self.extra_lines()
        cart = self.roles.get('cart')
        if not drop:
            return True
        keep = {i: self.held_units(i) or 1 for i in self.cart_ids() if i not in drop and (self.held_units(i) or 0) > 0}
        calls = self.cart_calls(keep, drop) if cart else None
        if not calls or len(calls) + 1 > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults:
                return False
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return False
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.trace.append({'kind': 'extra_lines_off', 'lines': drop})
        return not self.extra_lines()

    def short_cart(self) -> bool:
        held = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        return len(held) < len(self.items) or bool(self.missing_items())

    def reopen_reads(self) -> str:
        search = self.roles.get('search')
        if self.reopened or self.buys or not search or self.left() <= self.tail() + 3 or not self.short_cart():
            return ''
        if search in {t['function']['name'] for t in self.offered()}:
            return ''
        self.reopened = True
        self.trace.append({'kind': 'reopened', 'left': self.left()})
        return 'Search and the listing views are open again, since an item has no line in the cart: find and read a fitting listing for it, cart it and check out within the steps left.'

    def late_review(self) -> str:
        self.refuse_blocks = 2
        if not self.leads and not self.audited and self.clock() <= WIND_DOWN and self.judges():
            self.audited = True
            named = self.audit_fits(self.audit_call())
            if named:
                self.lead_items = named
                self.leads = [i for ids in named.values() for i in ids]
        first = next((i for i in self.leads if not self.sold_out(i)), None)
        basket = self.planned_basket(first) if first else None
        if not basket or self.clock() > WIND_DOWN:
            return ''
        calls = self.cart_calls(*basket)
        if not calls or len(calls) + 1 > self.left():
            return ''
        judged = sorted(basket[0])
        self.check_cart(judged, SPEND_HARD)
        if not self.verdicts.get(self.check_key(judged)):
            return ''
        self.confirmed = first
        self.trace.append({'kind': 'late_review', 'confirmed': first, 'basket': judged})
        return self.complete_cart()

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
            if left >= 3 and self.missing_items():
                keep.add(self.facts_tool())
        elif left <= len(self.items) + 5 and self.buys == 0 and not (self.reopened and self.short_cart()):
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
        if len(free) != 1:
            return (args, '')
        key = free[0]
        if name != self.roles.get('cart') and (name, key) not in self.id_args:
            return (args, '')

        def fix(value: Any) -> tuple[Any, str]:
            if not isinstance(value, str):
                return (value, '')
            bare = value.strip()
            if bare in self.rows:
                return (bare, '')
            if _id_like(value, True) or len(bare) < 8:
                return (value, '')
            low = bare.lower()
            carries = lambda row: any((k != self.id_key and isinstance(v, str) and v.strip().lower().startswith(low) for k, v in row.items()))
            hits = [i for i, row in self.rows.items() if carries(row)]
            if not hits:
                return (value, f'{value!r} is not a listing id; pass the id from the result rows (their {self.id_key} field)')
            if len(hits) > 1:
                return (value, f"several listings carry the text {value!r} ({', '.join(hits[:6])}); pass one listing id")
            return (hits[0], '')
        out = dict(args)
        if key not in args:
            return (out, '')
        raw = args[key]
        many = isinstance(raw, list)
        fixed = [fix(v) for v in raw] if many else [fix(raw)]
        problems = [p for _, p in fixed if p]
        if problems:
            return (args, problems[0])
        out[key] = [v for v, _ in fixed] if many else fixed[0][0]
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

    def zero_add(self, args: dict[str, Any], name: str) -> dict[str, Any]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        counts = [k for k, v in spec.items() if isinstance(v, dict) and 'integer' in _kinds(v)]
        if len(counts) != 1 or args.get(counts[0]) != 0 or any((isinstance(v, (list, dict)) for v in args.values())):
            return args
        if any((isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items())):
            return args
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.rows), None)
        if not ident or ident in self.cart_lines or ident in self.cart_ids():
            return args
        owners = [n for n in range(1, len(self.items) + 1) if ident in self.item_ids(n)]
        qty = self.items[owners[0] - 1].qty if owners else self.items[0].qty if len(self.items) == 1 else 1
        top = spec[counts[0]].get('maximum')
        qty = max(1, min(int(qty or 1), int(top))) if isinstance(top, (int, float)) and top >= 1 else max(1, int(qty or 1))
        self.trace.append({'kind': 'zero_add', 'id': ident, 'qty': qty})
        return {**args, counts[0]: qty}

    def counts_then_buy(self) -> tuple[str, dict[str, Any], list[str]] | None:
        buy = self.roles.get('buy')
        held = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not buy or len(held) < len(self.items) or self.missing_items() or self.left() < 3:
            return None
        faults = self.line_faults()
        counts = [f for f in faults if ' is held at ' in f]
        if not counts or not all((' is held at ' in f or f.startswith('the total is ') for f in faults)):
            return None
        fixed = self.fix_counts(self.count_fixes())
        if not fixed or self.line_faults():
            return None
        shape_faults: list[str] = []
        args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', shape_faults)
        return None if shape_faults else (buy, args, fixed)

    def placed_again(self, name: str, args: dict[str, Any]) -> str:
        cat_key = self.category_key()
        if self.cart_sets(name) or self.finished:
            return ''
        saved = (dict(self.cart_lines), dict(self.added_at), self.cart_at, self.cart_touched)
        before = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        try:
            self.note_cart(name, args)
            after = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        finally:
            self.cart_lines, self.added_at, self.cart_at, self.cart_touched = saved
        grown = [i for i in after if after[i] > before.get(i, 0)]
        if not grown or set(after) != set(before) or any((after[i] < before[i] for i in before)):
            return ''
        for ident in grown:
            owner = self.owner_of(str((self.rows.get(ident) or {}).get(cat_key) or '')) if cat_key else 0
            owner = owner or (1 if len(self.items) == 1 else 0)
            if not owner or ident in self.gone or self.sold_out(ident) or self.held_units(ident) < self.items[owner - 1].qty:
                return ''
        self.trace.append({'kind': 'placed_again', 'lines': grown})
        return f"Not run (no step used): {', '.join(grown)} is already in the cart at its item's quantity, and placing it again would add units."

    def late_second(self, name: str, args: dict[str, Any]) -> str:
        if self.finished or len(self.items) != 1 or self.left() > self.tail() + 1:
            return ''
        saved = (dict(self.cart_lines), dict(self.added_at), self.cart_at, self.cart_touched)
        before = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        try:
            self.note_cart(name, args)
            after = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        finally:
            self.cart_lines, self.added_at, self.cart_at, self.cart_touched = saved
        owner = lambda i: self.sole_owner(i) or (1 if len(self.items) == 1 else 0)
        for ident in [i for i in after if i not in before]:
            number = owner(ident)
            if not number:
                continue
            sound = [i for i in after if i != ident and i in before and owner(i) == number and i not in self.gone and self.buyable(i) and self.states_needs(i, number)]
            if sound:
                self.trace.append({'kind': 'late_second', 'new': ident, 'kept': sound[0], 'left': self.left()})
                return f"Not run (no step used): item {number} ({self.items[number - 1].name}) already has {sound[0]} in the cart, which states each of its requirements and is in stock; with {self.left()} steps left a line could not be taken off before the checkout, and two lines for one item fail the order. Check out with the cart as it is."
        return ''

    def swap_back(self, name: str, args: dict[str, Any]) -> str:
        if not self.agreed_pairs or self.finished or (self.swap_held is not None and self.swap_held != self.loop_calls):
            return ''
        saved = (dict(self.cart_lines), dict(self.added_at), self.cart_at, self.cart_touched)
        before = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        try:
            self.note_cart(name, args)
            after = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        finally:
            self.cart_lines, self.added_at, self.cart_at, self.cart_touched = saved
        cat_key = self.category_key()
        for old, new in self.agreed_pairs:
            if old in before or new not in before or (old not in after and new in after) or new in self.gone or self.sold_out(new):
                continue
            owner = self.owner_of(str((self.rows.get(new) or {}).get(cat_key) or '')) if cat_key else 0
            owner = owner or (1 if len(self.items) == 1 else 0)
            if owner and any((self.stated(new, need) is False for need in self.plain_needs(owner))):
                continue
            self.swap_held = self.loop_calls
            self.trace.append({'kind': 'swap_back', 'old': old, 'new': new})
            return f'Not run (no step used): Cairn swapped {old} out for {new} after its checks named {new}, and {new} still meets its stated requirements. Keep {new} unless it fails a requirement; to undo the swap, name that requirement and send the call again.'
        return ''

    def came_back(self, before: list[str], after: list[str]) -> list[str]:
        back = [i for i in after if i not in before and i in self.taken_out]
        return [i for i in back if any((self.added_at.get(j, -1) >= self.taken_out[i] for j in before if j != i))]

    def churn_back(self, name: str, args: dict[str, Any]) -> str:
        if self.backs < 1 or self.finished or self.version != self.back_version:
            return ''
        saved = (dict(self.cart_lines), dict(self.added_at), self.cart_at, self.cart_touched)
        before = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        try:
            self.note_cart(name, args)
            after = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        finally:
            self.cart_lines, self.added_at, self.cart_at, self.cart_touched = saved
        back = self.came_back(list(before), list(after))
        removed = [i for i in before if i not in after]
        if not back or any((self.sold_out(i) or i in self.gone for i in removed)):
            return ''
        total = sum(((self.price_of(i) or 0.0) * c for i, c in before.items()))
        if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and total > self.budget:
            return ''
        cat_key = self.category_key()
        for ident in removed:
            owner = self.owner_of(str((self.rows.get(ident) or {}).get(cat_key) or '')) if cat_key else 0
            owner = owner or (1 if len(self.items) == 1 else 0)
            if owner and any((self.stated(ident, need) is False for need in self.plain_needs(owner))):
                return ''
        self.trace.append({'kind': 'churn_back', 'back': back, 'out': removed})
        held = ', '.join(removed) or ', '.join(before)
        return f"Not run (no step used): the cart already went back once to a line it had taken out, and nothing has changed since. Putting {', '.join(back)} back again only repeats that swap. Keep {held} unless it fails a stated requirement (name that requirement and fix it), or check out now."

    def keeps_items(self, name: str, args: dict[str, Any]) -> str:
        if self.left() > self.tail() + 1 or self.finished:
            return ''
        cat_key = self.category_key()
        saved = (dict(self.cart_lines), dict(self.added_at), self.cart_at, self.cart_touched)
        before = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        try:
            self.note_cart(name, args)
            after = {i: c for i, c in self.cart_lines.items() if c and c > 0}
        finally:
            self.cart_lines, self.added_at, self.cart_at, self.cart_touched = saved
        removed = [i for i in before if i not in after]
        if any((self.sold_out(i) or i in self.gone for i in removed)) or not (removed or len(after) > len(before)):
            return ''
        total = sum(((self.price_of(i) or 0.0) * c for i, c in before.items()))
        if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and total > self.budget:
            return ''
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) if cat_key else 1
        lost = [i for i in removed if owner(i) and (not any((owner(j) == owner(i) for j in after)))]
        twins = [i for i in after if i not in before and owner(i) and len([j for j in after if owner(j) == owner(i)]) > len([j for j in before if owner(j) == owner(i)]) >= 1]
        if twins and not lost and len(self.items) > 1:
            self.trace.append({'kind': 'late_twin', 'lines': twins})
            return f"Not run (no step used): with {self.left()} steps left, this puts {', '.join(twins)} in beside the line its item already holds, and two lines for one item fail the order. Replace that line within the same call, or keep the cart and check out now."
        if not lost:
            return ''
        self.trace.append({'kind': 'late_keep', 'lines': lost})
        return f"Not run (no step used): with {self.left()} steps left, this takes {', '.join(lost)} out and leaves its item with no line, and no step would remain to put another in and check out. Keep it and check out now (or replace it within this same call)."


    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}

        def counted(values: Any, fallback: Any) -> Any:
            for value in values:
                number = _count(value)
                if number is not None and not isinstance(value, str):
                    return number
            return fallback
        enums = [((spec.get(key) or {}).get('enum'), value) for key, value in args.items()]
        removal = any([isinstance(options, list) and len(options) >= 2 and value in options[1:] for options, value in enums])
        loose_count = counted(args.values(), None)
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
                    continue
                if not isinstance(line, dict):
                    continue
                whole = True
                ident = next((v for v in line.values() if isinstance(v, str) and v in self.rows), None)
                count = counted(line.values(), 1)
                if ident:
                    lines.append((ident, count))
        if whole:
            held = [(ident, count) for ident, count in lines if count and count > 0]
            self.added_at.update({ident: self.step for ident, _ in held if ident not in self.cart_lines})
            self.cart_lines = dict(held)
            return
        sets = self.cart_sets(name)
        for ident, count in lines:
            have = self.cart_lines.get(ident, 0)
            if not removal:
                have = (count if count is not None else 1) + (0 if sets else have)
            else:
                drop = (count or 1) if any(('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict))) else None
                have = have - drop if drop is not None else (have - count if count else 0)
            if have > 0:
                if not removal:
                    self.added_at[ident] = self.step
                self.cart_lines[ident] = have
            else:
                self.cart_lines.pop(ident, None)

    def show(self, observation: Any) -> str:
        found = self.records_in(observation)
        if len(found) > 1 and not any((_fact_block(record) for _, record in found)):
            view = self.row_view(observation)
        else:
            view = _clip(observation, SHOW_CHARS if found else TEXT_CHARS)
        text = _dump(view)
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


    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        calls = self.join_opens(calls)
        for index, call in enumerate(calls):
            allowed = {t['function']['name'] for t in self.offered()}
            cid = call['id']
            if call.get('joined'):
                out.append((cid, self.joined_note(call)))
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
                args = self.zero_add(args, name)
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
            kept = (self.placed_again(name, args) or self.late_second(name, args) or self.keeps_items(name, args) or self.swap_back(name, args) or self.churn_back(name, args)) if name == self.roles.get('cart') else ''
            if kept:
                out.append((cid, kept + ' Cart now: ' + self.cart_text()))
                continue
            if self.is_refuse(name, args) and len(calls) == 1 and (not self.finished):
                counted = self.counts_then_buy()
                if counted is not None:
                    self.trace.append({'kind': 'decline_counts_fixed', 'fixed': counted[2]})
                    name, args = (counted[0], counted[1])
                    trimmed = '\n[Cairn] The cart held a line for every item and only the unit counts were wrong: Cairn set them (' + '; '.join(counted[2]) + ') and checks out instead of ending without a purchase.' + trimmed
            ending = self.is_buy(name, args) or self.is_refuse(name, args)
            room_at_call = self.left()
            plain_jobs = {tool for job, tool in self.roles.items() if job != 'search'}
            if ending and len(calls) > 1:
                out.append((cid, 'Not run (no step used): send the finishing call on its own, after reading your other results.'))
                continue
            if not ending and self.left() <= self.tail() and (self.roles.get('buy') or self.roles.get('refuse')):
                out.append((cid, "Not run (no step used): the last steps are kept for checking out (with the shopper's approval of the basket when it is due) or ending without a purchase."))
                continue
            if name == self.roles.get('cart_view') and self.buys >= 1 and self.left() <= 2 and (not self.finished):
                shown = self.late_show()
                if shown:
                    out.append((cid, 'Not run: ' + shown + ' Check out now.\nCart now: ' + self.cart_text()))
                    continue
            fresh = name not in plain_jobs and self.query_is_new(name, args)
            asked_for = args
            args = self.first_look(name, args, fresh)
            if args != asked_for:
                trimmed += f"\n[Cairn] This is a new search, so Cairn asked for its first page ({_dump(asked_for)} was the call you sent)."
            args = self.row_ids(name, args)
            name, args, chained = self.page_first(name, args)
            target = self.single_target(name)
            if name == self.roles.get('search') and self.codes_dead and self.names_code(args):
                out.append((cid, 'Not run (no step used): this store\'s search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows.'))
                continue
            if name == self.roles.get('search'):
                faults: list[str] = []
                sent = _shape(dict(args), self.schemas.get(name), 'args', faults)
                if not faults and isinstance(sent, dict):
                    args = sent
            mark = name + _dump(args)
            if not ending and name != self.roles.get('cart') and (mark in self.recent):
                out.append((cid, 'Not run (no step used): you just made this same call and nothing changed; its result is above.'))
                continue
            readers = {self.roles.get(r) for r in ('search', 'open', 'offer', 'compare')} - {None}
            same = self.cap_cached(name, args) if name == self.roles.get('search') else ''
            if same:
                out.append((cid, same))
                continue
            cached = self.read_cache.get(mark)
            if name in readers and cached and (cached[0] == self.version):
                out.append((cid, f'Not run (no step used): the same call at step {cached[1]} returned this, and nothing has changed since:\n' + cached[2][:3000]))
                continue
            twin = self.reordered_read(name, args) if name == self.roles.get('search') and (not cached) else None
            if twin is not None:
                self.trace.append({'kind': 'search_reordered', 'args': args})
                out.append((cid, 'Not run (no step used): this store showed the same rows for these words in another order, and that search returned these rows on this page; search other words or page on:\n' + self.show(twin)[:3000]))
                continue
            if name == self.roles.get('search') and cached:
                self.trace.append({'kind': 'search_cached', 'args': args})
                out.append((cid, f'Not run (no step used): the same search at step {cached[1]} returned these rows (a search sent again word for word shows the same listings; real race 18: 3841 such repeats in the field showed no new listing); search other words or page on:\n' + cached[2][:3000]))
                continue
            known = self.read_calls.get(self.call_mark(name, args)) if name == self.roles.get('search') else None
            if known is not None:
                self.trace.append({'kind': 'search_cached', 'args': args, 'by': 'code'})
                out.append((cid, 'Not run (no step used): Cairn already sent this same search and it returned these rows; search other words or page on:\n' + self.show(known)[:3000]))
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
                    swapped = self.self_swap()
                    if swapped:
                        trimmed += '\n[Cairn] ' + swapped
                    late = self.cheaper_proven() if self.cheap_holds < 1 and self.left() <= self.tail() + 3 else []
                    if late and self.left() >= self.tail() + 1 + 2 * len(late):
                        self.cheap_holds += 1
                        self.trace.append({'kind': 'cheaper_hold', 'swaps': late, 'late': True})
                        self.cheap_named.update(((old, new) for old, _, new, _ in late))
                        out.append((cid, 'Not run yet (no step used). ' + self.cheaper_text(late) + '\nCart now: ' + self.cart_text()))
                        continue
                    led = self.code_leads(self.tail() + len(self.items) + 3)
                    if led:
                        out.append((cid, 'Not run yet (no step used). ' + led + '\nCart now: ' + self.cart_text()))
                        continue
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
                    banned = [r for r in self.excluded_lines() if r[0] not in self.excl_noted] if not self.excl_held and self.left() > self.tail() + 2 else []
                    if banned:
                        self.excl_held = True
                        self.excl_noted.update((r[0] for r in banned))
                        self.trace.append({'kind': 'excluded_hold', 'lines': [r[0] for r in banned]})
                        out.append((cid, 'Not run yet (no step used). ' + (chain + '\n' if chain else '') + self.excluded_text(banned) + '\nCart now: ' + self.cart_text()))
                        continue
                    misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
                    if misfit:
                        self.fit_holds += 1
                        self.trace.append({'kind': 'fit_hold', 'faults': misfit[:4]})
                        sets = self.read_sets()
                        whole = (' A whole set already read fits by code and states every requirement: ' + self.set_text(sets) + '.') if sets else ''
                        out.append((cid, 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.' + whole + '\nCart now: ' + self.cart_text()))
                        continue
                    checked = self.must_check(True)
                    if checked:
                        out.append((cid, 'Not run yet (no step used). ' + checked + '\nCart now: ' + self.cart_text()))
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
                    self.show_links(lines, self.tail() + 1)
                    read += self.cheaper_rows()
                    seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                    cheaper = self.cheaper_proven() if self.cheap_holds < 1 and self.left() > self.tail() + 3 else []
                    if cheaper:
                        self.cheap_holds += 1
                        self.trace.append({'kind': 'cheaper_hold', 'swaps': cheaper})
                        self.cheap_named.update(((old, new) for old, _, new, _ in cheaper))
                        out.append((cid, 'Not run yet (no step used). ' + seen + self.cheaper_text(cheaper) + '\nCart now: ' + self.cart_text()))
                        continue
                    if self.weak_holds < 1 and self.left() > self.tail() + 3:
                        read += self.unstated_reads()
                        seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                    weak = self.weak_hold() if self.weak_holds < 1 and self.left() > self.tail() + 3 else ''
                    if weak:
                        self.weak_holds += 1
                        out.append((cid, weak.replace('Not run yet (no step used). ', 'Not run yet (no step used). ' + seen, 1) + '\nCart now: ' + self.cart_text()))
                        continue
                    agreed = self.agreed_swap()
                    if agreed:
                        out.append((cid, 'Not run yet (the checkout; the cart calls below used steps). ' + agreed + '\nCart now: ' + self.cart_text()))
                        continue
                    verdict = self.check_cart()
                    if verdict:
                        seen = "Cairn read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
                        out.append((cid, 'Not run yet. ' + chain + seen + verdict + '\nCart now: ' + self.cart_text()))
                        continue
                    lower = self.below_round()
                    if lower:
                        out.append((cid, lower + '\nCart now: ' + self.cart_text()))
                        continue
                    if reread and self.cost > SPEND_SOFT:
                        out.append((cid, "Not run yet (no step used). Cairn re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'))
                        continue
                elif self.left() > 5:
                    sets = self.read_sets() if self.bound and self.set_holds < 1 else []
                    if sets:
                        self.set_holds += 1
                        self.trace.append({'kind': 'set_hold', 'sets': sets[:SET_SHOWN]})
                        out.append((cid, 'Not run yet (no step used). The store has a whole set that fits: these listings, all read already, state every requirement in their attributes or title, and each bound line fits the device by code: ' + self.set_text(sets) + '. Set the cart to one of these and check out; end without a purchase only if a record clearly breaks a requirement.'))
                        continue
                    pointed = self.refuse_trail()
                    if pointed:
                        out.append((cid, 'Not run yet (no step used). ' + pointed))
                        continue
                    led = self.code_leads(self.tail() + 4)
                    if led:
                        out.append((cid, 'Not run yet (no step used). ' + led))
                        continue
                    checked = self.must_check(False)
                    if checked:
                        out.append((cid, 'Not run yet (no step used). ' + checked))
                        continue
                    self.lead_reads()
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
                        basket = self.planned_basket(first) if len(self.items) > 1 else None
                        judged = sorted(basket[0]) if basket else [first]
                        self.check_cart(judged, SPEND_HARD)
                        if self.verdicts.get(self.check_key(judged)) and first in self.leads:
                            self.confirmed = first
                            self.trace.append({'kind': 'refuse_blocked', 'confirmed': first, 'basket': judged})
                            if basket:
                                out.append((cid, f"Not run yet (no step used). An independent check of the basket {', '.join(judged)} says it meets every requirement, one line per item. Set the cart to exactly these lines at the requested quantities and check out; end without a purchase only if a record clearly breaks a requirement."))
                            else:
                                out.append((cid, f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."))
                            continue
            if self.is_refuse(name, args) and 2 <= self.left() <= 5 and (not self.confirmed) and (self.refuse_blocks < 2) and (len([i for i in self.built if not self.sold_out(i)]) < len(self.items)):
                done = self.late_review()
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
            if self.is_refuse(name, args) and self.left() <= 5 and (not self.late_held):
                self.late_held = True
                done = self.late_finish()
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
                lines = [i for i in self.built if not self.sold_out(i)]
                missing = self.put_back()
                if not self.finished and len(lines) >= len(self.items) and len(missing) + 1 <= self.left():
                    self.trace.append({'kind': 'late_decline_held', 'lines': lines, 'missing': missing})
                    redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                    out.append((cid, 'Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. ' + redo + ' End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again.'))
                    continue
            if self.is_refuse(name, args) and (not self.leads) and (not self.pushed) and (room_at_call > self.max_steps // 3) and (self.left() > self.tail() + len(self.items) + 2):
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
                late = self.late_question()
                if late:
                    out.append((cid, 'Not run yet. ' + late + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_buy(name, args) and self.left() == 2 and self.buys >= 1:
                shown = self.late_show()
                if shown:
                    trimmed = '\n[Cairn] ' + shown + trimmed
            if ending and self.left() >= 2:
                go, said = self.gate('order' if self.is_buy(name, args) else 'end')
                if not go:
                    out.append((cid, 'Not run yet. ' + said + '\nCart now: ' + self.cart_text()))
                    continue
                if said:
                    trimmed = '\n[Cairn] ' + said + trimmed
            held_before = self.cart_ids() if name == self.roles.get('cart') else None
            trimmed += self.page_cheaper(name, args) if name == self.roles.get('search') and (not ending) else ''
            reply = self.act(name, args)
            acted_at = self.step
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
            seen_before = len(self.seen_order)
            self.absorb(observation)
            if name == self.roles.get('compare'):
                rows = self.records_in(observation)
                if rows:
                    self.facts_from[name] = self.facts_from.get(name, False) or any((_fact_block(r) for _, r in rows))
            if name in readers - {self.roles.get('search')}:
                self.note_view(name, observation)
            plain = {tool for job, tool in self.roles.items() if job != 'search'}
            paged = self.reordered_pages(name, args, observation) if name == self.roles.get('search') and (not ending) else ''
            paged = paged or (self.more_pages(name, args, observation) if name not in plain and (not ending) else '')
            paged += self.last_page_first(name, args, observation) if fresh and (not ending) else ''
            paged += self.shorter_search(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.store_spelling(name, args) if name not in plain and (not ending) else ''
            paged += self.open_big(observation) if name not in plain and (not ending) else ''
            paged += self.end_reads(name, observation) if name not in plain and (not ending) else ''
            paged += self.series_sweep() if name in readers and (not ending) else ''
            early_led = self.code_leads(self.tail() + len(self.items) + 3, True) if name in readers - {self.roles.get('search')} and (not ending) else ''
            paged += f'\n[Cairn] {early_led}' if early_led else ''
            paged += self.lead_text() if name == self.roles.get('search') and (not ending) else ''
            dry = ''
            if name == self.roles.get('search'):
                self.dry_searches = 0 if len(self.seen_order) > seen_before else self.dry_searches + 1
                dry = self.dry_note() if self.dry_searches == DRY_SEARCHES else ''
            elif name in {self.roles.get(r) for r in ('open', 'offer', 'compare', 'cart')} - {None}:
                self.dry_searches = 0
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
                if held_before is not None:
                    held_now = self.cart_ids()
                    self.cart_moved = (self.step, [i for i in held_now if i not in held_before], [i for i in held_before if i not in held_now])
                    if self.came_back(held_before, held_now):
                        self.backs += 1
                        self.back_version = self.version
                    self.taken_out.update({i: self.step for i in held_before if i not in held_now})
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
                trimmed += self.dear_line([v for v in args.values() if isinstance(v, str) and v in self.rows]) if counts and counts[0] > 0 else ''
                trimmed += self.swap_page() if self.refused_at >= 0 and (not self.finished) else ''
            if name == self.roles.get('search') and self.names_code(args):
                self.code_tries.append(bool(self.records_in(observation)))
                self.codes_dead = self.code_tries.count(False) >= 2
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
                text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation) + self.word_match_note(name, args, observation)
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
                moves = self.price_moves
                meaning = self.take_note(lines)
                if meaning:
                    text += '\n[note read] ' + meaning + '. Apply this change to your picks before checking out.'
                if self.price_moves > moves and self.cart_ids() and (not self.finished) and self.left() >= len(self.cart_ids()) + self.tail() + 3:
                    for ident in self.cart_ids():
                        self.offer_seen[ident] = -99
                    fresh = self.reread_offers()
                    self.trace.append({'kind': 'price_reread', 'lines': self.cart_ids(), 'changed': bool(fresh)})
                    text += "\n[Cairn re-read the cart's lines after the price change; a line's new price may still be the lowest, so compare it before swapping]" + ('\n' + fresh if fresh else ' (no cart line changed)')
                    risen = self.rise_cheaper()
                    if risen:
                        text += risen
            refused = self.is_buy(name, args) and (not reply.get('finished'))
            if refused and (not self.finished):
                text = REFUSED_NOTE + '\n' + text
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
            if dry:
                text += '\n' + dry
            back = [i for i in self.moved_now()[0] if self.gone.get(i, acted_at) < acted_at] if name == self.roles.get('cart') else []
            if back and (not self.finished):
                text += f"\n[Cairn] {', '.join(back)} sold out at step {self.gone[back[0]]} and will not come back: take it out of the cart and add another fitting listing."
            if name == self.roles.get('cart') and not self.finished:
                noted = self.weak_note(acted_at)
                if noted:
                    text += '\n' + noted
                banned = [r for r in self.excluded_lines() if r[0] not in self.excl_noted]
                if banned:
                    self.excl_noted.update((r[0] for r in banned))
                    self.trace.append({'kind': 'excluded_note', 'lines': [r[0] for r in banned]})
                    text += '\n[Cairn] ' + self.excluded_text(banned)
            if self.queued:
                text += "\n[notes seen on Cairn's own calls] " + ' | '.join(self.queued)
                self.queued = []
            text += chained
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

    def _b_closing(self, tool: str, args: Any, stage: str, kind: str) -> tuple[Any, ...]:
        if self.left() >= 2:
            self.gate(stage)
        if self.finished or self.left() < 1:
            return ()
        reply = self.act(tool, args)
        self.trace.append({'kind': kind, 'reply': _clip(reply, 200)})
        return (reply,)

    @_soft(None)
    def cheap_at_end(self) -> None:
        if self.brief.get('pick') != 'cheapest' or self.cheap_ended or self.left() <= self.tail() + 10 or self.rushed() or self.finished:
            return
        self.cheap_ended = True
        pointed = {need for _, need in self.refs}
        if any((need in pointed for _, need in self.needs_now())):
            return
        self.cheaper_rows()
        cat_key = self.category_key()
        cart_now = self.cart_ids()
        room = min(CHEAP_END_OPENS, self.left() - self.tail() - 8)
        if cat_key and room > 0 and not self.finished:
            pool: list[str] = []
            for line in cart_now:
                price, label = self.price_of(line), str((self.rows.get(line) or {}).get(cat_key) or '').strip()
                owner = self.owner_of(label)
                if price is None or not label or not owner:
                    continue
                more = [i for i in self.seen_order if i not in cart_now and i not in self.full and i not in pool and self.buyable(i) and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == label.lower() and (self.price_of(i) if self.price_of(i) is not None else float('inf')) < price]
                more.sort(key=lambda i: (bool(self.floor_miss(i, owner) or self.title_miss(i, owner)), self.price_of(i) or 0.0))
                pool += more
            if pool:
                self.fill_facts(pool[:room], self.tail() + 6)
        swaps = self.cheaper_proven() if not self.finished and self.left() > self.tail() + 5 else []
        cart = self.roles.get('cart')
        now = {i: self.cart_lines.get(i, 1) or 1 for i in cart_now if (self.held_units(i) or 0) > 0}
        kept = []
        for old, was, new, cost in swaps:
            after = {(new if i == old else i): n for i, n in now.items()}
            if old in now and self.as_cart(after, lambda: self.conditions_kept(old)) and not self.as_cart(after, self.fit_faults) and not self.as_cart(after, self.excluded_lines):
                kept.append((old, was, new, cost))
        swaps = kept
        if not swaps or not cart:
            return
        planned = [next((new for old, _, new, _ in swaps if old == line), line) for line in cart_now]
        self.check_cart(planned, LIGHT_LINE)
        if self.verdicts.get(self.check_key(planned)) is not True or self.finished:
            self.trace.append({'kind': 'cheap_at_end', 'swaps': [(old, new) for old, _, new, _ in swaps], 'held': 'check'})
            return
        want = {new: max(1, self.held_units(old) or 1) for old, _, new, _ in swaps}
        calls = self.cart_calls(want, [old for old, _, _, _ in swaps])
        if not calls or len(calls) + self.tail() + 4 > self.left():
            return
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults:
                return
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.version += 1
        self.trace.append({'kind': 'cheap_at_end', 'swaps': [(old, new) for old, _, new, _ in swaps]})

    def finish(self, again: bool=False) -> str:
        if self.finished or self.broke or self.left() <= 0:
            return ''
        if self.note_turned and not self.note_again and not again:
            again = self.note_again = True
        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        holding = len(self.cart_ids()) > 0 if fresh else len(self.cart_lines) > 0
        several = len(self.items) > 1
        whole = True
        if holding and several:
            whole = self.fill_short_cart() or not self.can_refuse()
            if not whole:
                self.trace.append({'kind': 'short_cart_refused', 'lines': self.cart_ids()})
            elif len(self.cart_ids()) > 1:
                self.fill_facts(self.cart_ids(), self.tail())
                if self.left() > 2 and self.model_room() > 5:
                    self.show_links(self.cart_ids(), self.tail())
        if self.finished or self.left() < 1:
            return ''
        if whole and holding and several:
            if not self.trim_extra():
                whole = False
                self.trace.append({'kind': 'extra_lines_kept', 'lines': self.cart_ids()})
            elif self.short_cart() and not self.finished:
                whole = self.fill_short_cart() or not self.can_refuse()
                if not whole:
                    self.trace.append({'kind': 'short_after_trim', 'lines': self.cart_ids()})
        if self.finished or self.left() < 1:
            return ''
        if buy and not holding:
            if self.confirmed and not self.completed and not self.rushed():
                self.complete_cart()
                if self.finished or self.left() < 1:
                    return ''
                holding = len(self.cart_ids()) > 0
            if not holding and self.proven_basket():
                holding = True
        if buy and self.bound and not self.finished and self.left() > 1:
            sets = self.read_sets()
            mixed = not holding or bool(self.fit_faults()) or len(self.cart_ids()) < len(self.items)
            if sets and mixed and all((set(lines) != set(self.cart_ids()) for _, lines in sets)) and self.cart_set(sets[0][1]):
                holding = whole = True
        if whole and buy and holding and not self.finished and self.left() > 2:
            self.clause_swap()
        blind = self.cart_touched and not fresh and self.left() > 1 and not self.dropped and (self.buys == 0 or self.refused_at < self.cart_at)
        if whole and buy and (holding or blind):
            faults: list[str] = []
            args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if not faults:
                if self.left() > 1 and holding:
                    held = (self.need_notes, self.budget)
                    self.cheap_at_end()
                    self.reread_offers()
                    if (self.need_notes, self.budget) != held and not self.note_turned and self.left() > self.tail() + 3 and not self.finished:
                        self.note_turned = True
                        self.trace.append({'kind': 'note_at_buy', 'note': (self.notes or [''])[-1][:160]})
                        return 'a note changed the requirements while Cairn re-read the cart: ' + (self.notes or [''])[-1] + '. Check the cart against the requirements in force now (with a cheapest pick, list the category below the cart price for anything that now fits), fix the cart, then check out'
                if self.finished or self.left() < 1:
                    return ''
                sent = self._b_closing(buy, args, 'order', 'forced_buy')
                if not sent or self.finished or self.left() < 1:
                    return ''
                if again and sent[0] is not None:
                    self.buys += 1
                    self.refused_at = self.step
                    self.observe(buy, sent[0].get('observation'))
                    return 'the checkout was refused: %s' % self.show(sent[0].get('observation'))
        if not refuse:
            return ''
        faults = []
        args = _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
        if faults:
            return ''
        sent = self._b_closing(refuse, args, 'end', 'forced_refuse')
        if not sent or sent[0] is None or self.finished:
            return ''
        self.observe(refuse, sent[0].get('observation'))
        return 'ending without a purchase was refused: %s' % self.show(sent[0].get('observation'))

    def row_view(self, node: Any, depth: int=0) -> Any:
        if isinstance(node, list) and node and all((isinstance(entry, dict) for entry in node)):
            return [_clip(entry, ROW_CHARS, depth + 1) for entry in node]
        if isinstance(node, dict) and depth < 3:
            return {key: self.row_view(value, depth + 1) for key, value in node.items()}
        return _clip(node, SHOW_CHARS, depth)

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
        self.tell_plan()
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
        self.work(LOOP_CALLS, SPEND_HARD)
        line = SPEND_HARD
        if self.short_at_line():
            self.trace.append({'kind': 'rescue', 'cost': round(self.cost, 5), 'step': self.step, 'lines': len(self.cart_lines)})
            self.chat.append({'role': 'user', 'content': RESCUE_NOTE + '\n' + self.status()})
            self.work(self.loop_calls + RESCUE_CALLS, RESCUE_LINE)
            line = max(SPEND_HARD, self.cost)
        if not self.finished:
            turned = self.finish(again=True)
            if turned and (not self.finished) and (not self.broke) and (not self.no_credit) and (self.left() > 1):
                self.chat.append({'role': 'user', 'content': '[Cairn] Cairn tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 10, line + SPEND_STRETCH[0])
            for _ in range(2):
                if self.finished:
                    break
                turned = self.finish()
                if not turned or self.finished or self.broke or self.no_credit or self.left() <= 1:
                    break
                self.chat.append({'role': 'user', 'content': '[Cairn] Cairn tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 6, line + SPEND_STRETCH[1])
        self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def short_at_line(self) -> bool:
        if self.finished or self.broke or self.no_credit or self.cost < SPEND_HARD:
            return False
        if self.left() <= self.tail() + RESCUE_STEPS or self.model_room() < RESCUE_ROOM:
            return False
        return len(self.items) == 1 and not any((units > 0 for units in self.cart_lines.values()))

    @_soft(None)
    def tell_plan(self) -> None:
        self.spare = 0
        talk = [p for p in self.process if p['when'] == 'order' and p['messages']]
        if talk and self.roles.get('ask') and len(self.items) == 1 and self.msg_limit >= RETELL_FROM and self.msg_limit - self.reserve >= 3:
            self.reserve += 1
            self.spare = 1
            self.trace.append({'kind': 'retell_reserve', 'reserve': self.reserve, 'messages': self.msg_limit})

    def free_spare(self, told: list[str]) -> bool:
        if not getattr(self, 'spare', 0) or told:
            return False
        self.spare = 0
        self.reserve -= 1
        self.trace.append({'kind': 'spare_released', 'reserve': self.reserve})
        return self.msgs_free() > 0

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


    def _c_tool_call(self, number: int, call: dict[str, Any]) -> dict[str, Any]:
        fn = call.get('function')
        if not isinstance(fn, dict):
            fn = {}
        raw = fn.get('arguments')
        if isinstance(raw, dict):
            parsed = raw
        elif isinstance(raw, str) and raw.strip():
            parsed = _json_obj(raw)
        else:
            parsed = {}
        return dict(id=str(call.get('id') or f'k{self.loop_calls}_{number}'), type='function', function={'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})})
    def _c_idle_turn(self, content: str, idle: int) -> tuple[int, bool]:
        self.chat.append(dict(role='assistant', content=content or '(no call)'))
        reopened = self.reopen_reads()
        if reopened:
            idle = 0
        missing = 'no such tool' in content.lower()
        if missing:
            self.trace.append(dict(kind='tool_glitch', idle=idle))
        note = 'Call one of the tools to continue.' + (' The store and its tools work: call the store tool again with its exact name and arguments.' if missing else '') + (' ' + reopened if reopened else '')
        self.chat.append(dict(role='user', content=note + '\n' + self.status()))
        return (idle, idle >= 5 or (idle >= 3 and (self.left() <= 6 or self.clock() >= WIND_DOWN)))

    def turns(self, loop_cap: int, spend_cap: float) -> None:

        def going() -> bool:
            if self.finished or self.broke or not self.left() > 0 or not self.loop_calls < loop_cap or not self.cost < spend_cap:
                return False
            return self.clock() < LAST_TURN or (not self.cart_ids() and self.model_room() > EMPTY_ROOM)
        idle = 0
        while going():
            if self.ready_to_ask():
                summary = self.interview()
                if summary:
                    self.chat.append(dict(role='user', content=summary + '\n' + self.status()))
                continue
            self.trim()
            self.loop_calls += 1
            message = self.think(self.chat, [SPARE, HEAVY] if idle else [LIGHT, SPARE], LOOP_TOKENS, self.offered())
            if message is None:
                self.misses += 1
                halt = self.no_credit or self.calls >= ALL_CALLS
                if not halt and self.misses > 2:
                    halt = self.clock() >= OUTAGE_BY
                    if not halt:
                        time.sleep(BRIEF_GAP)
                if halt:
                    break
                continue
            calls = [self._c_tool_call(number, call) for number, call in enumerate(message.get('tool_calls') or []) if isinstance(call, dict)]
            content = message.get('content')
            if not isinstance(content, str):
                content = _dump(content) if content else ''
            if not calls:
                idle, stop = self._c_idle_turn(content, idle + 1)
                if stop:
                    break
                continue
            idle = 0
            self.chat.append(dict(role='assistant', content=content or None, tool_calls=calls))
            committing = {self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse')} - {None}
            if not self.asked and self.roles.get('ask') and (self.msgs_free() > 0) and any((c['function']['name'] in committing for c in calls)) and (self.left() > 8) and (self.clock() <= ASK_BY):
                self.chat.extend((dict(role='tool', tool_call_id=call['id'], content='Not run (no step used): the shopper is asked first.') for call in calls))
                summary = self.interview()
                self.chat.append(dict(role='user', content=(summary or 'The interviewer had nothing to ask.') + '\n' + self.status()))
                continue
            self.trace.append(dict(kind='turn', text=content[:300], calls=[c['function'] for c in calls]))
            replies = self.run_calls(calls)
            for cid, text in replies[:-1]:
                self.chat.append(dict(role='tool', tool_call_id=cid, content=text))
            if replies:
                cid, text = replies[-1]
                closing = text + '\n' + self.status()
                self.chat.append(dict(role='tool', tool_call_id=cid, content=closing))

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
__all__ = ['agent_main']
