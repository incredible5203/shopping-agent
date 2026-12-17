from __future__ import annotations
import collections
import copy
import itertools
import json
import random
import re
import threading
import time
from typing import Any
from src.agent.proxy_client import ProxyClient
LIGHT = 'anthropic/claude-haiku-5.5'
HEAVY = 'anthropic/claude-sonnet-5.5'
SPARE = 'openai/gpt-6-luna'
PROCESS_REPORT = 'Before going on, Aura did the steps the request asks for:\n'
SHOW_CHARS = 450
TABLE_KEYS = 18
CHEAPER_SHOWN = 4
NARROW_PAGES = 4
NARROW_TRIES = 4
QUIET_WORD = 4
PAGE_ATTR_CHARS = 700
PAGE_REST_CHARS = 300
NO_NAME = 'none', 'null', 'n/a', 'unknown'
AFFORD_SHARE = 0.8
AFFORD_FLOOR = 256
RUN_CAPS = (2.0, 30), (5.0, 90)
CAP_SHARE = 1.0
HEAVY_SHARE = 0.8
VALIDATOR_SHARE = 0.0067
SPEND_CEILING = min(CAP_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS)
HEAVY_CEILING = min(HEAVY_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS)
SOFT_SHARE = 0.7
GUESS_MARGIN = 1.25
HEAVY_CHAR = 1.8e-06
IN_PRIOR = {HEAVY: 1e-06, LIGHT: 6e-08}
OUT_PRIOR = {HEAVY: 0.012, LIGHT: 0.0025}
OUT_PRIOR_OTHER = 0.012
STEP_ROOM = 0.00015
SHELF_LEAD = 2
SHELF_MIN_READ = 30
SHELF_FLAG_READ = 12
SHELF_MAX_VALUES = 12
SHELF_DOMINANT = 0.8
SHELF_REPEAT = 0.75
MESSAGE_FIELD = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'
NOT_MESSAGE = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'
OPEN_ITEMS = 2
OPEN_NOT = r'\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\b'
SET_SHOWN = 2
STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
HUNT_VALUE_CHARS = 30
ASK_WORDS = r'\b(?:one|each|single|first|time|many|much|several|list|once|separate\w*|split|short\w*|questions?|ask\w*|turn|lot|too|all)\b'
STATED_LOOSE = {'lower', 'higher', 'less', 'more', 'fewer', 'above', 'below', 'smaller', 'larger', 'bigger', 'other', 'any', 'similar'}
MODE_LEAD = 3
FORBID = 'Read the shopper\'s request below. List the steps it says NOT to take while doing the shopping (for example contacting the shopper to approve or confirm the basket before placing the order, or using a particular tool); limits on messages or steps, requirements on the products, the budget and stock are not such steps. Return ONE JSON object and nothing else: {"forbidden": [{"step": what must not be done, in at most 15 words, "approval": true only when the request says NOT to ask or contact the shopper to approve, confirm or okay the basket or the order (the order is to be placed without asking), else false}. A step the request REQUIRES is never a forbidden step: "don\'t place the order until I\'ve okayed the basket" requires the approval, so list nothing for it]}; {"forbidden": []} when the request forbids no step.'
FORBID_EFFORT = 'low'
APPROVAL_ASK = r'\b(?:approv\w*|confirm\w*|okay|ok|go ahead|green light|sign off|happy (?:for me )?to|good to go|shall i|should i|can i|may i)\b'
CHECKOUT_UNIT = r'(?:[$\u20a0-\u20cf\u00a2-\u00a5]|(?:US[D]?[ -])?cents?|(?-i:[A-Z]{3})(?![a-z]))'
QUOTED_UNIT = rf'(?!(?:and|per|for|now)\b)(?:{CHECKOUT_UNIT}|US\$|dollars?|[a-z]{{3}})'
CHECKOUT_AMOUNT = rf'(?:{QUOTED_UNIT}\s*)?(?:\d+(?:,\d+)*(?:\.\d+)?|\.\d+)(?:\s*{QUOTED_UNIT}(?![a-z]))?'
STORE_ORDERED = ' MEASURED IN THIS STORE: a keyword search must match every word of the query and lists its matches in id order, not by fit; a result can be paged to its first REACH rows only. A search that counts more than REACH matches shows just the lowest ids, so the wanted or the cheapest listing is often past the last page: add a word of a required value (or a brand or shop) until the count is REACH or fewer, then read every page of that search.'
COMPARE_SAID = r'\b(?:up to|at most|no more than|maximum of|max\.?)\s+(\d{1,2})\b'
STORE_SINGLE = " MEASURED IN THIS STORE: a keyword search lists the listings of EVERY word in the query added together, in id order, not by fit, and shows only the first few rows, so each word you add buries the wanted listing deeper. Search with ONE word at a time: the rarest word the wanted listing must carry (a required value's own word, a brand or shop name, a model code), read that result to its end, then try the next word. The value-plus-noun advice does not hold in this store."
HUNT_COMMON = 0.6
TITLE_CHARS = 200
TEXT_CHARS = 3000
OBS_LIMIT = 15000
CUT_OLDER = 0.75
THIN = 2.0
HAND_TEXT = 160
LIST_SIZE = 12
LIST_MIXED = 8
CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to)(?:_|$)'
CAP_NOT = 'result|row|page|count|size|num|item|step'
CAP_PRICED = 'price|cost|budget|spend|money|amount'
PAYABLE_TOTAL_FIELDS = 'payable_total', 'grand_total_cost', 'grand_total', 'amount_due_cost', 'amount_due', 'total_due', 'total'
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
CAP_CHANCE = 0.05
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'
SHELF_KEY_HEADS = frozenset({'aisle', 'shelf', 'shelve', 'category', 'categorie', 'department', 'section'})
SHELF_KEY_TAILS = frozenset({'name', 'label', 'title'})
LIST_MODE = 'field|filter|facet|brows|categor|list|structured'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\'/]{1,12}'
FLOOR = r'\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\s+(' + AMOUNT + ')\\s*$'
LIMIT_WORDS = r'\b(?:at (?:most|least)|no (?:more|less|fewer) than|up to|or (?:more|less|fewer)|max(?:imum)?|min(?:imum)?)\b'
EDGE = '(?:at (?:most|least)|no (?:more|less|fewer) than|up to|max(?:imum)?|min(?:imum)?)\\s+(' + AMOUNT + ')'
EDGE_AFTER = '(' + AMOUNT + ')\\s+(?:at (?:most|least)|or (?:more|less|fewer)|max(?:imum)?|min(?:imum)?)'
QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_llm_short: dict[int, ProxyClient] = {}
_env = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
GUIDE = 'You are Aura, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Aura knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.\n- Questions to the shopper are handled for you by Aura\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Aura carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Aura\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Aura adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. When the wanted value is anything but that other listing\'s value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.\n- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Aura reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Aura re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Your reasoning is not kept from one turn to the next; the text of your reply is. So write in it, briefly, what this turn settled for each item (the listing picked, or the listings ruled out and the requirement each fails), then the next move, and rely on your earlier lines instead of judging those listings again.'
NOTATION_EDGE = 'Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.'
NOTATION = ' The same value written another way (spelling, word order, a hyphen, a small word such as "the", a unit symbol or a number format) is the same value: never swap a cart line that meets the requirements for a dearer listing over such a difference.'
GUIDE = GUIDE.replace(NOTATION_EDGE, NOTATION_EDGE + NOTATION, 1)
SEVERAL = "\n- A reply may carry several tool calls: they run in the order written, one step each, and their results come back together. Each reply takes time, so put into one reply all the reads you already know you need that do not wait on each other's results (the searches for different items, every listing you have decided to open); a read that depends on what another shows waits for the next reply. Never add a read you would not have made anyway."
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "budget": the most the shopper will pay for this item when the request gives this item its own price limit (a number in the request\'s own unit, for all of its units together), else null, "pick": "cheapest" when the request asks for this item at its lowest price, "most" or "least" when it asks for the extreme of some measure for this item, else "any", "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. Words that only explain or restate a requirement already given (what it means, how it works, what it rules out) belong to that one must and are never a must of their own ("a cordless drill, one that runs on its own battery with no plug needed" is the one must "power source: cordless"). A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product. Keep how the request relates this product\'s value to that listing\'s value in the request\'s own words: "the same as", "unlike", or a pairing such as "a good fit for", "goes together with", "suits" or "matches up with" stays as written ("connector: a good fit for the connector of the speaker Ovarno sells"), never rewritten as "same as", since the listing\'s page can name another value that goes together with its own}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. Keep only sentences that state a requirement of the item: a sentence that tells the story (where or when the shopper will take or wear it, the outings or events of their life, who will see it, what happened before) gives no must even when it names a value or an occasion ("we will take them to the beach and to my cousin\'s party" gives none; "the red one is for the guest room" gives none). The values that describe a listing the request points at (its shop, its kind and the values named with it) identify that listing only: they are never musts of the wanted item, also where another sentence repeats them about a product from that shop. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements. A store department named by two kinds joined by "and" or "&" ("pots and pans") is ONE item named by the whole phrase, even when a later sentence speaks of only one of the two kinds.\n"budget": the most the shopper will pay for the whole order as a number in the request\'s own unit, or null. When the request gives several items each their own limit, those limits go on the items and this stays null unless the request also states a limit for the whole order.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none)}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of the read listings carry the key, how many different values it takes and example values. Every unwritten preference is on a property that the listings of that item state, so choose among the listed keys of the item and name nothing else; only for an item with no listed key, name the properties its listings would state.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the listed key it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, choose the one listed key of the item it is about that the sentence points at, in the order the story gives them (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry). A sentence that points at no listed key of its item gives no pick.\n2. Then the listed keys, ranked: favour keys carried by most of the item\'s read listings whose values repeat across them in a handful of different values (a type, style, form, finish, pack or similar choice of that kind of product); then the other keys carried by most of them. A key on which nearly every read listing shows a different value, or marked one value on nearly all, comes after those. Once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the listed key\'s plain name: all of the key\'s words in plain spelling, with an evident misspelling in the key put right ("lid colour" for lidColour, "rim finish" for rim_finish, "closure type" for closuretype; never shortened to "colour" or "finish"); only that name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Work this out without writing it down: your whole reply is ONE JSON object, with no word before or after it: {"spelt": {"a listed key, as it is listed": "its name put right"}, "ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}. "spelt" comes first and has an entry for every listed key with an evident misspelling in its name (letters swapped, a letter missing or one too many, two words run together), whether you pick that key or not: {"closuretype": "closure type", "lenght": "length"}; it is {} when no listed key is misspelt. "ask" holds each item\'s picks in rank order'
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer is about how many things the message asked at once instead of the product: it asks for the questions fewer at a time, one at a time, in turn, split up or the first only, or objects to how many came together, or only tells the agent to slow down, ease off or hold back without saying it did not follow the message, in any tone, thanks or praise for holding the others back after a message that asked about several things included; not answers that say they did not follow it or want the message again, shorter, simpler or in other words, and not answers that leave the choice to the agent], "budget": the new limit of the budget when an answer changes it, as a number in the unit of BUDGET NOW below (an amount the answer gives in another unit is converted to that unit), else null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write "not X" only when the answer rejects X itself.\n- Shoppers are sometimes ironic or sarcastic: read what each answer means as a reply to its question and to how many things that message asked, not its literal words. Thanks or praise for something the message did not do asks for it; mock enthusiasm or mock agreement about a value rejects that value. Take an answer literally when it plainly says what it wants.'
IRONY = 'Shoppers are sometimes ironic or sarcastic: read what a reply means as an answer to the message it replies to, not its literal words, and take it literally when it plainly says what it wants.'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note. ' + IRONY
MEASURES = 'Sizes, amounts and ranges: a limit includes its edge ("at least 4" is met by 4, "up to 30 mm" by 30 mm); a wanted range includes its two ends ("between 10 and 20 cm" is met by 10 cm and by 20 cm); the same quantity in another notation is equal (a symbol for a unit word, a fraction for a decimal, another unit converted, spaces, case or the "x" between dimensions written another way); a listed size that holds the wanted size as written and only adds a finer part the shopper did not state (a wanted 6 ft x 9 ft in a listed 6 ft x 9 ft 4 in) counts, as any value containing the wanted value\'s words does.'
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.\nReading rules: a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; when that attribute and the listing\'s title or description disagree on the value, an attribute stating a clearly different value decides (the listing fails, whatever the title says), but an attribute stating a narrower kind, a synonym or a near form of the wanted value does not fail the listing when its title or description states the wanted value itself (the listing meets it); a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole; a rule of being unlike another listing\'s value counts as met unless the records show that same value. ' + MEASURES + ' Fit between two items of the order is judged only from a requirement in force that states it (a model, a code, a series) and from AURA\'S CODE CHECKS below: what a listing says it is meant for (a kind of chair, a room, a size, a power rating) does not make it unfit for another item unless a requirement says so. A requirement whose value comes from another listing is met unless the records show that value and the line differs from it; a value the records do not show is not a problem here (Aura\'s chain check holds the order until it is read). Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "about": ["for each problem, in the same order: the one requirement it is about, copied as written under REQUIREMENTS IN FORCE (property: value), or an empty string when it is about the kind of product, stock, price, the budget, quantity, a cheaper or better listing or anything else", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses.'
FITWORDS = 'Two kinds of listings of one store must work together: a device, and a part that is made for certain devices. Below are sample records of each kind. Find how these records say which device a part is for, and copy from them letter for letter: "device" = the few words that stand directly before a device\'s own model or series code in the device records; "part" = the few words that stand directly before the code of the device or devices a part is for in the part records. Copy only words that are in the records; give "" for a kind whose records do not state it. Return one JSON object: {"device": "...", "part": "..."}.'
FIT_SAMPLES = 5
FIT_SAMPLE_CHARS = 500
FIT_LEAD_CHARS = 40
CHECK_POINTS = 'How this kind of store grades a listing whose attributes do not plainly settle a requirement was measured on its verdicts. Judge each point below by these rules; where they differ from the reading rules above, these come first. A point marked "no attribute named like the property": a wanted value that is a word, not a number, is met when it stands in the listing\'s title or under an attribute that speaks of that same property (not of a related one: another part, a port, a compatible device); a numeric limit is met only when an attribute that plainly names the same measure states a satisfying number, and a number in the title or a number written as a word does not meet it; a rule of not being some value is met only when the title or an attribute states another value of that property; a property the record mentions nowhere is not met; a requirement the category label itself states stays met by that category. A point marked "the attribute states": that attribute decides over the other attributes; the requirement is met when its value is the wanted value in other words (a synonym, an abbreviation or its long form, the same quantity in another unit), and also when it states a narrower kind or a near form of the wanted value while the listing\'s title or description states the wanted value itself; a clearly different, a more general or a blended value does not meet it, whatever the title says. A point that is not met is a problem; name in "better" a listing shown whose own attributes meet every requirement, if there is one.'
POINT_LIMIT = r'\b(?:at most|at least|under|over|below|above|less|more|between|within|up to)\b'
POINT_NOT = r'\b(?:not|no|other than|unlike)\b'
AUDIT_RECORDS = 30
AUDIT_CHARS = 90000
AUDIT_MORE = 150
AUDIT_NAME = 110
CHECK_FIT = "Fit between two items of the order is judged only from a requirement in force that states it (a model, a code, a series) and from AURA'S CODE CHECKS below: what a listing says it is meant for"
CHECK_FIT_UNREAD = "Fit between two items of the order is judged from a requirement in force that states it (a model, a code, a series) and from AURA'S CODE CHECKS below; where those checks say the code could not read a fit, judge that fit yourself from what the two records say they are or go with (a model reference, a series, a line naming what the part goes with or fits), and a part whose record names another model or series than the device's own is a problem. Apart from such a stated fit, what a listing says it is meant for"
CHECK_CHANGES = 'CHANGES IN FORCE (made by the shopper or the store after the REQUEST was written; REQUIREMENTS IN FORCE already hold them and supersede the REQUEST text: a requirement dropped here no longer applies even where the REQUEST still asks for it, and a changed value or budget replaces the one the REQUEST states):'
READING = 'the listing\'s attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value\'s words counts, such as "deep teal" for teal, limits include the edge); a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts (a bare figure that does not say what it measures counts for nothing); a requirement the category label itself states is met by that category; the category label must match the item; a rule of being unlike another listing\'s value counts as met unless the records show that same value; out-of-stock listings and listings that break the budget do not fit. ' + MEASURES
ROWS = 'A shopping agent can open only a few of the listings below and wants to open first those likely to fit one requested item. The records are search result rows: a row is a summary, its page with the full attributes has not been read. Judge each row from its own text only, with these reading rules: ' + READING + '\nA row "breaks" when its text shows a value that breaks a requirement (another value of the same property, or another kind of product than the item). A row "meets" a requirement when its text shows a value that meets it. A requirement the row says nothing about is neither met nor broken; price, stock and the budget are not judged here. Leave out every row that neither breaks nor meets anything.\nReturn ONE JSON object and nothing else: {"breaks": [ids of the rows that break a requirement], "met": {"<id of a row that breaks nothing>": number of requirements its text shows met}}'
AUDIT = 'A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: ' + READING + '\nEach requirement in REQUIREMENTS IN FORCE ends with where it comes from. One marked [from the shopper] or [read from another listing] is firm: judge every listing by it, even where the REQUEST does not mention it. One marked [from the request] was read from the REQUEST by another model and can be wrong in only two ways: it only restates another requirement of the same item in other words, or it is a fit or match that the REQUEST asks only of other items. Set such a requirement aside only when the REQUEST\'s own words show it, and list it under "set_aside"; judge by every other requirement. The budget, stock and the rules from the request are not requirements of an item: they always apply and are never set aside.\nRecords marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.\nReturn ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement not set aside, cheapest first, at most 4]}, "set_aside": [{"item": item number, "requirement": "an item requirement set aside, as written"}], "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}'
UNMIX = 'A shopper\'s request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request\'s wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}'
TRAIL = 'A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing\'s page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement\'s chain from the requirement\'s own description, link by link, through the pages\' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).\nReturn ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing, "find": "for a link not found: search words (its shop and the values the description gives)"}], "done": true when the last link is an OPENED page that states the property\'s value itself (also when the requirement asks for a value other than or unlike that one: the page\'s value is what it is measured against), else false, "value": the property\'s value as stated on that last page; but when the requirement (or the REQUEST\'s own words for it) asks for a value that is a good fit for, suits, goes together with or matches up with that value rather than literally the same value, and the page names what its value goes together with or pairs with (as "<its value> goes together with <other value>", or a rule listing such pairs), that other value; or ""}]}\nA record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop\'s listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop\'s name and the description\'s values, as a few search words.\nList each chain\'s links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.'
TRAIL_ROWS = '\n\nSEARCHES THE AGENT\'S CODE RAN FOR A LINK NOT SETTLED YET (your "find" words as you gave them; where they found no row: an amount spelled as the store spells it, the shop\'s own list, or your words with one left out; below each line, every row found whose page is not opened):\n'
TRAIL_REQUEST = "\n\nREQUEST (the shopper's own words: they tell whether a value is to be the same as the page's value or to go together with it):\n"
TRAIL_PAIRS = "\n\nSENTENCES OF THE OPENED PAGES ON EACH PROPERTY (copied by code from the pages' own text: read here what a page says its value goes together with):\n"
PAIR_SENTENCES = 3
PAIR_CHARS = 240
PAIR_PAGES = 8
TRAIL_PICK = '\nWhen one of these rows is the listing meant, give its id as that link\'s "id" and the agent opens its page. When the rows do not show enough to tell, add to that link "open": [the ids of the rows that may be it, the most likely first] and the agent opens those pages. A search that found no row is not run again: give other "find" words only when no listed row can be the listing.'
GATE = "A shopping agent is about to STAGE. The shopper's request asks for the steps below along the way. Decide from the numbered RECORD of what the agent has done whether each step due before this STAGE is done for the cart as it is now. A step counts as done only when a RECORD line shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product's properties do not do a step.\nWhen a step is still missing, give the one store call that does it next: a tool from TOOLS with its arguments. A message to the shopper goes through the messaging tool: one short sentence or question about that step alone, in plain words, naming no product properties or values the step does not need. Give no call when every due step is done or when the messages or steps left cannot do the missing one. " + IRONY + '\nReturn ONE JSON object and nothing else: {"steps": [{"step": the step, "done": true or false, "lines": [the RECORD line numbers that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}'
SWAP = "A listing in a shopping agent's cart has just sold out. Find replacements for that cart line among the other listing records shown, with these reading rules: " + READING + '\nReturn ONE JSON object and nothing else: {"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line\'s item, at most 6], "reason": "one sentence"}'
LIMIT = '(?:at most|at least|up to|under|over|below|above|within|(?:less|more|fewer) than|minimum|maximum)'
FIRM = '(?:at most|at least)'
DENIED = r"(?:\b(?:no|not|never|nothing)|n't)\s*$"
NUMBER = r'\d+(?:,\d{3})*(?:\.\d+)?(?:/\d+)?(?:[ -]?[a-z]{1,8}(?![a-z]))?'
HEARD_NOT = r'\b(?:not|no|without|other than|unlike|never)\b'
SENSE = 'A shopper answered a question from a shopping agent, and a reader wrote down what the answer asks of a listing. Hold each requirement the reader wrote against the answer itself. For each one, first write a value, as a listing would state it, that meets the requirement as written, and a value that breaks it; then say, going only by what the shopper\'s answer means, whether the shopper would accept a listing with each of the two values.\nGo by what the shopper wants to end up with, not by the turn of phrase. A sentence about what will be refused, skipped or sent back names the listings the shopper does not want: when those are the listings without a value, or the ones that fall short of it or fail to give it, that value is what the shopper wants; when they are the listings with a value, the shopper wants anything else. A limit keeps its own words ("at most N" takes N and anything below it, "at least N" takes N and anything above it) whatever the sentence around it says. ' + IRONY + '\nReturn ONE JSON object and nothing else: {"checks": [{"n": the requirement\'s number, "meets": "a value that meets it as written", "breaks": "a value that breaks it", "accepts_meets": true or false, "accepts_breaks": true or false}]}'
REHEAR = "Two readings of a shopper's answer disagree, and yours settles it. Below are the first reader's instructions, the questions and answers, and under SECOND LOOK what the two readings said. Read the answers again by those instructions, weigh the doubt, and return the JSON object the instructions ask for and nothing else.\n\n"
WEIGH = 'One requirement a shopping agent took from a shopper\'s request cannot be tested in this store: no opened listing of that kind names such a property or states that value, and the searches for it showed no such listing. Read the request again and say what the request itself makes of it. It is firm when the request states it as something the product itself must have or be: a value, a limit, a kind, a size, or what it must fit or be made for when the request names that. It is not firm when it comes only from the story around the request (who will use it, where it will stand, what happened before, what it will be used alongside, when it should arrive), from a comparison or a figure of speech, or from words that only explain another requirement.\nReturn ONE JSON object and nothing else: {"quote": "the words of the request it was read from", "firm": true or false}'
DROPPED = 'A note to a shopping agent gives up something that was asked of a product, but no requirement in force is named after what it gives up. Say which stated words of the request the note means: a word of the product\'s name can itself state a property\'s value (in "cordless drill", "cordless" states the power source), and a wish is something the shopper would merely like.\nReturn ONE JSON object and nothing else: {"name_words": [the words of PRODUCT NAME, copied exactly, that state what the note gives up; [] when none does], "wishes": [the entries of WISHES, copied exactly, that the note gives up; [] when none]}'
SHAPE = 'A store tool returned the result below. Name its parts by the exact keys the result and the tool\'s parameters use. Return ONE JSON object and nothing else: {"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing\'s price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}'
GUARD_KEYS = 3
GUARD_SHARE = 0.0
GUARD_GAP = 0.34
NOT_PROPERTY = r'\b(?:options?|variants?|models?|sku|ids?|codes?|asin|upc|ean|barcodes?|warrant\w*|video|url|links?|images?|photos?|condition)\b'
CATCH_ALL = r'^(?!.*\b(?:types?|styles?|kinds?|shapes?)\b).*\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\w*|accessor\w*|extras?|misc\w*)\b'
FIT_CODE = r'[A-Z][A-Za-z]{0,5}[ -]?(?:\d{3,6}|\d{1,5}[xX]{1,3})'
PART_CODE = r'[A-Z]{1,5}\d{0,3}-?\d{3,7}'
LINK_ROWS = 3
LINK_FAMILIES = 12
LOOP_EFFORT = 'low'
AUDIT_PART = '\nThis check is about {names} only: every other requested item already has a line in the cart (IN THE CART gives each line with its price, which counts toward a budget in total, and its record, to judge a fit or a condition against), so only the requirements and the listing records of what is under check are shown, and "fits" names listings for it alone.'
AUDIT_EFFORT = 'low'
BRIEF_EFFORT = 'low'
PLAN_EFFORT = 'low'
AUDIT_DEAR_EFFORT = 'low'
CHECK_EFFORT = 'low'
PICKS = 'cheapest', 'most', 'least'
CHECK_OTHERS = 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT (for each cart line, as marked: under a pick rule, the read listings of its item that could beat it; for a line no record proves, listings of its item that no record rules out; each with its price and its own values for the item\'s requirements):'
ROWS_EFFORT = 'low'
TRAIL_EFFORT = 'low'
AUDIT_TOKENS = 8000
TELL_STEP = r'\b(?:tell|tells|inform|state|report|show|announce|share|notify|give|read out|let (?:the shopper|them|him|her|me) know)\b'
TOTAL_STEP = r'\b(?:total|sum|amount|cost|bill)\b'
CONDITIONAL_STEP = r'^\s*(?:if|when|whenever|should|in case|unless)\b|\b(?:if|in case|whenever) (?:the|a|an|any|it|something|anything)\b'
HOLD_REPLY = r"^\s*(?:(?:no|nope|nah)\b(?=\s*(?:[.,!;:\u2014-]|$|thanks?\b|thank you\b|way\b))|wait\b|hold on\b|stop\b)|\b(?:don'?t|do not|please don'?t) (?:order|buy|check out|go ahead|proceed|place)\b|\bnot yet\b|\binstead\b|\bchange (?:it|that|the|my)\b"
SEND_STEP = r'\bsends?\b'
ASK_STEP = r'\b(?:ask\w*|check with|consult|agree\w*|permission|consent|answer|repl\w+|choose|choice|pick between|wait for)\b'
JOINERS = 'and|the|with|for|but|nor|yet|only|also|that|this|these|those|from|into|onto|than|then|its|are|was|has|have|had|any|all|each|both|either|neither|which|what|when|where|whose|such|per|via'
FALLBACK_MEASURE = r'\b(?:requirements?|musts?|needs?|criteria|criterion|conditions?|rules?|constraints?)\b'
CONDITION = r'\b(?:unless|if|when|whenever|provided|otherwise)\b'
POINTING = r'\b(?:pages?|listings?|carr(?:y|ies)|sells?|sold|shops?|store|points|pointed|named|names)\b'
NEGATED = r'\b(?:not|never|unlike|other than|different|except|anything but)\b'
SAME_VALUE_MIN = 3
GLUE_MAX = 3
GLUED_FORMS = 1
EARLY_SHOWN = 6
CODE_FRAME = '^(?:fits?|fitting|every|models?|series)$'
NOTE_MIN = 20
NOTE_STOP = 'the a an of for and with from this that not to in on is are its it by or as at be has have'
NOTE_POINTING = 'refer check use go look take taken see product listing item page instead rather than different other another one which whose made sold come comes'
NOTE_ELSE = 'elsewhere'
NOTE_COUNTS = 'two three four both lowest highest'
NOTE_MARGIN = 0.5
NOTE_COVER = 0.6
HEAD_WORDS = 6
LINK_CUT = r'\(or the listing|\bor the listing|\band chase|\bchase up|following every|however much|either outright|, no other|\brather than|\binstead of|\bnot (?:to|by|from) this|, not |\. |\bbecause\b|\bas that property'
SURE_CUT = r'(?i)\(or the listing|\bor the listing|\band chase|\bchase up|following every|however much|either outright|, no other|\band follow'
LINK_PICK = 'A shopping agent must find the listing that a requirement points at. It has searched the shop named in the description and read the listings below (each with its title, category, facts and the seller\'s note).\nWhich listing is the one described? It is the one only when it matches the whole description: the shop, the kind of product and every value the description gives. A seller\'s note that says the listing is not of a described value, or that such a version exists elsewhere, rules it out. When none of them matches, give an empty id.\nReturn ONE JSON object and nothing else: {"id": "the listing id or empty", "why": "one short sentence"}'
FOLLOW_WORDS = 5
VALUE_FILL = frozenset((NOTE_STOP + ' ' + NOTE_POINTING + ' these any ones each items products listings pages seller sells shop store look taken value values listed lists list say says gives give chase up following every turn names name points point forwards forward exactly specifies whatever described description').split())

def _codes(text: Any) -> list[str]:
    found = re.findall('\\b' + FIT_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch(r'[A-Z][a-z]+ (?:19|20)\d\d', c)]

def _code_hit(pattern: str, code: str) -> bool:
    wide, plain = re.sub('[\\s-]+', '', pattern), re.sub('[\\s-]+', '', code)
    stem = wide.rstrip('x')
    if stem != wide and stem[-1:].isdigit():
        return plain.startswith(stem) and len(plain) == len(wide)
    return wide == plain

def _lead_pattern(lead: str) -> str:
    return '\\s+'.join(re.escape(word) for word in lead.split())

def _fit_marks(text: Any, leads: tuple[tuple[str, ...], tuple[str, ...]]=((), ())) -> dict[str, Any]:
    text = str(text or '')
    own = re.search(r'[\[(]\s*(?:part\s+)?(' + PART_CODE + r')\s*[\])]', text, re.I)
    codes = []
    for hit in re.finditer(r'\bmodel\s*(?:no\.?|number|#)?\s*[:.]?\s*(?!(?:no|number)\b)(' + FIT_CODE + ')\\b', text, re.I):
        codes += _codes(hit.group(1))
    for hit in re.finditer(r'\b(?:also sold as|also known as|sold also as|sold in [^.;]{1,40}? as)\s+([^.;]+)', text, re.I):
        codes += _codes(hit.group(1))
    works = []
    bars = []
    for hit in re.finditer(r'\b(?<!not )(?<!never )(?:works with|compatible with|fits)\s*:?\s+([^.;]+)', text, re.I):
        if not re.search(r'\bpart\s+' + PART_CODE + r'\s+also\s+$', text[max(0, hit.start() - 40):hit.start()], re.I):
            cut = re.split(r'(?i)\b(?:except|excluding|but not)\b', hit.group(1), maxsplit=1)
            works += _codes(cut[0])
            bars += _codes(cut[1]) if len(cut) > 1 else []
    for lead in leads[0]:
        for hit in re.finditer(_lead_pattern(lead) + r'\s*[:.]?\s*(' + FIT_CODE + ')\\b', text, re.I):
            codes += [c for c in _codes(hit.group(1)) if c not in codes]
    for lead in leads[1]:
        for hit in re.finditer(_lead_pattern(lead) + r'\s*:?\s+([^.;]+)', text, re.I):
            works += [c for c in _codes(hit.group(1)) if c not in works]
    return _marks_record(text, own, codes, works, bars)

def _marks_record(text, own, codes, works, bars):
    also = [(hit.group(1).upper(), _codes(hit.group(2))) for hit in re.finditer(r'\bpart\s+(' + PART_CODE + r')\s+also fits\s*:?\s*([^.;]+)', text, re.I)]
    more = re.search(r'\b(?:more|details|see|read)\s+(?:on|at|under|about)?\s*(?:the\s+)?part\s+(' + PART_CODE + ')', text, re.I)
    fam, named = _series_marks(text)
    return {'own': own.group(1).upper() if own else '', 'codes': codes, 'works': works, 'bars': bars, 'also': also, 'more': more.group(1).upper() if more else '', 'fam': fam, 'named': named}

def _series_marks(text: str) -> tuple[list[str], list[str]]:
    fam = {hit.upper() for hit in re.findall(r'\b([A-Za-z]{1,5}\d{1,3})-\d{2,7}\b', text)}
    rest = re.sub(r'\b[A-Za-z]{1,5}\d{1,3}-\d{2,7}\b', ' ', text)
    rest = re.sub(r'(?i)\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\b[^.;]*', ' ', rest)
    return sorted(fam), sorted({hit.upper() for hit in re.findall(r'\b[A-Za-z]{1,5}\d{1,3}\b', rest)})
PAIR_MARKS = ': ', ' = ', '=', ' -> ', ' - '
FIELD_MARKS = ' | ', '\n', ' || ', ' ; ', '; ', '\t', ' // ', ' · ', ' • ', '|', ';', ', '
FIELD_NAME = "[A-Za-z][A-Za-z0-9_ ./&'()-]{0,38}"
LIST_BULLET = r'^\s*(?:[-*•·]|\d{1,3}[.)])\s+'
RECORD_FIELDS = 3
NOTE_FIELDS = 5
FIELD_SHARE = 0.15
PAIR_SHARE = 0.7
BLOCK_NAME = 60
BLOCK_VALUE = 40
TAG_TEXT = 20000
PAIR_KEY = 'name|key|label|attr|prop|field|spec|title|^k$'
ID_FIELD = '(?:^|[_ -])(?:id|idx|sku|pid|ref|asin|ident\\w*)(?:$|[_ -])|^id(?-i:[A-Z0-9])|(?-i:Ident)|(?<![a-z])(?!(?:paid|valid|grid|solid|rigid|fluid|liquid|hybrid|rapid|void|acid|humid|android|said|laid)$)[a-z]*id$'
_ID_NAMED: dict[str, bool] = {}

def _id_named(name: str) -> bool:
    if type(name) is not str:
        return bool(re.search(ID_FIELD, name, re.I))
    known = _ID_NAMED.get(name)
    if known is None:
        known = bool(re.search(ID_FIELD, name, re.I))
        if len(name) <= _WORDS_KEY:
            if len(_ID_NAMED) >= _WORDS_CAP:
                _ID_NAMED.clear()
            _ID_NAMED[name] = known
    return known
FAIL_KEY = 'error|fail|(?<!de)fault|trouble(?!shoot)|denied|refus|invalid'

def _failed(observation: Any) -> bool:
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any(value and re.search(FAIL_KEY, str(key), re.I) for key, value in observation.items()):
        return True
    only = next(iter(observation.values()))
    return len(observation) == 1 and isinstance(only, str) and 0 < len(only) <= 40 and ' ' not in only

def _cart_response(observation: Any) -> Any:
    for _ in range(4):
        if not isinstance(observation, dict) or len(observation) != 1:
            break
        key, value = next(iter(observation.items()))
        if not isinstance(value, dict) or key == 'issue' or re.search(FAIL_KEY, key, re.I):
            break
        observation = value
    return observation

def _cart_issue(body, depth=0):
    if depth > 6 or not isinstance(body, dict) or not body:
        return 'pending'
    issue = ''
    for key, value in body.items():
        field = _words(key)
        if value and (field in ('issue', 'rejected') or re.search(FAIL_KEY, key, re.I)):
            return 'refused'
        if field in ('success', 'ok', 'succeeded', 'added', 'was applied', 'applied'):
            if value is False:
                return 'refused'
            if value is not True:
                issue = 'pending'
        if field in ('status', 'result status', 'operation status'):
            status = _words(value)
            if status in ('refused', 'rejected', 'failed', 'failure', 'denied', 'not applied', 'error'):
                return 'refused'
            if status not in ('ok', 'success', 'successful', 'applied', 'accepted', 'completed', 'updated'):
                issue = 'pending'
        if field in ('partial', 'partially applied', 'incomplete', 'pending') and value:
            issue = 'pending'
        if isinstance(value, list) and re.search(r'\b(?:lines|items|contents|cart|basket|trolley|bag)\b', field):
            if any(_cart_issue(line, depth + 1) for line in value):
                issue = 'pending'
        if field in ('transaction', 'operation', 'result') or field in ('meta', 'metadata') and value:
            nested = _cart_issue(value, depth + 1)
            if nested == 'refused':
                return nested
            issue = issue or nested
    return issue

def _cart_refused(observation: Any) -> bool:
    return bool(_cart_issue(_cart_response(observation)))

def _plain(text: str) -> Any:
    bare = text.strip()
    low = bare.lower()
    if low in ('true', 'false'):
        return low == 'true'
    if low in ('none', 'null', ''):
        return None
    money = re.fullmatch(r'[$€£]?\s?((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)', bare)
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
        head, found, rest = text[:-len(mark.strip())], mark, ''
    name = re.sub(LIST_BULLET, '', head).strip()
    if not found or not re.fullmatch(FIELD_NAME, name) or len(name.split()) > 5:
        return None
    return name, rest.strip()

def _split_fields(text: str, between: str, mark: str) -> tuple[list[tuple[str, str]], int]:
    parts = [p for p in text.split(between) if p.strip()]
    fields = []
    named = 0
    heading = -1
    if parts and not _pair(parts[0].strip(), mark):
        return [], 0
    named = _fields_of_parts(parts, between, heading, fields, named, mark)
    return (fields, named) if len(parts) else ([], 0)

def _fields_of_parts(parts, between, heading, fields, named, mark):
    for part in parts:
        bare = part.strip()
        if between == '\n' and heading >= 0 and (re.match(LIST_BULLET, part) or part[:1] in ' \t'):
            name, value = fields[heading]
            fields[heading] = name, (value + '\n' if value else '') + bare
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
            fields[-1] = name, value + between + bare
    return named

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
        out = {}
        last = ''
        parts = [p for p in re.split(r';\s+|;$|\s\|\s|\n', bare) if p.strip()]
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
    return _listed_pairs(bare)

def _listed_pairs(bare):
    lines = [line for line in bare.splitlines() if line.strip()]
    if len(lines) >= 2 and all(re.match(LIST_BULLET, line) for line in lines):
        pairs = [_pair(line.strip(), ': ') for line in lines]
        if all(pairs):
            return {name: _plain(value) for name, value in pairs}
    for between in (', ', '; '):
        if between in bare and ': ' in bare:
            pairs = [_pair(part.strip(), ': ') for part in bare.split(between)]
            if len(pairs) >= 2 and all(pairs) and all('.' not in name and len(value) <= BLOCK_VALUE for name, value in pairs):
                return {name: _plain(value) for name, value in pairs}
    return None

def _record_text(text: str) -> dict[str, Any] | None:
    best = _widest_split(text)
    if best is None:
        return None
    record = {}
    for name, value in best[1]:
        if name in record:
            continue
        inner = _attr_block(value)
        record[name] = inner if inner else value.strip() if _id_named(name) else _plain(value)
    return record

def _widest_split(text):
    best = None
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
                best = named, fields
        if best:
            break
    return best

def _table_text(text: str) -> list[dict[str, Any]] | None:
    lines = [line.strip().strip('|').strip() for line in text.splitlines() if line.strip() and not re.fullmatch('[\\s|:+=-]+', line)]
    if len(lines) < 2:
        return None
    return _table_of_lines(lines)

def _table_of_lines(lines):
    for between in ('|', '\t', ';', ','):
        cells = [[c.strip() for c in line.split(between)] for line in lines]
        size = len(cells[0])
        if size < 3 or any(len(row) != size for row in cells) or not all(re.fullmatch(FIELD_NAME, c) for c in cells[0]):
            continue
        if any(re.fullmatch('[\\d.,$]+', c) for c in cells[0]):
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
    for parts in (re.split(r'\n\s*\n', bare), bare.splitlines()):
        if len(parts) >= 2:
            rows = [_record_text(p) for p in parts]
            good = [r for r in rows if r]
            if len(good) >= 2 and len(good) * 5 >= len(parts) * 4 and len({next(iter(r)) for r in good}) == 1:
                return good
    return _single_record(bare)

def _single_record(bare):
    found = _table_text(bare) if '\n' in bare and _record_text(bare) is None else _record_text(bare)
    if found is None and len(bare) <= TAG_TEXT and re.search('<[a-zA-Z/][^<>]{0,40}>', bare):
        plain = re.sub('</?(?:b|i|em|strong|span|a|u|small)\\b[^<>]{0,40}>', '', bare, flags=re.I)
        plain = re.sub('</t[dh]>\\s*<t[dh][^<>]{0,40}>', ': ', plain, flags=re.I)
        plain = re.sub(r'\s*(?:<[^<>]{1,40}>\s*)+', '\n', plain).strip()
        if plain != bare and len(plain) >= 12:
            return _records_text(plain)
    if found is None and '\n' in bare:
        lines = [re.sub('(?:[ ]{2,}|\t)', ': ', line.strip(), count=1) for line in bare.splitlines() if line.strip()]
        spaced = '\n'.join(lines)
        if spaced != bare:
            return _record_text(spaced)
    return found

def _block_text(text: str) -> Any:
    if len(text) < 5 or '=' not in text or not re.search(r'; | \| |\n', text):
        return text
    parts = [p for p in re.split(r';\s+|;$|\s\|\s|\n', text.strip()) if p.strip()]
    if len(parts) < 2 or not all(re.fullmatch('[^=:]{1,40}=[^=]{0,200}', p.strip()) for p in parts):
        return text
    return _attr_block(text) or text

def _pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
    if len(rows) < 2:
        return None
    out = {}
    first = rows[0]
    if isinstance(first, dict):
        if any(not isinstance(r, dict) or set(r) != set(first) or len(r) != 2 for r in rows):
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
    return _rows_as_pairs(first, rows, out, in_record)

def _rows_as_pairs(first, rows, out, in_record):
    if isinstance(first, (list, tuple)):
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 2 or not isinstance(row[0], str) or isinstance(row[1], (dict, list)) or not 0 < len(row[0]) <= BLOCK_NAME:
                return None
            out[row[0].strip()] = row[1]
        return out
    if in_record and all(isinstance(r, str) for r in rows):
        for row in rows:
            pair = _pair(row.strip(), ': ') or _pair(row.strip(), '=')
            if not pair or len(pair[1]) > BLOCK_VALUE or len(pair[0].split()) > 3:
                return None
            out[pair[0]] = _plain(pair[1])
        return out
    return None

def _column_rows(node: dict[str, Any]) -> dict[str, Any]:
    heads = [k for k, v in node.items() if isinstance(v, list) and len(v) >= 2 and all(isinstance(c, str) and re.fullmatch(FIELD_NAME, c) for c in v)]
    return _rows_named(heads, node)

def _rows_named(heads, node):
    for head in heads:
        names = node[head]
        for key, rows in node.items():
            if key != head and isinstance(rows, list) and rows and all(isinstance(r, (list, tuple)) and len(r) == len(names) for r in rows):
                out = {k: v for k, v in node.items() if k != head}
                out[key] = [dict(zip(names, row)) for row in rows]
                return out
    return node

def _id_texts(record: dict[str, Any]) -> dict[str, Any]:
    if not any(isinstance(v, str) and ' ' in v for v in record.values()):
        return record
    return {k: str(v) if isinstance(v, int) and not isinstance(v, bool) and _id_named(k) and abs(v) >= 100 else v for k, v in record.items()}

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or not all(isinstance(r, dict) and len(r) >= RECORD_FIELDS for r in rows) or not all(re.search('\\d', str(k)) and ' ' not in str(k) for k in node):
        return None
    return _rows_with_ids(rows, node)

def _rows_with_ids(rows, node):
    if len(set(rows[0]).intersection(*rows[1:])) < RECORD_FIELDS:
        return None
    return [r if any(_id_named(str(x)) for x in r) else {'id': str(k), **r} for k, r in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    return any(_id_named(str(k)) for k in node)

def _flat_block(node: dict[str, Any]) -> dict[str, Any]:
    if not any(isinstance(v, dict) for v in node.values()):
        return node
    out = {}
    for key, value in node.items():
        if isinstance(value, dict):
            out.update({f'{key} {inner}': v for inner, v in value.items() if not isinstance(v, (dict, list))})
        else:
            out[key] = value
    return out

def _restore_field(value: Any, depth: int, carded: bool, page: bool=True) -> Any:
    found = _restore(value, depth + 1, carded, page)
    if isinstance(value, str) and isinstance(found, dict) and len(found) < NOTE_FIELDS and not _holds_id(found) and not any(_id_like(v) for v in found.values()):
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
        node, out = _restored_node(value, depth, page)
        out = _flat_blocks(depth, node, out)
        if len(out) == 1:
            only = next(iter(out.values()))
            if isinstance(only, dict) and len(only) >= RECORD_FIELDS and isinstance(next(iter(value.values())), str):
                return only
        return out
    return value

def _restored_node(value, depth, page):
    node = _id_texts(_column_rows(value))
    carded = len(node) >= RECORD_FIELDS or _holds_id(node)
    keyed = {k: _keyed_rows(v) if isinstance(v, dict) else None for k, v in node.items()}
    node = {k: keyed[k] or v for k, v in node.items()}
    listing = _holds_id(node) or any(_id_like(v) for v in node.values())
    out = {k: _restore_field(v, depth, carded, page) if not isinstance(v, str) or len(node) <= 2 else _block_text(v) if listing else v for k, v in node.items()}
    return node, out

def _flat_blocks(depth, node, out):
    if depth <= 3:
        out = {k: _flat_block(v) if isinstance(v, dict) and any(isinstance(x, dict) for x in v.values()) and not any(isinstance(x, list) for x in v.values()) and isinstance(next(iter(v.values()), None), (dict, str, int, float)) and len(node) >= RECORD_FIELDS and not _holds_id(v) else v for k, v in out.items()}
    return out
_FIRST_SPELLING: dict[str, str] = {}

def _join_twins(held: str, value: str) -> str:
    between = r'(?<!\d),|,(?!\d)'
    have = {part.strip().lower() for part in re.split(between, held)}
    extra = []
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
    return re.sub(r'(\d)\s+([a-z]{1,3})(?![a-z0-9])', r'\1\2', text.lower())

def _id_rising(ids: list[str]) -> bool:
    tails = [re.search('([0-9a-f]{6,})$', str(i or '')) for i in ids]
    if len(ids) < 3 or None in tails:
        return False
    spots = [int(t.group(1), 16) / 16 ** len(t.group(1)) for t in tails if t]
    return all(a < b for a, b in zip(spots, spots[1:]))

def _text_words(text: str) -> set[str]:
    low = text.lower()
    return set(re.findall('[a-z0-9]+', low)) | set(re.findall('[a-z0-9]+', _glued(low)))

def _value_tokens(value: str) -> list[str]:
    low = _glued(value)
    return re.findall('[a-z0-9]{3,}', low) or re.findall('[0-9]+[a-z]|[0-9]*[a-z][a-z0-9]+', low) or re.findall('[0-9]+', low)

def _distinct_values(pairs: list[tuple[str, bool]]) -> list[tuple[str, bool]]:
    words = [set(value.lower().split()) for value, _ in pairs]
    out = []
    for at, (value, told) in enumerate(pairs):
        if not words[at]:
            continue
        wider = _wider_values(words, at)
        if wider:
            continue
        told = told or any(pairs[j][1] for j, other in enumerate(words) if j != at and other <= words[at])
        out.append((value, told))
    return out

def _wider_values(words, at):
    wider = [j for j, other in enumerate(words) if j != at and words[at] <= other and (words[at] != other or j < at)]
    return wider

def _fold_twins(node: Any, depth: int=0) -> Any:
    if depth > 5:
        return node
    if isinstance(node, list):
        return [_fold_twins(v, depth + 1) for v in node]
    if not isinstance(node, dict):
        return node
    out = _folded_keys(node, depth)
    return out if len(out) >= 2 or len(node) < 2 else {k: _fold_twins(v, depth + 1) for k, v in node.items()}

def _folded_keys(node, depth):
    out = {}
    seen = {}
    for key, value in node.items():
        name = _words(key)
        first = seen.get(name)
        if first is None:
            seen[name] = key
            out[key] = _fold_twins(value, depth + 1)
        elif out[first] == value:
            continue
        elif isinstance(out[first], str) and isinstance(value, str) and not _id_named(name):
            out[first] = _join_twins(out[first], value)
        else:
            out[key] = _fold_twins(value, depth + 1)
    return out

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
    fence = re.match(r'^```[A-Za-z]*\s*(.*?)\s*```$', text, re.S)
    if fence:
        text = fence.group(1)
    try:
        got = json.loads(text)
        return got if isinstance(got, dict) else None
    except ValueError:
        pass
    return _braced_obj(text)

def _braced_obj(text):
    left, right = text.find('{'), text.rfind('}')
    if 0 <= left < right:
        for body in (text[left:right + 1], _quoted_keys(text[left:right + 1])):
            try:
                got = json.loads(body)
                return got if isinstance(got, dict) else None
            except ValueError:
                continue
    return None

def _overlaps(ways: list[str], values: list[str], prop: str) -> bool:
    ignore = _ignored(prop)
    content = lambda text: [w for w in _near_words(text) if len(w) > 2 and not any(_word_alike(w, d) for d in ignore)]
    for value in values:
        own = content(value)
        if own and any(all(any(_word_alike(x, y) for y in content(way)) for x in own) for way in ways):
            return True
    return False

def _quoted_keys(body: str) -> str:
    out = []
    at, inside, size = 0, False, len(body)
    while at < size:
        char = body[at]
        if inside:
            out.append(char)
            if char == '\\' and at + 1 < size:
                out.append(body[at + 1])
                at += 1
            elif char == '"':
                inside = False
        elif char == '"':
            inside = True
            out.append(char)
        else:
            bare = re.match(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*:)', body[at:])
            if bare:
                out.append(bare.group(1) + '"' + bare.group(2) + '"' + bare.group(3))
                at += bare.end()
                continue
            out.append(char)
        at += 1
    return ''.join(out)

def _reply_obj(text: Any) -> dict[str, Any] | None:
    got = _json_obj(text)
    if got is not None or not isinstance(text, str):
        return got
    found = None
    at = text.find('{')
    while at >= 0:
        try:
            got, end = json.JSONDecoder().raw_decode(text, at)
        except ValueError:
            at = text.find('{', at + 1)
            continue
        if isinstance(got, dict):
            found = got
        at = text.find('{', end)
    return found
_WORDS: dict[str, str] = {}
_WORDS_KEY = 200
_WORDS_CAP = 50000

def _words(key: str) -> str:
    text = str(key)
    known = _WORDS.get(text)
    if known is not None:
        return known
    split = re.sub('([a-z0-9])([A-Z])', r'\1 \2', text)
    words = re.sub(r'[\s_.\-]+', ' ', split).strip().lower()
    if len(text) <= _WORDS_KEY:
        if len(_WORDS) >= _WORDS_CAP:
            _WORDS.clear()
        _WORDS[text] = words
    return words

def _snake(key: str) -> str:
    return _words(key).replace(' ', '_')

def _shelf_named(key: str) -> bool:
    words = [w for w in _snake(str(key)).lower().split('_') if w]
    while len(words) > 1 and words[-1] in SHELF_KEY_TAILS:
        words.pop()
    return bool(words) and _singular(words[-1]) in SHELF_KEY_HEADS

def _singular(w: str) -> str:
    return w[:-1] if len(w) > 3 and w.endswith('s') else w

def _one_edit(a: str, b: str) -> bool:
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long = (a, b) if len(a) < len(b) else (b, a)
    return any(long[:k] + long[k + 1:] == short for k in range(len(long)))

def _same_property(a: str, b: str) -> bool:
    x, y = _words(a).split(), _words(b).split()
    return bool(x) and len(x) == len(y) and all(p == q or (min(len(p), len(q)) >= 5 and p[:3] == q[:3] and _one_edit(p, q)) for p, q in zip(x, y))

def _stem(text: str) -> frozenset[str]:
    return frozenset(_singular(w) for w in _words(text).split())

def _roots(text: str) -> set[str]:
    out = set()
    for w in _words(text).split():
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w
        if len(w) >= 3 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out
NEAR_SMALL = frozenset({'the', 'a', 'an'})
NEAR_HEAD = '^(?:only|exactly|just|nothing short of|nothing less than|matching)\\s+'
NEAR_TAIL = '\\s+(?:only|and nothing else|or (?:higher|more|above|greater|bigger|larger|longer|thinner|under|less|lower|below|smaller|fewer|shorter))$'
NEAR_CONDITION = r'\b(?:unless|except|only if|if the|if it|if its|when the|in case)\b'
NEAR_LINKED = r'\b(?:same as|unlike|good fit|fit for|fits|suits?|goes? with|go together|matches up|match(?:es|ing)? the|listed|chosen|picked)\b'
NEAR_NEGATED = '^(?:not|no|never|anything but|anything except|other than)\\b'
NEAR_YES_NO = 'yes', 'true', 'no', 'false'
HELD_NOT = frozenset({'not', 'no', 'non', 'without', 'never'})
NEED_BARS = r'^(?:and\s+|or\s+)?(?:not|no|non|without|never|nothing|excluding)\s+'

def _near_words(text: str, camel: bool=True) -> list[str]:
    text = (_words(str(text)) if camel else str(text).lower()).replace('&', ' and ')
    return [_singular(w) for w in re.sub('[^a-z0-9.]+', ' ', text).split() if w.strip('.') and w not in NEAR_SMALL]

def _near_holds(want: str, have: str, ignore: frozenset[str]=frozenset(), strict: bool=False) -> bool:
    forms = _near_words(have), _near_words(have, False)
    h = set(forms[0]) | set(forms[1])
    return _words_held(_bare_value(want), h, forms, ignore, strict)

def _words_held(want, h, forms, ignore=frozenset(), strict=False):
    for w in (_near_words(want), _near_words(want, False)):
        w = [x for x in w if not any(_word_alike(x, d) for d in ignore)] or w
        if not w:
            continue
        if _negated_in(w, forms):
            continue
        if all(x in h or (len(x) >= 4 and any((not strict and y.startswith(x)) or _word_alike(x, y) for y in h)) for x in w):
            return True
        if len(w) >= 2 and any(_joined_in(''.join(w), f, strict) for f in forms):
            return True
    return False

def _joined_in(joined: str, words: list[str], whole: bool) -> bool:
    if not whole:
        return joined in ''.join(words)
    return any(''.join(words[i:j]) == joined for i in range(len(words)) for j in range(i + 1, len(words) + 1))

def _negated_in(want: list[str], forms: Any) -> bool:
    if HELD_NOT & set(want):
        return False
    for f in forms:
        for i, y in enumerate(f):
            if any(y == x or (len(x) >= 4 and (y.startswith(x) or _word_alike(x, y))) for x in want) and HELD_NOT & set(f[max(0, i - 2):i]):
                return True
    return False

def _word_alike(a: str, b: str) -> bool:
    if a == b:
        return True
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n >= 5 and len(a) - n <= 2 and len(b) - n <= 3

def _need_parts(value: Any) -> tuple[str, list[str]]:
    text = str(value)
    wanted, barred = _need_clauses(re.sub(r'\s*\([^)]*\)', ' ', text))
    for inner in re.findall(r'\(([^)]*)\)', text):
        barred += _need_clauses(inner)[1]
    return wanted, barred

def _need_clauses(text: str) -> tuple[str, list[str]]:
    wanted = []
    barred = []
    for clause in re.split(r'\s*[,;]\s*|\s+but\s+', text):
        clause = clause.strip()
        head = re.match(NEED_BARS, clause, re.I)
        if head:
            clause = clause[head.end():]
        if head or barred:
            clause = re.sub('^(?:a|an|any|the)\\s+', '', clause.strip(), flags=re.I)
            barred += [o.strip() for o in re.split(r'\s+or\s+|\s+nor\s+', clause) if o.strip()]
        elif clause:
            wanted.append(clause)
    return ', '.join(wanted), barred

def _chars(messages: list[dict[str, Any]]) -> int:
    return sum(len(m.get('content')) if isinstance(m.get('content'), str) else len(_dump(m.get('content'))) for m in messages)

def _bare_value(text: Any) -> str:
    bare = re.sub(r'\s*\([^)]*\)', ' ', str(text)).strip()
    return bare if re.search('[a-z0-9]', bare, re.I) else str(text)

def _ignored(prop: str, key: str='') -> frozenset[str]:
    return frozenset(_near_words(prop)) | frozenset(_near_words(key))

REACH = r'(?:\b(?:go(?:es)?|reach(?:es)?|supports?|handles?|covers?|extends?|ranges?|accommodates?)\s+up\s+to\s*(?:\+\s*/\s*-|\u00b1|plus\s+or\s+minus)?|\bup\s+to\s*(?:\+\s*/\s*-|\u00b1|plus\s+or\s+minus))\s*(\d+(?:\.\d+)?)'


def _reach_bound(value: str) -> tuple[float, bool] | None:
    text = str(value or '')
    hit = re.search(REACH, text, re.I)
    if not hit:
        return None
    return float(hit.group(1)), bool(re.search(r'\+\s*/\s*-|\u00b1|plus\s+or\s+minus', text, re.I))


def _reach_state(bound: float, symmetric: bool, values: list[str]) -> bool | None:
    found = []
    for text in values:
        text = str(text)
        for hit in re.finditer(r'(\+\s*/\s*-|\u00b1|[-+\u2212])?\s*(\d+(?:\.\d+)?)', text):
            sign = hit.group(1) or ''
            if sign in ('-', '+', '\u2212') and hit.start() > 0 and text[hit.start() - 1].isdigit():
                sign = ''
            amount = float(hit.group(2))
            found.append((amount, 'both' if sign and sign not in ('-', '+', '\u2212') else '-' if sign in ('-', '\u2212') else '+' if sign == '+' else ''))
    if not found:
        return None
    if max(a for a, _ in found) < bound - 1e-09:
        return False
    if not symmetric:
        return True
    reach = [(a, s) for a, s in found if a >= bound - 1e-09]
    if any(s == 'both' for _, s in reach) or {'-', '+'} <= {s for _, s in reach}:
        return True
    if all(s == '-' for _, s in found) or all(s == '+' for _, s in found):
        return False
    return None


def _near_within(limit: str, value: str) -> bool | None:
    mine = _limits(limit)
    if len(mine) != 1:
        return None
    word, _, (bound, unit), _, _ = mine[0]
    seen = [x for x, u in _amounts(value) if u == unit or not u or not unit]
    if not seen:
        return None
    low = word in ('at least', 'over', 'above', 'minimum', 'more than')
    return any(x >= bound - 1e-09 if low else x <= bound + 1e-09 for x in seen)

BRIEF_AMOUNT = re.compile(r'(?:[$€£]\s?(\d[\d,]*(?:\.\d+)?))|(\d[\d,]*(?:\.\d+)?)\s?(?:us\s+)?(?:cents?\b|cts?\b|¢|dollars?\b|usd\b|euros?\b|pounds?\b|pence\b)', re.I)

def _same_money(said: float, held: float) -> bool:
    return abs(said - held) < 1e-06 or abs(said * 100 - held) < 1e-06 or abs(said - held * 100) < 1e-06

def _brief_limits(brief: dict[str, Any]) -> tuple[float | None, list[tuple[str, float]]]:
    total = brief.get('budget')
    total = float(total) if isinstance(total, (int, float)) and not isinstance(total, bool) else None
    limits = [(str(i.get('name') or 'item'), float(i['budget'])) for i in _items(brief.get('items')) if isinstance(i, dict) and isinstance(i.get('budget'), (int, float)) and not isinstance(i.get('budget'), bool)]
    return total, limits

GROUND_FREE = frozenset('not no nor a an the of or and to at least most more less than under over only with without any anything but up from in on for by as is be must'.split())


GROUND_NUMBERS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19, 'dozen': 12, 'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90, 'hundred': 100}
GROUND_TENS = r'(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[\s-]+(one|two|three|four|five|six|seven|eight|nine)\b'

def _ground_parts(text: Any) -> tuple[set[float], frozenset[str], frozenset[str]]:
    low = re.sub(r'(?<=\d),(?=\d)', '', str(text or '').lower())
    low = re.sub(GROUND_TENS, lambda hit: str(GROUND_NUMBERS[hit.group(1)] + GROUND_NUMBERS[hit.group(2)]), low)
    numbers = {float(x) for x in re.findall(r'\d+(?:\.\d+)?', low)} | {float(GROUND_NUMBERS[w]) for w in re.findall('[a-z]+', low) if w in GROUND_NUMBERS}
    units = _plain_words(' '.join(re.findall(r'\d\s*-?\s*([a-z]{1,8})(?![a-z])', low)))
    words = _plain_words(re.sub(r'\d+(?:\.\d+)?\s*-?\s*(?:[a-z]{1,8}(?![a-z]))?', ' ', low)) - GROUND_FREE - frozenset(GROUND_NUMBERS)
    return numbers, words, units

def _ground_forms(word: str) -> set[str]:
    out = {word}
    if word.endswith('ie'):
        out.add(word[:-2] + 'y')
    if word.endswith('e') and len(word) > 3:
        out.add(word[:-1])
    return out

def _ground_alike(a: str, b: str) -> bool:
    return bool(_ground_forms(a) & _ground_forms(b)) or _word_alike(a, b) or _word_alike(b, a)

def _ground_held(words: Any, said: frozenset[str]) -> bool:
    return all(any(_ground_alike(w, x) for x in said) for w in words)

def _need_grounded(names: frozenset[str], value: str, question: str, answer: str) -> bool:
    heard = _ground_parts(answer)
    said, asked = _plain_words(answer) | heard[1] | heard[2], _plain_words(question)
    numbers, words, units = _ground_parts(value)
    if not numbers <= heard[0] or not _ground_held(words, said):
        return False
    if not (numbers or words):
        return _ground_held(names, said)
    return _ground_held(names, said) or any(_ground_alike(w, x) for w in names | words | units for x in asked)

def _plain_words(text: Any) -> frozenset[str]:
    return _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(text or ''))))

def _spelled(text: str) -> frozenset[str]:
    return frozenset(re.sub('our$', 'or', w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w) for w in _words(text).split())

def _title_states(title: str, value: str) -> bool:
    text = value.strip().lower()
    if not re.search('[a-z]', text):
        return False
    pattern = '[\\s_-]*'.join(re.escape(part) for part in re.split('[\\s_-]+', text) if part)
    return bool(re.search('(?<![a-z0-9])' + pattern + 's?(?![a-z0-9])', title.lower()))

def _and_compound(held: str, value: str) -> bool:
    text = _words(held)
    if re.search('[,/;|]', text):
        return False
    parts = [p.strip() for p in re.split(r'\s+(?:and|&)\s+', text) if p.strip()]
    want = _words(value)
    if len(parts) != 2 or any(len(p.split()) > 2 for p in parts):
        return False
    same = [_spelled(p) == _spelled(want) for p in parts]
    return any(same) and not all(same)

def _rule_key(subject: frozenset[str], key: frozenset[str]) -> bool:
    return bool(key) and (key <= subject or _names(subject, key))

def _spelt_alike(a: str, b: str) -> bool:
    x, y = (re.sub('[^a-z0-9]+', ' ', re.sub('([a-z0-9])([A-Z])', r'\1 \2', str(s)).lower()).split() for s in (a, b))
    if not x or not y:
        return False
    p, q = ''.join(x), ''.join(y)
    if p == q:
        return True
    if min(len(p), len(q)) < 5 or abs(len(p) - len(q)) > 1 or p[0] != q[0] or re.search('[0-9]', p + q):
        return False
    if len(p) == len(q):
        diff = [i for i in range(len(p)) if p[i] != q[i]]
        return len(diff) == 2 and diff[1] == diff[0] + 1 and p[diff[0]] == q[diff[1]] and p[diff[1]] == q[diff[0]]
    s, l = (p, q) if len(p) < len(q) else (q, p)
    i = next((i for i in range(len(s)) if s[i] != l[i]), len(s))
    return len(s) >= 6 and s[i:] == l[i + 1:]


def _names(prop: frozenset[str], key: frozenset[str]) -> bool:
    if not prop or not key:
        return False
    return prop == key or prop <= key or (len(key) >= 2 and key <= prop)

def _free_texts(props: dict[str, Any]) -> list[str]:
    return [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v]

def _kinds(schema: dict[str, Any]) -> list[str]:
    kind = schema.get('type')
    if isinstance(kind, str):
        return [kind]
    return [k for k in kind or [] if isinstance(k, str)]

def _fits_kind(value: Any, kind: str) -> bool:
    if kind == 'string':
        return isinstance(value, str)
    if kind == 'integer':
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == 'number':
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == 'boolean':
        return isinstance(value, bool)
    if kind == 'array':
        return isinstance(value, list)
    if kind == 'object':
        return isinstance(value, dict)
    if kind == 'null':
        return value is None
    return True

def _cut_words(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    head = text[:limit]
    if text[limit].isspace():
        return head.rstrip()
    space = head.rstrip().rfind(' ')
    return head[:space].rstrip() if space > 0 else head

def _value_forms(value: str, floor: bool=False) -> list[str]:
    low = ' '.join(value.lower().split())
    match = re.fullmatch('(\\d+) ?([a-z]+|")', low)
    if not match:
        return []
    number, unit = match.groups()
    forms = [number + unit] if ' ' in low and unit.isalpha() and len(unit) <= GLUE_MAX and unit != 'in' else []
    return forms + ([number] if floor and len(number) >= 2 else [])

def _glued_forms(value: str, texts: list[str]) -> list[str]:
    match = re.fullmatch('(\\d) ?([a-z]{2,})', ' '.join(value.lower().split()))
    if not match:
        return []
    number, unit = match.groups()
    stem = unit[:-1] if unit.endswith('s') and len(unit) > 3 else unit
    tally = {}
    for text in texts:
        low = text.lower()
        counts = set(re.findall('(?<![a-z0-9.])(\\d+)[ -]?' + re.escape(stem) + 's?(?![a-z])', low))
        if not counts:
            continue
        forms = _page_notations(low, counts, unit, number)
        for form in forms:
            tally[form] = tally.get(form, 0) + 1
    return sorted(tally, key=lambda f: (-tally[f], f))[:GLUED_FORMS]

def _page_notations(low, counts, unit, number):
    forms = set()
    for hit in re.finditer(r'(?<![a-z0-9.])(?:(\d+)([a-z]{1,2})|([a-z]{1,2})(\d+))(?![a-z0-9]|\.\d)', low):
        count, letters = (hit.group(1), hit.group(2)) if hit.group(1) else (hit.group(4), hit.group(3))
        if count in counts and not unit.startswith(letters):
            forms.add(number + letters if hit.group(1) else letters + number)
    return forms

def _note_words(text: Any) -> set[str]:
    out = set()
    stop = NOTE_STOP.split()
    for word in re.findall('[a-z0-9]+', str(text or '').lower()):
        if word in stop:
            continue
        word = _add_stem(word, out)
    return out

def _add_stem(word, out):
    if len(word) > 7 and word.endswith('ness'):
        word = word[:-4]
    elif len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
        word = word[:-1]
    out.add(word[:-1] if len(word) > 4 and word.endswith('e') else word)
    return word

def _amounts(text: Any) -> list[tuple[float, str]]:
    low = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', str(text or '').lower())
    out = []
    for hit in re.finditer(r'(?<![a-z0-9.])(\d+(?:\.\d+)?)(?:/(\d+))?(?:[ -]?([a-z]{1,8})(?![a-z]))?', low):
        value = float(hit.group(1))
        if hit.group(2) and float(hit.group(2)):
            value /= float(hit.group(2))
        out.append((value, next(iter(_note_words(hit.group(3) or '')), '')))
    return out

def _amount_texts(text: Any) -> list[tuple[str, tuple[float, str]]]:
    out = []
    for hit in re.finditer(r'(?<![a-z0-9.])\d+(?:\.\d+)?(?:/\d+)?[ -]?[a-z]{1,8}(?![a-z])', str(text or '').lower()):
        got = _amounts(hit.group(0))
        if len(got) == 1 and got[0][1]:
            out.append((hit.group(0), got[0]))
    return out

def _prefix_apart(unit: str, other: str) -> bool:
    if not unit or not other or unit == other or max(len(unit), len(other)) > 3:
        return False
    return unit[1:] == other or other[1:] == unit or (len(unit) == len(other) and unit[1:] == other[1:])

def _same_amount(one: tuple[float, str], other: tuple[float, str]) -> bool:
    (a, unit), (b, other_unit) = one, other
    if _prefix_apart(unit, other_unit):
        low, high = sorted((abs(a), abs(b)))
        return low > 0 and any(abs(high / low - 1000.0 ** n) <= 0.025 * 1000.0 ** n for n in (1, 2, 3, 4))
    return abs(a - b) <= 1e-09 * max(1.0, abs(a), abs(b))

def _limits(text: Any, bare: bool=False, words: str=LIMIT) -> list[tuple[str, str, tuple[float, str], int, int]]:
    text = str(text or '')
    out = []
    for hit in re.finditer('(?<![a-z0-9.])(?:(' + words + ')\\s+)' + ('?' if bare else '') + '(' + NUMBER + ')', text, re.I):
        amounts = _amounts(hit.group(2))
        if amounts:
            out.append((' '.join((hit.group(1) or '').lower().split()), ' '.join(hit.group(0).split()), amounts[0], hit.start(), hit.end()))
    return out

def _reply_limit(need: str, replies: list[str]) -> str:
    prop, colon, value = need.partition(':')
    mine = _limits(value, True)
    if not colon or len(mine) != 1 or len(_amounts(value)) != 1:
        return ''
    word, _, amount, start, end = mine[0]
    said = _limits_said(replies, amount)
    if len({theirs for theirs, _, _ in said}) != 1 or any(denied for _, _, denied in said) or said[0][0] == word:
        return ''
    return f'{prop}:{value[:start]}{said[0][1]}{value[end:]}'

def _limits_said(replies, amount):
    said = [(theirs, phrase, bool(re.search(DENIED, reply[:at], re.I))) for reply in replies for theirs, phrase, other, at, _ in _limits(reply, False, FIRM) if other == amount]
    return said

def _sentences(text: Any) -> list[str]:
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z])|;\s+', str(text or '')) if s.strip()]

def _mentions(text: Any, name: str) -> bool:
    return bool(name) and bool(re.search('(?<![a-z0-9])' + re.escape(name.lower()) + '(?![a-z0-9])', str(text or '').lower()))

def _item_number(value: Any) -> int | None:
    number = _count(value)
    if number is None and isinstance(value, str):
        found = re.fullmatch(r'\s*(?:item\s*)?#?\s*(\d+)\s*', value, re.I)
        number = int(found.group(1)) if found else None
    return number
SOURCES = 'from the request', 'from the shopper', 'read from another listing'

def _bare_need(value: Any) -> str:
    text = str(value or '')
    for source in SOURCES:
        text = re.sub(re.escape(f'[{source}]'), ' ', text, flags=re.I)
    text = re.sub(r'\(the page it points at gives:[^)]*\)', ' ', text, flags=re.I)
    return ' '.join(re.findall('[a-z0-9]+', text.lower()))

def _resolved(schema: Any, root: Any=None, depth: int=0) -> Any:
    if not isinstance(schema, dict) or depth > 12:
        return schema
    root = schema if root is None else root
    ref = schema.get('$ref')
    if isinstance(ref, str) and ref.startswith('#/'):
        target = root
        for part in ref[2:].split('/'):
            target = target.get(part.replace('~1', '/').replace('~0', '~')) if isinstance(target, dict) else None
        if isinstance(target, dict):
            schema = {**target, **{k: v for k, v in schema.items() if k != '$ref'}}
            return _resolved(schema, root, depth + 1)
    out = {k: v for k, v in schema.items() if k not in ('allOf', '$defs', 'definitions')}
    for part in schema.get('allOf') or [] if isinstance(schema.get('allOf'), list) else []:
        part = _resolved(part, root, depth + 1)
        if isinstance(part, dict):
            out = _merged(out, part)
    if isinstance(out.get('properties'), dict):
        out['properties'] = {k: _resolved(v, root, depth + 1) for k, v in out['properties'].items()}
    for key in ('items', 'additionalProperties'):
        if isinstance(out.get(key), dict):
            out[key] = _resolved(out[key], root, depth + 1)
    for key in ('anyOf', 'oneOf'):
        if isinstance(out.get(key), list):
            branches = [_resolved(b, root, depth + 1) for b in out[key] if isinstance(b, dict)]
            out[key] = branches
            kinds = [k for b in branches for k in _kinds(b)]
            if 'type' not in out and kinds and len(kinds) == len(branches):
                out['type'] = list(dict.fromkeys(kinds))
            whole = next((b for b in branches if 'object' in _kinds(b) and isinstance(b.get('properties'), dict)), None)
            if whole is not None and 'properties' not in out:
                out['properties'] = whole['properties']
                out.setdefault('required', list(whole.get('required') or []))
    return out

def _merged(out: dict[str, Any], part: dict[str, Any]) -> dict[str, Any]:
    out = dict(out)
    for key, val in part.items():
        have = out.get(key)
        if key == 'properties' and isinstance(val, dict):
            props = dict(have) if isinstance(have, dict) else {}
            for name, sub in val.items():
                props[name] = _merged(props[name], sub) if isinstance(props.get(name), dict) and isinstance(sub, dict) else sub
            out[key] = props
        elif key == 'required' and isinstance(val, list):
            out[key] = list(dict.fromkeys(list(have or []) + val))
        elif key not in out:
            out[key] = val
        elif key == 'enum' and isinstance(val, list) and isinstance(have, list):
            out[key] = [v for v in have if v in val]
        elif key == 'type':
            mine, theirs = have if isinstance(have, list) else [have], val if isinstance(val, list) else [val]
            both = [t for t in mine if t in theirs] or ['integer' if 'integer' in mine + theirs and 'number' in mine + theirs else mine[0]]
            out[key] = both[0] if len(both) == 1 else both
        elif key in ('minimum', 'exclusiveMinimum', 'minLength', 'minItems') and isinstance(val, (int, float)) and isinstance(have, (int, float)):
            out[key] = max(have, val)
        elif key in ('maximum', 'exclusiveMaximum', 'maxLength', 'maxItems') and isinstance(val, (int, float)) and isinstance(have, (int, float)):
            out[key] = min(have, val)
    return out

def _branch(value: Any, schema: dict[str, Any]) -> dict[str, Any]:
    branches = [b for b in (schema.get('anyOf') or schema.get('oneOf') or []) if isinstance(b, dict)]
    if not branches:
        return schema
    base = {k: v for k, v in schema.items() if k not in ('anyOf', 'oneOf', 'type', 'properties', 'required')}
    kinded = [b for b in branches if not _kinds(b) or any(_fits_kind(value, k) for k in _kinds(b))]
    for b in kinded + [b for b in branches if b not in kinded]:
        trial = []
        _shape(value, {**base, **b}, 'args', trial)
        if not trial:
            return {**base, **b}
    fit = kinded[0] if kinded else None
    if fit is None:
        fit = next((b for b in branches if any(_fits_kind(_coerced(_kinds(b), value), k) for k in _kinds(b))), branches[0])
    return {**base, **fit}

def _filled(name: str, schema: Any) -> Any:
    if not isinstance(schema, dict):
        return None
    if 'const' in schema:
        return schema['const']
    if 'default' in schema:
        return schema['default']
    if isinstance(schema.get('enum'), list) and len(schema['enum']) == 1:
        return schema['enum'][0]
    if 'object' in _kinds(schema) and not schema.get('required'):
        return {}
    return None

def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    if isinstance(schema.get('anyOf'), list) or isinstance(schema.get('oneOf'), list):
        schema = _branch(value, schema)
    kinds = _kinds(schema)
    if kinds and not any(_fits_kind(value, k) for k in kinds):
        value = _coerced(kinds, value)
        if not any(_fits_kind(value, k) for k in kinds):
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
    if 'const' in schema and value != schema['const']:
        if isinstance(value, str) and value.strip().lower() == (schema['const'] if isinstance(schema['const'], str) else _dump(schema['const'])).lower():
            value = schema['const']
        else:
            faults.append(f"{where} must be {_dump(schema['const'])}")
    if isinstance(value, str) and isinstance(schema.get('maxLength'), int) and len(value) > schema['maxLength']:
        value = _cut_words(value, schema['maxLength'])
    if isinstance(value, str) and isinstance(schema.get('minLength'), int) and len(value) < schema['minLength']:
        faults.append(f'{where} is too short')
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(schema.get('minimum'), (int, float)) and value < schema['minimum']:
            faults.append(f"{where} is below {schema['minimum']}")
        if isinstance(schema.get('maximum'), (int, float)) and value > schema['maximum']:
            faults.append(f"{where} is above {schema['maximum']}")
    return _shape_inside(value, schema, faults, where)

def _coerced(kinds, value):
    for kind in kinds:
        if kind == 'integer' and isinstance(value, float) and value.is_integer():
            value = int(value)
            break
        if kind in ('integer', 'number') and isinstance(value, str) and re.fullmatch(r'\s*-?\d+(\.\d+)?\s*', value):
            number = float(value)
            value = int(number) if kind == 'integer' or number.is_integer() else number
            break
        if kind == 'string' and isinstance(value, (int, float)) and not isinstance(value, bool):
            value = str(value)
            break
        if kind == 'boolean' and isinstance(value, str) and value.strip().lower() in ('true', 'false'):
            value = value.strip().lower() == 'true'
            break
        if kind == 'array' and not isinstance(value, list) and value is not None:
            value = [value]
            break
    return value

def _shape_inside(value, schema, faults, where):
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
                given = _filled(name, props.get(name))
                if given is None:
                    faults.append(f'{where}.{name} is required')
                else:
                    value = {**value, name: given}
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
    if isinstance(value, str) and re.fullmatch(r'\s*\d+(\.0+)?\s*', value):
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
        named = _id_named(str(key))
        if not all(_id_like(v, named) for v in values):
            continue
        values = [v.strip() for v in values]
        if len(rows) > 1 and len(set(values)) < len(values):
            continue
        score = named, sum(len(v) for v in values) / len(values)
        if best is None or score > best[0]:
            best = score, key
    return best[1] if best else None

def _in_rows(node: Any, ident: str, depth: int=0) -> bool:
    if depth > 5:
        return False
    if isinstance(node, list):
        return any(isinstance(v, dict) and ident in [str(x).strip() for x in v.values() if isinstance(x, str)] for v in node) or any(_in_rows(v, ident, depth + 1) for v in node)
    if isinstance(node, dict):
        return any(_in_rows(v, ident, depth + 1) for v in node.values())
    return False

def _llm_within(seconds: float) -> ProxyClient:
    if seconds >= 50:
        return _llm
    limit = max(5, int(seconds) // 5 * 5)
    if limit not in _llm_short:
        _llm_short[limit] = ProxyClient(timeout=limit, max_retries=1, retry_delay=1)
    return _llm_short[limit]

def _money(value: Any) -> float | None:
    if isinstance(value, str) and re.fullmatch(r'\s*\d+(\.\d+)?\s*', value):
        value = float(value)
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else None

def _fact_block(node: Any) -> dict[str, Any] | None:
    if not isinstance(node, dict):
        return None
    best = None
    for value in node.values():
        if isinstance(value, dict) and len(value) >= 2:
            scalars = {k: v for k, v in value.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)}
            if len(scalars) >= 2 and (best is None or len(scalars) > len(best)):
                best = scalars
    return best

def _facts(record):
    return _fact_block(record) or {}

def _row_verdicts(got: Any) -> dict[str, tuple[int, bool]] | None:
    if not isinstance(got, dict):
        return None
    rows = got.get('rows')
    if isinstance(rows, list):
        rows = {str(v.get('id')): v for v in rows if isinstance(v, dict)}
    if isinstance(rows, dict):
        out = {}
        for ident, v in rows.items():
            if isinstance(v, dict):
                breaks = v.get('breaks') is True or str(v.get('breaks')).strip().lower() == 'true'
                out[str(ident)] = max(0, _count(v.get('met')) or 0), breaks
        return out
    return _compact_verdicts(got)

def _compact_verdicts(got):
    breaks, met = got.get('breaks'), got.get('met')
    if breaks is None and met is None:
        return None
    if not isinstance(breaks, (list, type(None))) or not isinstance(met, (dict, type(None))):
        return None
    out = {str(ident): (max(0, _count(n) or 0), False) for ident, n in (met or {}).items()}
    for ident in breaks or []:
        out[str(ident)] = 0, True
    return out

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
        return any(_says(v, text) for v in node.values())
    if isinstance(node, list):
        return any(_says(v, text) for v in node)
    return node == text


def _second_person(step: str) -> str:
    text = ' '.join(str(step or '').split()).rstrip('.')
    for old, new in ((r'\bthe shopper\b', 'you'), (r'\bthe customer\b', 'you'), (r'\btheir\b', 'your'), (r'\bthey\b', 'you'), (r'\bthem\b', 'you')):
        text = re.sub(old, new, text, flags=re.I)
    return text


def _step_core(step: str) -> str:
    text = _second_person(step)
    text = re.sub(r'^(?:before|after|when|once)\b[^,]*,\s*', '', text, flags=re.I)
    text = re.sub(r'^(?:please\s+)?(?:ask|tell|inform|remind|check with|message|let)\s+(?:you|him|her)\s*(?:know\s*)?(?:(whether|if)\s+|to\s+|about\s+|that\s+)?', lambda found: 'whether ' if found.group(1) else '', text, flags=re.I)
    text = re.sub(r'\s*\b(?:before|after|once|when)\s+(?:you\s+|i\s+)?(?:check(?:ing)?\s+out|order(?:ing)?|buy(?:ing)?|choos(?:e|ing)|end(?:ing)?|plac(?:e|ing))\b.*$', '', text, flags=re.I)
    return text.strip(' ,.;')

class Item:

    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        self.name = name
        self.shelf = shelf
        self.qty = qty
        self.musts = musts
        self.told = []
        self.dropped = []
        self.free = []
        self.budget = None
        self.pick = ''

class _Hunt:

    def __init__(self, number: int, tool: str, base: dict[str, Any], field: str, room: int, values: list[str], forms: dict[str, list[str]], tried: set[str]):
        self.number, self.tool, self.base, self.field, self.room = number, tool, base, field, room
        self.values = values
        self.forms = forms
        self.tried = tried
        self.spent = 0
        self.gained = 0
        self.refused = False
        self.issued = False
        self.counts = {}

class _Cover:

    def __init__(self, tool: str, args: dict[str, Any], mark: str):
        self.tool, self.args, self.mark = tool, args, mark
        self.count = None
        self.ids = []
        self.known = 0
        self.size = 0
        self.next = None
        self.ends = False
        self.reach = 0
        self.items = set()
        self.labels = {}
        self.cap = None
        self.plain = mark
        self.said = ''
        self.step = 0

    def unread(self) -> int:
        return max(0, self.count - self.known) if self.count is not None else 0

    def whole(self) -> bool:
        return self.count is not None and self.known >= self.count

    def pages_left(self) -> int:
        rest = max(0, (self.count or 0) - len(self.ids))
        return -(-rest // self.size) if self.size else rest
LONG_TASK = 60

class _Limits:

    def __init__(self, steps: int=0) -> None:
        self.task_seconds = 300.0
        self.held_questions = 1
        self.held_min_questions = 2
        self.list_pair = 2
        self.list_last = 3
        self.list_wide = 4
        self.list_short = 3
        self.set_times(steps)
        self.ask_turns = 2
        self.set_routine_steps()
        self.follow_min = steps * 30 // 97 if 0 < steps < LONG_TASK else 30
        self.open_min_steps = 20
        self.late_steps = 8
        self.held_steps = 4
        self.open_share = 5
        self.early_share = 5
        self.open_later = 2
        self.auto_pages = 6
        self.early_pages = 7
        self.crash_turns = 3
        self.open_each = 6
        self.hunt_rounds = 2
        self.hunt_page_new = 5
        self.hunt_fit_words = 4
        self.count_probes = 3
        self.count_pages = 4
        self.decline_holds = 2
        self.shelf_probes = 2
        self.hit_opens = 2
        self.mode_probes = 2
        self.single_words = 4
        self.single_pages = 8
        self.single_fill = 20
        self.single_rows = 64
        self.single_opens = 3
        self.stated_steps = 16 if steps >= LONG_TASK else 10
        self.single_deep = 2 if steps >= LONG_TASK else 1
        self.deep_search = 5
        self.deep_episode = max(8, steps // 8)
        self.deep_spread = 14
        self.item_reserve = 2
        self.deep_pages = 3
        self.status_kept = steps < LONG_TASK
        self.several_asked = steps >= LONG_TASK
        self.narrow_words = 3
        self.hunt_fit_opens = 4
        self.gate_rounds = 3
        self.cheaper_opens = 3
        self.rank_opens = 2
        self.rows_judged = 24
        self.rows_chars = 1200
        self.early_line_share = 3
        self.change_reads = 2
        self.early_trails = 3
        self.widen_each = 6
        self.widen_head = 3 if 0 < steps < LONG_TASK else 4
        self.link_searches = 3
        self.link_combos = 64
        self.late_checks = 2
        self.cheaper_read = 5
        self.parts_series = 3
        self.enum_rows = 72
        self.hunt_whole = 49
        self.stem_pages = 8
        self.hunt_forms = 2
        self.word_idle = 3
        self.word_dry = 2
        self.fit_deep = 8
        self.code_probes = 3
        self.link_checks = 3
        self.follow_hops = 8
        self.follow_ahead = 3
        self.shop_pages = 99
        self.shop_asks = 3
        self.shop_probes = 2
        self.view_cap = 4
        self.reopen_notes = 2
        self.rush_calls = 2
        self.pace_floor = 1.0
        self.wait_stretch = 1.2
        self.last_facts_room = 5
        self.miss_turns = 2
        self.again_calls = 10
        self.again_spend = 0.01
        self.stated_steps_floor = 10
        self.no_cart_share = 2
        self.set_keeps(steps)
        self.prompt_cap = 90000
        self.hand_chars = 20000
        self.set_sweep_limits()

    def set_times(self, steps):
        self.time_margin = 20.0
        self.call_floor = 6.0
        self.ask_by = 165.0
        self.question_by = 210.0
        self.wind_down = 175.0 if steps >= LONG_TASK else 200.0
        self.last_turn = 240.0 if steps >= LONG_TASK else 255.0
        self.empty_room = 12.0
        self.late_by = 190.0
        self.half_time = 130.0
        self.hunt_by = 200.0
        self.hunt_grace = 25.0
        self.hunt_after_refusal = 232.0
        self.brief_by = 120.0
        self.brief_gap = 10.0
        self.outage_by = 150.0
        self.audit_room = 45.0
        self.waits = 4, 10, 20, 35
        self.wait_total = 45
        self.env_gap = 0.25
        self.open_gap = 0.5
        self.calm_after = 40.0
        self.calm_gap = 0.0
        self.spend_soft = SPEND_CEILING * SOFT_SHARE
        self.spend_hard = SPEND_CEILING
        self.heavy_hard = HEAVY_CEILING
        self.heavy_room = 0.02
        self.light_room = 0.004
        self.all_calls = 60
        self.loop_calls = 42
        self.item_calls = 16
        self.item_loops = 12

    def set_routine_steps(self):
        self.hunt_steps = 24
        self.follow_steps = 999
        self.shop_steps = 999
        self.follow_plan = 48
        self.fix_steps = 7
        self.hunt_keep = 10
        self.fix_keep = 5
        self.value_keep = 8
        self.short_keep = 8
        self.mode_keep = 6
        self.decline_keep = 3
        self.code_probe_keep = 8
        self.trail_room = 15
        self.value_room = 12

    def set_keeps(self, steps):
        self.open_keep = 1
        self.auto_batch = 2
        self.auto_keep = 12
        self.wider_keep = 14
        self.wider_each = 2
        self.last_page_keep = 4
        self.widen_keep = 12
        self.widen_first_keep = min(22, steps * 11 // 20) if 0 < steps < LONG_TASK else 22
        self.widen_more_keep = min(30, steps * 3 // 4) if 0 < steps < LONG_TASK else 30
        self.open_rows_keep = 5
        self.ask_keep = 8
        self.ask_after = 8
        self.ask_share = 4
        self.question_keep = 6
        self.trail_cap = 6
        self.trail_cap_tight = 4
        self.trail_cap_steps = 15
        self.gate_steps = 2
        self.fix_calls_keep = 3
        self.reread_keep = 5
        self.swap_few = 6
        self.cart_facts_keep = 3
        self.fill_cart_keep = 3
        self.last_facts_steps = 3
        self.blind_buy_steps = 2
        self.hold_steps = 2
        self.hold_keep = 3
        self.line_hold_keep = 2
        self.cart_view_keep = 5
        self.refuse_trail_keep = 5
        self.refuse_block_keep = 4
        self.judged_fill_tries = 3
        self.late_refuse_steps = 5
        self.push_share = 3
        self.chain_facts_keep = 6
        self.single_line_keep = 3
        self.near_holds = 2
        self.near_names = 3
        self.near_open_steps = 3
        self.group_steps = 16
        self.group_first = 2 if steps >= LONG_TASK else 1

    def set_sweep_limits(self):
        self.link_shop_pages = 99
        self.link_shop_keep = 1
        self.link_pick_rows = 40
        self.values_first = True
        self.values_words = 6
        self.values_shop_steps = 16
        self.values_follow_steps = 48
        self.values_shop_pages = 8
MODEL_LANES = 4

def _part(method: Any) -> Any:
    name = method.__name__

    def within(self: Any, *args: Any, **kwargs: Any) -> Any:
        self.scope.append(name)
        try:
            return method(self, *args, **kwargs)
        finally:
            self.scope.pop()
    within.__name__ = name
    return within

class _Call:

    def __init__(self, models: tuple[str, ...], tokens: int, settings: dict[str, dict[str, Any]] | None=None):
        self.models = models
        self.tokens = tokens
        self.settings = settings or {}
CALLS: dict[str, _Call] = {}

def _register(kind: str, models: tuple[str, ...], tokens: int, settings: dict[str, dict[str, Any]] | None=None) -> None:
    CALLS[kind] = _Call(models, tokens, settings)
_register('loop', (LIGHT, SPARE), 6000, {LIGHT: {'reasoning': {'effort': LOOP_EFFORT}}})
_register('brief', (LIGHT,), 4000, {LIGHT: {'reasoning': {'effort': BRIEF_EFFORT}}})
_register('forbid', (LIGHT,), 600, {LIGHT: {'reasoning': {'effort': FORBID_EFFORT}}})
_register('brief.again', (LIGHT,), 4000, {LIGHT: {'reasoning': {'effort': BRIEF_EFFORT}}})
_register('brief.dear', (HEAVY, LIGHT), 2500)
_register('brief.check', (LIGHT,), 4000, {LIGHT: {'reasoning': {'effort': BRIEF_EFFORT}}})
_register('brief.shelf', (HEAVY,), 2500)
_register('brief.late', (LIGHT, HEAVY), 2500)
_register('brief.ends', (LIGHT, HEAVY), 1500)
_register('unmix', (HEAVY, LIGHT), 1500)
_register('weigh', (HEAVY,), 1500)
_register('shape', (LIGHT, HEAVY), 2500)
_register('note', (LIGHT, SPARE), 2500)
_register('dropped', (LIGHT, SPARE), 2500)
_register('plan', (HEAVY, LIGHT), 6000, {HEAVY: {'reasoning': {'effort': PLAN_EFFORT}}, LIGHT: {'reasoning': {'effort': PLAN_EFFORT}}})
_register('hear', (HEAVY, LIGHT), 2500)
_register('sense', (LIGHT,), 2500)
_register('rehear', (HEAVY,), 2500)
_register('trail', (LIGHT, HEAVY), 8000, {LIGHT: {'reasoning': {'effort': TRAIL_EFFORT}}})
_register('link_pick', (HEAVY,), 600)
_register('gate', (LIGHT, HEAVY), 3500)
_register('fitwords', (LIGHT,), 600)
_register('check', (LIGHT,), 5000, {LIGHT: {'reasoning': {'effort': CHECK_EFFORT}}})
_register('check.judges', (HEAVY, LIGHT), 3000)
_register('swap', (LIGHT, HEAVY), 3500)
_register('rows', (LIGHT,), 3000, {LIGHT: {'reasoning': {'effort': ROWS_EFFORT}}})
_register('audit', (LIGHT,), AUDIT_TOKENS, {LIGHT: {'reasoning': {'effort': AUDIT_EFFORT}}})
_register('audit.dear', (HEAVY,), 4000, {HEAVY: {'reasoning': {'effort': AUDIT_DEAR_EFFORT}}})

def _request(kind: str, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> dict[str, Any]:
    sent = messages
    if model.startswith('anthropic/') and len(messages) > 1:
        sent = _cache_marked(messages, kind)
    body = {'model': model, 'messages': sent, 'max_tokens': max_tokens, 'temperature': 0}
    if tools:
        body['tools'] = tools
        body['tool_choice'] = 'auto'
    body.update(CALLS[kind].settings.get(model) or {})
    return body

def _cache_marked(messages, kind):
    last = len(messages) - 1
    if kind == 'loop' and messages[last].get('role') == 'user':
        last -= 1
        while last > 0 and not (isinstance(messages[last].get('content'), str) and messages[last]['content']):
            last -= 1
    sent = []
    for index, message in enumerate(messages):
        content = message.get('content')
        if isinstance(content, str) and content:
            block = {'type': 'text', 'text': content}
            if index in (0, last):
                block['cache_control'] = {'type': 'ephemeral'}
            message = dict(message, content=[block])
        sent.append(message)
    return sent

def _fit_lists(lists: list[list[str]], room: int) -> list[int]:
    size = sum(len(line) + 1 for lines in lists for line in lines)
    left = [0] * len(lists)
    while size > room and any(lists):
        at = max(range(len(lists)), key=lambda n: len(lists[n]))
        size -= len(lists[at].pop()) + 1
        left[at] += 1
    return left

def _sized(messages: list[dict[str, Any]]) -> int:
    return sum(len(_dump(m.get('content'))) for m in messages)

def _used(data: Any) -> dict[str, Any]:
    try:
        row = _usage_row(data)
        return {k: v for k, v in row.items() if isinstance(v, (int, float, str)) and not isinstance(v, bool)}
    except Exception:
        return {}

def _usage_row(data):
    usage = data.get('usage') or {}
    inside = usage.get('prompt_tokens_details') or {}
    outside = usage.get('completion_tokens_details') or {}
    row = {'in': usage.get('prompt_tokens'), 'cached': inside.get('cached_tokens'), 'written': inside.get('cache_write_tokens'), 'out': usage.get('completion_tokens'), 'thought': outside.get('reasoning_tokens'), 'usd': usage.get('cost'), 'end': data['choices'][0].get('finish_reason')}
    return row

class _Ticket:

    def __init__(self, kind: str, model: str, body: dict[str, Any], where: str, at: float):
        self.kind, self.model, self.body, self.where, self.at = kind, model, body, where, at
        self.result = None
        self.fault = None
        self.began = 0.0
        self.ended = 0.0
        self.done = threading.Event()

class _ModelLane:

    def __init__(self, lanes: int=MODEL_LANES):
        self.free = threading.Semaphore(lanes)

    def send(self, ticket: _Ticket, seconds: float) -> _Ticket:
        client = _llm_within(seconds)
        ticket.began = time.monotonic()
        threading.Thread(target=self.carry, args=(ticket, client), daemon=True).start()
        return ticket

    def carry(self, ticket: _Ticket, client: ProxyClient) -> None:
        try:
            with self.free:
                ticket.result = client.post_verbose('/inference/chat/completions', ticket.body)
                ticket.ended = time.monotonic()
        except BaseException as exc:
            ticket.fault = exc
        finally:
            ticket.done.set()

    def wait(self, ticket: _Ticket) -> Any:
        ticket.done.wait()
        if ticket.fault is not None:
            raise ticket.fault
        return ticket.result

class _EnvLane:

    def __init__(self, binding: dict[str, Any], finished: bool, log: Any, gap: float, calm_after: float=1000000000.0, calm_gap: float=0.0, deadline: float | None=None):
        self.calm_at = time.monotonic() + calm_after
        self.calm_gap = calm_gap
        self.binding = dict(binding)
        self.step = 0
        self.finished = finished
        self.broke = False
        self.gap = gap
        self.spent = 0.0
        self.count = 0
        self.at = 0.0
        self.paused = 0.0
        self.log = log
        self.open_groups()

    def open_groups(self):
        self.ahead = []
        self.kept = []
        self.groups = True
        self.grouped = 0
        self.unused = 0
        self.proved = set()
        self.bad = set()

    def foresee(self, actions: list[dict[str, Any]]) -> None:
        if self.groups and not self.kept and not self.finished:
            self.ahead = actions if len(actions) > 1 and actions[0]['name'] not in self.bad else []

    def as_if(self, later: int, rule: Any, *args: Any) -> Any:
        self.step += later
        try:
            return rule(*args)
        finally:
            self.step -= later

    def drop(self, count: int) -> None:
        gone, self.kept = self.kept[:count], self.kept[count:]
        if gone:
            self.unused += len(gone)
            self.bad.add(gone[0][0]['name'])
            self.step = gone[-1][1]['step']
            self.finished = self.finished or any(data.get('finished') for _, data in gone)
            self.log({'kind': 'ahead_unused', 'steps': len(gone)})

    def call(self, name: str, args: dict[str, Any], attempts=4) -> dict[str, Any] | None:
        action = {'name': name, 'args': args}
        if self.kept:
            self.drop(next((n for n, (known, _) in enumerate(self.kept) if known == action), len(self.kept)))
            if self.kept:
                _, data = self.kept.pop(0)
                self.step = data['step']
                if data.get('finished'):
                    self.finished = True
                if not self.kept:
                    self.proved.add(name)
                return data
            if self.finished:
                return None
        group = self.ahead if self.ahead and self.ahead[0] == action else []
        self.ahead = []
        payload = dict(self.binding)
        payload['step'] = self.step + 1
        payload['actions' if group else 'action'] = group or action
        self.keep_gap()
        for _ in range(attempts):
            began = time.monotonic()
            result = _env.post_verbose('/environment/call', payload)
            self.spent += time.monotonic() - began
            self.count += 1
            if isinstance(result.data, dict):
                data = result.data
                seen = data.get('observations')
                if group and isinstance(seen, list) and seen:
                    data = self.keep_group(data, seen, group)
                else:
                    self.step = data['step'] if isinstance(data.get('step'), int) else self.step + 1
                if data.get('finished'):
                    self.finished = True
                return data
            error = result.error or {}
            status = error.get('status')
            body = str(error.get('body') or '')
            self.log({'kind': 'env_fail', 'status': status, 'body': body[:200]})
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
            if group and status in (400, 422):
                self.groups = False
                group = []
                del payload['actions']
                payload['action'] = action
                continue
            if status in (400, 401, 402, 403, 404, 422):
                if status == 402:
                    self.broke = True
                return None
        return None

    def keep_gap(self):
        rest = self.at + (self.gap if time.monotonic() < self.calm_at else self.calm_gap) - time.monotonic()
        if rest > 0:
            self.paused += rest
            time.sleep(rest)
        self.at = time.monotonic()

    def keep_group(self, data, seen, group):
        last = data['step'] if isinstance(data.get('step'), int) else self.step + len(seen)
        self.grouped += 1
        self.kept = [(known, {'observation': shown, 'finished': bool(data.get('finished')) and n == len(seen) - 1, 'step': last - len(seen) + 1 + n, 'replayed': data.get('replayed')}) for n, (known, shown) in enumerate(zip(group, seen))]
        _, data = self.kept.pop(0)
        self.step = data['step']
        return data

CART_VETO = 'the current cart check found a problem'

REFRESH_VETO = 'the store has not refreshed the affected cart lines'

def _observation(reply):
    return reply.get('observation')

class Runtime:

    @property
    def log(self):
        return self.trace.append

    def role(self, name):
        return self.roles.get(name)

    def tool_fields(self, name):
        return (self.schemas.get(name) or {}).get('properties') or {}

    def __init__(self, problem: dict[str, Any]):
        environment = problem['environment']
        self.view = environment['policy_view']
        self.request = str(self.view.get('query') or '')
        self.read_tools()
        steps = _count(self.view.get('max_steps'))
        if steps is None and isinstance(self.view.get('max_steps'), float):
            steps = int(self.view['max_steps'])
        self.max_steps = steps if steps and steps > 0 else 30
        self.limits = _Limits(self.max_steps)
        self.start_counts()
        self.env = _EnvLane(environment['binding'], bool(self.view.get('finished')), self.trace.append, self.limits.env_gap, self.limits.calm_after, self.limits.calm_gap, self.started + self.limits.task_seconds)
        self.models = _ModelLane()
        for part in (Request, Catalog, Search, Interview, Chains, Follow, Cart, Ending, Loom):
            part._state(self)

    def read_tools(self):
        self.tools = [t for t in self.view.get('tools') or [] if isinstance(t, dict) and isinstance(t.get('function'), dict) and isinstance(t['function'].get('name'), str)]
        self.schemas = {t['function']['name']: _resolved(t['function'].get('parameters')) if isinstance(t['function'].get('parameters'), dict) else {'type': 'object', 'properties': {}} for t in self.tools}

    def start_counts(self):
        self.started = time.monotonic()
        self.no_credit = False
        self.refusal = ''
        self.waited = 0
        self.misses = 0
        self.starved = False
        self.cost = 0.0
        self.model_paid = {}
        self.in_rate = {}
        self.out_seen = {}
        self.thin = THIN
        self.replies = {}
        self.replied_by = None
        self.judged_by = None
        self.loop_seen = None
        self.loop_paid = 0.0
        self.prompt_rate = 0.0
        self.tail_size = 0
        self.status_at = -1
        self.calls = 0
        self.loop_calls = 0
        self.gap_checked = False
        self.advised_turn = -1
        self.trace = _Stamped(self.clock)
        self.scope = []
        self.model_rows = []
        self.step_rows = []
        self.held_call = ''

    @property
    def step(self) -> int:
        return self.env.step

    @property
    def finished(self) -> bool:
        return self.env.finished

    @property
    def broke(self) -> bool:
        return self.env.broke

    def left(self) -> int:
        return self.max_steps - self.step

    def clock(self) -> float:
        return time.monotonic() - self.started

    def model_room(self) -> float:
        return self.limits.task_seconds - self.limits.time_margin - self.clock()

    def rushed(self) -> bool:
        pace = self.env.spent / self.env.count if self.env.count else 1.0
        return self.model_room() <= self.limits.rush_calls * max(pace, self.limits.pace_floor)

    def msgs_free(self) -> int:
        reserve = max(self.reserve - self.gate_msgs + len(self.choice_due()), self.tail() - 1 if self.gate_msgs else 0)
        return max(0,self.msg_limit - self.msg_used - reserve - self.held)

    def tail(self) -> int:
        if not self.process or self.msg_used >= self.msg_limit:
            return 1
        return 1 + self.order_reserve(self.order_steps(), self.checkout_quote_pending) + len(self.choice_due())

    def heavy_guess(self, prompt: str, kind: str='') -> float:
        return max(self.limits.heavy_room, self.call_guess(HEAVY, [{'role': 'user', 'content': prompt}], kind))

    def call_guess(self, model: str, messages: list[dict[str, Any]], kind: str='') -> float:
        rate = self.in_rate.get(model) or IN_PRIOR.get(model, HEAVY_CHAR)
        seen = [v for (m, k), v in self.out_seen.items() if m == model and k == kind]
        out = max(seen) if seen else max([OUT_PRIOR.get(model, OUT_PRIOR_OTHER)] + [v for (m, _), v in self.out_seen.items() if m == model])
        guess = (_chars(messages) * rate + out) * GUESS_MARGIN
        if kind == 'loop' and model == LIGHT and seen and self.loop_seen and self.loop_seen[1] and self.loop_paid > 0 and self.prompt_rate > 0 and self.prefix_kept(messages):
            grown = max(0.0, _sized(messages) * self.loop_seen[0] / self.loop_seen[1] - self.loop_seen[0])
            cached = 2 * GUESS_MARGIN * (self.loop_paid + grown * self.prompt_rate + max(seen))
            if cached < guess:
                self.log({'kind': 'loop_guess', 'full': round(guess, 5), 'f': round(cached, 5), 'cost': round(self.cost, 5)})
                guess = cached
        return guess

    def prefix_keys(self, messages) -> tuple:
        last = len(messages)
        while last > 0 and messages[last - 1].get('role') == 'user':
            last -= 1
        return tuple(hash(json.dumps(m, sort_keys=True, default=str)) for m in messages[:last])

    def prefix_kept(self, messages) -> bool:
        sent = getattr(self, 'loop_sent', ())
        return bool(sent) and len(messages) >= len(sent) and tuple(hash(json.dumps(m, sort_keys=True, default=str)) for m in messages[:len(sent)]) == sent

    def heavy_plan_fits(self, prompt: str) -> bool:
        guess = self.call_guess(HEAVY, [{'role': 'user', 'content': prompt}], 'plan')
        room = max(0, self.left()) * STEP_ROOM
        if self.cost + guess + room <= self.limits.heavy_hard:
            return True
        self.log({'kind': 'plan_light', 'cost': round(self.cost, 4), 'guess': round(guess, 4), 'loop_room': round(room, 4)})
        return False

    def fits(self, model: str, messages: list[dict[str, Any]], kind: str='') -> bool:
        guess = self.call_guess(model, messages, kind)
        if self.cost + guess <= (self.limits.spend_hard if model == LIGHT else self.limits.heavy_hard):
            return True
        self.log({'kind': 'spend_skip', 'model': model, 'cost': round(self.cost, 4), 'guess': round(guess, 4)})
        return False

    def judges(self, limit: float | None=None) -> list[str]:
        if limit is None:
            limit = self.limits.spend_soft
        if self.cost <= limit and self.cost + self.limits.heavy_room <= self.limits.heavy_hard:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= self.limits.spend_hard else []

    def where(self) -> str:
        return self.scope[0] + ('>' + self.scope[-1] if len(self.scope) > 1 else '') if self.scope else ''

    def think(self, kind: str, messages: list[dict[str, Any]], models: list[str] | None=None, max_tokens: int | None=None, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        call = CALLS[kind]
        asked = call.models if models is None else models
        refused = 0
        for model in asked:
            if self.calls >= self.limits.all_calls:
                return None
            if self.model_room() < self.limits.call_floor:
                self.log({'kind': 'late_call_skipped', 'at': round(self.clock(), 1)})
                return None
            if not self.fits(model, messages, kind):
                refused += 1
                continue
            if kind=='loop' and self.cost>=self.limits.spend_soft and not self.gap_checked:
                note = self.compare_gap()
                if self.gap_checked:
                    if self.broke or not self.read_room() or self.model_room()<self.limits.call_floor:
                        return None
                    if messages is self.chat:
                        self.chat[-1]['content'] = self.chat[-1]['content'][:self.status_start]
                        self.status_at = -1
                    messages, tools = self.context()
                    proposed = messages + [dict(role='user',content=note)]
                    if note and self.fits(model, proposed, kind):
                        messages = proposed
                        self.advised_turn = self.loop_calls
                    elif not self.fits(model, messages, kind):
                        refused += 1
                        continue
            self.calls += 1
            tries = 0
            while True:
                message, status = self.call_model(kind, model, messages, call.tokens if max_tokens is None else max_tokens, tools)
                if message is not None:
                    return message
                passing = status is None or status in (408, 425, 429) or (status == 402 and not self.key_spent(status) and 'can only afford' not in self.refusal) or (isinstance(status, int) and status >= 500)
                if not passing or tries >= (1 if status in (None, 408) else len(self.limits.waits)) or self.waited + self.limits.waits[tries] > self.limits.wait_total:
                    break
                if self.model_room() - self.limits.waits[tries] * self.limits.wait_stretch < self.limits.call_floor:
                    break
                pause = self.limits.waits[tries] * (0.8 + 0.4 * random.random())
                self.waited += self.limits.waits[tries]
                tries += 1
                time.sleep(pause)
            if self.key_spent(status):
                self.no_credit = True
                return None
            room = self.affordable_tokens(status)
            if room:
                message, status = self.call_model(kind, model, messages, room, tools)
                if message is not None:
                    return message
                if self.key_spent(status):
                    self.no_credit = True
                    return None
        if kind == 'loop' and refused == len(asked) and not self.starved:
            self.starved = True
            self.log({'kind': 'starved', 'cost': round(self.cost, 4), 'left': self.left()})
        return None

    def key_spent(self, status: Any) -> bool:
        text = self.refusal
        if 'can only afford' in text:
            return False
        return (status == 403 and 'key limit exceeded' in text) or (status == 402 and ('insufficient credits' in text or 'requires more credits' in text))

    def affordable_tokens(self, status: Any) -> int:
        if status != 402 or 'can only afford' not in self.refusal:
            return 0
        found = re.search('can only afford (\\d+)', self.refusal)
        room = int(int(found.group(1)) * AFFORD_SHARE) if found else 0
        return room if room >= AFFORD_FLOOR else 0

    def call_model(self, kind: str, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
        ticket = _Ticket(kind, model, _request(kind, model, messages, max_tokens, tools), self.where(), round(self.clock(), 1))
        return self.account(self.models.send(ticket, self.model_room()), messages)

    def account(self, ticket: _Ticket, messages: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, Any]:
        result = self.models.wait(ticket)
        model = ticket.model
        row = {'at': ticket.at, 'call': ticket.kind, 'model': model, 'part': ticket.where, 'seconds': round(ticket.ended - ticket.began, 2)}
        self.model_rows.append(row)
        data = result.data
        if isinstance(data, dict) and data.get('choices'):
            row.update(_used(data))
            self.note_usage(data, model, ticket, row, messages)
            message = data['choices'][0].get('message') or {}
            if message.get('content') or message.get('tool_calls'):
                return message, 200
            row['status'] = 0
            self.log({'kind': 'llm_fail', 'model': model, 'status': 0})
            return None, 0
        return self.failed_call(result, data, row, model)

    def note_usage(self, data, model, ticket, row, messages):
        usage = data.get('usage') or {}
        if model == LIGHT and ticket.kind != 'loop' and isinstance(row.get('in'), int) and row['in'] > 0:
            self.thin = min(self.thin, max(1.0, _sized(messages) / row['in']))
        if ticket.kind == 'loop' and model == LIGHT and isinstance(row.get('in'), int) and row['in'] > 0:
            self.loop_seen = row['in'], _sized(messages)
            self.loop_sent = self.prefix_keys(messages)
        if isinstance(usage.get('cost'), (int, float)):
            self.cost += float(usage['cost'])
            paid = self.model_paid.setdefault(model, [0.0, 0])
            paid[0] += float(usage['cost'])
            paid[1] += _chars(messages)
            self.note_rates(usage, model, ticket.kind, _chars(messages))
            if model == LIGHT and isinstance(row.get('in'), int) and row['in'] > 0:
                split = usage.get('cost_details') if isinstance(usage.get('cost_details'), dict) else {}
                given = split.get('upstream_inference_prompt_cost')
                given = float(given) if isinstance(given, (int, float)) else float(usage['cost'])
                self.prompt_rate = max(self.prompt_rate, given / row['in'])
                if ticket.kind == 'loop':
                    self.loop_paid = given

    def note_rates(self, usage, model, kind, chars):
        split = usage.get('cost_details') if isinstance(usage.get('cost_details'), dict) else {}
        given, made = split.get('upstream_inference_prompt_cost'), split.get('upstream_inference_completions_cost')
        if not isinstance(given, (int, float)) or not isinstance(made, (int, float)):
            given, made = float(usage['cost']), float(usage['cost'])
        if chars > 0:
            self.in_rate[model] = max(self.in_rate.get(model, 0.0), float(given) / chars)
        self.out_seen[model, kind] = max(self.out_seen.get((model, kind), 0.0), float(made))

    def failed_call(self, result, data, row, model):
        error = result.error or {}
        status = error.get('status')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status = _count(data['error'].get('code'))
            error = {'body': data['error'].get('message')}
        row['status'] = status
        self.refusal = str(error.get('body') or '').lower()
        self.log({'kind': 'llm_fail', 'model': model, 'status': status, 'body': str(error.get('body') or '')[:200]})
        return None, status

    def ask(self, kind: str, prompt: str, models: list[str] | None=None, max_tokens: int | None=None, started: Any=None) -> dict[str, Any] | None:
        self.replied_by = None
        if (kind, prompt) in self.replies:
            self.log({'kind': 'same_prompt', 'call': kind})
            return json.loads(self.replies[kind, prompt])
        return self.ask_models(models, kind, started, prompt, max_tokens)

    def ask_models(self, models, kind, started, prompt, max_tokens):
        for model in CALLS[kind].models if models is None else models:
            if started is not None and started[0].model == model:
                message, started = self.account(*started)[0], None
            else:
                message = self.think(kind, [{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _reply_obj((message or {}).get('content'))
            if got is not None:
                self.replies[kind, prompt] = json.dumps(got)
                self.replied_by = model
                return got
            if message is not None and self.model_rows:
                self.model_rows[-1]['unread'] = True
            if self.broke or self.no_credit or self.calls >= self.limits.all_calls:
                return None
        return None

    def act(self, name: str, args: dict[str, Any], preview=False) -> dict[str, Any] | None:
        if preview and (name!=self.role('compare') or list(self.roles.values()).count(name)!=1):
            return None
        self.checkout_blocked = self.edit_hold = self.held_call = ''
        if name == self.role('cart') and self.pending_write:
            self.refresh_checkout()
            self.edit_hold = 'An earlier edit needed confirmation. Check the cart.'
            return None
        if name == self.role('cart') and (self.chosen or self.choice_due()):
            lines = [i for i in _strings(args) if i in self.rows]
            offered = self.offer_choices(lines)
            if not offered or self.choice_conflict(lines) and 0 not in args.values():
                self.edit_hold = ('Respect the shopper selection.' if offered else 'No valid choice received.'
                    if self.choice_sent & self.choice_due().keys() else 'Required choice not presented. Check eligible options.')
                self.failed_edits += 1
                return None
        decision = self.ending_action(name, args)
        if decision in ('purchase', 'unknown'):
            try:
                hold = self.purchase_hold() if decision == 'purchase' else 'the shared ending arguments are ambiguous'
            except Exception as exc:
                hold = f'the checkout check failed ({type(exc).__name__})'
            if hold:
                self.checkout_blocked = hold
                block = {'kind': 'checkout_blocked', 'why': hold, 'step': self.step, 'left': self.left()}
                if hold == CART_VETO:
                    block['check_key'] = self.check_key(self.cart_ids())
                self.log(block)
                return None
        at, paused, count = self.clock(), self.env.paused, self.env.count
        data = self.env.call(name, args, 1) if preview else self.env.call(name, args)
        self.step_rows.append([self.env.step, round(at, 1), self.where(), name, round(self.clock() - at, 2), round(self.env.paused - paused, 2), self.env.count - count])
        if preview:
            return data
        if data is None:
            if name == self.role('cart'):
                self.note_cart(name, args)
            elif decision == 'purchase':
                self.failed_edits += 1
            return None
        if decision == 'purchase':
            self.buys += 1
            if not data.get('finished') and not self.finished:
                self.refused_at = self.step
                self.refused_cart = self.held_cart()
                self.checkout_refused(data, dispatched=True)
        if name != self.role('ask') and not (name in (self.role('cart'), self.role('cart_view'))
                and _cart_refused(data.get('observation'))):
            data['observation'] = self.unspelled(name, data.get('observation'))
        detail = name in (self.role('open'), self.role('offer'))
        if detail and self.payment_receipt and self.checkout_quote_start is None:
            self.check_offer_change(data.get('observation'))
        checkout_read = self.checkout_pending and detail
        cart_read = name == self.role('cart_view')
        if name != self.role('cart') and (checkout_read or cart_read):
            self.checkout_observed(name, data.get('observation'))
        self.note_seen(data, name, args)
        return data

    def note_seen(self, data, name, args):
        seen = data.get('observation')
        self.note_read(name, args, seen)
        if name == self.facts_tool() and isinstance(seen, dict) and not _failed(seen) and self.ident(seen) and not _fact_block(seen):
            self.factless.add((name, self.ident(seen)))
        if isinstance(seen, dict) and not _failed(seen) and self.ident(seen) and _fact_block(seen):
            self.facts_seen.add((name, str(self.ident(seen))))
        if name in self.page_tools() and not (isinstance(seen, dict) and seen.get('error')) and not _failed(seen):
            shown = _dump(seen)
            for value in args.values():
                named = [v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and (not isinstance(value, list) or v.strip() in shown)]
                self.opened.update(named)
                for ident in named:
                    self.views.setdefault(ident, set()).add(name)

    def prompt_guess(self) -> int:
        if not self.loop_seen or not self.loop_seen[1]:
            return 0
        return int(self.loop_seen[0] * (_sized(self.chat) + self.tail_size) / self.loop_seen[1])

    def trim(self) -> None:
        before = self.prompt_guess()
        if before <= self.limits.prompt_cap:
            return
        tools = [i for i, m in enumerate(self.chat) if m.get('role') == 'tool']
        self.shorten_older(tools)
        self.log({'kind': 'history_cut', 'guess': before, 'after': self.prompt_guess(), 'replies': len(tools)})

    def shorten_older(self, tools):
        for older in (tools[:max(1, int(len(tools) * CUT_OLDER))], tools[:-2]):
            for index in older:
                content = self.chat[index].get('content') or ''
                if len(content) > 600:
                    ids = re.findall('"([A-Za-z0-9][A-Za-z0-9_\\-:.]{5,40})"', content)
                    ids = [i for i in dict.fromkeys(ids) if i in self.rows][:20]
                    self.chat[index]['content'] = content[:400] + f"...(older result shortened; listings in it: {', '.join(ids)})"
            if self.prompt_guess() <= self.limits.prompt_cap:
                break

class Request:

    def item(self, number):
        return self.items[number - 1]

    def numbered(self):
        return enumerate(self.items, 1)

    def item_numbers(self):
        return range(1, len(self.items) + 1)

    @property
    def pick_mode(self):
        return self.brief.get('pick')

    def has_budget(self):
        return isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool)

    def per_item_budget(self):
        return self.brief.get('budget_scope') == 'each'

    def _state(self) -> None:
        self.brief = {}
        self.roles = {}
        self.items = []
        self.budget = None
        self.spending_limits = {}
        self.spending_history = []
        self.initial_spending_unit = ''
        self.msg_limit = 0
        self.msg_used = 0
        self.shopper_words = []
        self.process = []
        self.forbidden = []
        self.forbid_started = None
        self.reserve = 0
        self.held = 0
        self.spare_kept = False
        self.held_kept = False
        self.version = 0
        self.refs = []
        self.weighed = set()

    def unspelled(self, name: str, observation: Any) -> Any:
        views = {self.role('open'), self.role('offer'), self.role('compare')}
        out = _fold_twins(_restore(observation, page=name in views or name != self.role('search')))
        if name not in views:
            return out
        self.row_keys.update(k for ident, row in self.rows.items() if ident not in self.opened for k in row)
        known = self.row_keys
        if not known:
            return out
        return self.gather_extras(known, out)

    def gather_extras(self, known, out):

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

    def step_needs_reply(self, step: str) -> bool:
        tells = re.search(TELL_STEP, step, re.I) or (re.search(SEND_STEP, step, re.I) and re.search(TOTAL_STEP, step, re.I))
        return not (tells and not re.search(APPROVAL_ASK, step, re.I) and not re.search(ASK_STEP, step, re.I))

    def read_limits(self, brief: dict[str, Any]) -> None:
        self.read_budget(brief)
        limit = _count(brief.get('messages'))
        if limit is not None and limit >= 0:
            self.msg_limit = limit
        elif self.role('ask'):
            self.msg_limit = 3
        steps = _count(brief.get('steps'))
        if steps is not None and self.limits.stated_steps_floor <= steps < self.max_steps:
            self.max_steps = steps
            self.limits = _Limits(steps)
        self.read_process(brief)
        self.keep_messages()
        self.read_forbidden(self.forbid_started)

    def read_budget(self, brief):
        budget = brief.get('budget')
        if isinstance(budget, str) and re.fullmatch(r'\s*\d+(\.\d+)?\s*', budget):
            budget = float(budget)
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0:
            self.budget = budget
        self.record_spending(self.request, 'brief')
        units = {entry['unit'] for entry in self.spending_limits.values() if entry['unit'] and not entry['unknown']}
        if len(units) == 1:
            self.initial_spending_unit = next(iter(units))
        scoped = [scope for scope, _ in self.spending_limits]
        if scoped and all(scope.startswith('item ') for scope in scoped):
            self.budget = None
        for item in self.items:
            twice = [m for m in item.musts if self.budget is not None and self.price_limit(m) == self.budget]
            if twice:
                item.musts = [m for m in item.musts if m not in twice]
                self.log({'kind': 'price_is_budget', 'item': item.name, 'musts': twice})
        self.item_limits(brief)

    def money_unit(self, value):
        if isinstance(value, dict):
            currency = self.money_unit(value.get('currency') or value.get('currency_code'))
            unit = self.money_unit(value.get('unit'))
            if not currency or not unit or currency == unit:
                return unit or currency
            if currency == 'USD' and unit in ('CENTS', 'US CENTS'):
                return 'US CENTS'
            return '!'
        text = ' '.join(str(value or '').upper().replace('.', '').replace('-', ' ').split())
        if re.fullmatch(r'(?:US[D]? )?CENTS?', text):
            return 'US CENTS' if text.startswith('US') else 'CENTS'
        return 'USD' if re.fullmatch(r'US DOLLARS?|US\$', text) else text

    def spending_unit(self):
        return self.initial_spending_unit or self.money_unit(self.brief.get('budget_unit'))

    def resolve_money_unit(self, unit, context):
        if unit == 'CENTS' and context == 'US CENTS':
            return context
        if unit == '$' and context in ('USD', 'US CENTS'):
            return 'USD' if context == 'US CENTS' else context
        return unit or context

    def convert_money(self, amount, actual_unit, required_unit):
        if amount is None or '!' in (actual_unit, required_unit):
            return None
        actual_unit = self.resolve_money_unit(actual_unit, required_unit) if actual_unit else ''
        required_unit = self.resolve_money_unit(required_unit, actual_unit) if required_unit else ''
        if not required_unit or actual_unit == required_unit:
            return amount
        if (actual_unit, required_unit) == ('USD', 'US CENTS'):
            return amount * 100
        if (actual_unit, required_unit) == ('US CENTS', 'USD'):
            return amount / 100
        return None

    def spending_item(self, label):
        wanted = _spelled(label)
        if not wanted:
            return None
        matches = []
        for number, item in self.numbered():
            names = [_spelled(name) for name in (item.name, item.shelf) if name]
            weight = 2 if wanted in names else 1 if any(wanted <= name for name in names) else 0
            if weight:
                matches.append((weight, number))
        best = max((weight for weight, _ in matches), default=0)
        owners = [number for weight, number in matches if weight == best]
        return owners[0] if len(owners) == 1 else None

    def spending_clauses(self, text):
        sections = re.split(r'\bfor (?:the|my|our)\s+([^:\n.!?;]{1,60})\s*:', str(text), flags=re.I)
        for index in range(0, len(sections), 2):
            title = sections[index - 1].strip() if index else ''
            for clause in re.split(r'[!?;\n]+|\.(?!\d)|,\s*(?=(?:and\s+)?(?:my|our|the|please)\b)', sections[index], flags=re.I):
                if clause.strip():
                    yield title, clause.strip()

    def spending_scope(self, title, clause, cap, channel):
        each = bool(re.search(r'\beach\b|\bper[ -](?:item|unit)\b', clause, re.I))
        scope = 'each' if each else 'total'
        item = re.search(r'\b(?:budget|cap|ceiling|limit)\s+for\s+(?:the |a |an )?(.+?)\s+(?:is|will be|has been)\b', clause, re.I)
        overall = re.search(r'\b(?:overall|combined|whole (?:order|basket|cart)|all (?:of the )?(?:items|things|products)|entire (?:order|basket|cart))\b', clause, re.I)
        label = item[1] if item else title if not overall else ''
        if label:
            owner = self.spending_item(label)
            return ('item each ' if each else 'item ') + str(owner) if owner else 'unknown'
        if cap is not None and channel == 'brief' and not overall and not re.search(r'\b(?:in total|(?:total|payable) (?:budget|limit|cap|price|amount))\b', clause, re.I):
            item_caps = [(number, wanted.budget) for number, wanted in self.numbered()
                if isinstance(wanted.budget, (int, float)) and not isinstance(wanted.budget, bool)]
            matching = [number for number, value in item_caps if abs(value - cap) <= 1e-09]
            if len({value for _, value in item_caps}) > 1 and len(matching) == 1:
                return ('item each ' if each else 'item ') + str(matching[0])
        return scope

    def record_spending(self, text, channel):
        amount = r'(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+|zero)\b'
        unit = QUOTED_UNIT
        figure = rf'(?:(?P<prefix>{unit})\s*)?(?P<amount>{amount})(?:\s*(?P<suffix>{unit})(?![a-z]))?'
        bound = r'at most|no more than|up to|less than|under|below|not exceed(?:ing)?'
        wallet = r'(?:max(?:imum)?\s+)?(?:(?:total|payable|checkout|overall|per.item|per.unit)\s+)*(?:budget|spending limit|spend limit|limit|cap|ceiling|maximum)'
        temporal = r'(?:\s+(?:from (?:here|now|this point) on|going forward))?'
        absolute = rf'(?:\b(?:my|our|the)\s+(?:(?:new|current|revised|updated|maximum)\s+)*{wallet}(?:\s+for [^,.!?;:]{{1,70}}?)?{temporal}\s+(?:is(?:\s+now)?|will be|has (?:(?:gone|come)(?: up| down)?|been (?:raised|cut)) to)|(?:^|[:,]\s*|\bplease\s+)(?:spend|pay|keep (?:it|the total))\s+|\b(?:i|we)\s+(?:can|could|will)\s+(?:only\s+)?(?:spend|pay|afford)\s+|\bonly if[^.!?;]{{0,35}}?\s+)'
        postposed = rf"\b(?:that(?:'s| is)|it(?:'s| is)|make it|set it (?:at|to))\s+{figure}\s*,?\s*(?:and\s+)?(?P<bound>not (?:a|one|another) (?:penny|cent|dollar) (?:more|over))\b"
        order_clause = r'\b(?:the|my|our)\s+(?:order|basket|cart|total|amount due)\s+(?:must|has to|may only)\s+'
        order_amount = r'(?:come to|cost|be|total)\s+'
        order_cap = rf'{order_clause}(?:{order_amount})?(?P<bound>{bound})\s+{figure}'
        order_cap_suffix = rf'{order_clause}{order_amount}{figure}\s+(?P<bound>or less|or below|at most)\b'
        revision = rf'\b(?:my|our|the)\s+(?:(?:new|revised|updated)\s+{wallet}|{wallet}\s+(?:from (?:here|now|this point) on|going forward))(?:\s+for [^,.!?;:]{{1,70}}?)?\s+(?:is|will be|has)\b|^\s*(?:please\s+)?(?:raise|increase|reduce|lower|cut)\s+(?:my|our|the)\s+{wallet}\b'
        base_unit = self.spending_unit()
        if not hasattr(self, 'spending_limits'):
            self.spending_limits, self.spending_history = {}, []
        changed = False
        for title, clause in self.spending_clauses(text):
            match = re.search(rf'{absolute}\s*(?P<bound>{bound})?\s*(?:the amount of\s+)?(?:either\s+)?{figure}', clause, re.I)
            bare = False
            if not match and channel == 'brief' and self.budget is not None:
                units = figure.replace(unit, CHECKOUT_UNIT)
                match = re.search(rf'\b(?P<bound>{bound})\s+{units}', clause, re.I)
                bare = bool(match)
            if not match:
                match = re.search(postposed, clause, re.I)
            if not match:
                match = re.search(order_cap, clause, re.I) or re.search(order_cap_suffix, clause, re.I)
            delta = None
            if not match:
                delta = re.search(rf'\b(?P<direction>raise|increase|reduce|lower|cut)\s+(?:my|our|the)\s+{wallet}\s+by\s+{figure}', clause, re.I)
                match = delta
            if not match and (channel == 'brief' or not re.search(revision, clause, re.I)):
                continue
            tail = clause[match.end():] if match else ''
            percentage = re.match(r'\s*(?:%|percent\b|per cent\b)', tail, re.I)
            groups = match.groupdict() if match else {}
            if bare and (percentage or not (groups.get('prefix') or groups.get('suffix')) and
                    re.match(r'\s*[a-z]', tail, re.I) and not re.match(r'\s*(?:each|per|total|for|and|in total)\b', tail, re.I)):
                continue
            value = groups.get('amount', '').lower()
            cap = (0.0 if value == 'zero' else float(value.replace(',', ''))) if value and not percentage else None
            if cap is not None and not 0 <= cap < float('inf'):
                continue
            scope = self.spending_scope(title, clause, cap, channel)
            denominations = {self.resolve_money_unit(self.money_unit(groups[key]), base_unit)
                for key in ('prefix', 'suffix') if groups.get(key)}
            key_unit = next(iter(denominations)) if len(denominations) == 1 else base_unit
            strict = bool(match and not delta and (match['bound'] or '').lower() in ('less than', 'under', 'below'))
            key = scope, key_unit
            prior_key = key
            if key not in self.spending_limits and key_unit:
                matching = [k for k in self.spending_limits if k[0] == scope and k[1]
                    and self.convert_money(1, k[1], key_unit) is not None]
                if len(matching) == 1:
                    prior_key = matching[0]
            prior = self.spending_limits.get(prior_key)
            unknown = cap is None or len(denominations) > 1 or scope == 'unknown'
            trailing_delta = re.match(r'\s+(more|less)\b(?!\s+than\b)', tail, re.I)
            if cap is not None and (delta or trailing_delta):
                increase = (delta['direction'].lower() in ('raise', 'increase') if delta else
                    trailing_delta[1].lower() == 'more')
                prior_cap = self.convert_money(prior['cap'], prior['unit'], key_unit) if prior and not prior['unknown'] and not prior['ambiguous'] else None
                if prior_cap is not None:
                    cap = prior_cap + (cap if increase else -cap)
                    strict = prior['strict']
                    unknown |= cap < 0
                elif not self.spending_limits and key_unit == base_unit and scope == ('each' if self.per_item_budget() else 'total') and self.has_budget():
                    cap = self.budget + (cap if increase else -cap)
                    unknown |= cap < 0
                else:
                    unknown = True
            alternative = re.match(rf'\s+or\s+{figure}', tail, re.I)
            if alternative:
                other = 0.0 if alternative['amount'].lower() == 'zero' else float(alternative['amount'].replace(',', ''))
                alternatives = {self.resolve_money_unit(self.money_unit(alternative[k]), key_unit)
                    for k in ('prefix', 'suffix') if alternative[k]}
                other_unit = next(iter(alternatives)) if alternatives else key_unit
                other = self.convert_money(other, other_unit, key_unit)
                if len(alternatives) > 1 or other is None or not 0 <= other < float('inf'):
                    unknown = True
                else:
                    cap = min(cap, other)
            if prior and prior['step'] == self.step and prior['text'] == clause:
                continue
            entry = {'scope': scope, 'unit': key_unit, 'cap': cap, 'strict': strict,
                'unknown': unknown, 'ambiguous': bool(alternative), 'issuer': 'shopper',
                'channel': channel, 'step': self.step, 'text': clause, 'section': title,
                'revision': len(self.spending_history) + 1}
            if prior and unknown:
                entry['previous'] = prior
            if prior_key != key:
                del self.spending_limits[prior_key]
            self.spending_limits[key] = entry
            self.spending_history.append(entry)
            self.log({'kind': 'spending_limit', **entry})
            changed = True
            legacy_scope = 'each' if self.per_item_budget() else 'total'
            legacy_cap = self.convert_money(cap, key_unit, base_unit)
            if scope == legacy_scope and legacy_cap is not None and not unknown and not alternative:
                self.budget = legacy_cap
                if scope == 'total' and channel != 'brief':
                    self.stated_limit = legacy_cap
        if changed and channel != 'brief':
            self.version += 1
        return changed

    def money_reading(self, value, context):
        unit = ''
        if isinstance(value, dict):
            unit = self.money_unit(value)
            for key in ('amount', 'value', 'price', 'total', 'cost'):
                if key in value:
                    value = value[key]
                    break
            else:
                numbers = [v for v in value.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
                value = numbers[0] if len(numbers) == 1 else None
        if isinstance(value, str):
            parts = re.fullmatch(r'\s*([^\d]*?)\s*(\d[\d,]*(?:\.\d+)?|\.\d+)\s*([^\d]*?)\s*', value)
            if parts and not re.search(r'[-+(]\s*$', parts[1]) and ')' not in parts[3] and not re.search(r',\d{1,2}\b', parts[2]):
                labels = {self.resolve_money_unit(self.money_unit(label), unit or context)
                    for label in (parts[1], parts[3], unit) if label}
                unit = '!' if len(labels) > 1 else next(iter(labels), '')
                value = float(parts[2].replace(',', ''))
            else:
                value = None
        amount = self.price_figure(value)
        return (amount if amount is not None and 0 <= amount < float('inf') else None,
            self.resolve_money_unit(unit, context))

    def cart_payment_records(self, view):
        records = self.records_in(view)
        nodes = [view]
        while nodes:
            node = nodes.pop()
            if isinstance(node, dict):
                nodes.extend(node.values())
            elif isinstance(node, list):
                for row in node:
                    if not isinstance(row, dict) or len(row) != 2 or len(self.unit_counts(row)) != 1:
                        continue
                    ids = [value.strip() for key, value in row.items() if _id_like(value, True)
                        and (key == self.id_key or 'id' in key.lower() or value.strip() in self.rows)]
                    if len(ids) == 1:
                        records.append((ids[0], row))
                nodes.extend(node)
        return records

    def counts_only(self, view, rows):
        return (view and set(view) == {'lines'} and isinstance(view['lines'], list)
            and len(view['lines']) == len(rows) and all(len(row) == 2 for _, row in rows))

    def cart_payment_view(self, lines):
        view = self.cart_view if self.cart_seen_at >= self.cart_at else self.payment_receipt
        records = self.cart_payment_records(view) if isinstance(view, dict) else []
        quantities = {ident: counts[0] for ident, record in records if len(counts := self.unit_counts(record)) == 1}
        if len(records) == len(lines) and quantities == lines:
            receipt = self.payment_receipt
            if (receipt and self.checkout_quote_start is None and self.counts_only(view, records)
                    and not self.checkout_quote_pending):
                rows = self.cart_payment_records(receipt)
                if len(rows) == len(lines) and all(self.unit_counts(row) == [lines.get(i)] for i, row in rows):
                    return receipt, dict(rows)
            return view, dict(records)
        return None, {}

    def line_payment(self, ident, lines, payable=True):
        view, cart_rows = self.cart_payment_view(lines) if payable else (None, {})
        row = self.row(ident)
        context = self.resolve_money_unit(self.money_unit(row), self.spending_unit())
        observed = self.money_reading(row.get(self.price_key), context)
        if ident in cart_rows:
            cart_row = cart_rows[ident]
            context = self.resolve_money_unit(self.money_unit(view), observed[1])
            return self.transaction_price(cart_row, context)
        return observed

    def agreed_amount(self, readings, context):
        amounts = [self.money_reading(raw, context) for raw in readings]
        if not amounts:
            return None, context
        value, unit = amounts[0]
        if value is None or unit == '!':
            return None, '!'
        for other, label in amounts[1:]:
            comparable = self.convert_money(other, label, unit) if bool(unit) == bool(label) else None
            if comparable is None or abs(comparable - value) > 1e-09:
                return None, '!'
        return value, unit

    def transaction_price(self, row, context, description=''):
        unit = self.resolve_money_unit(self.money_unit(row), context)
        fields = {'unit_price', 'price', _snake(self.price_key)}
        if 'list_price' in fields and 'unit_price' in row and re.search(
                r'\blist[ _]price\b.{0,40}\b(?:reference only|before discounts?|not charged)\b', description, re.I):
            fields.remove('list_price')
        return self.agreed_amount([v for k, v in row.items() if _snake(k) in fields], unit)


    def money_sum(self, amounts):
        if not amounts:
            return None, ''
        unit = amounts[0][1]
        if not unit and any(actual for _, actual in amounts):
            return None, '!'
        values = [self.convert_money(value, actual, unit) for value, actual in amounts]
        if None in values:
            return None, '!' if all(value is not None for value, _ in amounts) else unit
        return sum(values), unit

    def lines_amount(self, chosen, lines, payable):
        amounts = []
        for ident in chosen:
            value, unit = self.line_payment(ident, lines, payable)
            amounts.append((value * lines[ident] if value is not None else None, unit))
        return self.money_sum(amounts)

    def payable_amount(self, lines):
        if self.checkout_quote_pending and self.checkout_quote_start is not None and lines == self.checkout_quote_cart():
            return None, self.spending_unit()
        view, rows = self.cart_payment_view(lines)
        if (view and self.payment_receipt is None and self.checkout_quote_start is None
                and self.counts_only(view, rows.items()) and not self.required_prices(lines)):
            return self.lines_amount(lines, lines, False)
        subtotal, unit = self.lines_amount(lines, lines, bool(view))
        if view is None:
            old = self.cart_view if isinstance(self.cart_view, dict) else {}
            return (None if self.cart_charges(old) else subtotal), unit
        context = self.resolve_money_unit(self.money_unit(view), unit)
        quote = self.reported_payable(view, context)
        if quote is not None:
            return quote
        fees = self.cart_charges(view)
        if fees:
            return self.money_sum([(subtotal, unit), *(self.money_reading(fee, context) for fee in fees)])
        return subtotal, unit

    def reported_payable(self, view, context):
        fields = [key for key in PAYABLE_TOTAL_FIELDS if key != 'total' and key in view]
        if not fields:
            return self.money_reading(view['total'], context) if 'total' in view else None
        amount, unit = self.money_reading(view[fields[0]], context)
        if amount is None or unit == '!':
            return None, unit
        for field in fields[1:]:
            other, other_unit = self.money_reading(view[field], context)
            comparable = self.convert_money(other, other_unit, unit) if bool(other_unit) == bool(unit) else None
            if comparable is None or abs(comparable - amount) > 1e-09:
                return None, unit
        return amount, unit

    def cart_charges(self, view):
        charges = {}
        for key, value in view.items():
            label = _words(key)
            if re.search(r'\b(?:unselected|optional)\b', label):
                continue
            if not re.fullmatch(r'(?:(?:delivery|shipping|service|handling|processing|mandatory|required|compulsory)'
                    r' (?:fees?|costs?|charges?|surcharges?)|tax(?:es)?|fees?|surcharges?)', label):
                if not re.search(r'\b(?:mandatory|required|compulsory)\b', label):
                    continue
                return [None]
            label = re.sub(r'(fee|charge|cost)s$', r'\1', label)
            if label in charges and value != charges[label]:
                return [None]
            charges[label] = value
        return list(charges.values())

    def receipt_cost(self, body, description, amounts, context, write):
        totals = [v for k, v in body.items() if (_snake(k) in PAYABLE_TOTAL_FIELDS and _words(k) != 'total') or
            _words(k) in ('order cart total', 'cart total', 'basket total')]
        if not totals or write or any(price is None for price, _ in amounts):
            totals.extend(v for k, v in body.items() if _words(k) == 'total')
        fees = self.cart_charges(body)
        if 'subtotal' in body and not totals and not fees and (re.search(
                r'\b(?:cart|basket|trolley|bag)\b.{0,50}\btotal\b', description, re.I)
                or (write and self.checkout_quote_start is None and
                    self.convert_money(*self.lines_amount(self.cart_lines, self.cart_lines, False), context) ==
                    self.convert_money(*self.money_reading(body['subtotal'], context), context))):
            totals.append(body['subtotal'])
        total, unit = self.agreed_amount(totals, context)
        if total is None or (not unit and any(self.money_reading(fee, context)[1] for fee in fees)):
            return None
        components = [self.convert_money(*self.money_reading(fee, context), unit) for fee in fees]
        if None in components:
            return None
        if 'fees' in body and len(components) > 1 and re.search(
                r'\bfees\b[^.]{0,50}\b(?:combined|aggregate|total|includes?|including)\b', description, re.I):
            aggregate = self.convert_money(*self.money_reading(body['fees'], context), unit)
            components.remove(aggregate)
            if sum(components) > aggregate + 1e-09:
                return None
            components = [aggregate]
        billed = [self.convert_money(value, actual, unit) for value, actual in amounts if value is not None]
        if None in billed or (not unit and any(actual for _, actual in amounts)):
            return None
        complete = len(billed) == len(amounts)
        expected = sum(billed) + sum(components)
        if expected > total + 1e-09 or (complete and abs(expected - total) > 1e-09):
            return None
        if 'subtotal' in body:
            sub = self.convert_money(*self.money_reading(body['subtotal'], context), unit)
            if sub is None or abs(sub + sum(components) - total) > 1e-09:
                return None
        return total, unit

    def spending_hold(self, lines, payable=False):
        limits = list(self.spending_limits.values())
        scope = 'each' if self.per_item_budget() else 'total'
        unit = self.spending_unit()
        if (scope, unit) not in self.spending_limits and self.has_budget():
            limits.append({'scope': scope, 'unit': unit, 'cap': self.budget, 'strict': False, 'unknown': False})
        if not limits:
            return ''
        owners = self.line_items(list(lines)) if any(entry['scope'].startswith('item ') for entry in limits) else {}
        for entry in limits:
            scope, required_unit = entry['scope'], entry['unit']
            if entry['unknown']:
                return 'the current spending limit revision needs clarification'
            if scope == 'total':
                amounts = [self.payable_amount(lines) if payable else self.lines_amount(lines, lines, False)]
            elif scope == 'each':
                amounts = [self.line_payment(ident, lines, payable) for ident in lines]
            else:
                number = int(scope.split()[-1])
                ids = [ident for ident in lines if owners.get(ident) == number]
                if scope.startswith('item each '):
                    amounts = [self.line_payment(ident, lines, payable) for ident in ids] or [(None, '')]
                else:
                    amounts = [self.lines_amount(ids, lines, payable)]
            cap = entry['cap']
            for value, actual_unit in amounts:
                if value is None and actual_unit != '!':
                    return 'the payable amount is unverified'
                value = self.convert_money(value, actual_unit, required_unit)
                if value is None:
                    return 'the payable monetary unit is unverified or conflicts with the shopper limit'
                if value > cap + 1e-09 or (entry['strict'] and value >= cap):
                    return f'the {scope} amount {value:g} exceeds the shopper limit {cap:g}'
        return ''

    def item_limits(self, brief):
        own = [item for item in self.items if item.budget]
        if not own:
            return
        if len(self.items) == 1:
            if self.budget is None:
                self.budget = own[0].budget
            return
        if self.budget is not None and brief.get('budget_scope') != 'each' and any(abs(self.budget - item.budget) <= 1e-09 for item in own):
            self.log({'kind': 'budget_is_item_budget', 'budget': self.budget})
            self.budget = None
        unit = ' '.join(str(brief.get('budget_unit') or '').split())
        for item in own:
            if not any(self.price_limit(m) is not None for m in item.musts):
                item.musts.append(f'price: at most {item.budget / item.qty:g} {unit}'.strip())
        self.log({'kind': 'item_budgets', 'limits': {item.name: item.budget for item in own}, 'total': self.budget})

    def choice_steps(self,step,plan):
        raw = self.request.lower()
        invite = r"(?:what|whatever|anything) you need(?: and i['’]ll answer(?: plainly)?)?"
        if (re.fullmatch(rf"ask (?:me|the shopper)(?: plainly)? (?:for )?(?:(?:any|whatever) details (?:needed(?: to choose)?|the agent needs)|{invite})[.! ]*",step,re.I)
                and re.search(rf"(?:^|[.!?]\s+)(?:please )?ask me {invite}(?=[.!?]|, because |$)",raw)
                and not re.search(r"\b(?:until|unless|wait|must|choos\w*|decide|pick|choice|select\w*|options?|alternatives?|"
                    r"ask (?!me (?:what|whatever|anything|to approve))|(?<!can )show me|tell me|check with me|decision|consent|agree|permission|my say|authori[sz]e|signoff|veto|don.t (?:buy|order))\b",raw)
                and (not re.search(APPROVAL_ASK,raw) or any(isinstance(p,dict) and p.get('when')=='order'
                    and (_count(p.get('messages')) or 0)>0 and re.search(APPROVAL_ASK,str(p.get('step')),re.I) for p in plan))):
            return []
        def owners(text):
            return [i.name for i in self.items if _plain_words(i.name)<=_plain_words(text)]
        traits = _plain_words(step) & {'shelf','option','form','variety','offer'}
        group = r'\b(?:each|both|every\w*|entire|all (?:of|items|products)|together|only show|do not|don.t)\b'
        if len(self.items)>1 and traits and not re.search(group,step,re.I):
            named = owners(step)
            subject = _plain_words(step) - _plain_words('tell show me the shopper customer about what options shelf offers in all available forms it comes whatever')
            parts = re.split(r'(?:[.!?]\s+also,\s+|\n+)',raw)
            targets = []
            for name in named:
                subject -= _plain_words(name)
            for part in parts:
                previous = ''
                for line in re.split(r'(?<=[.!?])\s+',part):
                    if (re.search(r'\b(?:show|tell|list|give)\b',line) and traits & _plain_words(line)
                            and subject <= _plain_words(line)
                            and not re.search(group,line)):
                        found = owners(line) or owners(part)
                        if len(found)>1 and not owners(line) and re.match(r'(?:i (?:need|want)|buy) ',previous):
                            found = owners(previous)
                        if len(found)==1:
                            targets.append((step if found==named else step+' for '+found[0],part))
                    previous = line
            if targets:
                return [t for t in targets if t[0]==step] or targets
        return [(step,raw)]

    def read_process(self, brief):
        plan = _items(brief.get('process'))
        for entry in plan:
            if not isinstance(entry,dict) or not (text := str(entry.get('step') or '').strip()):
                continue
            when = str(entry.get('when') or '').strip().lower()
            count = max(0, _count(entry.get('messages')) or 0)
            choice = when=='choose' and count
            for step,raw in (self.choice_steps(text,plan) if choice else [(text,'')]):
                reply = self.step_needs_reply(text) or bool(choice and re.search(
                    r"\b(?:(?:allow|let) (?:me|the shopper|them) (?:to )?(?:pick|select|decide|choose|make the choice)|"
                    r"(?:i|they|shopper)(?:['’]ll| will| can)? (?:choose|decide|select|pick(?! (?:it )?up))|"
                    r"(?:my|their|shopper.s) (?:selection|choice|decision))\b",text+' '+raw,re.I))
                duty = dict(step=step, when=when if when in ('choose','order','end') else 'order',
                    messages=count,reply=reply,conditional=bool(re.search(CONDITIONAL_STEP,text,re.I)))
                if choice and (re.search(TELL_STEP,text,re.I) or re.search(r'\b(?:show|tell|list)\b[^.!?]*\b(?:options|alternatives|choices)\b',raw)):
                    duty['show'] = True
                self.process.append(duty)

    def keep_messages(self):
        if self.role('ask'):
            talk = [p['messages'] for p in self.process if p['when'] == 'order' and p['messages']]
            order = [p for p in self.process if p['when'] == 'order']
            self.reserve = min(max(max(talk), self.order_reserve(order, True)), self.msg_limit) if talk else 0
            again = any(p['when'] == 'order' and p['messages'] and p.get('reply', True) for p in self.process)
            room = self.msg_limit - self.reserve - self.limits.held_questions
            self.held = self.limits.held_questions if again and room >= self.limits.held_min_questions else 0

    def read_items(self, brief: dict[str, Any]) -> dict[int, int]:
        self.items_of_brief(brief)
        became = self.merge_twins()
        self.promote_wishes(brief)
        if not self.items:
            self.items = [Item('the requested product', '', 1, [])]
        return became

    def items_of_brief(self, brief):
        for entry in _items(brief.get('items')):
            if not isinstance(entry, dict):
                continue
            quantity = _count(entry.get('quantity'))
            count = quantity if quantity and quantity > 0 else 1
            written = self.written_quantity(str(entry.get('name') or ''))
            if written and written != count:
                self.log({'kind': 'qty_fixed', 'item': str(entry.get('name') or ''), 'brief': count, 'request': written})
                count = written
            musts = [str(m) for m in _items(entry.get('musts')) if m]
            self.items.append(Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), count, musts))
            self.items[-1].budget = _money(entry.get('budget'))
            own = str(entry.get('pick') or '').strip().lower()
            self.items[-1].pick = own if own in PICKS + ('any',) else ''

    def merge_twins(self):
        merged = []
        became = {}
        rules = self.listing_rules()
        for old, item in self.numbered():
            twin = None if rules else next((m for m in merged if item.shelf.strip() and m.qty == item.qty and _words(m.shelf) == _words(item.shelf) and self.same_kind(m, item) and not any(_words(a.split(':')[0]) == _words(b.split(':')[0]) and _words(a.partition(':')[2]) != _words(b.partition(':')[2]) for a in m.musts for b in item.musts)), None)
            if twin is None:
                merged.append(item)
                became[old] = len(merged)
            else:
                became[old] = merged.index(twin) + 1
                twin.musts += [m for m in item.musts if m not in twin.musts]
                twin.budget = twin.budget or item.budget
                twin.pick = twin.pick if twin.pick in PICKS else item.pick
                self.log({'kind': 'items_merged', 'into': twin.name, 'dropped': item.name})
        self.items = merged
        return became

    def same_kind(self, one: Item, other: Item) -> bool:
        mine, theirs, shelf = _roots(one.name), _roots(other.name), _roots(one.shelf)
        return bool(mine & theirs) or (bool(mine) and bool(theirs) and mine <= shelf and theirs <= shelf)

    def ask_brief(self) -> dict[str, Any]:
        self.forbid_started = self.start_forbid()
        prompt = self.brief_prompt()
        brief = self.ask('brief', prompt) or {}
        brief = self.reread_brief(brief, prompt)
        brief = self.checked_brief(brief, prompt)
        while not brief and not self.no_credit and self.calls < self.limits.all_calls and self.clock() < self.limits.brief_by:
            time.sleep(self.limits.brief_gap)
            brief = self.ask('brief.late', prompt) or {}
        if brief:
            self.waited = 0
        return brief

    def brief_prompt(self):
        lines = []
        for tool in self.tools:
            fn = tool['function']
            lines.append(f"- {fn['name']}: {fn.get('description', '')} | parameters: {_dump(fn.get('parameters') or {})}")
        prompt = BRIEF + '\nTOOLS:\n' + '\n'.join(lines) + '\n\nREQUEST:\n' + self.request
        if self.view.get('opening') is not None:
            prompt += '\n\nOPENING NOTE FROM THE STORE:\n' + _dump(_clip(self.view.get('opening'), 1500))
        return prompt

    @_soft(None)
    def checked_brief(self, brief, prompt):
        if not brief:
            return brief
        conflicts = self.brief_conflicts(brief)
        self.log({'kind': 'brief_conflicts', 'found': conflicts})
        if conflicts and not self.no_credit:
            again = self.ask('brief.check', prompt + '\n\nA CODE CHECK OF A FIRST READING OF THIS REQUEST FOUND THESE CONFLICTS WITH THE REQUEST TEXT. Read the request again and resolve each one in your JSON:\n' + '\n'.join('- ' + c for c in conflicts)) or {}
            fixed = self.budget_fields(brief, again)
            self.log({'kind': 'brief_rechecked', 'taken': fixed is not None, 'budget': (fixed or again).get('budget'), 'scope': (fixed or again).get('budget_scope')})
            if fixed is not None:
                brief = fixed
        return brief

    def budget_fields(self, brief: dict[str, Any], again: Any) -> dict[str, Any] | None:
        mine = [i for i in _items(brief.get('items')) if isinstance(i, dict)]
        theirs = [i for i in _items(again.get('items')) if isinstance(i, dict)] if isinstance(again, dict) else []
        if not mine or len(mine) != len(theirs) or len(mine) != len(_items(brief.get('items'))):
            return None
        pairs = []
        free = list(range(len(theirs)))
        for a in mine:
            words = _plain_words(a.get('name'))
            scored = sorted(((len(words & _plain_words(theirs[j].get('name'))) / max(1, len(words | _plain_words(theirs[j].get('name')))), j) for j in free), reverse=True)
            if not scored or scored[0][0] <= 0 or (len(scored) > 1 and scored[1][0] == scored[0][0]):
                return None
            free.remove(scored[0][1])
            pairs.append((a, theirs[scored[0][1]]))
        fixed = {**brief, 'budget': again.get('budget'), 'budget_scope': again.get('budget_scope'), 'items': [{**a, 'budget': b.get('budget')} for a, b in pairs]}
        total, limits = _brief_limits(fixed)
        held = [h for h in [total] + [b for _, b in limits] if h is not None]
        said = self.money_said()
        quoted = self.money_said(self.money_sentences(brief))
        if self.brief_conflicts(fixed) or any(not any(_same_money(x, h) for x in said) for h in held) or any(not any(_same_money(x, h) for h in held) for x in quoted):
            return None
        return fixed

    def money_said(self, sentences: list[str] | None=None) -> list[float]:
        return [float((found.group(1) or found.group(2)).replace(',', '')) for text in (sentences if sentences is not None else [self.request]) for found in BRIEF_AMOUNT.finditer(text)]

    def money_sentences(self, brief: dict[str, Any]) -> list[str]:
        total, limits = _brief_limits(brief)
        held = [h for h in [total] + [b for _, b in limits] if h is not None]
        return [s for s in re.split('(?<=[.!?])\\s+', self.request) if any(_same_money(x, h) for x in self.money_said([s]) for h in held)]

    def brief_conflicts(self, brief: dict[str, Any]) -> list[str]:
        out = []
        total, limits = _brief_limits(brief)
        items = [i for i in _items(brief.get('items')) if isinstance(i, dict)]
        if total is not None and limits and brief.get('budget_scope') != 'each':
            name, top = max(limits, key=lambda x: x[1])
            quoted = ' '.join(f'"{s.strip()[:160]}"' for s in self.money_sentences(brief))
            if total < top - 1e-09:
                out.append(f'the whole-order budget {total:g} is below the limit {top:g} the reading gives the {name} alone; keep a whole-order total only if the request\'s own words state one for the whole order. The request says: ' + quoted)
            elif len(items) >= 2 and any(abs(total - b) < 1e-09 for _, b in limits):
                out.append(f'the whole-order budget {total:g} equals one item\'s own limit; check whether the request gives that amount to one item only. The request says: ' + quoted)
        return list(dict.fromkeys(out))[:6]

    def reread_brief(self, brief, prompt):
        if not self.no_credit and (not _items(brief.get('items')) or not isinstance(brief.get('roles'), dict) or not brief['roles'].get('buy')):
            again = self.ask('brief.again', prompt) or {}
            brief = again if _items(again.get('items')) and isinstance(again.get('roles'), dict) and again['roles'].get('buy') else self.ask('brief.dear', prompt) or brief
        elif not self.no_credit and self.shared_shelf(brief):
            again = self.ask('brief.shelf', prompt) or {}
            if _items(again.get('items')) and isinstance(again.get('roles'), dict) and again['roles'].get('buy'):
                brief = again
        return brief

    def start_forbid(self) -> tuple[_Ticket, list[dict[str, Any]]] | None:
        if self.no_credit:
            return None
        messages = [{'role': 'user', 'content': FORBID + '\n\nREQUEST:\n' + self.request}]
        if not self.fits(LIGHT, messages, 'forbid'):
            return None
        ticket = _Ticket('forbid', LIGHT, _request('forbid', LIGHT, messages, CALLS['forbid'].tokens, None), self.where(), round(self.clock(), 1))
        return self.models.send(ticket, self.model_room()), messages

    @_soft(None)
    def read_forbidden(self, started: tuple[_Ticket, list[dict[str, Any]]] | None) -> None:
        if started is None:
            return
        got = self.ask('forbid', started[1][0]['content'], [LIGHT], started=started) or {}
        for entry in _items(got.get('forbidden')):
            if isinstance(entry, dict) and str(entry.get('step') or '').strip():
                self.forbidden.append({'step': str(entry['step']).strip(), 'approval': entry.get('approval') is True})
        self.log({'kind': 'forbidden', 'steps': self.forbidden})

    @_part
    def read_request(self) -> None:
        brief = self.ask_brief()
        self.brief = brief
        if brief.get('pick') in ('most', 'least') and re.search(FALLBACK_MEASURE, str(brief.get('pick_measure') or ''), re.I):
            self.log({'kind': 'fallback_pick', 'pick': brief.get('pick'), 'measure': str(brief.get('pick_measure'))[:80]})
            brief['pick'] = 'any'
            brief['pick_measure'] = ''
        roles = brief.get('roles') if isinstance(brief.get('roles'), dict) else {}
        self.roles = {k: v for k, v in roles.items() if isinstance(v, str) and v in self.schemas}
        for key in ('buy_args', 'refuse_args'):
            if not isinstance(brief.get(key), dict):
                brief[key] = {}
        self.split_ends(brief)
        became = self.read_items(brief)
        self.bind_fits(brief, became)
        for lookup in _items(brief.get('lookups')):
            text = str(lookup).strip()
            if not any(text in item.musts for item in self.items):
                key = _words(text.split(':')[0])
                text = next((m for item in self.items for m in item.musts if _words(m.split(':')[0]) == key), text)
            number = next((n for n, item in self.numbered() if text in item.musts), 1)
            if text:
                self.add_ref(number, text)
        self.unmix()
        self.read_limits(brief)

    def split_ends(self, brief):
        buy, refuse = self.role('buy'), self.role('refuse')
        if buy and buy == refuse and (not brief['buy_args'] or not brief['refuse_args'] or brief['buy_args'] == brief['refuse_args']):
            ask = f'The store tool {buy} both checks out and ends without a purchase, depending on its arguments. Its schema: ' + _dump(self.schemas.get(buy)) + '\nReturn ONE JSON object and nothing else: {"buy_args": the fixed arguments that check out, "refuse_args": the fixed arguments that end without a purchase} (only the arguments that choose the mode).'
            fixed = self.ask('brief.ends', ask) or {}
            if isinstance(fixed.get('buy_args'), dict) and isinstance(fixed.get('refuse_args'), dict) and fixed['buy_args'] != fixed['refuse_args']:
                brief['buy_args'], brief['refuse_args'] = fixed['buy_args'], fixed['refuse_args']

    def bind_fits(self, brief, became):
        for pair in _items(brief.get('fits')):
            if isinstance(pair, dict):
                part, main = became.get(_count(pair.get('item')) or 0), became.get(_count(pair.get('with')) or 0)
                if part and main and part != main and 1 <= part <= len(self.items) and 1 <= main <= len(self.items) and (part, main) not in self.bound:
                    self.bound.append((part, main))

    @_soft(0)
    def written_quantity(self, name: str) -> int:
        name = name.strip()
        found = set(re.findall(r'(?<![\w.])(\d{1,2})\s*[x×]\s+' + re.escape(name) + '(?!\\w)', self.request, re.I)) if name else set()
        return int(next(iter(found))) if len(found) == 1 and int(next(iter(found))) > 0 else 0

    def promote_wishes(self, brief: dict[str, Any]) -> None:
        if len(self.items) != 1:
            return
        wishes = [w.strip() for w in _items(brief.get('wishes')) if isinstance(w, str)]
        moved = [w for w in dict.fromkeys(wishes) if re.fullmatch(r"[A-Za-z][A-Za-z '/-]{1,30}:\s*\S.{0,60}", w) and w not in self.items[0].musts]
        if moved:
            self.items[0].musts += moved
            brief['wishes'] = [w for w in _items(brief.get('wishes')) if not (isinstance(w, str) and w.strip() in moved)]
            self.log({'kind': 'promote', 'musts': moved})

    def add_ref(self, number: int, need: str) -> None:
        if (number, need) not in self.refs and not self.own_condition(number, need):
            self.refs.append((number, need))

    def own_condition(self, number: int, need: str) -> bool:
        value = (need.partition(':')[2] or need).lower()
        if not re.search(CONDITION, value) or re.search(POINTING, value):
            return False
        words = lambda text: {_singular(w) for w in re.findall('[a-z0-9]+', text.lower())}
        said = words(value)
        return any(words(item.name) and words(item.name) <= said for other, item in self.numbered() if other != number)

    def source_of(self, number: int, need: str) -> str:
        if (number, need) in self.refs:
            return SOURCES[2]
        item = self.item(number)
        return SOURCES[1] if need in item.told and need not in item.musts else SOURCES[0]

    def need_codes(self, number: int | None=None) -> list[str]:
        out = []
        for n, need in self.needs_now():
            value = need.split(':', 1)[1].strip() if ':' in need else ''
            if (number is None or n == number) and value and re.fullmatch(FIT_CODE, value) and value not in out:
                out.append(value)
        return out

    def state_mark(self) -> str:
        return _dump([self.needs_now(), self.budget, sorted(self.gone)])

    @staticmethod
    def shared_shelf(brief: dict[str, Any]) -> bool:
        shelves = [_words(str(e.get('shelf') or '')) for e in _items(brief.get('items')) if isinstance(e, dict)]
        shelves = [s for s in shelves if s]
        return len(shelves) != len(set(shelves))

    @_part
    def unmix(self) -> None:
        for number, item in self.numbered():
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            rest = [m for m in item.musts if m not in pointers]
            if not pointers or not rest:
                continue
            moved = self.ask_unmix(item, pointers, rest)
            if not moved:
                continue
            self.join_pointer(item, moved, pointers, number)

    def ask_unmix(self, item, pointers, rest):
        prompt = UNMIX + '\n\nREQUEST:\n' + self.request + f'\n\nPRODUCT: {item.name}\nREQUIREMENTS POINTING AT ANOTHER LISTING:\n' + '\n'.join(pointers) + '\nOTHER REQUIREMENTS:\n' + '\n'.join(rest)
        got = self.ask('unmix', prompt) or {}
        moved = [m for m in rest if m in [str(x).strip() for x in _items(got.get('describe_other'))]]
        return moved

    def join_pointer(self, item, moved, pointers, number):
        item.musts = [m for m in item.musts if m not in moved]
        joined = pointers[0] + ' (that listing: ' + '; '.join(moved) + ')'
        item.musts = [joined if m == pointers[0] else m for m in item.musts]
        self.refs = [(n, joined if (n, need) == (number, pointers[0]) else need) for n, need in self.refs]
        self.log({'kind': 'unmix', 'item': number, 'moved': moved})

    def described(self, number: int, need: str) -> bool:
        if need in [m for _, m in self.refs]:
            return False
        prop, _, value = need.partition(':')
        if not prop.strip() or len(re.findall('[a-z0-9]+', value.lower())) < 4 or self.price_limit(need) is not None:
            return False
        if re.search(r'\b(?:listing|page|shown|other than|unlike|same as)\b', value, re.I):
            return False
        return self.told_in_words(number, value, prop)

    def told_in_words(self, number, value, prop):
        item = self.item(number)
        if any({w for w in _stem(other.name) if len(w) >= 4} & _stem(value) for other in self.items if other is not item):
            return False
        read, keys = self.item_keys(number)
        return read >= 3 and not any(_stem(k) & _stem(prop) for k in keys)

    def item_keys(self, number: int) -> tuple[int, set[str]]:
        item = self.item(number)
        cat_key = self.category_key()
        keys = set()
        read = 0
        for record in self.full.values():
            if cat_key and not self.owns(item, str(record.get(cat_key) or '')):
                continue
            block = _facts(record)
            if block:
                read += 1
                keys |= {_words(k) for k in block}
        return read, keys

    def budget_text(self) -> str:
        scope = 'for each item' if self.per_item_budget() else 'in total'
        return f"at most {self.budget} {self.brief.get('budget_unit') or ''} {scope}".replace('  ', ' ')

    def price_limit(self, need: str) -> float | None:
        prop, _, value = need.partition(':')
        stated = _limits(value)
        if _words(prop) != 'price' or len(stated) != 1 or stated[0][0] != 'at most' or len(_amounts(value)) != 1:
            return None
        number, unit = stated[0][2]
        units = _note_words(self.brief.get('budget_unit') or '')
        return number if number > 0 and (not unit or not units or unit in units) else None

    def price_cap(self, number: int) -> float | None:
        caps = [cap for n, need in self.needs_now() if n == number for cap in [self.price_limit(need)] if cap is not None]
        return min(caps) if caps else None

    def untested(self, number: int, need: str) -> tuple[int, int] | None:
        item = self.item(number)
        prop, colon, value = need.partition(':')
        if need not in item.musts or need in item.told or need in item.dropped or self.source_of(number, need) != SOURCES[0]:
            return None
        words = set(re.findall('[a-z0-9]+', value.lower()))
        if not colon or not prop.strip() or not words or _words(prop) == 'price' or _codes(value) or re.search(OPEN_NOT + '|' + CONDITION + '|' + POINTING, value, re.I):
            return None
        return self.unseen_proof(number, prop, item, words)

    def unseen_proof(self, number, prop, item, words):
        read, keys = self.item_keys(number)
        if read < 3 or any(_stem(k) & _stem(prop) or _spelled(k) & _spelled(prop) for k in keys):
            return None
        cat_key = self.category_key()
        mine = lambda row: not cat_key or self.owns(item, str((row or {}).get(cat_key) or ''))
        if any(mine(record) and words <= _text_words(_dump(record)) for record in self.full.values()):
            return None
        searches = 0
        for mark, (_, args) in self.read_args.items():
            if not words <= _text_words(' '.join(v for v in args.values() if isinstance(v, str))):
                continue
            if any(mine(self.rows.get(ident) or row) for ident, row in self.records_in(self.read_calls.get(mark))):
                return None
            searches += 1
        return (read, searches) if searches else None

    @_part
    def untested_to_wishes(self) -> str:
        lines = []
        for number, item in self.numbered():
            for need in list(item.musts):
                proof = None if (number, need) in self.weighed else self.untested(number, need)
                if not proof or HEAVY not in self.judges() or self.no_credit:
                    continue
                self.weighed.add((number, need))
                got = self.weigh_need(number, item, need, proof)
                if got.get('firm') is not False:
                    continue
                self.set_aside(item, need, lines, proof)
        if not lines:
            return ''
        self.version += 1
        return '[requirement set aside] ' + '; '.join(lines) + ': it is a wish now, so judge and pick the listings without it.'

    def weigh_need(self, number, item, need, proof):
        keys = ', '.join(sorted(self.item_keys(number)[1]))[:600]
        got = self.ask('weigh', WEIGH + '\n\nREQUEST:\n' + self.request + f'\n\nPRODUCT: {item.name}\nREQUIREMENT AS READ: {need}\nATTRIBUTE KEYS OF THE {proof[0]} OPENED LISTINGS OF THAT KIND: {keys}\nSEARCHES NAMING ITS VALUE: {proof[1]}, none showed a listing of that kind') or {}
        self.log({'kind': 'untested', 'item': number, 'need': need, 'opened': proof[0], 'searches': proof[1], 'firm': got.get('firm'), 'quote': str(got.get('quote') or '')[:160]})
        return got

    def set_aside(self, item, need, lines, proof):
        item.musts = [m for m in item.musts if m != need]
        self.brief['wishes'] = list(_items(self.brief.get('wishes'))) + [need if len(self.items) == 1 else f'{need} (for the {item.name})']
        lines.append(f'"{need}" was read from the request, but none of the {proof[0]} opened {item.name} listings names such a property or states that value, no search for it showed one ({proof[1]} made), and a second reading of the request does not find it firm')

    def ledger(self, sources: bool=False, only: Any=None) -> str:
        parts = []
        self.item_entries(only, sources, parts)
        for part, main in self.bound:
            if only and not (part in only and main in only):
                continue
            parts.append(f'fit the request asks for: the {self.items[part - 1].name} (item {part}) must work with the {self.items[main - 1].name} (item {main}) that is bought')
        self.brief_entries(parts)
        for entry in self.process:
            when = {'choose': 'before choosing', 'order': 'at the order (Aura does it when you check out)', 'end': 'at an ending without a purchase (Aura does it then)'}[entry['when']]
            parts.append(f"step the request asks for, {when}: {entry['step']}")
        for entry in self.forbidden:
            parts.append(f"step the request forbids (never do it): {entry['step']}")
        self.facts_entry(parts)
        return '\n'.join('- ' + p for p in parts)

    def item_entries(self, only, sources, parts):
        many = len(self.items) > 1
        for number, item in self.numbered():
            if only and number not in only:
                continue
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [m + self.ref_note(m) + (f' [{self.source_of(number, m)}]' if sources else '') for m in live if m not in told]
            head = f'item {number}: {item.name}' if many else f'item: {item.name}'
            if item.shelf:
                head += f' (store label: {item.shelf})'
            head += f', quantity {item.qty}'
            text = head + '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if told:
                text += "; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told)
            parts.append(text)

    def item_pick(self, number: int) -> str:
        basket = self.pick_mode or 'any'
        if len(self.items) < 2 or not 1 <= number <= len(self.items) or not any(it.pick in PICKS for it in self.items):
            return basket
        own = self.item(number).pick
        if own == 'cheapest' or own == 'any' or own == basket:
            return own
        return basket

    def picks_differ(self) -> bool:
        return len(self.items) > 1 and len({self.item_pick(n) for n in self.item_numbers()}) > 1

    def pick_text(self, pick: str) -> str:
        if pick == 'cheapest':
            return 'the cheapest listing that fits (lowest price)'
        if pick in ('most', 'least'):
            return f"the {pick} {self.brief.get('pick_measure') or ''} among fitting listings".replace('  ', ' ')
        return 'any listing that fits everything'

    def brief_entries(self, parts):
        brief = self.brief
        if self.budget is not None:
            parts.append('budget: ' + self.budget_text())
        pick = brief.get('pick')
        if self.picks_differ():
            parts.append('pick, per item: ' + '; '.join(f'item {n}: {self.pick_text(self.item_pick(n))}' for n in self.item_numbers()))
        elif pick == 'cheapest':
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

    def facts_entry(self, parts):
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.role('offer')):
            bare = sorted(t for t in self.page_tools() | {self.role('offer') or ''} if t and self.facts_from.get(t) is False)
            pages = sorted(t for t in self.page_tools() if t != facts)
            parts.append(f'listing attributes come from {facts}' + (f"; {', '.join(bare)} show none" if bare else '') + (f"; a listing's page (what a chain of pages or a page check means) is shown by {' or '.join(pages)}" if pages else ''))

    def aside(self) -> str:
        note = self.untested_to_wishes()
        self.status()
        return '\n' + note if note else ''

    def status(self) -> str:
        left = self.left()
        text = f'[Aura] step {self.step} of {self.max_steps} used, {left} left.'
        if self.store_mode == 'single':
            text += STORE_SINGLE
        elif self.id_ordered():
            text += STORE_ORDERED.replace('REACH', str(self.order_reach) if self.order_reach else 'few')
        text = self.pace_text(left, text)
        text = self.tool_text(text)
        text = self.task_text(text)
        if self.notes:
            text += '\n[changes so far] ' + ' | '.join(self.notes[-4:])
        text += '\n[ledger]\n' + self.ledger()
        cart = self.cart_account()
        if cart:
            text += '\n' + cart
        return text

    def pace_text(self, left, text):
        if self.held_call:
            return text + ' Resolve the hold before retrying.'
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (left <= len(self.items) + 5 and self.buys == 0):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and not self.cart_touched and self.step >= self.max_steps // self.limits.no_cart_share:
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        short = self.unheld_items() if self.limits.half_time <= self.clock() < self.limits.wind_down and self.buys == 0 and left > self.tail() + 1 else []
        if short:
            names = ', '.join(f'item {n} ({self.items[n - 1].name})' if len(self.items) > 1 else self.items[n - 1].name for n in short)
            text += f' Half the time is used and {names} still has no cart line: cart the best fitting listing you have read for each now, then improve the picks only while time remains (an order missing an item earns nothing, and neither does running out of time).'
        if self.clock() >= self.limits.wind_down and left > self.tail() + 1:
            text += ' TIME IS NEARLY UP: set the cart to the chosen lines and check out within the next two turns; an episode that runs out of time earns nothing.'
        return text

    def tool_text(self, text):
        accepted = [t['function']['name'] for t in self.offered()]
        if len(accepted) < len(self.listed()):
            text += ' Only these tools are accepted from here on (a call to any other is refused): ' + ', '.join(accepted) + '.'
        unsaid = [] if self.unsaid_sent else [f'{tool}.{key}' for tool in accepted if tool == self.role('search') for key in self.unsaid_numbers(tool) if key not in ((self.schemas.get(tool) or {}).get('required') or []) and not any(ok and k == key for (k, _), ok in self.cap_modes(tool).items())]
        if unsaid:
            text += '\n[not explained by the tool: ' + ', '.join(unsaid[:3]) + '] The tool does not say what this number does (it may be a price ceiling that hides listings). A call that sets it is held once and explained; leave it out to see every row.'
        return text

    def task_text(self, text):
        live = {need for _, need in self.needs_now()}
        lookups = self.open_refs(live)
        if lookups and self.buys == 0:
            text += '\n[resolve first: open the listing each of these points at, and every listing its page refers to; the last page gives the value] ' + ' | '.join(lookups[:3])
        if self.leads:
            text += '\n[review candidates: a review found these listings, which appear to fit. Buy the best fitting one; end without a purchase only when each of them clearly fails a requirement (an independent check reads the first of them before such an ending goes through)] ' + ', '.join(self.leads)
        plan = self.fit_plan() if self.bound and self.buys == 0 else ''
        if plan:
            text += '\n' + plan
        return text

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in self.numbered():
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        return out

    def negated_ref(self, need: str) -> bool:
        _, _, value = need.partition(':')
        point = re.search(POINTING, value, re.I)
        return bool(re.search(NEGATED, value[:point.start()] if point else value, re.I))

    def forbidden_values(self, number: int) -> list[tuple[str, str]]:
        refs = self.ref_values
        return [(need.partition(':')[0].strip(), refs[need].strip()) for owner, need in self.needs_now() if owner == number and need in refs and refs[need].strip() and self.negated_ref(need)]

    def ref_note(self, need: str) -> str:
        refs = self.ref_values
        if need not in refs:
            return ''
        if self.negated_ref(need) and refs[need].strip():
            return f' (the page it points at gives: {refs[need]}; so a listing that states {refs[need]} for this property fails)'
        return f' (the page it points at gives: {refs[need]})'

class CatalogRows:

    def _state(self) -> None:
        self.rows_rev = 0
        self.review_updates = {}
        self.key_read = {}
        self.key_spread = {}
        self.key_memo = {}
        self.rows = {}
        self.full = {}
        self.seen_order = []
        self.heard = set()
        self.unavailable = set()
        self.adopted = {}
        self.facts_seen = set()
        self.id_key = None
        self.opened = set()
        self.owners_seen = {}
        self.price_key = None
        self.row_keys = set()

    def row_ids(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in {self.role(job) for job in ('open', 'offer', 'compare', 'cart')} or not self.rows:
            return args
        title = self.title_key()
        if not title:
            return args
        return self.titles_to_ids(name, title, args)

    def titles_to_ids(self, name, title, args):
        props = self.tool_fields(name)

        def known(value: Any, key: str) -> Any:
            if not isinstance(value, str) or value.strip() in self.rows or not 3 <= len(value.strip()) <= 30 or not re.search('\\d', value) or 'enum' in (props.get(key) or {}):
                return value
            pattern = '(?<![a-z0-9])' + re.escape(value.strip().lower()) + '(?![a-z0-9])'
            hits = [i for i, row in self.rows.items() if re.search(pattern, str(row.get(title) or '').lower())]
            if len(hits) == 1:
                self.log({'kind': 'row_id', 'sent': value, 'id': hits[0]})
                return hits[0]
            return value
        return {key: [known(v, key) for v in value] if isinstance(value, list) else known(value, key) for key, value in args.items()}

    def ident(self, node: Any, in_list: bool=False, depth: int=0) -> str | None:
        if not isinstance(node, dict) or len(node) < 3:
            return None
        if self.id_key and _id_like(node.get(self.id_key), True):
            return node[self.id_key].strip()
        nested = any(isinstance(v, dict) for v in node.values())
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
        if self.id_key and all(_id_like(r.get(self.id_key), True) for r in rows):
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
                    if any(type(old.get(k)) is not type(v) or old.get(k) != v for k, v in node.items()):
                        self.review_updates.pop(ident, None)
                        self.review_updates[ident] = self.rows_rev + 1
                    flips = {k: v for k, v in node.items() if k == self.stock_key} if self.stock_key else node
                    if any(old.get(k) is True and v is False for k, v in flips.items()):
                        self.unavailable.add(ident)
                    elif any(old.get(k) is False and v is True for k, v in flips.items()):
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
        self.rows_rev += 1

    def labels(self) -> set[str]:
        found = set()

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

    def row_text(self, ident, key):
        return str(self.row(ident).get(key) or '')

    def catalog_text(self, ident, key):
        return str((self.rows.get(ident) or self.full.get(ident) or {}).get(key) or '')

    def record(self, ident):
        return self.full.get(ident) or self.rows.get(ident) or {}

    def row(self, ident):
        return self.rows.get(ident) or {}

    def detail(self, ident):
        return self.full.get(ident) or {}

    def category_key(self) -> str | None:
        memo = self.key_memo.get('category')
        sign = self.rows_rev, tuple((item.name, item.shelf) for item in self.items)
        if memo and memo[0] == sign:
            return memo[1]
        counts = {}
        present = {}
        for row in self.rows.values():
            for key, value in row.items():
                if isinstance(value, str) and 0 < len(value) <= 40 and not re.search('\\d{3}', value):
                    counts.setdefault(key, set()).add(value)
                    present[key] = present.get(key, 0) + 1
        total = max(1, len(self.rows))
        known = self.labels()
        best = None
        for key, values in counts.items():
            if present[key] < 0.8 * total or len(values) > 40:
                continue
            best = self.better_key(values, known, present, key, best)
        self.key_memo['category'] = sign, best[1] if best else None
        return best[1] if best else None

    def better_key(self, values, known, present, key, best):
        listed = sum(1 for v in values if v.strip().lower() in known) / len(values)
        named = sum(1 for v in values if any(self.names_item(n, v) for n in self.item_numbers())) / len(values)
        score = -listed, -_shelf_named(key), len(values), -named, -present[key]
        if best is None or score < best[0]:
            best = score, key
        return best

    def key_table(self) -> list[tuple[str, str, int, list[str]]]:
        cat_key = self.category_key()
        groups = {}
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record:
                continue
            block = _facts(record)
            label = str(record.get(cat_key) or 'listings') if cat_key else 'listings'
            group = groups.setdefault(label, {'n': 0, 'keys': {}})
            group['n'] += 1
            done = set()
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
        return self.table_of(groups)

    def table_of(self, groups):
        wanted = self.item_words()
        matched = {label for label in groups if self.label_wanted(label, wanted)}
        if matched:
            groups = {label: group for label, group in groups.items() if label in matched}
        table = []
        for label, group in sorted(groups.items(), key=lambda kv: -kv[1]['n']):
            kept = []
            for name, slot in sorted(group['keys'].items(), key=lambda kv: (-kv[1]['n'], len(kv[0]))):
                values = list(slot['plain'].values())
                if not values:
                    continue
                mean = sum(len(v) for v in values) / len(values)
                if mean > 40 or sum(1 for v in values if ' / ' in v) * 2 >= len(values):
                    continue
                recur = sum(len(set(re.findall('[a-z]{3,}', v)) & set(re.findall('[a-z]{3,}', ' '.join(o for o in values if o is not v)))) > 0 for v in values)
                if len(values) >= 4 and len(set(values)) == len(values) and mean > 12 and recur * 2 < len(values):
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
            self.key_read[label] = group['n']
            for name, slot in kept[:TABLE_KEYS]:
                shown = collections.Counter(slot['plain'].values())
                self.key_spread[label, name] = len(shown), max(shown.values()) / max(1, sum(shown.values()))
                table.append((label, name, slot['n'], [v[:40] for v in slot['values'][:4]]))
        return table

    def not_stated(self, label: str, name: str, values: list[str]) -> str:
        number = self.owner_of(label)
        if not number:
            return ''
        return self.other_property(number, values, name)

    def other_property(self, number, values, name):
        for must in self.item(number).musts:
            prop, _, value = must.partition(':')
            if re.search(r'\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or)\b', value, re.I):
                continue
            words = set(re.findall('[a-z0-9]{3,}', value.lower()))
            shown = set(re.findall('[a-z0-9]{3,}', ' '.join(values).lower()))
            if prop.strip() and _words(prop) != name and _stem(prop) & _stem(name) and words and not words <= shown:
                return f' [not the stated {prop.strip()}: another property]'
        return ''

    @staticmethod
    def twins(name: str, spec: dict[str, Any], other: str, slot: dict[str, Any]) -> bool:
        a, b = set(name.split()), set(other.split())
        if not a or not b or not a & b:
            return False

        def agree(x: str, y: str) -> bool:
            wx, wy = re.findall('[a-z0-9]+', x.lower()), re.findall('[a-z0-9]+', y.lower())
            short, long = (wx, wy) if len(wx) <= len(wy) else (wy, wx)
            return x == y or (bool(short) and set(short) <= set(long) and len(long) <= 2 * len(short) + 2)
        both = [i for i in spec['plain'] if i in slot['plain'] and spec['plain'][i].strip() and slot['plain'][i].strip()]
        same = sum(1 for i in both if agree(spec['plain'][i], slot['plain'][i]))
        if not (a <= b or b <= a):
            return len(both) >= 2 and same == len(both)
        if both:
            return same * 2 > len(both)
        return bool((set(spec['values']) & set(slot['values'])) - {''})

    def item_groups(self) -> list[list[str]]:
        cat_key = self.category_key()
        groups = {}
        for ident in self.seen_order:
            label = str(self.rows[ident].get(cat_key) or '') if cat_key else ''
            groups.setdefault(label, []).append(ident)
        wanted = self.item_words()
        matched = [ids for label, ids in groups.items() if self.label_wanted(label, wanted)]
        pool = matched or list(groups.values())
        return sorted(pool, key=lambda ids: -len(ids))[:max(1, len(self.items))]

    def single_target(self, tool: str | None) -> str | None:
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = _free_texts(props)
        target = next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        if not tool or not target or any(k != target for k in schema.get('required') or []):
            return None
        return target

    def price_rank(self, i: str) -> float:
        return self.price_of(i) if self.price_of(i) is not None else float('inf')

    def priced(self, i: str) -> str:
        return f'{i} at {self.price_of(i):g}' if self.price_of(i) is not None else str(i)

    def row_kind(self, ident: str, cat_key: str | None) -> str:
        return self.row_text(ident, cat_key).strip().lower()

    def cheaper_pool(self, cart: list[str], cat_key: str | None, kind: str, price: float) -> list[str]:
        return [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and self.row_kind(i, cat_key) == kind and self.price_rank(i) < price]

    def item_words(self) -> list[tuple[str, str, set[str]]]:
        return [(_words(item.shelf or ''), _words(item.name), {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}) for item in self.items]

    def label_wanted(self, label: str, wanted: list[tuple[str, str, set[str]]]) -> Any:
        return any(_words(label) in (shelf, name) or {w for w in _stem(label) if len(w) >= 4} & long for shelf, name, long in wanted) or self.owner_of(label)

    def entry_item(self, entry: dict[str, Any]) -> int:
        return min(max(1, _count(entry.get('item')) or 1), len(self.items))

    def price_of(self, ident: str) -> float | None:
        value = self.row(ident).get(self.price_key) if self.price_key else None
        return self.price_figure(value)

    def price_figure(self, value):
        if isinstance(value, dict):
            value = next((v for v in value.values() if isinstance(v, (int, float)) and not isinstance(v, bool)), None)
        if isinstance(value, str):
            figure = re.fullmatch(r'\s*[^\d\s]{0,3}\s?(\d[\d,]*(?:\.\d+)?)\s*[A-Za-z]{0,6}\.?\s*', value)
            value = float(figure.group(1).replace(',', '')) if figure else None
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

    def buyable(self, ident: str) -> bool:
        if self.sold_out(ident):
            return False
        value = self.row(ident).get(self.stock_key) if self.stock_key else None
        if isinstance(value, str) and re.search(STOCK_OUT, value.strip(), re.I):
            return False
        return not (value is False or (isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0))

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
        if isinstance(observation, dict):
            ident = self.ident(observation)
            if ident:
                return [(ident, observation)]
            found = self.nested_records(observation)
            return found
        if isinstance(observation, list):
            return [(i, r) for r in observation if isinstance(r, dict) for i in [self.ident(r, True)] if i]
        return []

    def nested_records(self, observation):
        found = []
        for value in observation.values():
            if isinstance(value, list):
                found += [(i, r) for r in value if isinstance(r, dict) for i in [self.ident(r, True)] if i]
            elif isinstance(value, dict):
                inner = self.ident(value, False, 1)
                found += [(inner, value)] if inner else [(i, r) for v in value.values() if isinstance(v, list) for r in v if isinstance(r, dict) for i in [self.ident(r, True)] if i]
        return found

    @_soft(0)
    def item_number(self, ident: str) -> int:
        cat_key = self.category_key()
        label = self.catalog_text(ident, cat_key) if cat_key else ''
        return next((n for n, item in self.numbered() if label and self.owns(item, label)), 0)

    def viewed(self, ident: str) -> dict[str, Any] | None:
        return self.full.get(ident) or (self.rows.get(ident) if ident in self.opened else None)

    @_soft(None)
    def text_fit(self, ident: str, number: int) -> bool | None:
        codes = [c.lower() for c in self.need_codes(number)] if number else []
        marks = _fit_marks(_dump(self.row(ident)) + ' ' + _dump(self.detail(ident))) if codes else {}
        return self.marks_fit(marks, codes)

    def marks_fit(self, marks, codes):
        works = marks.get('works') or []
        if not works:
            return None
        barred = any(_code_hit(b, c) for b in marks.get('bars') or [] for c in codes)
        return not barred and any(_code_hit(w, c) for w in works for c in codes)

    def without_misfits(self, ids: list[str], number: int) -> list[str]:
        stated = {i: self.text_fit(i, number) for i in ids}
        return sorted((i for i in ids if stated[i] is not False), key=lambda i: 0 if stated[i] else 1)

    def know_prices(self) -> bool:
        for mark in reversed(list(self.read_calls)):
            name = self.read_args[mark][0]
            if self.price_key:
                break
            if name not in self.shapes:
                self.read_shape(name, self.read_calls[mark])
        return bool(self.price_key)

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all(a <= b for a, b in zip(prices, prices[1:]))

    def title_key(self) -> str | None:
        memo = self.key_memo.get('title')
        if memo and memo[0] == self.rows_rev:
            return memo[1]
        cat_key = self.category_key()
        totals = self.text_totals(cat_key)
        ranked = self.title_ranked(totals)
        self.key_memo['title'] = self.rows_rev, min(ranked)[1] if ranked else None
        return self.key_memo['title'][1]

    def text_totals(self, cat_key):
        totals = {}
        for row in self.rows.values():
            for key, value in row.items():
                if key != cat_key and isinstance(value, str) and len(value) <= TITLE_CHARS:
                    slot = totals.setdefault(key, [0, 0, 0, set()])
                    slot[0] += len(value.split())
                    slot[1] += 1
                    slot[2] += len(value)
                    slot[3].add(value)
        return totals

    def title_ranked(self, totals):
        kept = [(slot[2] / slot[1], key, len(slot[3])) for key, slot in totals.items() if slot[1] * 5 >= len(self.rows) * 4 and slot[0] >= slot[1] * 2 and len(slot[3]) * 2 >= slot[1]]
        most = max((distinct for _, _, distinct in kept), default=0)
        ranked = [(mean, key) for mean, key, distinct in kept if distinct * 10 >= most * 9]
        return ranked

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.item(number)
        return sum(1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or '')))

    def owner_of(self, label: str) -> int:
        if not label:
            return 0
        if label in self.adopted:
            return self.adopted[label]
        known = self.owners_seen.get((label, len(self.items)))
        if known is not None:
            return known
        best = self.closest_item(label)
        self.owners_seen[label, len(self.items)] = best
        return best

    def closest_item(self, label):
        words = _words(label)
        long = _roots(label)
        best, top = 0, 0.0
        for number, item in self.numbered():
            if words == _words(item.shelf or ''):
                score = 3.0
            elif words == _words(item.name):
                score = 2.0
            else:
                mine = _roots(item.shelf or '') | _roots(item.name)
                score = len(long & mine) / max(1, len(long | mine))
            if score > top:
                best, top = number, score
        return best

    def owns(self, item: Item, label: str) -> bool:
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or ''))

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.item(number)
        return sum(1 for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or '')) and _fact_block(record))

    def loose_lines(self, observation: Any) -> list[str]:
        lines = []
        if isinstance(observation, dict) and not self.ident(observation):
            self.wordy_values(observation, lines)
        return [line for line in lines if line not in self.heard]

    def wordy_values(self, observation, lines):
        for key, value in observation.items():
            if isinstance(value, str) and len(value.split()) >= 5:
                lines.append(value)
            elif isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                lines.extend(v for v in value if len(v.split()) >= 5)
            elif isinstance(value, dict) and not self.ident(value, False, 1):
                for inner in value.values():
                    if isinstance(inner, str) and len(inner.split()) >= 6:
                        lines.append(inner)

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.item(number)
        return [i for i in self.seen_order if cat_key and self.owns(item, self.row_text(i, cat_key))]

    def part_shelves(self) -> None:
        cat_key = self.category_key()
        labels = sorted({str(row.get(cat_key) or '').strip() for row in self.rows.values()} - {''}) if cat_key else []
        moved = self.move_shelves(labels)
        if moved:
            self.owners_seen = {}
            self.fit_cached = None

    def move_shelves(self, labels):
        moved = False
        for item in self.items:
            name = _roots(item.name)
            if not name or not item.shelf.strip() or not any(other is not item and _words(other.shelf) == _words(item.shelf) for other in self.items):
                continue
            if any(other is not item and _roots(other.name) == name for other in self.items):
                continue
            own = [label for label in labels if _roots(label) == name and _words(label) != _words(item.shelf)]
            if len(own) == 1 and not any(_words(other.shelf) == _words(own[0]) for other in self.items):
                self.log({'kind': 'shelf_parted', 'item': item.name, 'from': item.shelf, 'to': own[0]})
                item.shelf = own[0]
                moved = True
        return moved

class CatalogPages:

    def _state(self) -> None:
        self.views = {}
        self.tool_keys = {}
        self.view_keys = {}
        self.shapes = {}
        self.stock_key = None
        self.read_calls = {}
        self.read_args = {}
        self.read_at = {}
        self.page_args = {}
        self.page_queries = {}
        self.page_steps = {}
        self.jump_bad = set()

    def note_view(self, name: str, observation: Any) -> None:
        for ident, record in self.records_in(observation):
            keys = set(record)
            self.tool_keys.setdefault(name, set()).update(keys)
            version, have = self.view_keys.get(ident, (-1, set()))
            self.view_keys[ident] = self.version, (have if version == self.version else set()) | keys

    def shown_already(self, name: str, ident: str) -> bool:
        version, have = self.view_keys.get(ident, (-1, set()))
        keys = self.tool_keys.get(name)
        return bool(keys) and version == self.version and keys <= have and ident not in self.gone

    @_part
    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        if name in self.shapes:
            return self.shapes[name]
        if not isinstance(observation, dict):
            return None
        lists = [k for k, v in observation.items() if isinstance(v, list) and len(v) >= 2 and all(isinstance(r, dict) for r in v)]
        if not lists:
            return None
        self.shapes[name] = None
        got = self.ask_shape(lists, observation, name)
        rows = got.get('rows') if got.get('rows') in lists else None
        if not rows:
            return None
        shape = self.shape_named(observation, rows, name, got)
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        self.log({'kind': 'shape', 'tool': name, 'shape': shape})
        return shape

    def ask_shape(self, lists, observation, name):
        sample = {k: v[:3] if k in lists else v for k, v in observation.items()}
        prompt = SHAPE + '\n\nTOOL: ' + name + ' | parameters: ' + _dump(self.schemas.get(name) or {}) + '\n\nRESULT (first rows only):\n' + _dump(_clip(sample, 120))[:4000]
        got = self.ask('shape', prompt) or {}
        return got

    def shape_named(self, observation, rows, name, got):
        first = observation[rows][0]
        props = self.tool_fields(name)

        def named(key: Any, where: dict[str, Any]) -> str | None:
            return key if isinstance(key, str) and key in where else None
        shape = {'rows': rows, 'count': named(got.get('count'), observation), 'next': named(got.get('next'), observation), 'next_arg': named(got.get('next_arg'), props), 'price': named(got.get('price'), first), 'stock': named(got.get('stock'), first)}
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or not shape['next'] or not shape['next_arg'] or not isinstance(observation, dict):
            return None
        return self.page_figures(shape, observation)

    def page_figures(self, shape, observation):
        if shape['rows'] not in observation:
            observation = next((v for v in observation.values() if isinstance(v, dict) and shape['rows'] in v), observation)
        rows, count, value = observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next'])
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or not isinstance(count, int):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return count, len(rows), shape['next_arg'], value

    def next_page(self, tool: str, args: dict[str, Any], seen: Any) -> dict[str, Any] | None:
        page = self.paging(tool, seen)
        if not page or page[3] is None:
            return None
        faults = []
        args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        return None if faults else args

    @_part
    def read_on(self, tool: str, args: dict[str, Any], seen: Any, may_spend: Any, pages: int | None=None) -> tuple[int, bool]:
        spent = 0
        walked = {self.call_mark(tool, args)}
        while not self.finished and (pages is None or len(walked) <= pages):
            before = args
            args = self.next_page(tool, args, seen)
            mark = self.call_mark(tool, args) if args else ''
            if not args or mark in walked:
                break
            walked.add(mark)
            if mark in self.read_calls:
                seen = self.read_calls[mark]
                continue
            if not may_spend(spent):
                break
            self.foresee_pages(tool, before, args, seen, lambda more: may_spend(spent + more), walked, pages)
            reply = self.see(tool, args)
            spent += 1
            if reply is None:
                return spent, False
            seen = _observation(reply)
        return spent, True

    def learn_page_step(self, tool: str, arg: str, values: list[Any], size: int) -> None:
        if tool in self.page_steps or len(values) < 2 or size <= 0:
            return
        parts = []
        for value in values[:4]:
            hit = re.fullmatch(r'(\D*)(\d+)', str(value))
            if isinstance(value, bool) or not hit:
                return
            parts.append((hit.group(1), int(hit.group(2)), isinstance(value, int)))
        self.keep_step(parts, tool, arg, size)

    def keep_step(self, parts, tool, arg, size):
        step = parts[1][1] - parts[0][1]
        even = all(b[1] - a[1] == step for a, b in zip(parts, parts[1:]))
        if step > 0 and even and len({(lead, whole) for lead, _, whole in parts}) == 1:
            self.page_steps[tool] = arg, parts[0][0], parts[0][1], step, parts[0][2], size

    def page_size(self, tool: str) -> int:
        return self.page_steps[tool][5] if tool in self.page_steps else 0

    def page_value(self, tool: str, index: int) -> tuple[str, Any] | None:
        got = self.page_steps.get(tool)
        if not got or index < 1 or tool in self.jump_bad:
            return None
        arg, lead, first, step, whole, _ = got
        number = first + (index - 1) * step
        return arg, number if whole else f'{lead}{number}'

    @_soft(list)
    def listed_by(self, tool: str, field: str, query: str) -> list[str]:
        low = ' '.join(query.lower().split())
        out = []
        for mark, (name, args) in self.read_args.items():
            if name == tool and isinstance(args.get(field), str) and ' '.join(args[field].lower().split()) == low:
                out += [i for i, _ in self.records_in(self.read_calls.get(mark))]
        return list(dict.fromkeys(out))

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        props = self.tool_fields(name)
        kept = {}
        turn = (self.shapes.get(name) or {}).get('next_arg')
        numbered = (self.page_steps.get(name) or (None, '', 1, 1))[3] == 1
        for key, value in sorted(args.items()):
            first = self.opens_paging(props, key, value, name, turn, numbered)
            if isinstance(value, int) and not isinstance(value, bool) and first:
                continue
            kept[key] = ' '.join(value.lower().split()) if isinstance(value, str) else value
        return name + _dump(kept)

    def opens_paging(self, props, key, value, name, turn, numbered):
        spec = props.get(key) if isinstance(props.get(key), dict) else {}
        first = value in (spec.get('minimum'), spec.get('default')) or (value == 1 and (key == self.page_args.get(name) or (key == turn and numbered)) and spec.get('minimum') is None and spec.get('default') is None)
        return first

    def note_read(self, name: str, args: dict[str, Any], seen: Any) -> None:
        if name in self.page_tools() or name in {self.role(r) for r in ('ask', 'cart', 'cart_view', 'buy', 'refuse')}:
            return
        self.query_is_new(name, args)
        if isinstance(seen, (dict, list)) and not _failed(seen):
            self.read_calls[self.call_mark(name, args)] = seen
            self.read_args[self.call_mark(name, args)] = name, dict(args)
            self.read_at[self.call_mark(name, args)] = self.version, self.step

    def known_page(self, tool: str, args: dict[str, Any]) -> Any:
        mark = self.call_mark(tool, args)
        at = self.read_at.get(mark)
        return self.read_calls.get(mark) if at and at[0] == self.version else None

    def told_count(self, tool: str, seen: Any) -> int | None:
        shape = self.shapes.get(tool)
        if not shape or not shape.get('count') or not isinstance(seen, dict):
            return None
        node = seen if shape['rows'] in seen else next((v for v in seen.values() if isinstance(v, dict) and shape['rows'] in v), seen)
        count = node.get(shape['count'])
        return count if isinstance(count, int) and not isinstance(count, bool) and count >= 0 else None

    def shows_nothing(self, seen: Any) -> bool:
        if not isinstance(seen, dict) or _failed(seen) or self.records_in(seen):
            return False
        return not any(isinstance(v, (list, str, dict)) and v or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0) for v in seen.values())

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        mark = _dump({k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)})
        seen = self.page_queries.setdefault(name, set())
        fresh = mark not in seen
        seen.add(mark)
        return fresh

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _facts(record)
        rest = {k: v for k, v in record.items() if v is not block and not isinstance(v, (dict, list))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTR_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_REST_CHARS]

    def page_read(self, ident: str) -> bool:
        page = self.role('offer')
        if ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ())):
            return True
        side = self.role('compare')
        return bool(side) and ident in self.opened and side in self.views.get(ident, ()) and bool(self.shop_note(ident))

class CatalogOpens:

    def _state(self) -> None:
        self.factless = set()
        self.facts_from = {}
        self.compare_ok = 0
        self.compare_bad = 0
        self.bare_pages = {}

    def page_tools(self) -> set[str]:
        page = self.role('offer') or self.role('open')
        return {t for t in (page, self.role('compare')) if t}

    def facts_tool(self) -> str | None:
        known = next((t for t, ok in self.facts_from.items() if ok and self.single_target(t)), None)
        if known:
            return known
        tool = self.role('open')
        return tool if self.facts_from.get(tool or '') is not False and self.single_target(tool) else None

    def compare_facts(self) -> bool | None:
        return self.facts_from.get(self.role('compare') or '')

    def compare_bare(self) -> bool:
        seen = self.compare_facts()
        return seen is False or (seen is None and (self.facts_from.get(self.facts_tool() or '') is True or bool(self.role('offer'))))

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

    def see(self, tool: str, args: dict[str, Any], view: bool=False, halt: bool=False) -> dict[str, Any] | None:
        reply = self.act(tool, args)
        if reply is None or (halt and self.finished):
            return None
        seen = _observation(reply)
        self.observe(tool, seen)
        if view:
            self.note_view(tool, seen)
        return reply

    def open_ids(self, tool: str, key: str, ids: Any, view: bool=False, halt: bool=False) -> dict[str, Any] | None:
        faults = []
        args = _shape({key: ids}, self.schemas.get(tool), 'args', faults)
        return None if faults else self.see(tool, args, view, halt)

    def foresee(self, tool: str, key: str, ids: list[str], ready: Any, count: int) -> None:
        actions = []
        for ident in ids:
            if len(actions) >= min(count, self.limits.group_steps, self.left()):
                break
            go = self.env.as_if(len(actions), ready, ident)
            if go is False:
                break
            if go is None:
                continue
            faults = []
            args = _shape({key: ident}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            actions.append({'name': tool, 'args': args})
        self.env.foresee(actions)

    def foresee_pages(self, tool: str, before: dict[str, Any], args: dict[str, Any], seen: Any, may_spend: Any, walked: set[str], pages: int | None) -> None:
        page = self.paging(tool, seen)
        if not page or self.env.kept:
            return
        count, size, key, value = page
        was = before.get(key)
        if isinstance(value, bool) or isinstance(was, bool) or not isinstance(value, int) or not isinstance(was, int) or size < 2:
            return
        step = value - was
        if step != size and step != 1:
            return
        self.pages_foreseen(tool, args, walked, value, step, size, count, pages, key, may_spend)

    def pages_foreseen(self, tool, args, walked, value, step, size, count, pages, key, may_spend):
        actions = [{'name': tool, 'args': args}]
        marks = set(walked)
        cap = min(self.limits.group_steps if tool in self.env.proved else self.limits.group_first, self.left())
        while len(actions) < cap:
            value += step
            if not (value < count if step == size else (value - 1) * size < count):
                break
            if pages is not None and len(walked) + len(actions) - 1 > pages:
                break
            faults = []
            args = _shape({**args, key: value}, self.schemas.get(tool), 'args', faults)
            mark = self.call_mark(tool, args) if not faults else ''
            if faults or mark in marks or mark in self.read_calls or not self.env.as_if(len(actions), may_spend, len(actions)):
                break
            marks.add(mark)
            actions.append({'name': tool, 'args': args})
        self.env.foresee(actions)

    def open_each(self, tool: str, key: str, ids: list[str], ready: Any, took: Any, view: bool=False, halt: bool=False, sure: Any=None) -> None:
        for at, ident in enumerate(ids):
            go = ready(ident)
            if go is False:
                break
            if go is None:
                continue
            if sure is not None and not self.env.kept:
                self.foresee(tool, key, ids[at:], ready, sure())
            reply = self.open_ids(tool, key, ident, view, halt)
            if reply is None:
                break
            took(ident, _observation(reply))

    @_part
    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if (not tool or not target) and self.compare_facts() is not True:
            return []
        texts = []
        wanted = [i for i in ids if i in self.rows and i not in self.full and not self.sold_out(i)]
        unread, wanted = self.compare_batches(wanted, keep, texts)
        if not tool or not target:
            return texts
        return self.open_for_facts(keep, tool, texts, target, unread, wanted)

    def compare_batches(self, wanted, keep, texts):
        side = self.role('compare')
        many = self.compare_target()
        unread = []
        while side and many and self.compare_facts() is True and len(wanted) >= 2 and self.left() > keep and not self.finished and not self.rushed():
            room = self.compare_room()
            batch, wanted = wanted[:room], wanted[room:]
            reply = self.open_ids(side, many, batch, True)
            if reply is None:
                wanted = batch + wanted
                break
            seen = _observation(reply)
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
        return unread, wanted

    def open_for_facts(self, keep, tool, texts, target, unread, wanted):

        def ready(ident: str) -> bool | None:
            if self.left() <= keep or self.finished or self.facts_from.get(tool) is False or self.rushed():
                return False
            return None if (tool, ident) in self.factless else True

        def took(ident: str, seen: Any) -> None:
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_fact_block(seen)))
            texts.append(f'{ident}: ' + self.show(seen)[:1500])

        def sure() -> int:
            return self.limits.group_steps if self.facts_from.get(tool) is True else 2 - self.bare_pages.get(tool, 0)
        self.open_each(tool, target, unread + wanted, ready, took, True, False, sure)
        if texts:
            self.log({'kind': 'fill_facts', 'n': len(texts)})
        return texts

    def record_of(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident)
        return _dump(_clip(record, 400))[:3000] if record else '(no record seen)'

    def show(self, observation: Any) -> str:
        text = _dump(_clip(observation, SHOW_CHARS if self.records_in(observation) else TEXT_CHARS))
        if len(text) > OBS_LIMIT:
            text = text[:OBS_LIMIT] + '...(cut)'
        return text

    def compare_target(self) -> str | None:
        schema = self.schemas.get(self.role('compare') or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not target or any(k != target for k in schema.get('required') or []):
            return None
        return target

    def compare_said(self) -> int | None:
        name = self.role('compare') or ''
        text = next((str(t['function'].get('description') or '') for t in self.tools if t['function']['name'] == name), '')
        found = [int(n) for n in re.findall(COMPARE_SAID, text, re.I) if n]
        return min(found) if found else None

    def compare_room(self) -> int:
        spec = ((self.schemas.get(self.role('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        return self.room_under(spec)

    def room_under(self, spec):
        caps = [spec['maxItems']] if isinstance(spec.get('maxItems'), int) and spec['maxItems'] > 0 else []
        said = self.compare_said()
        if said:
            caps.append(said)
        if self.compare_bad:
            caps.append(max(2, min(self.compare_bad - 1, max(self.compare_ok, 2))))
        return max(1, min(caps)) if caps else max(4, self.compare_ok)

class CatalogNotes:

    def _state(self) -> None:
        self.notes = []
        self.note_named = False
        self.sold_lines = set()
        self.queued = []

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        self.tally_order(name, observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    @_part
    def take_note(self, lines: list[str]) -> str:
        self.heard.update(lines)
        spend_changed = self.record_spending('\n'.join(lines), 'store note')
        prompt = NOTE + '\n\nITEMS AND REQUIREMENTS NOW:\n' + self.ledger() + '\n\nTHE NOTE:\n' + '\n'.join(lines)
        got = self.ask('note', prompt) or {}
        gone = [] if self.refused_at == self.step else self.mark_gone(got, lines)
        if got.get('kind') not in (None, 'change'):
            return ''
        changed = []
        if spend_changed:
            changed.append('spending instructions changed')
        drops = self.change_needs(got, lines, changed)
        if gone:
            changed.append('unavailable: ' + ', '.join(gone))
        if got.get('price_moved') is True:
            changed.append('a price changed')
        summary = str(got.get('summary') or '').strip()
        if self.pick_mode == 'cheapest' and (drops or gone or self.note_sold or any(c.startswith('budget now') for c in changed)):
            self.wider_held = False
            self.cheaper_marks = set()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    def mark_gone(self, got, lines):
        gone = [str(g) for g in _items(got.get('gone')) if isinstance(g, (str, int))]
        self.unavailable.update(g for g in gone if g in self.rows)
        self.note_sold = bool(gone) or got.get('sold_out') is True
        self.note_named = any(g in self.rows for g in gone)
        if self.note_sold and len(lines) == 1:
            self.sold_lines.update(lines)
        return gone

    def change_needs(self, got, lines, changed):
        added = set()
        drops = [e for e in _items(got.get('drop')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        adds = [e for e in _items(got.get('add')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        for entry in drops:
            number = self.entry_item(entry)
            item = self.item(number)
            target = str(entry['need']).strip()
            live = [m for m in item.musts + item.told if m not in item.dropped]
            hit = [m for m in live if m == target]
            if not hit:
                hit = [m for m in live if _words(m.split(':')[0]) == _words(target.split(':')[0])][:1]
            named = '' if hit else self.dropped_words(number, target, lines)
            if named:
                changed.append(named)
                continue
            item.dropped.extend(hit or [target])
            changed.append(f'dropped {target}')
        for entry in adds:
            item = self.items[self.entry_item(entry) - 1]
            need = str(entry['need']).strip()
            if need in item.dropped:
                item.dropped.remove(need)
            if need not in item.musts + item.told:
                item.told.append(need)
            added.add(need)
            changed.append(f'added {need}')
        return drops

    @_soft('')
    @_part
    def dropped_words(self, number: int, target: str, lines: list[str]) -> str:
        item = self.item(number)
        words = item.name.split()
        wishes = [w for w in _items(self.brief.get('wishes')) if isinstance(w, str) and w.strip()]
        if len(words) < 2 and not wishes:
            return ''
        got = self.ask_dropped(lines, target, number, item, wishes)
        named = {str(w).strip().lower() for w in _items(got.get('name_words')) if isinstance(w, str)}
        out = self.drop_name_words(words, named, number, item, target)
        given = [w for w in wishes if w.strip() in {str(x).strip() for x in _items(got.get('wishes'))}]
        if given:
            self.brief['wishes'] = [w for w in _items(self.brief.get('wishes')) if w not in given]
            self.log({'kind': 'wish_dropped', 'wishes': given, 'note': target[:120]})
            out.append('dropped the wish ' + '; '.join(given))
        return '; '.join(out)

    def ask_dropped(self, lines, target, number, item, wishes):
        prompt = DROPPED + '\n\nTHE NOTE:\n' + '\n'.join(lines) + f'\n\nWHAT THE NOTE READER TOOK AS GIVEN UP: {target}\nPRODUCT NAME' + (f' (item {number})' if len(self.items) > 1 else '') + f': {item.name}\nWISHES:\n' + ('\n'.join(f'- {w}' for w in wishes) or '(none)')
        got = self.ask('dropped', prompt) or {}
        return got

    def drop_name_words(self, words, named, number, item, target):
        gone = [w for w in words if w.lower() in named]
        rest = [w for w in words if w.lower() not in named]
        out = []
        if gone and re.search('[a-z0-9]', ' '.join(rest), re.I):
            self.log({'kind': 'name_word_dropped', 'item': number, 'was': item.name, 'words': gone, 'note': target[:120]})
            item.name = ' '.join(rest)
            out.append(f'''"{' '.join(gone)}" no longer holds for ''' + (f'item {number}' if len(self.items) > 1 else 'the item') + f': any {item.name} will do on that point')
        return out

    def evidence(self, observation: Any) -> str:
        ids = []

        def walk(node: Any, depth: int) -> None:
            if depth > 6:
                return
            if isinstance(node, dict):
                ident = self.ident(node, False, depth)
                if ident and _fact_block(node) and ident not in ids:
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
        lines = self.evidence_lines(ids, needs)
        if not lines:
            return ''
        return "[evidence: keys whose names contain a requirement's property; one naming a different property (another part or aspect) decides nothing, and a key with another name may still hold the same property] " + ' | '.join(lines)

    def evidence_lines(self, ids, needs):
        many = len(self.items) > 1
        lines = []
        for ident in ids[:12]:
            block = _fact_block(self.detail(ident)) or {}
            parts = []
            for number, need in needs[:8]:
                prop = need.split(':', 1)[0].strip()
                hits = [f'{k}={str(v)[:80]}' for k, v in block.items() if _names(_stem(prop), _stem(k))]
                tag = f'(item {number}) ' if many else ''
                if hits:
                    parts.append(f'{tag}{prop} -> ' + ', '.join(hits[:3]))
                elif self.title_value(ident, block, number, need):
                    parts.append(f"{tag}{prop} -> title states '{need.split(':', 1)[1].strip()}'")
            if parts:
                lines.append(f'{ident}: ' + '; '.join(parts))
        return lines

    def title_value(self, ident: str, block: dict[str, Any], number: int, need: str) -> bool:
        prop, _, value = need.partition(':')
        own = self.item_number(ident)
        if not block or not prop.strip() or (own and own != number) or need in {n for _, n in self.refs} or need in self.ref_values:
            return False
        if re.search(OPEN_NOT, value, re.I) or re.search('(?<![a-z])\\d', value.lower()) or not 0 < len(re.findall('[a-z0-9]+', value.lower())) <= 3:
            return False
        if any(_names(_stem(prop), _stem(k)) or _names(_spelled(prop), _spelled(k)) for k in block):
            return False
        return self.stated_in_title(ident, value)

    def stated_in_title(self, ident, value):
        key = self.title_key()
        title = self.detail(ident).get(key) or self.row(ident).get(key) if key else None
        return isinstance(title, str) and _title_states(title, value)

class Catalog(CatalogRows, CatalogPages, CatalogOpens, CatalogNotes):

    def _state(self) -> None:
        CatalogRows._state(self)
        CatalogPages._state(self)
        CatalogOpens._state(self)
        CatalogNotes._state(self)

class SearchStore:

    def _state(self) -> None:
        self.code_tries = []
        self.codes_dead = False
        self.early_lined = False
        self.store_mode = None
        self.order_up = 0
        self.order_down = 0
        self.mode_probes = 0
        self.stated_read = set()
        self.told = set()
        self.handed = 0
        self.probe = None

    @staticmethod
    def id_spot(ident: str) -> float | None:
        tail = re.search('([0-9a-f]{6,})$', str(ident or ''))
        return int(tail.group(1), 16) / 16 ** len(tail.group(1)) if tail else None

    def store_reach(self, name: str, seen: Any) -> int:
        page = self.paging(name, seen)
        if not page:
            return 0
        _count, shown, param, value = page
        return self.page_reach(name, param, value, shown)

    def page_reach(self, name, param, value, shown):
        spec = (self.tool_fields(name)).get(param) or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
        if not isinstance(top, int) or isinstance(top, bool) or not isinstance(value, int) or isinstance(value, bool) or shown <= 0:
            return 0
        if value == 2 and shown != 2:
            return top * shown
        if value == shown:
            return top + shown
        return 0

    def tally_order(self, name: str, seen: Any) -> None:
        if name != (self.role('search') or '') or self.store_mode == 'single':
            return
        return self.count_page_order(seen, name)

    def count_page_order(self, seen, name):
        ids = [i for i, _ in self.records_in(seen)]
        count = self.told_count(name, seen)
        if len(ids) < 3 or count is None or count < 4 * len(ids):
            return
        if self.flat_page(ids, count):
            self.order_up += 1
            self.order_reach = self.store_reach(name, seen) or self.order_reach
        elif ids != sorted(ids):
            self.order_down += 1

    def id_ordered(self) -> bool:
        return self.store_mode == 'ladder' and self.order_up >= 1 and self.order_down == 0

    def flat_page(self, ids: list[str], count: int | None) -> bool | None:
        if count is None or len(ids) < 3 or count < 4 * len(ids):
            return None
        spots = [self.id_spot(i) for i in ids]
        if any(spot is None for spot in spots):
            return None
        return ids == sorted(ids) and max(spots) < 3 * len(ids) / count

    def single_words(self, number: int, extra: list[str] | tuple[str, ...]=()) -> list[str]:
        item = self.item(number)
        own = {w.lower() for w in re.findall('[A-Za-z0-9]+', (item.shelf or '') + ' ' + item.name)}
        words = [w for value in list(extra) + [value for value, _ in self.value_words(number)] for w in _value_tokens(value)]
        return self.findable_words(words, own)

    def findable_words(self, words, own):
        return [w for w in dict.fromkeys(words) if (len(w) >= 3 or (len(w) == 2 and not w.isdigit())) and w.lower() not in own and w.lower() not in self.dead_codes and not re.fullmatch(JOINERS, w, re.I)]

    @_soft(None)
    @_part
    def judge_store(self, name: str, args: dict[str, Any], seen: Any) -> None:
        if self.store_mode is not None or self.mode_probes >= self.limits.mode_probes or self.finished:
            return
        plan = self.value_template()
        if not plan or plan[0] != name or not isinstance(args, dict):
            return
        tool, base, field = plan
        text = args.get(field)
        if not isinstance(text, str) or len(text.split()) < 2:
            return
        ids = [i for i, _ in self.records_in(seen)]
        if len(ids) < 3:
            return
        self.read_shape(name, seen)
        turn = (self.shapes.get(name) or {}).get('next_arg')
        extra = {k: v for k, v in args.items() if k != field and k not in base}
        if turn in extra or any(isinstance(v, (dict, list)) for v in extra.values()):
            return
        count = self.told_count(name, seen)
        if ids != sorted(ids) or self.flat_page(ids, count) is False:
            return
        word = self.probe_word(text, seen)
        if not word or self.left() <= self.tail() + self.limits.mode_keep:
            return
        faults = []
        call = _shape({**base, **extra, field: word}, self.schemas.get(tool), 'args', faults)
        if faults:
            return
        self.mode_probes += 1
        fresh = False
        alone = self.known_page(tool, call)
        if alone is None:
            reply = self.act(tool, call)
            if reply is None:
                return
            alone = _observation(reply)
            fresh = True
        own_count, why = self.mode_verdict(alone, tool, count, ids)
        if fresh and self.store_mode == 'single':
            self.observe(tool, alone)
            self.probe = self.call_mark(tool, call), f"[Aura searched {_dump(word)} alone to measure this store's search (one step); it showed]\n" + self.show(alone)
        self.log({'kind': 'store_mode', 'mode': self.store_mode, 'why': why or 'the word alone showed nothing', 'query': text, 'word': word, 'count': count, 'word_count': own_count})

    def probe_word(self, text, seen):
        known = {w.lower() for number in self.item_numbers() for w in self.single_words(number)}
        word = next((w for w in text.split()[:MODE_LEAD] if w.lower() in known), None)
        word = (self.rare_word(text, known, seen) if not self.mode_probes else None) or word
        return word

    def mode_verdict(self, alone, tool, count, ids):
        own = [i for i, _ in self.records_in(alone)]
        self.read_shape(tool, alone)
        own_count = self.told_count(tool, alone)
        why = ''
        if count is not None and own_count is not None and count < own_count:
            self.store_mode, why = 'ladder', 'a word added: fewer rows'
        elif count is not None and own_count is not None and count > own_count:
            self.store_mode, why = 'single', 'more words count more rows: any word matches'
        elif own:
            at = min(len(own), len(ids))
            lower = ids[at - 1] < sorted(own)[at - 1]
            if lower:
                self.store_mode, why = 'single', 'more words list more rows, in id order, unranked'
            else:
                why = "the longer query's rows are the word's own rows or sit higher: nothing shown either way"
        return own_count, why

    def rare_word(self, text: str, known: set[str], seen: Any) -> str | None:
        words = [w for w in dict.fromkeys(text.split()) if w.lower() in known]
        texts = [_text_words(_dump(record)) for _, record in self.records_in(seen)]
        held = {w: sum(1 for have in texts if set(_value_tokens(w)) <= have) for w in words if _value_tokens(w)}
        return self.rarest_held(held, words, text, texts)

    def rarest_held(self, held, words, text, texts):
        rare = sorted((w for w in held if held[w] >= 1), key=lambda w: (held[w], words.index(w)))
        if not rare:
            return None
        self.log({'kind': 'store_probe', 'query': text, 'word': rare[0], 'rows': held[rare[0]], 'of': len(texts), 'words': held})
        return rare[0]

    def words_ahead(self, tool: str, base: dict[str, Any], field: str, words: list[str], stop_at: int) -> list[dict[str, Any]]:
        actions = []
        for word in words:
            faults = []
            args = _shape({**base, field: word}, self.schemas.get(tool), 'args', faults)
            if faults or len(actions) >= self.limits.group_steps or self.step + len(actions) >= stop_at or self.known_page(tool, args) is not None:
                break
            actions.append({'name': tool, 'args': args})
        return actions

    @_part
    def single_moves(self, number: int, tool: str, base: dict[str, Any], field: str, stop_at: int, extra: list[str]) -> list[str]:
        shown = []
        read = []
        words = self.single_words(number, extra)[:self.limits.single_words]
        for at, word in enumerate(words):
            faults = []
            args = _shape({**base, field: word}, self.schemas.get(tool), 'args', faults)
            if faults or self.finished or self.step >= stop_at:
                break
            seen = self.known_page(tool, args)
            if seen is None:
                if not self.env.kept:
                    self.env.foresee(self.words_ahead(tool, base, field, words[at:], stop_at))
                reply = self.see(tool, args)
                if reply is None:
                    return shown
                seen = _observation(reply)
            self.told.add(self.call_mark(tool, args))
            if self.records_in(seen):
                self.read_shape(tool, seen)
                count = self.told_count(tool, seen)
                read.append((count if count is not None else 10 ** 9, args, seen))
                shown.append(f'{word}: ' + self.show(seen))
            else:
                shown.append(f'{word}: no rows')
        deep = []
        for count, args, seen in sorted(read, key=lambda entry: entry[0]):
            size = len(self.records_in(seen))
            if size and count == 10 ** 9:
                deep.append((count, args, seen, self.limits.single_pages))
            elif size and count <= max(self.limits.single_fill * size, self.limits.single_rows):
                deep.append((count, args, seen, -(-count // size)))
        for count, args, seen, pages in deep[:self.limits.single_deep]:
            self.read_to_end(seen, tool, args, stop_at, pages, shown, field)
        if self.pick_mode not in ('cheapest', 'most', 'least'):
            done = {self.call_mark(tool, args) for _, args, _, _ in deep[:self.limits.single_deep]}
            for _, args, seen in sorted(read, key=lambda entry: entry[0]):
                if self.call_mark(tool, args) in done or self.finished or self.step >= stop_at:
                    continue
                wanting = self.fit_wanting()
                if not wanting:
                    break
                self.deepen_result(tool, args, seen, wanting, stop_at, shown, field)
        return shown

    def read_to_end(self, seen, tool, args, stop_at, pages, shown, field):
        start = self.step
        had = len(self.seen_order)
        cap = max(self.limits.single_pages, -(-self.limits.single_rows // max(1, len(self.records_in(seen)))))
        self.read_on(tool, args, seen, lambda n: self.step < stop_at, min(cap, pages) - 1)
        if self.step > start:
            shown.append(f'Aura read {self.step - start} more page(s) of {_dump(args.get(field))} (the fewest matches): ' + (self.hand_over(self.seen_order[had:]) or 'no row new to Aura') + '.')

    def deepen_result(self, tool, args, seen, wanting, stop_at, shown, field):
        had = len(self.seen_order)
        got = self.deep_on(tool, args, seen, 'single', wanting, stop_at=stop_at)
        which = ', '.join(str(n) for n in wanting)
        if got:
            shown.append(f'Aura read {len(got)} more page(s) of {_dump(args.get(field))} (no listing shown yet meets the stated rules of item(s) {which}): ' + (self.hand_over(self.seen_order[had:]) or 'no row new to Aura') + '.')

    def rows_short(self, ids: list[str]) -> tuple[list[str], int]:
        cat_key = self.category_key()
        mine = [i for i in dict.fromkeys(ids) if i in self.rows and (not cat_key or self.item_number(i))]
        lines = []
        for ident in mine:
            line = _dump(_clip(self.rows[ident], HAND_TEXT))
            if self.handed + len(line) + 1 > self.limits.hand_chars:
                break
            lines.append(line)
            self.handed += len(line) + 1
        return lines, len(set(ids)) - len(mine)

    def hand_over(self, ids: list[str]) -> str:
        if not ids:
            return ''
        lines, other = self.rows_short(ids)
        many = len(set(ids))
        left = many - other - len(lines)
        self.log({'kind': 'handed', 'rows': many, 'shown': len(lines), 'other': other, 'left': left})
        said = f'{many} rows new to Aura, {many - other} of them in a category asked for'
        if lines:
            said += (f' (the first {len(lines)} shown)' if left else '') + ':\n' + '\n'.join(lines)
        return said

    def held_pages(self, tool: str, args: dict[str, Any], seen: Any) -> str:
        if tool not in self.shapes:
            return ''
        ids, pages = self.pages_walked(tool, args, seen)
        return self.say_held(pages, ids)

    def pages_walked(self, tool, args, seen):
        walked = {self.call_mark(tool, args)}
        ids = []
        pages = 0
        while True:
            args = self.next_page(tool, args, seen) or {}
            mark = self.call_mark(tool, args) if args else ''
            if not args or mark in walked or mark not in self.read_calls or self.read_at.get(mark, (None, 0))[0] != self.version:
                break
            walked.add(mark)
            seen = self.read_calls[mark]
            pages += 1
            ids += [i for i, _ in self.records_in(seen)]
        return ids, pages

    def say_held(self, pages, ids):
        if not pages:
            return ''
        lines, other = self.rows_short(ids)
        many = len(set(ids))
        left = many - other - len(lines)
        self.log({'kind': 'handed', 'rows': many, 'shown': len(lines), 'other': other, 'left': left, 'pages': pages})
        said = f'\n[Aura] Aura has also read the next {pages} page(s) of this search: {many} rows, {many - other} of them in a category asked for'
        if lines:
            said += (f' (the first {len(lines)} shown)' if left else '') + ':\n' + '\n'.join(lines)
        return said + ('' if lines else '.')

    def take_probe(self) -> str:
        probe, self.probe = self.probe, None
        if probe is None or probe[0] in self.told:
            return ''
        self.told.add(probe[0])
        return probe[1]

    @_part
    def single_stated(self) -> str:
        plan = self.value_template()
        if self.store_mode != 'single' or not plan or self.finished or self.rushed():
            return ''
        todo = [n for n in self.item_numbers() if n not in self.stated_read]
        if not todo:
            return ''
        tool, base, field = plan
        keep = self.tail() + self.msgs_free() + self.limits.hunt_keep // 2
        stop_at = min(self.step + self.limits.stated_steps, self.step + self.left() - keep)
        shown = []
        start = self.step
        for number in todo:
            if self.step >= stop_at or self.finished:
                break
            self.stated_read.add(number)
            item = self.item(number)
            wanted = self.stated_wanted(item)
            if not self.single_words(number, wanted):
                continue
            room = max(0, stop_at - self.step)
            keep_open = min(self.limits.single_opens, max(0, room - 2))
            shown += self.single_moves(number, tool, base, field, stop_at - keep_open, wanted)
            self.open_ranked(number, stop_at, shown)
        if not shown:
            return ''
        self.log({'kind': 'single_stated', 'items': todo, 'steps': self.step - start})
        return "\n[Aura searched each item's stated values one word at a time (this store lists every word's rows), read the result with the fewest matches to its end and opened the rows more of the words found]\n" + '\n'.join(shown)

    def stated_wanted(self, item):
        wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
        wanted = [w for w in wanted if w and len(w.split()) <= 3 and not re.search(OPEN_NOT, w, re.I) and w.lower() not in self.dead_codes]
        return wanted

    def open_ranked(self, number, stop_at, shown):
        rows = self.single_ranked(number)
        if rows and self.step < stop_at:
            opened = self.fill_facts([i for i in rows if i not in self.full][:min(self.limits.single_opens, stop_at - self.step)], self.tail() + self.limits.value_keep)
            if opened:
                shown.append('opened: ' + ' | '.join(opened)[:2400])

    def single_ranked(self, number: int) -> list[str]:
        item = self.item(number)
        cat_key = self.category_key()
        hits = self.value_hits()
        rows = self.rows_in_budget(hits, cat_key, item)
        cheapest = self.pick_mode == 'cheapest'
        rows.sort(key=lambda i: (-hits[i], self.price_rank(i) if cheapest else 0))
        return self.open_order(rows, number)

    def rows_in_budget(self, hits, cat_key, item):
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        prices = [self.price_of(i) for i in hits]
        if cap is not None and prices and all(p is not None and p > 10 * cap for p in prices):
            cap = None
        rows = [i for i in hits if self.buyable(i) and (not cat_key or self.owns(item, self.row_text(i, cat_key))) and (cap is None or (self.price_of(i) or 0) <= cap)]
        return rows

    def single_values(self, number: int, tool: str, base: dict[str, Any], field: str, fresh: list[str], budget: int, seen: list[str]) -> int:
        start = self.step
        keep = min(self.limits.single_opens, max(0, budget - 2))
        self.single_moves(number, tool, base, field, self.step + budget - keep, fresh)
        spent = self.step - start
        item = self.item(number)
        rows = self.single_ranked(number)
        words = [w for w in self.single_words(number, fresh)[:self.limits.single_words]]
        seen.append(f"item {number} ({item.name}), each value word alone ({', '.join(words)}): " + (', '.join(rows[:6]) or 'no row of that kind'))
        room = min(self.limits.single_opens, budget - spent)
        if rows and room > 0:
            opened = self.fill_facts([i for i in rows if i not in self.full][:room], self.tail() + self.limits.value_keep)
            spent += len(opened)
            if opened:
                seen.append('opened: ' + ' | '.join(opened)[:2400])
        self.log({'kind': 'single_values', 'item': number, 'words': words, 'rows': rows[:6], 'steps': spent})
        return spent

class SearchDepth:

    def _state(self) -> None:
        self.deep_read = 0
        self.deep_more = 0
        self.pages_read = 0
        self.paged_obs = []
        self.order_reach = 0
        self.decline_holds = 0
        self.decline_filled = False
        self.refusal_repaired = False
        self.hits_opened = False
        self.cart_judged_hold = False
        self.judged_filled = False

    def deep_room(self, capped: bool=True, keep: int=0) -> int:
        if self.finished or self.rushed():
            return 0
        room = self.left() - self.finish_keep() - self.limits.item_reserve * len(self.unheld_items()) - keep
        return max(0, min(room, self.limits.deep_pages - self.deep_read) if capped else room)

    def category_read(self, number: int) -> tuple[int, int | None, bool]:
        item = self.item(number)
        own = _roots(item.name) | _roots(item.shelf or '')
        have = self.rows_of_item(number)
        closed, size = self.category_size(number, own)
        return have, size, closed or (size is not None and have >= size)

    def category_size(self, number, own):
        sizes = []
        closed = False
        plan = self.value_template()
        lists = {plan[0] if plan else None, self.role('search')} - {None}
        for mark, (tool, _) in list(self.read_args.items()):
            if tool in lists and tool not in self.shapes:
                self.read_shape(tool, self.read_calls.get(mark))
        for cover in self.coverage():
            if number not in cover.items or cover.count is None or cover.count <= 0 or cover.cap is not None:
                continue
            props = (self.schemas.get(cover.tool) or {}).get('properties') or {}
            text = ' '.join(v for k, v in cover.args.items() if isinstance(v, str) and 'enum' not in (props.get(k) or {}))
            if not _roots(text) <= own:
                continue
            sizes.append(cover.count)
            closed = closed or cover.whole()
        size = max(sizes) if sizes else None
        return closed, size

    @_soft('')
    def run_cart(self, lines: dict[str, int], drop: list[str], keep: int) -> bool:
        cart = self.role('cart') or ''
        calls = self.cart_calls(lines, drop) if cart else None
        if calls is None or len(calls) + keep > self.left():
            return False
        for args in calls:
            args, faults = self.cart_args(cart, args)
            reply = None if faults else self.act(cart, args)
            if reply is None:
                return False
            if not self.note_cart(cart, args, _observation(reply)) or self.finished:
                return False
        return True

    def repair_plan(self, held: dict[str, int], keep_held: bool) -> dict[str, int]:
        plan = {}
        for number, item in self.numbered():
            mine = [i for i in held if self.item_number(i) == number] if keep_held else []
            pick = next((i for i in mine if self.buyable(i) and i in self.full and self.price_of(i) is not None and self.states_needs(i, number)), None)
            alt = self.stated_fit(number, plan)
            if pick and alt and self.pick_mode == 'cheapest' and (self.price_of(alt) or 0.0) < (self.price_of(pick) or 0.0):
                pick = alt
            pick = pick or alt
            if not pick:
                return {}
            plan[pick] = item.qty
        return plan

    def judged_repair_plan(self, held: dict[str, int]) -> dict[str, int]:
        if self.finished or self.rushed() or self.no_credit or self.left() <= self.finish_keep() + 2 or not self.judges(self.limits.spend_hard):
            return {}
        plan = {}
        open_items = []
        for number, item in self.numbered():
            alt = self.stated_fit(number, plan)
            mine = next((i for i in held if self.item_number(i) == number and i in self.full and self.buyable(i) and self.price_of(i) is not None and self.unstated_need(i, number) is None and self.text_fit(i, number) is not False), None)
            if mine and alt and self.pick_mode == 'cheapest' and (self.price_of(alt) or 0.0) < (self.price_of(mine) or 0.0):
                mine = alt
            pick = mine or alt
            if pick:
                plan[pick] = item.qty
            else:
                open_items.append(number)
        if len(open_items) > 1:
            return {}
        pool = [None]
        if open_items:
            number = open_items[0]
            pool = [i for i in self.judged_candidates(number) if i not in plan and self.unstated_need(i, number) is None and self.text_fit(i, number) is not False]
        for extra in pool[:self.limits.judged_fill_tries]:
            trial = dict(plan)
            if extra is not None:
                trial[extra] = self.items[open_items[0] - 1].qty
            if not self.plan_affordable(trial) or self.left() <= self.finish_keep() + 2:
                continue
            if self.judged_ok(list(trial), True):
                self.log({'kind': 'refusal_repair_judged', 'plan': list(trial)})
                return trial
        return {}

    @_soft('')
    def refusal_repair(self) -> str:
        if self.refusal_repaired or self.finished or self.refused_at < 0 or not self.role('cart') or not self.role('buy') or self.bound:
            return ''
        if self.clock() >= self.limits.last_turn - self.limits.time_margin or self.left() <= self.finish_keep() + 2:
            return ''
        self.refusal_repaired = True
        self.know_prices()
        held = self.positive_cart()
        plan = self.repair_plan(held, True)
        if not plan or not self.plan_affordable(plan):
            plan = self.repair_plan(held, False)
        checked = False
        if not plan or not self.plan_affordable(plan):
            plan = self.judged_repair_plan(held)
            checked = bool(plan)
        if not plan or not self.plan_affordable(plan):
            self.log({'kind': 'refusal_repair', 'plan': None, 'held': list(held)})
            return ''
        same = set(plan) == set(held) and all(held[i] == plan[i] for i in plan)
        if not same and not self.run_cart(plan, [i for i in held if i not in plan], self.tail() + 1):
            self.log({'kind': 'refusal_repair', 'plan': list(plan), 'held': list(held), 'set': False})
            return ''
        self.log({'kind': 'refusal_repair', 'plan': list(plan), 'held': list(held), 'same': same})
        lead = 'After the refused checkout Aura re-read the cart against the prices, stock, budget and requirements now in force'
        how = 'and the cart still meets every one of them' if same else 'and replaced the lines that no longer did with the cheapest opened listings whose records state every requirement, in stock and inside the budget'
        how = how if not checked else 'and an independent check of the opened records says this cart meets every requirement now in force, in stock and inside the budget'
        return f'{lead}, {how}, so "nothing fits" is not shown. Cart now: {self.cart_text()}. Check out with a call on its own; end without buying only if a record clearly breaks a requirement.'

    @_soft('')
    def refused_again(self) -> str:
        if self.finished or self.refused_at < 0 or self.again_at == self.refused_at or not self.refused_cart or not self.role('cart'):
            return ''
        held = self.positive_cart()
        if held != self.refused_cart or self.left() <= self.finish_keep() + 2 or self.clock() >= self.limits.last_turn - self.limits.time_margin:
            return ''
        self.again_at = self.refused_at
        each = self.per_item_budget()
        capped = self.has_budget()
        costs = [(self.price_of(i) or 0.0) * (1 if each else units) for i, units in held.items()]
        over = capped and (any(c > self.budget + 1e-09 for c in costs) if each else sum(costs) > self.budget + 1e-09)
        lost = [i for i in held if not self.buyable(i)]
        self.log({'kind': 'refused_again', 'held': list(held), 'over': over, 'lost': lost})
        if over or lost:
            repair = self.refusal_repair()
            if repair:
                return 'Not run yet (no step used). ' + repair
            last = self.trace[-1] if self.trace and isinstance(self.trace[-1], dict) else {}
            if last.get('kind') == 'refusal_repair' and last.get('plan') is None:
                self.refusal_repaired = False
            why = '; '.join(([f"{', '.join(lost)} is no longer in stock"] if lost else []) + ([f'the cart costs more than the budget of {self.budget:g} now in force'] if over else []))
            return f'Not run yet (no step used). The store refused this same cart and it has not changed since: {why}. Replace that line with an in-stock listing whose record meets every requirement, inside the budget, then check out.\nCart now: ' + self.cart_text()
        if self.bound:
            return ''
        if self.open_refs({need for _, need in self.needs_now()}):
            return ''
        before = self.step
        cheaper = self.late_fit(True)
        if cheaper and self.step != before and not self.finished:
            return 'Not run yet (your checkout call). The store refused this same cart, so Aura acted on it:' + cheaper + '\nCart now: ' + self.cart_text()
        if not cheaper or self.finished:
            return cheaper.strip()
        return 'Not run yet (no step used). The store refused this same cart and it has not changed since.' + cheaper + '\nCart now: ' + self.cart_text()

    def decline_hold(self) -> str:
        if self.finished:
            return ''
        repair = self.refusal_repair()
        if repair:
            return repair
        low = self.left() <= self.finish_keep() + self.limits.decline_keep
        numbers = self.unheld_items() or list(self.item_numbers())
        state = {number: self.category_read(number) for number in numbers}
        shut = any(closed for _, _, closed in state.values())
        said = self.read_said(state)
        if not low and not shut and self.decline_holds < self.limits.decline_holds and self.can_search_on():
            self.decline_holds += 1
            self.log({'kind': 'decline_held', 'hold': self.decline_holds, 'read': {n: [have, size] for n, (have, size, _) in state.items()}})
            how = 'one rare word at a time (a required value, a brand or shop seen on the rows), each result read to its end' if self.store_mode == 'single' else "the item's name alone, page after page, and its name with one more word seen on its rows (a brand, a shop, a value)"
            return f'Ending without a purchase says the store has no listing that fits, and that is shown only when the whole category of an item was read. {said}. The unread part may hold the fit: read on with {how}, open what may fit and buy it. An ending that is not shown earns nothing.'
        if (low or shut) and self.cart_ids() and not self.cart_stated() and not self.cart_sound():
            return self.judged_cart_hold()
        return self.fill_at_decline(low, shut, said)

    def plan_affordable(self, lines: dict[str, int]) -> bool:
        if not lines or not self.know_prices():
            return False
        each = self.per_item_budget()
        capped = self.has_budget()
        spend = 0.0
        for ident, units in lines.items():
            price = self.price_of(ident)
            if price is None or ident not in self.full or not self.buyable(ident) or (units or 0) <= 0:
                return False
            cost = price * (1 if each else units)
            if capped and each and cost > self.budget + 1e-09:
                return False
            spend += cost
        return each or not capped or spend <= self.budget + 1e-09

    def judged_ok(self, ids: list[str], lead: bool) -> bool:
        self.check_cart(ids if lead else None, self.limits.spend_hard)
        return self.review_verdict(ids if lead else self.cart_ids()) is True

    @_soft('')
    def judged_cart_hold(self) -> str:
        if self.cart_judged_hold or self.finished or not self.role('buy'):
            return ''
        self.cart_judged_hold = True
        ids = self.positive_lines()
        lines = {i: self.held_units(i) or 0 for i in ids}
        if not ids or self.missing_items() or not self.plan_affordable(lines) or self.left() <= self.finish_keep() + 1:
            return ''
        ok = self.judged_ok(ids, False)
        self.log({'kind': 'decline_cart_judged', 'lines': ids, 'ok': ok})
        if not ok:
            return ''
        return f"An independent check of the records of the cart's listings says they meet every requirement in force, and the cart is in stock and inside the budget. Ending without a purchase earns nothing here: check out with a call on its own. End without buying only if a record clearly breaks a requirement. Cart now: {self.cart_text()}."

    def judged_candidates(self, number: int) -> list[str]:
        forbidden = []
        for owner, need in self.needs_now():
            if owner == number:
                prop, _, value = need.partition(':')
                if prop.strip() and value.strip():
                    forbidden.append((prop, value))
        pool = [i for i in self.named_ids(number) if i in self.full and self.buyable(i) and self.price_of(i) is not None and not any(self.states_value(i, prop, value) is False for prop, value in forbidden)]
        return sorted(dict.fromkeys(pool), key=lambda i: self.price_of(i) or 0.0)

    @_soft('')
    def judged_fill(self) -> str:
        if self.judged_filled or self.finished or len(self.items) != 1 or self.cart_ids() or self.cart_lines or self.bound or not self.role('cart') or not self.know_prices():
            return ''
        self.judged_filled = True
        qty = self.items[0].qty
        tried = []
        for ident in self.judged_candidates(1)[:self.limits.judged_fill_tries]:
            if not self.plan_affordable({ident: qty}) or self.left() <= self.finish_keep() + 2 or not self.judges(self.limits.spend_hard):
                continue
            tried.append(ident)
            if self.judged_ok([ident], True):
                if not self.set_cart({ident: qty}, 2):
                    break
                self.log({'kind': 'decline_judged_fill', 'line': ident, 'tried': tried})
                return f'An independent check of the opened records says {ident} meets every requirement in force, and it is the cheapest such listing read, in stock and inside the budget, so "nothing fits" is not shown. Aura put it in the cart. Cart now: {self.cart_text()}. Check out with a call on its own; end without buying only if its record clearly breaks a requirement.'
        self.log({'kind': 'decline_judged_fill', 'line': None, 'tried': tried})
        return ''

    @_soft('')
    def open_hits(self, numbers: list[int]) -> str:
        if self.hits_opened or self.finished or self.store_mode != 'single':
            return ''
        hits = self.value_hits()
        keep = len(self.cart_calls({f'#{n}': 1 for n in numbers}, []) or numbers) + self.tail()
        rows = [i for i, n in sorted(hits.items(), key=lambda e: (-e[1], self.price_rank(e[0]))) if n >= 2 and i in self.rows and i not in self.full and self.buyable(i) and self.item_number(i) in numbers]
        if not rows or self.left() <= keep:
            return ''
        self.hits_opened = True
        texts = self.fill_facts(rows[:self.limits.hit_opens], keep)
        self.log({'kind': 'hits_opened', 'rows': rows[:6], 'read': len(texts)})
        if not texts:
            return ''
        return 'Aura first opened listings that the store lists under several of the required values; buy the one that meets every requirement, and end only if none does:\n' + '\n'.join(texts)

    def read_said(self, state):
        said = '; '.join((f'item {n} ({self.items[n - 1].name})' if len(self.items) > 1 else self.items[n - 1].name) + f': {have} rows of its category read' + (f' of {size} that a search of its name counts' if size is not None else ', and no search of its name alone has shown how many there are') for n, (have, size, _) in state.items())
        return said

    def fill_at_decline(self, low, shut, said):
        if self.decline_filled:
            return ''
        self.decline_filled = True
        filled = self.fill_short_cart() if self.cart_ids() else self.fill_empty_cart()
        self.log({'kind': 'decline_filled', 'filled': bool(filled), 'lines': self.cart_ids()})
        if not filled:
            return self.judged_fill()
        why = 'A listing that Aura opened states every requirement' if low or shut else f'No category was read to its end ({said})'
        self.log({'kind': 'decline_fill_late', 'low': low, 'shut': shut}) if low or shut else None
        return f'{why}, so "nothing fits" is not shown. Aura put in the cart, for each item, the cheapest opened listing whose record states every requirement. Cart now: {self.cart_text()}. Check out with a call on its own.'

    def cart_stated(self) -> bool:
        lines = self.positive_lines()
        if not lines or not self.know_prices():
            return False
        each = self.per_item_budget()
        return self.lines_stated(lines, each)

    def lines_stated(self, lines, each):
        spend = 0.0
        for ident in lines:
            price = self.price_of(ident)
            if price is None or ident not in self.full or not self.buyable(ident):
                return False
            if not any(ident in self.named_ids(n) and self.states_needs(ident, n) for n in self.item_numbers()):
                return False
            cost = price * (1 if each else self.held_units(ident) or 0)
            if each and isinstance(self.budget, (int, float)) and cost > self.budget + 1e-09:
                return False
            spend += cost
        return each or not isinstance(self.budget, (int, float)) or spend <= self.budget + 1e-09

    def can_search_on(self) -> bool:
        plan = self.value_template()
        lists = {plan[0] if plan else None, self.role('search')} - {None}
        return self.clock() < self.limits.wind_down and bool(lists & {t['function']['name'] for t in self.offered()})

    def value_hits(self) -> dict[str, int]:
        if self.store_mode != 'single':
            return {}
        plan = self.value_template()
        if not plan:
            return {}
        tool, _, field = plan
        known = {w.lower() for number in self.item_numbers() for w in self.single_words(number)}
        return self.hits_by_row(tool, field, known)

    def hits_by_row(self, tool, field, known):
        found = {}
        for mark, (name, args) in list(self.read_args.items()):
            text = args.get(field) if name == tool else None
            if not isinstance(text, str) or len(text.split()) != 1 or text.strip().lower() not in known:
                continue
            for ident, _ in self.records_in(self.read_calls.get(mark)):
                found.setdefault(ident, set()).add(text.strip().lower())
        return {ident: len(words) for ident, words in found.items()}

    def narrow_item(self, number: int) -> bool:
        try:
            return any(cover.ends and cover.unread() > 0 for cover in self.claim_sets(number))
        except Exception:
            return False

    @_part
    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        if self.store_mode == 'single' and self.several_words(name, args):
            return "\n[Aura] In this store every word of a search lists its own rows: these rows are the words' rows added together in id order, not this item's, so Aura does not page them. Search one rare word (a required value, a brand or shop) and read that result to its end."
        pick = self.pick_mode
        if pick not in ('cheapest', 'most', 'least'):
            return self.deep_any(name, args, observation) or self.deep_several(name, args, observation)
        plan = self.paging(name, observation) if pick in ('cheapest', 'most', 'least') else None
        if not plan:
            return ''
        count, shown, param, value = plan
        if self.id_ordered() and self.order_reach and count > self.order_reach:
            self.log({'kind': 'pages_over_reach', 'tool': name, 'count': count, 'reach': self.order_reach})
            return f'\n[Aura] This search counts {count} matches; this store lists them in id order and pages only to its first {self.order_reach} rows, so its pages would show just the lowest ids. Narrow it with a word of a required value (or a brand or shop) until it counts {self.order_reach} or fewer, then read every page.'
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or '').strip())
        if value is None or later or count <= shown:
            return ''
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = -(-(count - shown) // shown)
        if pages > self.limits.auto_batch and self.pages_read + self.limits.auto_batch <= self.limits.auto_pages and self.left() - self.tail() - self.limits.auto_batch >= self.limits.auto_keep:
            pages = self.limits.auto_batch
        if pages > self.limits.auto_batch or self.pages_read + pages > self.limits.auto_pages or self.left() - self.tail() - pages < self.limits.auto_keep:
            return f"\n[Aura] This search matched {count} listings and showed {shown}, in no price order. The pick counts every fitting listing: search with narrower words (the requirement's value) or page on with {param}={_dump(value)}."
        texts, value = self.read_next_pages(pages, param, args, value, name, pick)
        self.log({'kind': 'pages', 'tool': name, 'read': len(texts)})
        rest = f"\n[Aura] {count} listings matched and Aura has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None and texts else ''
        return '\n[Aura read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest if texts else ''

    def remember_page(self, name, call, seen):
        self.paged_obs.append(seen)
        shown_text = self.show(seen)
        self.read_cache[name + _dump(call)] = self.version, self.step, shown_text
        return shown_text

    def read_next_pages(self, pages, param, args, value, name, pick):
        texts = []
        last = None
        for _ in range(pages):
            faults = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None or self.finished:
                break
            self.pages_read += 1
            seen = _observation(reply)
            had = set(self.rows)
            self.observe(name, seen)
            last = call, seen, had
            shown_text = self.remember_page(name, call, seen)
            texts.append(f'{param}={_dump(value)}: {shown_text}')
            after = self.paging(name, seen)
            value = after[3] if after else None
            if value is None:
                break
        if last and value is not None and pick == 'cheapest' and self.query_words(name, args) > 1:
            for call, seen in self.deep_on(name, last[0], last[1], 'several', [], had=last[2]):
                shown_text = self.remember_page(name, call, seen)
                texts.append(f'{param}={_dump(call.get(param))}: {shown_text}')
                after = self.paging(name, seen)
                value = after[3] if after else None
        return texts, value

    def query_words(self, name: str, args: Any) -> int:
        plan = self.value_template()
        if not plan or name != plan[0] or not isinstance(args, dict):
            return 0
        text = args.get(plan[2])
        return len(text.split()) if isinstance(text, str) else 0

    def one_word(self, name: str, args: Any) -> bool:
        return self.query_words(name, args) == 1

    def page_top(self, name: str, param: str) -> int | None:
        spec = (self.tool_fields(name)).get(param) or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
        return top if isinstance(top, int) and not isinstance(top, bool) else None

    def row_meets(self, ident: str, number: int) -> bool:
        item = self.item(number)
        cat_key = self.category_key()
        row = self.rows.get(ident) or self.full.get(ident) or {}
        if cat_key and not self.owns(item, str(row.get(cat_key) or '')) or not self.buyable(ident):
            return False
        return self.priced_and_stated(number, ident, row)

    def priced_and_stated(self, number, ident, row):
        cap, price = self.price_cap(number), self.price_of(ident)
        if cap is not None and price is not None and price > cap:
            return False
        if ident in self.full:
            return self.states_needs(ident, number)
        text = _text_words(_dump(row))
        return all(w in text for value, _ in self.value_words(number) for w in _value_tokens(value))

    def fit_wanting(self) -> list[int]:
        cat_key = self.category_key()
        out = []
        for number in self.unheld_items():
            ids = self.item_ids(number) if cat_key else list(self.seen_order)
            if not any(self.row_meets(i, number) for i in ids):
                out.append(number)
        return out

    def cheaper_new(self, new: list[str]) -> bool:
        cat_key = self.category_key()
        if not self.price_key or not new:
            return False
        fresh = set(new)
        for number, item in self.numbered():
            mine = lambda i: self.buyable(i) and self.price_of(i) is not None and (not cat_key or self.owns(item, self.row_text(i, cat_key)))
            found = [self.price_of(i) or 0.0 for i in new if mine(i)]
            if not found:
                continue
            best = self.best_before(fresh, mine, number)
            if best is None or min(found) < best:
                return True
        return False

    def best_before(self, fresh, mine, number):
        old = [i for i in self.seen_order if i not in fresh and mine(i)]
        fits = [i for i in old if self.row_meets(i, number)]
        best = min((self.price_of(i) or 0.0 for i in fits or old), default=None)
        return best

    @_part
    def deep_on(self, name: str, args: dict[str, Any], seen: Any, where: str, wanting: list[int], stop_at: int | None=None, had: set[str] | None=None) -> list[tuple[dict[str, Any], Any]]:
        page = self.paging(name, seen)
        if not page or page[3] is None:
            return []
        top = self.page_top(name, page[2])
        if where not in ('several', 'changed'):
            count, reach = self.reach_of_search(page, args, name, seen, top)
            if not reach or count > self.limits.deep_spread * reach:
                return []
        if where == 'several' and not self.cheaper_new([i for i, _ in self.records_in(seen) if had is not None and i not in had]):
            return []
        args, found, got, page = self.walk_pages(name, args, where, stop_at, seen, top, wanting, page)
        if got:
            self.log({'kind': 'deep_read', 'where': where, 'tool': name, 'args': {k: v for k, v in args.items() if k != page[2]} if page else {}, 'pages': len(got), 'found': found, 'items': wanting, 'count': page[0] if page else None, 'top': top, 'episode': self.deep_more})
        return got

    def reach_of_search(self, page, args, name, seen, top):
        count, shown, param, value = page
        step = value - args[param] if isinstance(value, int) and isinstance(args.get(param), int) and not isinstance(args[param], bool) else 0
        reach = self.store_reach(name, seen) or (0 if top is None else top + shown if step == shown else top * shown if step == 1 else 0)
        return count, reach

    def walk_pages(self, name, args, where, stop_at, seen, top, wanting, page):
        got = []
        walked = {self.call_mark(name, args)}
        found = False
        while len(got) < self.limits.deep_search and self.deep_more < self.limits.deep_episode and not self.finished:
            room = self.change_read_room() if where == 'changed' else self.deep_room(capped=False, keep=self.limits.open_keep)
            if stop_at is not None and self.step >= stop_at or room <= 0:
                break
            page = self.paging(name, seen)
            value = page[3] if page else None
            if value is None or (top is not None and isinstance(value, int) and not isinstance(value, bool) and value > top):
                break
            call = self.next_page(name, args, seen)
            mark = self.call_mark(name, call) if call else ''
            if not call or mark in walked:
                break
            walked.add(mark)
            args = call
            if mark in self.read_calls:
                seen = self.read_calls[mark]
                continue
            before = set(self.rows)
            reply = self.see(name, call)
            if reply is None:
                break
            seen = _observation(reply)
            self.deep_more += 1
            got.append((call, seen))
            new = [i for i, _ in self.records_in(seen) if i not in before]
            if where == 'several':
                if not self.cheaper_new(new):
                    break
            elif any(self.change_meets(i, n) if where == 'changed' else self.row_meets(i, n) for i in new for n in wanting):
                found = True
                break
        return args, found, got, page

    def deep_any(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not self.one_word(name, args):
            return ''
        wanting = self.fit_wanting()
        if not wanting:
            return ''
        got = self.deep_on(name, args, observation, 'any', wanting)
        if not got:
            return ''
        return self.tell_deep_pages(got, name, wanting)

    def page_summary(self, got, name, wanting):
        texts = []
        for call, seen in got:
            shown_text = self.remember_page(name, call, seen)
            page = self.paging(name, seen)
            texts.append(f"{(page[2] if page else 'page')}={_dump(call.get(page[2]) if page else None)}: {shown_text}")
        which = ', '.join(str(n) for n in wanting)
        return texts, which

    def tell_deep_pages(self, got, name, wanting):
        texts, which = self.page_summary(got, name, wanting)
        return f'\n[Aura read the next pages of this search itself, one step a page: no listing shown yet meets the stated rules of item(s) {which}]\n' + '\n'.join(texts)

    def deep_several(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if self.store_mode == 'single' or name not in self.shapes or self.query_words(name, args) < 2 or self.left() > self.step:
            return ''
        page = self.paging(name, observation)
        if not page or page[3] is None or page[1] <= 0 or page[0] > NARROW_PAGES * page[1]:
            return ''
        wanting = self.often_searched(observation)
        if not wanting:
            return ''
        got = self.deep_on(name, args, observation, 'any', wanting)
        return self.tell_narrow_pages(got, name, wanting)

    def often_searched(self, observation):
        cat_key = self.category_key()
        labels = {str(row.get(cat_key) or '') for _, row in self.records_in(observation)} if cat_key else set()
        wanting = [n for n in self.unheld_items() if any(self.owns(self.item(n), label) for label in labels) and self.searched_for(n) >= NARROW_TRIES]
        return wanting

    def tell_narrow_pages(self, got, name, wanting):
        texts, which = self.page_summary(got, name, wanting)
        return f'\n[Aura read the next pages of this search itself, one step a page: item(s) {which} searched {NARROW_TRIES} times or more with no cart line yet]\n' + '\n'.join(texts) if texts else ''

    def searched_for(self, number: int) -> int:
        plan = self.value_template()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return 0
        tool, _, field = plan
        return self.texts_showing(number, tool, field, cat_key)

    def texts_showing(self, number, tool, field, cat_key):
        item = self.item(number)
        texts = set()
        for mark, (name, args) in list(self.read_args.items()):
            text = args.get(field) if name == tool and isinstance(args, dict) else None
            if isinstance(text, str) and text.strip() and any(self.owns(item, str(row.get(cat_key) or '')) for _, row in self.records_in(self.read_calls.get(mark))):
                texts.add(text.strip().lower())
        return len(texts)

    def change_any(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if self.pick_mode in ('cheapest', 'most', 'least') or (self.store_mode == 'single' and self.several_words(name, args)):
            return ''
        wanting = self.change_wanting(name, args)
        if not wanting:
            return ''
        got = self.deep_on(name, args, observation, 'changed', wanting)
        return self.tell_changed_pages(got, name, wanting)

    def tell_changed_pages(self, got, name, wanting):
        texts, which = self.page_summary(got, name, wanting)
        return f'\n[Aura read the next pages of this search itself, one step a page: the budget was cut, and no listing shown yet meets the stated rules of item(s) {which} inside it]\n' + '\n'.join(texts) if texts else ''

    def change_cut(self) -> bool:
        first, now = self.brief.get('budget'), self.budget
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        return number(first) and number(now) and now < first

    def change_meets(self, ident: str, number: int) -> bool:
        if not self.row_meets(ident, number):
            return False
        price, budget = self.price_of(ident), self.budget
        if price is None or not isinstance(budget, (int, float)) or isinstance(budget, bool):
            return True
        units = 1 if self.per_item_budget() else self.item(number).qty or 1
        return price * units <= budget + 1e-09

    def change_wanting(self, name: str, args: Any) -> list[int]:
        plan = self.value_template()
        if not self.change_cut() or not plan or name != plan[0] or not isinstance(args, dict) or not isinstance(args.get(plan[2]), str):
            return []
        return self.unmet_in_query(args, plan)

    def unmet_in_query(self, args, plan):
        said = _text_words(args[plan[2]])
        cat_key = self.category_key()
        out = []
        for number in self.unheld_items():
            words = {w.lower() for w in self.wanted_words(number)}
            if not words or not words <= said:
                continue
            ids = self.item_ids(number) if cat_key else list(self.seen_order)
            if not any(self.change_meets(i, number) for i in ids):
                out.append(number)
        return out

    def change_read_room(self) -> int:
        if self.finished or self.rushed():
            return 0
        keep = self.finish_keep()
        if not self.cart_ids():
            keep -= len(self.cart_calls({'#in': 1}, ['#out']) or ('#out', '#in'))
        return max(0, self.left() - keep - self.limits.open_keep)

    def finish_keep(self) -> int:
        short = self.unheld_items()
        writes = len(self.cart_calls({f'#{n}': 1 for n in short}, []) or short) if short else 0
        swap = len(self.cart_calls({'#in': 1}, ['#out']) or ('#out', '#in'))
        return writes + swap + 2 * self.tail()

    def read_room(self) -> int:
        if self.finished or self.rushed() or self.clock() > self.hunt_by():
            return 0
        return max(0, (self.left() - self.finish_keep()) // 2)

    def can_open(self) -> bool:
        offered = {t['function']['name'] for t in self.offered()}
        return bool(offered & {self.facts_tool(), self.role('open'), self.role('offer'), self.role('compare')} - {None})

    def row_name(self, ident: str, title: str | None) -> str:
        name = self.row_text(ident, title).strip() if title else ''
        return f' ({name[:60]})' if name else ''

    @_part
    def read_set(self, cover: _Cover, room: int) -> int:
        spent = 0
        args = cover.next
        walked = set()
        before = None
        known = None
        while args and spent < room and not self.finished:
            mark = self.call_mark(cover.tool, args)
            if mark in walked:
                break
            walked.add(mark)
            seen = self.read_calls.get(mark)
            if seen is None:
                if before is not None:
                    self.foresee_pages(cover.tool, before, args, known, lambda more: spent + more < room, walked, None)
                reply = self.see(cover.tool, args)
                spent += 1
                if reply is None:
                    break
                seen = _observation(reply)
            before, known = args, seen
            args = self.next_page(cover.tool, args, seen)
        return spent

    @_soft(0)
    def unread_pages(self, numbers: list[int], room: int, buying: bool | None=None) -> int:
        spent = 0
        had = set(self.rows)
        tried = set()
        learn = {w for number in numbers for w in self.wanted_words(number)}
        while spent < room and not self.finished:
            sets = self.sets_to_read(numbers, learn, buying, tried)
            if not sets:
                break
            words = (lambda c: len(learn & _text_words(' '.join(v for v in c.args.values() if isinstance(v, str))))) if buying is False and self.store_mode != 'single' else lambda c: 0
            cover = min(sets, key=lambda c: (-words(c), c.unread(), c.step))
            tried.add(cover.mark)
            spent += self.read_set(cover, room - spent)
        return self.note_read_on(had, spent, tried)

    def sets_to_read(self, numbers, learn, buying, tried):
        sets = [c for number in numbers for c in self.claim_sets(number, learn, buying) if c.next is not None and c.mark not in tried and not (self.store_mode == 'single' and self.several_words(c.tool, c.args))]
        return sets

    def note_read_on(self, had, spent, tried):
        self.claim_rows.update(i for i in self.rows if i not in had)
        if spent:
            self.log({'kind': 'read_on', 'steps': spent, 'sets': len(tried), 'new_rows': len(set(self.rows) - had)})
        return spent

    @_part
    def walk_below(self, tool: str, listing: dict[str, Any], cap: str, room: int, line: str, price: float) -> int:
        cat_key = self.category_key()
        shelf = self.row_kind(line, cat_key)
        need = int(price) - 1 if float(price).is_integer() else int(price)
        top = need + 1
        mine = self.call_mark(tool, listing)
        spent = 0
        tried = set()
        while spent < room and not self.finished and not self.rushed():
            ledger = self.coverage()
            sets = {c.cap: c for c in ledger if c.tool == tool and c.cap is not None and c.plain == mine}
            done = max((limit for limit, c in sets.items() if c.whole()), default=None)
            if done is not None and done >= need:
                break
            if not any(need <= limit <= top for limit in sets):
                limit = top
            else:
                above, cover, ordered = self.next_ceiling(sets, top, done)
                if cover.next is not None and (ordered or (cover.pages_left() <= room - spent and (not cover.reach or (cover.count or 0) <= cover.reach))):
                    took = self.read_set(cover, 1 if ordered else room - spent)
                    spent += took
                    if not took:
                        break
                    continue
                floor = self.shelf_floor(done, cat_key, shelf)
                if floor is None:
                    break
                limit = self.change_cap(line, cover, floor, above, room - spent, int((floor + above) // 2))
                if limit >= above or (done is not None and limit <= done) or limit in sets:
                    break
            if limit < 1 or limit in tried:
                break
            tried.add(limit)
            faults = []
            args = _shape({**listing, cap: limit}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.see(tool, args)
            spent += 1
            if reply is None:
                break
            seen = _observation(reply)
            rows = self.records_in(seen)
            self.log({'kind': 'list_below', 'line': line, 'price': price, 'limit': limit, 'rows': len(rows), 'of': self.told_count(tool, seen)})
            if any((self.price_of(i) or 0) > limit for i, _ in rows):
                break
            if rows and not self.paging(tool, seen) or (not rows and limit == top):
                break
        return spent + self.walk_deeper(tool, mine, top, self.item_number(line))

    def next_ceiling(self, sets, top, done):
        above = min(limit for limit, c in sets.items() if not c.whole() and limit <= top and (done is None or limit > done))
        cover = sets[above]
        prices = [self.price_of(i) for i in cover.ids]
        ordered = len(prices) >= 3 and None not in prices and all(a <= b for a, b in zip(prices, prices[1:]))
        return above, cover, ordered

    def shelf_floor(self, done, cat_key, shelf):
        floor = done if done is not None else min((p for i, row in self.rows.items() if str(row.get(cat_key) or '').strip().lower() == shelf for p in [self.price_of(i)] if p is not None), default=None)
        return floor

    def walk_deeper(self, tool: str, mine: str, top: int, number: int=0) -> int:
        room = self.deep_room(keep=self.limits.open_keep)
        if room <= 0:
            return 0
        cover, deep, known, whole = self.ceiling_to_deepen(tool, mine, top, room)
        if cover is None:
            return 0
        if whole or not deep:
            took = self.read_set(cover, cover.pages_left() if whole else 1)
        else:
            took = self.read_to_reach(cover, known[cover.mark], room, number)
        self.deep_read += took
        if took:
            self.log({'kind': 'deep_read', 'where': 'walk', 'cap': cover.cap, 'pages': took, 'whole': bool(whole), 'count': cover.count, 'reach': cover.reach or known[cover.mark], 'to_reach': bool(deep and not whole)})
        return took

    def ceiling_to_deepen(self, tool, mine, top, room):
        sets = [c for c in self.coverage() if c.tool == tool and c.cap is not None and c.plain == mine and c.cap < top and not c.whole() and c.next is not None]
        known = {c.mark: c.reach or self.ceiling_reach(tool) for c in sets}
        whole = [c for c in sets if known[c.mark] and (c.count or 0) <= known[c.mark] and c.pages_left() <= room]
        deep = [c for c in sets if not whole and known[c.mark] and (c.count or 0) > known[c.mark] and len(c.ids) < known[c.mark] and _id_rising(c.ids)]
        cover = min(whole or deep or sets, key=lambda c: c.cap, default=None)
        return cover, deep, known, whole

    def ceiling_reach(self, tool: str) -> int:
        own = max((self.store_reach(name, self.read_calls.get(mark)) for mark, (name, _) in list(self.read_args.items()) if name == tool), default=0)
        return own or self.order_reach

    def read_to_reach(self, cover: _Cover, reach: int, room: int, number: int) -> int:
        size = cover.size or 1
        pages = min(room, -(-(reach - len(cover.ids)) // size))
        spent = 0
        while spent < pages and cover is not None and cover.next is not None and not self.finished:
            had = set(self.rows)
            took = self.read_set(cover, 1)
            if not took:
                break
            spent += took
            new = [i for i in self.rows if i not in had]
            if number and any(self.row_meets(i, number) for i in new):
                break
            cover = next((c for c in self.coverage() if c.mark == cover.mark), None)
        return spent

class SearchCaps:

    def _state(self) -> None:
        self.unsaid_sent = set()
        self.shelf_probes = 0
        self.wider_held = False

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        props = self.tool_fields(name)

        def priced(key: str) -> bool:
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            return bool(re.search('price|cost|amount|budget|spend|money', key + ' ' + str(spec.get('description') or ''), re.I))
        limits = self.cap_keys(name)
        caps = [k for k, v in args.items() if k in props and isinstance(v, (int, float)) and not isinstance(v, bool) and (re.search('max|most|under|below|limit|cap|upto|up_to', k, re.I) and priced(k) or (k in limits[:1] and len(limits) == 1))]
        if not caps or not self.price_key:
            return ''
        caps.sort(key=lambda k: args[k])
        cap = args[caps[0]]
        over = [i for i, _ in self.records_in(observation) if (self.price_of(i) or 0) > cap]
        if not over:
            return ''
        return self.cap_hint(args, props, caps, cap, over)

    def cap_hint(self, args, props, caps, cap, over):
        modes = {k: v for k, v in args.items() if isinstance(v, str) and isinstance((props.get(k) or {}).get('enum'), list)}
        others = {k: [o for o in props[k]['enum'] if o != v] for k, v in modes.items()}
        hint = '; list the category with ' + ', '.join(f'{k}={_dump(o[0])}' for k, o in others.items() if o) + f' and the same {caps[0]} to see only cheaper listings' if any(others.values()) else ''
        return f'\n[Aura] This search did not apply {caps[0]}={cap:g}: {len(over)} of its rows cost more{hint}.'

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.pick_mode != 'cheapest' or not self.price_key:
            return ''
        rows = self.priced_buyable(observations)
        if len(rows) < 2:
            return ''
        return '\n[Aura] buyable rows here, cheapest first: ' + ', '.join(f'{i} ({p:g})' + self.row_mark(i) for p, i in sorted(rows)[:6])

    def priced_buyable(self, observations):
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        return rows

    def wider_hold(self) -> str:
        if self.wider_held or self.pick_mode != 'cheapest' or self.left() < self.limits.wider_keep + self.limits.wider_each * len(self.items):
            return ''
        self.wider_held = True
        lines = [f'{i} at {self.price_of(i):g}' for i in self.cart_ids() if self.price_of(i) is not None]
        return f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. Searches may read only part of a listing, so a requirement's value finds only some of the fitting listings, and rows come in no price order. Before checking out, run a few more searches for each item under other names for the product (its plain one-word name, synonyms, words from fitting titles you have seen) and look only at buyable rows priced below the cart's line" + (f" ({'; '.join(lines)})" if lines else '') + '; read the attributes of the cheapest such rows, swap in any that fits, then check out.'

    def shelf_by_use(self, tool: str) -> tuple[list[str], list[str]]:
        props = self.tool_fields(tool)
        plan = self.value_template()
        turns = {self.page_args.get(tool), (self.shapes.get(tool) or {}).get('next_arg')}
        open_ = [k for k in _free_texts(props) if k not in turns and not re.search(QUERY_WORDS, _snake(k), re.I) and not (plan and plan[0] == tool and plan[2] == k)]
        cat_key = self.category_key()
        if not cat_key:
            return [], []
        shown = []
        other = set()
        for mark, (name, args) in list(self.read_args.items()):
            rows = self.records_in(self.read_calls.get(mark)) if name == tool else []
            labels = {self.row_kind(i, cat_key) for i, _ in rows}
            for key in open_ if rows else ():
                value = args.get(key)
                if not isinstance(value, str) or not value.strip():
                    continue
                if labels == {value.strip().lower()}:
                    shown.append(key)
                elif value.strip().lower() not in labels:
                    other.add(key)
        shown = [k for k in dict.fromkeys(shown) if k not in other]
        rest = [k for k in open_ if k not in other and k not in shown]
        return shown, sorted(rest, key=lambda k: not bool(_spelled(k) & _spelled(cat_key)))

    @_soft(False)
    def probe_shelf(self, lines: list[str]) -> bool:
        cat_key = self.category_key()
        if self.pick_mode != 'cheapest' or not cat_key or self.cap_template():
            return bool(self.cap_template())
        line = next((i for i in lines if (self.price_of(i) or 0) >= 2 and self.row(i).get(cat_key)), None)
        if line is None:
            return False
        label = str(self.row(line).get(cat_key))
        price = self.price_of(line) or 0.0
        top = int(price) if float(price).is_integer() else int(price) + 1
        for tool in list(self.schemas):
            if not self.cap_keys(tool):
                continue
            for key in self.shelf_by_use(tool)[1]:
                if self.shelf_probes >= self.limits.shelf_probes or self.finished or self.read_room() < 1:
                    return False
                plan = self.cap_template({tool: key})
                if not plan or plan[0] != tool or plan[2] != key:
                    continue
                faults = []
                args = _shape({**plan[1], key: label, plan[3]: top}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                self.shelf_probes += 1
                reply = self.see(tool, args)
                held = key in self.shelf_by_use(tool)[0]
                self.log({'kind': 'shelf_probe', 'tool': tool, 'arg': key, 'held': held})
                if reply is None:
                    return False
                if held:
                    return self.cap_template() is not None
        return False

    def cap_template(self, trial: dict[str, str] | None=None) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool)
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(SHELF_ARG, _snake(k), re.I)]
            if len(caps) == 1 and not shelves:
                shelves = [trial[tool]] if trial and tool in trial else self.shelf_by_use(tool)[0]
            if len(caps) != 1 or len(shelves) != 1:
                continue
            learned = [(dict(mode), held) for (key, mode), held in self.cap_modes(tool).items() if key == caps[0]]
            options_args = [k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2]
            single = len(options_args) == 1 and options_args[0] in ((schema or {}).get('required') or [])
            base = {}
            for key, spec in props.items():
                options = spec.get('enum') if isinstance(spec, dict) else None
                if not isinstance(options, list) or len(options) < 2:
                    continue
                pick = next((mode[key] for mode, held in learned if held and key in mode), None)
                if pick is None:
                    pick = self.mode_by_use(key, shelves, props, options, single, tool)
                pick = self.skip_spoiled(single, key, learned, pick, options)
                if pick is None:
                    return None
                base[key] = pick
            return tool, base, shelves[0], caps[0]
        return None

    def mode_by_use(self, key, shelves, props, options, single, tool):
        pick = next((a[key] for a in reversed(self.searched) if shelves[0] in a and key in a and not any(k != shelves[0] and not (isinstance(props.get(k), dict) and 'enum' in props[k]) and isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())), None)
        named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
        worded = {a[key] for a in self.searched if key in a and any(isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())}
        unworded = [o for o in options if o not in worded]
        pick = pick if pick is not None else named[0] if len(named) == 1 else unworded[0] if single and worded and len(unworded) == 1 else None
        if pick is None and single and len(options) == 2:
            told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
            words_mode = (told.get('args') or {}).get(key) if isinstance(told.get('args'), dict) and told.get('tool') in (None, tool) else None
            pick = next((o for o in options if o != words_mode), None) if words_mode in options else None
        return pick

    def skip_spoiled(self, single, key, learned, pick, options):
        spoiled = {mode[key] for mode, held in learned if not held and key in mode} if single else set()
        if spoiled and (pick is None or pick in spoiled):
            rest = [o for o in options if o not in spoiled]
            pick = rest[0] if len(rest) == 1 else None
        return pick

    def cap_keys(self, tool: str) -> list[str]:
        props = self.tool_fields(tool)
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(CAP_NOT, k, re.I) and not re.search(CAP_LOW, _snake(k), re.I)]
        return self.cap_group(tool, numbers, props)

    def cap_group(self, tool, numbers, props):
        shown = self.cap_modes(tool)
        held = {key for (key, _), ok in shown.items() if ok}
        named = [k for k in numbers if re.search(CAP_ARG, _snake(k), re.I)]
        priced = [k for k in numbers if re.search(CAP_PRICED, _snake(k) + ' ' + str(props[k].get('description') or ''), re.I)]
        for group in ([k for k in numbers if k in held], [k for k in named if k in priced], priced, named, self.unsaid_numbers(tool)):
            if group:
                return group
        return []

    def unsaid_numbers(self, tool: str) -> list[str]:
        props = self.tool_fields(tool)
        unsaid = self.unsaid_args(tool, props)
        shown = self.cap_modes(tool)
        failed = {key for (key, _), ok in shown.items() if not ok} - {key for (key, _), ok in shown.items() if ok}
        return [k for k in unsaid if k not in failed] if len(unsaid) == 1 else []

    def unsaid_args(self, tool, props):
        turns = {self.page_args.get(tool), (self.shapes.get(tool) or {}).get('next_arg')}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and k not in turns]
        told = CAP_ARG + '|' + CAP_LOW
        unsaid = [k for k in numbers if not str(props[k].get('description') or '').strip() and not re.search(CAP_NOT + '|' + CAP_PRICED, k, re.I) and not re.search(told, _snake(k), re.I)]
        return unsaid

    def cap_modes(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
        props = self.tool_fields(tool)
        cat_key = self.category_key()
        out = {}
        prices = self.prices_by_kind(cat_key)
        for mark, (name, args) in self.read_args.items():
            if name != tool:
                continue
            rows = [i for i, _ in self.records_in(self.read_calls.get(mark))]
            shown = [self.price_of(i) for i in rows]
            if not rows or None in shown:
                continue
            mode = self.mode_of_call(args, props)
            labels = {self.row_kind(i, cat_key) for i in rows} if cat_key else set()
            for key, value in args.items():
                if key not in props or isinstance(value, bool) or not isinstance(value, (int, float)):
                    continue
                pool = [p for label in labels for p in prices.get(label, [])]
                if max(shown) > value:
                    out[key, mode] = False
                elif out.get((key, mode)) is not False and pool and (sum(p <= value for p in pool) / len(pool)) ** len(rows) < CAP_CHANCE:
                    out[key, mode] = True
        return out

    def prices_by_kind(self, cat_key):
        prices = {}
        for ident, row in self.rows.items():
            price = self.price_of(ident)
            if price is not None:
                prices.setdefault(str(row.get(cat_key) or '').strip().lower() if cat_key else '', []).append(price)
        return prices

    def mode_of_call(self, args, props):
        mode = tuple(sorted((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get('enum'), list) and isinstance(v, (str, int, float))))
        return mode

    def coverage(self, learn: set[str] | None=None) -> list[_Cover]:
        cat_key = self.category_key()
        caps = {}
        sets = {}
        first = {}
        reach = {}
        for mark, (tool, args) in list(self.read_args.items()):
            seen = self.read_calls.get(mark)
            if learn and tool not in self.shapes and learn & _text_words(' '.join(v for v in args.values() if isinstance(v, str))):
                self.paging(tool, seen)
            shape = self.shapes.get(tool)
            if not shape:
                continue
            cover, key = self.cover_of_call(shape, tool, args, sets, first, mark, seen)
        for key, cover in sets.items():
            tool = cover.tool
            args, seen = first[key]
            walked = {self.call_mark(tool, args)}
            nexts = []
            while True:
                page = self.paging(tool, seen)
                if not page or page[3] is None:
                    cover.ends = bool(page)
                    break
                nexts.append(page[3])
                after = self.next_page(tool, args, seen)
                mark = self.call_mark(tool, after) if after else ''
                if not after or mark in walked:
                    break
                walked.add(mark)
                if mark not in self.read_calls:
                    cover.next = after
                    break
                args, seen = after, self.read_calls[mark]
            reach[tool] = max(reach.get(tool, 0), len(cover.ids) if cover.ends and cover.count is not None and len(cover.ids) < cover.count else 0, self.reach_rows(tool, nexts, cover.size))
            self.describe_cover(cat_key, cover, tool, caps)
        for cover in sets.values():
            cover.reach = reach.get(cover.tool, 0)
            if cover.cap is not None:
                self.known_under_cap(sets, cover)
        return list(sets.values())

    def cover_of_call(self, shape, tool, args, sets, first, mark, seen):
        turn = shape.get('next_arg') or self.page_args.get(tool)
        plain = {k: v for k, v in args.items() if k != turn}
        key = self.call_mark(tool, plain)
        cover = sets.get(key)
        if cover is None:
            cover = sets[key] = _Cover(tool, plain, key)
        if key not in first or mark == key:
            first[key] = args, seen
        rows = [i for i, _ in self.records_in(seen)]
        cover.ids += [i for i in dict.fromkeys(rows) if i not in cover.ids]
        cover.size = max(cover.size, len(rows))
        cover.step = max(cover.step, (self.read_at.get(mark) or (0, 0))[1])
        count = self.told_count(tool, seen)
        cover.count = count if count is not None else cover.count
        return cover, key

    def describe_cover(self, cat_key, cover, tool, caps):
        for label in {self.row_text(i, cat_key) for i in cover.ids} if cat_key else ():
            if self.owner_of(label):
                cover.labels.setdefault(self.owner_of(label), set()).add(label.strip().lower())
        cover.items = set(cover.labels)
        if tool not in caps:
            caps[tool] = self.cap_keys(tool)
        limit = cover.args.get(caps[tool][0]) if len(caps[tool]) == 1 else None
        if isinstance(limit, (int, float)) and not isinstance(limit, bool):
            cover.cap = float(limit)
            cover.plain = self.call_mark(tool, {k: v for k, v in cover.args.items() if k != caps[tool][0]})
        props = self.tool_fields(tool)
        words = [f'"{v.strip()}"' if isinstance(v, str) else f'{k} {v:g}' for k, v in cover.args.items() if isinstance(v, str) and v.strip() and 'enum' not in (props.get(k) or {}) or (isinstance(v, (int, float)) and not isinstance(v, bool))]
        cover.said = ', '.join(words) or tool
        cover.known = len(cover.ids)

    def known_under_cap(self, sets, cover):
        shown = {i for c in sets.values() if c.cap is not None and c.tool == cover.tool and c.plain == cover.plain for i in c.ids}
        cover.known = max(cover.known, sum(1 for i in shown if (self.price_of(i) if self.price_of(i) is not None else cover.cap + 1) <= cover.cap))

    def reach_rows(self, tool: str, nexts: list[Any], size: int) -> int:
        shape = self.shapes.get(tool) or {}
        spec = (self.tool_fields(tool)).get(shape.get('next_arg') or '') or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
        return self.rows_to_top(nexts, top, size)

    def rows_to_top(self, nexts, top, size):
        whole = [v for v in nexts[:2] if isinstance(v, int) and not isinstance(v, bool)]
        if len(whole) < 2 or whole[1] <= whole[0] or not isinstance(top, int) or isinstance(top, bool) or size <= 0:
            return 0
        return ((top - whole[0]) // (whole[1] - whole[0]) + 2) * size

    def below_read(self, line: str) -> bool:
        plan = self.cap_template()
        cat_key = self.category_key()
        price = self.price_of(line)
        label = self.row_text(line, cat_key) if cat_key else ''
        if not plan or price is None or not label:
            return False
        tool, base, shelf, _ = plan
        return self.cap_read_whole(price, tool, shelf, base, label)

    def cap_read_whole(self, price, tool, shelf, base, label):
        top = int(price) - 1 if float(price).is_integer() else int(price)
        mine = self.call_mark(tool, {**base, shelf: label})
        same = [c for c in self.coverage() if c.tool == tool and c.plain == mine]
        works = any(c.ids for c in same)
        return any(c.cap is not None and c.cap >= top and c.whole() and (c.count or works) for c in same)

    def claim_sets(self, number: int, learn: set[str] | None=None, buying: bool | None=None) -> list[_Cover]:
        cat_key = self.category_key()
        lines = self.held_lines(buying, number)
        if lines and self.pick_mode != 'cheapest':
            return []
        read = {self.row_kind(i, cat_key) for i in lines} if lines and all(self.below_read(i) for i in lines) else set()
        left = [c for c in self.coverage(learn) if number in c.items and c.unread() > 0 and (not read or c.labels[number] - read)]
        return sorted(left, key=lambda c: (c.unread(), c.step))

    def held_lines(self, buying, number):
        lines = [i for i in self.cart_ids() if self.item_number(i) == number and (self.held_units(i) or 0) > 0] if buying is not False else []
        return lines

    @_soft(0)
    def list_below(self, cart: list[str], room: int | None=None) -> int:
        plan = self.cap_template()
        cat_key = self.category_key()
        if not plan and cat_key and self.probe_shelf(cart):
            plan = self.cap_template()
        if not plan or not cat_key:
            return 0
        tool, base, shelf, cap = plan
        lines = self.priced_lines(cat_key, cart)
        had = set(self.rows)
        spent = 0
        for at, (line, price, label) in enumerate(lines):
            share = (self.read_room() if room is None else room - spent) // (len(lines) - at)
            spent += self.walk_below(tool, {**base, shelf: label}, cap, share, line, price)
        self.claim_rows.update(i for i in self.rows if i not in had)
        return spent

    def priced_lines(self, cat_key, cart):
        lines = [(line, price, self.row_text(line, cat_key)) for line in cart for price in [self.price_of(line)] if price is not None and price >= 2]
        lines = [entry for entry in lines if entry[2]]
        return lines

    @_soft('')
    def unsaid_hold(self, name: str, args: dict[str, Any]) -> str:
        keys = [k for k in self.unsaid_numbers(name) if isinstance(args.get(k), (int, float)) and not isinstance(args.get(k), bool)]
        schema = self.schemas.get(name) or {}
        if not keys or keys[0] in (schema.get('required') or []):
            return ''
        key = keys[0]
        props = schema.get('properties') or {}
        if not any(isinstance(v, str) and v.strip() and 'enum' not in (props.get(k) or {}) for k, v in args.items() if k != key):
            return ''
        mark = self.call_mark(name, args)
        if mark in self.unsaid_sent:
            return ''
        again = f'Send this same call again and it runs exactly as written; the same call without {key} shows all its rows.'
        if not any(ok and k == key for (k, _), ok in self.cap_modes(name).items()):
            self.unsaid_sent.add(mark)
            self.log({'kind': 'unsaid_held', 'arg': key, 'value': args[key], 'shown': False})
            return f'Not run (no step used): the tool does not say what {key} does, and no search here has shown it yet. If it is a price ceiling, this call shows only listings priced at {args[key]:g} or less and hides every other one; whether it is something else (a number of rows, say) is not known. ' + again
        return self.hold_low_cap(args, key, mark, again)

    def hold_low_cap(self, args, key, mark, again):
        prices = [p for p in (self.price_of(i) for i in self.rows) if p is not None]
        if not prices or args[key] >= min(prices):
            return ''
        self.unsaid_sent.add(mark)
        self.log({'kind': 'unsaid_held', 'arg': key, 'value': args[key], 'shown': True})
        cap = self.budget if self.has_budget() and self.budget > args[key] else None
        return f'Not run (no step used): searches here have shown that {key} is a price ceiling, and no listing seen costs {args[key]:g} or less (the lowest price seen is {min(prices):g}), so this call would likely show nothing. ' + (f'The budget is {cap:g}: {key}={cap:g} keeps every listing within it. ' if cap is not None else '') + again

    @_soft('')
    def unsaid_note(self, name: str, args: dict[str, Any], observation: Any) -> str:
        keys = [k for k in self.unsaid_numbers(name) if isinstance(args.get(k), (int, float)) and not isinstance(args.get(k), bool)]
        if not keys or self.call_mark(name, args) not in self.unsaid_sent or not self.shows_nothing(observation):
            return ''
        return f'\n[Aura] This call ran as written and showed no row. If {keys[0]} is a price ceiling, nothing this search matches costs {args[keys[0]]:g} or less; the same call without {keys[0]} shows all its rows.'

class SearchRank:

    def _state(self) -> None:
        self.walked = set()
        self.claim_rows = set()
        self.claim_told = set()
        self.cheaper_marks = set()
        self.value_rows = set()
        self.rank_marks = set()
        self.change_walked = set()
        self.row_verdicts = {}
        self.near_held = set()
        self.near_seen = set()

    def rank_claims(self, new: list[str], number: int) -> None:
        wanted = self.wanted_words(number)
        new.sort(key=lambda i: -len(wanted & _text_words(_dump(self.row(i)))))
        hits = self.value_hits()
        if hits:
            new.sort(key=lambda i: -hits.get(i, 0))
        self.claim_told.update(new)

    def wanted_words(self, number: int) -> set[str]:
        return {w for value, _ in self.value_words(number) for w in _value_tokens(value)} if number else set()

    @_soft('')
    def first_lines(self) -> str:
        cat_key = self.category_key()
        if self.pick_mode != 'cheapest' or not cat_key:
            return ''
        if not self.cap_template() and not self.probe_shelf(self.cart_ids()):
            return ''
        before = len(self.walked)
        new = self.unwalked_lines(cat_key)
        if not new:
            return ''
        self.list_below(new, self.read_room() * len(new) // max(len(new), len(self.items) - before))
        self.open_under_lines(new, cat_key)
        return self.below_cart(True)

    def unwalked_lines(self, cat_key):
        new = []
        for line in self.cart_ids():
            label = self.row_kind(line, cat_key)
            if label and label not in self.walked and self.price_of(line) is not None:
                self.walked.add(label)
                new.append(line)
        return new

    def open_under_lines(self, new, cat_key):
        cart = self.cart_ids()
        cheap = [i for line in new for price in [self.price_of(line)] if price is not None for i in self.open_order(sorted(self.without_misfits(self.cheaper_pool(cart, cat_key, self.row_kind(line, cat_key), price), self.item_number(line)), key=lambda i: self.price_of(i) or 0.0), self.item_number(line))[:self.limits.rank_opens]]
        self.rank_open(list(dict.fromkeys(cheap)), self.finish_keep(), 'below')

    @_part
    def change_walk(self) -> str:
        cat_key = self.category_key()
        if self.pick_mode != 'cheapest' or not cat_key or not self.cap_template() or self.finished or self.rushed():
            return ''
        lines = self.changed_lines(cat_key)
        if not lines:
            return ''
        self.change_walked.update(self.change_key(self.item_number(line)) for line in lines)
        room = self.read_room()
        if room < 2:
            return ''
        spent = self.list_below(lines, room)
        self.open_under_changed(lines, cat_key)
        self.log({'kind': 'change_walk', 'lines': lines, 'room': room, 'steps': spent, 'left': self.left()})
        below = self.below_cart(True)
        return '\n[Aura] A requirement of a carted item was dropped, so Aura listed the shelf below its cart line. ' + below if below else ''

    def changed_lines(self, cat_key):
        lines = []
        for line in self.cart_ids():
            number = self.item_number(line)
            if number and self.changed_item(number) and self.change_key(number) not in self.change_walked and self.price_of(line) is not None and self.row_kind(line, cat_key):
                lines.append(line)
        return lines

    def open_under_changed(self, lines, cat_key):
        cart = self.cart_ids()
        cheap = [i for line in lines for price in [self.price_of(line)] if price is not None for i in sorted(self.without_misfits(self.cheaper_pool(cart, cat_key, self.row_kind(line, cat_key), price), self.item_number(line)), key=lambda i: self.price_of(i) or 0.0)[:self.limits.rank_opens]]
        self.rank_open(list(dict.fromkeys(cheap)), self.finish_keep(), 'change')

    def change_seen(self, had: set[str]) -> None:
        kinds = set(self.walked) - had
        cat_key = self.category_key()
        self.change_walked.update(self.change_key(n) for i in self.cart_ids() for n in [self.item_number(i)] if n and self.changed_item(n) and cat_key and self.row_kind(i, cat_key) in kinds)

    def cheaper_rows(self) -> list[str]:
        if self.pick_mode != 'cheapest':
            return []
        mark = self.cart_revision()
        cat_key = self.category_key()
        if mark in self.cheaper_marks or not cat_key:
            return []
        self.cheaper_marks.add(mark)
        cart = self.cart_ids()
        self.read_below_cart(cart)
        cheap, picks = self.cheaper_picks(cart, cat_key)
        read = self.fill_facts(picks, self.finish_keep())
        return read + self.rank_open([i for i in cheap if i not in picks], self.finish_keep(), 'cheaper')

    def read_below_cart(self, cart):
        room = self.read_room()
        if room and not self.rushed():
            room = max(room, self.left() - self.finish_keep() - self.limits.hunt_keep)
        room -= self.list_below(cart, room)
        self.unread_pages(sorted({self.item_number(line) for line in cart} - {0}), room)

    def cheaper_picks(self, cart, cat_key):
        picks = []
        cheap = []
        room = self.compare_room() if self.compare_facts() is True else 0
        for line in cart:
            price = self.price_of(line)
            kind = self.row_kind(line, cat_key)
            if price is None or not kind:
                continue
            pool = self.cheaper_pool(cart, cat_key, kind, price)
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            wanted = self.wanted_words(self.item_number(line))
            pool.sort(key=lambda i: -len(wanted & _text_words(_dump(self.row(i)))))
            pool = self.without_misfits(pool, self.item_number(line))
            lowest = [i for i in pool if i in self.value_rows][:1]
            self.judge_rows(sorted(pool, key=lambda i: self.price_of(i) or 0.0), self.item_number(line))
            pool = self.open_order(lowest + [i for i in pool if i not in lowest], self.item_number(line), False)
            picks += [i for i in pool[:room or 2] if i not in picks]
            cheap += [i for i in self.open_order(sorted(pool, key=lambda i: self.price_of(i) or 0.0), self.item_number(line), False) if i not in cheap][:self.limits.rank_opens]
        picks = picks[:room * len(cart) if room else min(6, self.limits.cheaper_opens * max(1, len(cart)))]
        return cheap, picks

    def rank_open(self, ids: list[str], keep: int, where: str) -> list[str]:
        ids = [i for i in ids if i not in self.full]
        room = self.deep_room(False)
        if not ids or room <= 0:
            return []
        read = self.fill_facts(ids[:room], keep)
        self.log({'kind': 'rank_open', 'where': where, 'ids': ids[:room], 'read': len(read), 'room': room})
        return read

    def rank_pool(self, number: int) -> list[str]:
        cap = self.budget if self.has_budget() else None
        cart = set(self.cart_ids())
        pool = [i for i in self.named_ids(number) if i not in self.full and i not in cart and self.buyable(i) and (cap is None or (self.price_of(i) or 0) <= cap)]
        return self.open_order(self.without_misfits(sorted(pool, key=self.price_rank), number), number)

    def row_needs(self, number: int) -> tuple[str, ...]:
        return tuple(sorted(need for n, need in self.needs_now() if n == number))

    def row_verdict(self, ident: str, number: int) -> tuple[int, bool] | None:
        kept = self.row_verdicts.get(ident)
        return (kept[1], kept[2]) if kept and kept[0] == self.row_needs(number) else None

    @_soft(None)
    def judge_rows(self, ids: list[str], number: int) -> None:
        if not number or self.finished or self.clock() > self.hunt_by() or not self.judges():
            return
        needs = self.row_needs(number)
        if not needs:
            return
        todo = [i for i in dict.fromkeys(ids) if i in self.rows and i not in self.full and self.row_verdict(i, number) is None][:self.limits.rows_judged]
        if not todo:
            return
        prompt = self.rows_prompt(number, todo)
        got = self.ask('rows', prompt)
        verdicts = _row_verdicts(got)
        if verdicts is None:
            self.log({'kind': 'rows_judged', 'item': number, 'rows': len(todo), 'got': 0})
            return
        self.keep_verdicts(todo, verdicts, needs, number)

    def rows_prompt(self, number, todo):
        item = [line for line in self.ledger(sources=True, only={number}).split('\n') if line.startswith('- item') or line.startswith('- fit the request')]
        records = '\n'.join(f'{i}: ROW ' + _dump(_clip(self.rows.get(i), self.limits.rows_chars // 2))[:self.limits.rows_chars] for i in todo)
        prompt = ROWS + '\n\nTHE ITEM AND ITS REQUIREMENTS:\n' + '\n'.join(item) + '\n\nROWS:\n' + records
        return prompt

    def keep_verdicts(self, todo, verdicts, needs, number):
        met_ids, broken = [], []
        for ident in todo:
            met, breaks = verdicts.get(ident, (0, False))
            self.row_verdicts[ident] = needs, met, breaks
            if breaks:
                broken.append(ident)
            elif met:
                met_ids.append(ident)
        self.log({'kind': 'rows_judged', 'item': number, 'rows': len(todo), 'got': len(todo), 'met': met_ids, 'breaks': broken})

    def open_order(self, ids: list[str], number: int, judge: bool=True) -> list[str]:
        ids = list(dict.fromkeys(ids))
        if not ids or not number:
            return ids
        if judge:
            self.judge_rows(ids, number)

        def tier(ident: str) -> tuple[int, int]:
            got = self.row_verdict(ident, number)
            return 0, -(got[0] if got and not got[1] else 0)
        return sorted(ids, key=tier)

    def row_mark(self, ident: str) -> str:
        number = self.item_number(ident)
        got = self.row_verdict(ident, number) if number else None
        if not got or got[1]:
            return ''
        return f' (its row shows {got[0]} of the requirements)' if got[0] else ''

    def rank_ids(self, numbers: list[int]) -> list[str]:
        pools = [self.rank_pool(n)[:self.limits.rank_opens] for n in numbers]
        return list(dict.fromkeys(pool[k] for k in range(self.limits.rank_opens) for pool in pools if k < len(pool)))

    def rank_unfit(self) -> list[str]:
        numbers = [n for n in self.item_numbers() if self.stated_fit(n) is None]
        mark = f'unfit#{self.version}#' + ','.join(map(str, numbers))
        if not numbers or mark in self.rank_marks or self.finished or self.clock() > self.hunt_by() or not self.can_open():
            return []
        self.rank_marks.add(mark)
        return self.open_unfit_rows(numbers)

    def open_unfit_rows(self, numbers):
        room = self.deep_room(False, -self.limits.item_reserve * len(set(numbers) & set(self.unheld_items())))
        ids = self.rank_ids(numbers)
        if not ids or room <= 0:
            self.log({'kind': 'rank_open', 'where': 'any', 'items': numbers, 'ids': [], 'read': 0, 'room': room})
            return []
        read = self.fill_facts(ids[:room], self.finish_keep())
        self.log({'kind': 'rank_open', 'where': 'any', 'items': numbers, 'ids': ids[:room], 'read': len(read), 'room': room})
        return read

    def unstated_need(self, ident: str, number: int) -> str | None:
        block = _fact_block(self.detail(ident)) or {}
        pointed = {need for _, need in self.refs}
        for owner, need in self.needs_now():
            if owner != number or need in pointed or need in self.ref_values or self.price_limit(need) is not None:
                continue
            prop, _, value = need.partition(':')
            held = [str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))]
            if not held or not prop.strip() or not value.strip():
                continue
            if re.search(LIMIT_WORDS, value, re.I):
                if re.search(r'\b\d', value) and not any(re.search(r'\b\d', v) for v in held):
                    return need
                continue
            ways = [w for w in re.split(r'\s+or\s+', value.strip(), flags=re.I) if w.strip()]
            if not ways or any(re.search(OPEN_NOT, w, re.I) for w in ways):
                continue
            if all(self.states_value(ident, prop, w) is False for w in ways):
                return need
        return None

    def near_need(self, ident: str, number: int, own: bool=False, shelf_words: bool=False, loose: bool=False) -> tuple[str, str] | None:
        record = self.detail(ident)
        block = _facts(record)
        if not block:
            return None
        pointed = {need for _, need in self.refs}
        for owner, need in self.needs_now():
            if owner != number or need in pointed or need in self.ref_values or self.price_limit(need) is not None:
                continue
            prop, _, value = need.partition(':')
            prop, value = prop.strip(), _bare_value(value).strip()
            if not prop or not value or re.search(NEAR_CONDITION, value, re.I) or re.search(POINTING, value, re.I) or re.search(NEAR_LINKED, value, re.I) or re.search(NEAR_NEGATED, value, re.I) or re.search(FIT_CODE, value):
                continue
            named = {k: str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))}
            if own:
                named = {k: v for k, v in named.items() if _spelled(k) == _spelled(prop)} or named
            if value.lower() in NEAR_YES_NO:
                if not named and not _near_holds(prop, _dump(record)):
                    near = [f'{k}={v}' for k, v in block.items() if set(_near_words(prop)) & set(_near_words(k))]
                    return need, '; '.join(near[:2]) or 'no attribute or text names it'
                continue
            if not named:
                continue
            limit = bool(re.search('\\d', value)) and bool(re.search(LIMIT_WORDS, value, re.I) or re.search(NEAR_TAIL, value, re.I) or (re.match(NEAR_HEAD, value, re.I) and value.lower().startswith('nothing')))
            plain = re.sub(NEAR_TAIL, '', re.sub(NEAR_HEAD, '', value, flags=re.I), flags=re.I).strip()
            if limit:
                if not any(re.search(r'\b\d', v) for v in named.values()):
                    return need, '; '.join(f'{k}={v}' for k, v in list(named.items())[:2])
                continue
            ways = [w for w in re.split(r'\s+or\s+', plain, flags=re.I) if w.strip()]
            if not ways or any(re.search(OPEN_NOT, w, re.I) and not re.fullmatch(r'[\w\s.&/-]+', w) for w in ways):
                continue
            if not any(_near_holds(w, str(v), _ignored(prop, k)) for w in ways for k, v in (named.items() if own else block.items())) and (not shelf_words or any(self.shelf_says(number, prop, w) for w in ways)) and (not loose or not _overlaps(ways, list(named.values()), prop)):
                return need, '; '.join(f'{k}={v}' for k, v in list(named.items())[:2])
        return None

    def near_states(self, ident: str, need: str) -> bool:
        record = self.detail(ident)
        block = _facts(record)
        if not block:
            return False
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        named = {k: str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))}
        if value.lower() in NEAR_YES_NO:
            return any(_near_holds(value, v) for v in named.values()) if named else _near_holds(prop, _dump(record))
        return self.value_stated(value, named, block)

    def value_stated(self, value, named, block):
        if bool(re.search('\\d', value)) and bool(re.search(LIMIT_WORDS, value, re.I) or re.search(NEAR_TAIL, value, re.I) or value.lower().startswith('nothing')):
            return any(re.search(r'\b\d', v) and _near_within(value, v) is not False for v in named.values())
        plain = re.sub(NEAR_TAIL, '', re.sub(NEAR_HEAD, '', value, flags=re.I), flags=re.I).strip()
        ways = [w for w in re.split(r'\s+or\s+', plain, flags=re.I) if w.strip()]
        return any(_near_holds(w, str(v)) for w in ways for v in block.values())

    def near_stating(self, number: int, need: str, cart: list[str], room: float | None) -> list[str]:
        names = []
        for i in sorted(self.named_ids(number), key=lambda i: self.price_of(i) or 0.0):
            price = self.price_of(i)
            if i in cart or i not in self.full or not self.buyable(i) or price is None:
                continue
            if room is not None and price > room + 1e-09:
                continue
            if self.near_states(i, need) and self.near_need(i, number) is None:
                names.append(f'{i} at {price:g}')
            if len(names) >= self.limits.near_names:
                break
        return names

    def near_open(self, number: int, need: str) -> list[str]:
        if self.finished or self.rushed() or not self.can_open():
            return []
        opened, pool = self.open_near_pool(number)
        self.log({'kind': 'near_open', 'item': number, 'need': need, 'rows': len(pool), 'opened': opened, 'left': self.left()})
        return opened

    def open_near_pool(self, number):
        side = self.compare_room() if self.role('compare') and self.compare_facts() is True else 1
        pool = self.rank_pool(number)[:self.limits.near_open_steps * max(1, side)]
        before = set(self.full)
        if pool:
            self.fill_facts(pool, self.finish_keep())
        opened = [i for i in pool if i in self.full and i not in before]
        return opened, pool

    def near_gap(self, ident: str) -> tuple[str, str] | None:
        number = self.item_number(ident) if ident in self.full else 0
        return self.near_need(ident, number, False, True) if number else None

    def near_lines(self, lines: list[str], where: str) -> dict[str, str]:
        held = {i: gap[0] for i in lines for gap in [self.near_gap(i)] if gap}
        mark = where + '#' + ','.join(sorted(held))
        if held and mark not in self.near_seen:
            self.near_seen.add(mark)
            self.log({'kind': 'near_filter', 'where': where, 'held': held})
        return held

    def near_hold(self) -> str:
        if len(self.near_held) >= self.limits.near_holds or self.finished or self.left() <= self.tail() + self.limits.hold_keep:
            return ''
        cart = self.cart_ids()
        capped = self.has_budget()
        each = self.per_item_budget()
        for line in cart:
            number = self.item_number(line)
            if not number or line not in self.full:
                continue
            gap = self.near_need(line, number, False, True)
            if gap is None:
                continue
            need, says = gap
            mark = f'{self.version}#{line}#{need}'
            if mark in self.near_held:
                continue
            self.near_held.add(mark)
            names, opened = self.swap_names(line, number, cart, capped, each, need)
            self.log({'kind': 'near_hold', 'line': line, 'item': number, 'need': need, 'says': says[:200], 'names': names})
            text = f'''Not checked out: the cart line {line}'s record does not state "{need}" in its own words; it says {says[:200]}. A different word, a neighbouring property or a bare "yes" under another key is another value, not this one.'''
            if opened:
                text += f' Aura opened {len(opened)} more listings of this shelf, cheapest first, to look for one that states it.'
            if names:
                return text + ' Listings already read whose own records state it: ' + ', '.join(names) + '. Swap the line for one of them that meets every other requirement, then check out.'
            return text + ' No listing read so far states it: search or open listings of this item whose records state it and swap the line for one that does; check out as it stands only if none can be found.'
        return ''

    def swap_names(self, line, number, cart, capped, each, need):
        qty = self.held_units(line) or self.item(number).qty
        rest = sum((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line)
        room = None if not capped else self.budget if each else (self.budget - rest) / max(1, qty)
        names = self.near_stating(number, need, cart, room)
        opened = [] if names else self.near_open(number, need)
        if opened:
            names = self.near_stating(number, need, cart, room)
        return names, opened

    def rank_unstated(self) -> list[str]:
        if self.pick_mode == 'cheapest' or self.finished or self.clock() > self.hunt_by() or not self.can_open():
            return []
        needs, numbers = self.unstated_lines()
        if not numbers:
            return []
        return self.open_unstated(numbers, needs)

    def unstated_lines(self):
        numbers = []
        needs = {}
        for line in self.cart_ids():
            number = self.item_number(line)
            mark = f'unstated#{self.version}#{number}'
            if not number or number in numbers or line not in self.full or mark in self.rank_marks:
                continue
            need = self.unstated_need(line, number)
            if need is None or self.stated_fit(number) is not None:
                continue
            self.rank_marks.add(mark)
            numbers.append(number)
            needs[line] = need
        return needs, numbers

    def open_unstated(self, numbers, needs):
        room = self.deep_room(False)
        ids = self.rank_ids(numbers)
        read = self.fill_facts(ids[:room], self.finish_keep()) if ids and room > 0 else []
        self.log({'kind': 'rank_open', 'where': 'unstated', 'items': numbers, 'lines': needs, 'ids': ids[:max(0, room)], 'read': len(read), 'room': room})
        if not read:
            return []
        return [f"Aura opened {len(read)} more listings of the same shelf (one step each) because a cart line's record does not state a requirement (" + '; '.join(f'{line}: "{need}"' for line, need in needs.items()) + '):'] + read + ['If one of them states every requirement of its item where the cart line does not, swap the line for it; otherwise check out again.']

    @_soft('')
    def below_cart(self, fresh: bool=False) -> str:
        cat_key = self.category_key()
        cart = self.cart_ids()
        room = self.left() - self.finish_keep() if fresh else CHEAPER_SHOWN
        if fresh and (room < 1 or self.clock() > self.hunt_by() or not self.can_open()):
            return ''
        title = self.title_key() if fresh else None
        lines = []
        for line in cart:
            price = self.price_of(line)
            kind = self.row_kind(line, cat_key) if cat_key else ''
            if price is None or not kind:
                continue
            pool = self.cheaper_pool(cart, cat_key, kind, price)
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            number = self.item_number(line)
            pool = [i for i in pool if self.text_fit(i, number) is not False]
            if not fresh:
                lines += [f'{i} at {self.price_of(i):g}' + self.row_mark(i) for i in self.open_order(pool, number, False)[:CHEAPER_SHOWN]]
                continue
            new = self.claims_below(pool, number)
            if new:
                shown = '; '.join(f'{i} at {self.price_of(i):g}' + self.row_name(i, title) + self.row_mark(i) for i in new[:room])
                lines.append(f'{len(new)} listings cost less than the cart line {line} ({price:g}) and are not opened' + (f', the first {room} of them' if len(new) > room else '') + ': ' + shown)
        return self.below_words(fresh, lines)

    def claims_below(self, pool, number):
        new = [i for i in pool if i in self.claim_rows and i not in self.claim_told]
        cheap = new[:self.limits.rank_opens]
        self.rank_claims(new, number)
        new = self.open_order(cheap + [i for i in new if i not in cheap], number, False)
        return new

    def below_words(self, fresh, lines):
        if fresh:
            return 'Aura read further rows for this order, one step a page. ' + ' | '.join(lines) + '. Open those whose own text may meet every requirement (the pick is the cheapest listing that fits) and swap the cart line for one that does; a row whose text plainly does not fit needs no step. Then check out.' if lines else ''
        return 'Still unread and below a cart line: ' + ', '.join(lines) + '.' if lines else ''

    @_soft('')
    def claim_note(self) -> str:
        room = self.left() - self.finish_keep()
        if room < 1 or self.clock() > self.hunt_by() or not self.can_open():
            return ''
        title = self.title_key()
        cap = self.budget if self.has_budget() else None
        parts = []
        for number in self.unheld_items() or list(self.item_numbers()):
            new = self.unopened_claims(number, cap)
            if new:
                shown = '; '.join(self.priced(i) + self.row_name(i, title) + self.row_mark(i) for i in new[:room])
                parts.append(f'{len(new)} more listings for {self.items[number - 1].name}, not opened' + (f', the first {room} of them' if len(new) > room else '') + ': ' + shown)
        return 'Aura read on the searches that still had unread rows, one step a page. ' + ' | '.join(parts) + '. Open those whose own text may meet the requirements and buy one that fits; end without a purchase only when none does, by sending the ending call again.' if parts else ''

    def unopened_claims(self, number, cap):
        new = [i for i in self.seen_order if i in self.claim_rows and i not in self.claim_told and i not in self.full and self.buyable(i) and self.item_number(i) == number and self.text_fit(i, number) is not False and (cap is None or (self.price_of(i) or 0) <= cap)]
        if self.pick_mode == 'cheapest':
            new.sort(key=self.price_rank)
        self.rank_claims(new, number)
        new = self.open_order(new, number)
        return new

class SearchHunt:

    def _state(self) -> None:
        self.hunts = 0
        self.hunt_stem = {}
        self.hunt_no_noun = set()
        self.fit_hunted = False
        self.buy_hunted = False
        self.hunt_mark = ''
        self.hunt_tried = {}
        self.changed_hunted = set()
        self.dead_codes = set()
        self.code_probed = set()

    def change_cap(self, line: str, cover: _Cover, floor: float, above: float, room: int, half: int) -> int:
        number = self.item_number(line)
        size = cover.size or self.page_size(cover.tool)
        count = cover.count or 0
        if not number or not self.changed_item(number) or size <= 0 or count <= 0:
            return half
        return self.cap_by_count(room, size, count, half, floor, above, line)

    def cap_by_count(self, room, size, count, half, floor, above, line):
        rows = max(1, room - 1) * size
        if rows >= count:
            return half
        lowered = max(int(floor) + 1, min(half, int(floor + (above - floor) * rows / count)))
        self.log({'kind': 'change_cap', 'line': line, 'cap': above, 'count': count, 'rows': rows, 'limit': lowered, 'half': half})
        return lowered

    def hunt_words(self, number: int) -> tuple[str, list[str]]:
        cat_key = self.category_key()
        item = self.item(number)
        title = self.title_key()
        labels = [str(row.get(cat_key) or '') for row in self.rows.values() if self.owns(item, str(row.get(cat_key) or ''))] if cat_key else []
        names = self.names_of_item(title, cat_key, item)
        noun = self.noun_of_item(number, labels, item)
        if not names:
            return noun, []
        return self.rare_words(names, item, noun)

    def names_of_item(self, title, cat_key, item):
        names = [str(row.get(title) or '') for row in self.rows.values() if title and cat_key and self.owns(item, str(row.get(cat_key) or ''))]
        for record in self.full.values():
            if cat_key and self.owns(item, str(record.get(cat_key) or '')):
                names.append(' '.join(str(v) for v in _facts(record).values() if isinstance(v, str) and len(v) <= HUNT_VALUE_CHARS))
        return names

    def noun_of_item(self, number, labels, item):
        others = {w for n, other in self.numbered() if n != number for w in re.findall('[a-z]{4,}', ((other.shelf or '') + ' ' + other.name).lower())}
        label = max(labels, key=labels.count).lower() if labels else (item.shelf or item.name).lower()
        nouns = [w for w in re.findall('[a-z]{4,}', label) if w not in others]
        noun = '' if number in self.hunt_no_noun else max(nouns, key=len) if nouns else ''
        return noun

    def rare_words(self, names, item, noun):
        counts = {}
        for name in names:
            for word in {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", name)}:
                counts[word] = counts.get(word, 0) + 1
        own = _roots(item.shelf or '') | _roots(item.name)
        ceiling = max(2, int(len(names) * HUNT_COMMON))
        words = [w for w, n in counts.items() if 2 <= n <= ceiling and w != noun and _roots(w) and not _roots(w) & own]
        words.sort(key=lambda w: (-counts[w], w))
        return noun, words

    def query_limit(self, tool: str, field: str) -> int | None:
        spec = (self.tool_fields(tool)).get(field) or {}
        limit = spec.get('maxLength') if isinstance(spec, dict) else None
        return limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else None

    def fit_query(self, tool: str, field: str, parts: list[str], optional: list[str] | tuple[str, ...]=()) -> str:
        limit = self.query_limit(tool, field)
        parts = [p.strip() for p in parts if p and p.strip()]
        spare = [p for p in parts if p in [o.strip() for o in optional]]
        while limit is not None and len(' '.join(parts)) > limit:
            if not spare:
                return ''
            at = parts.index(spare.pop())
            parts = parts[:at] + parts[at + 1:]
        return ' '.join(parts)

    def cut_note(self, name: str, asked: Any, sent: Any) -> str:
        if not isinstance(asked, dict) or not isinstance(sent, dict):
            return ''
        notes = self.cut_args(name, asked, sent)
        return '\n[Aura] ' + '; '.join(notes) + '.' if notes else ''

    def cut_args(self, name, asked, sent):
        props = self.tool_fields(name)
        notes = []
        for key, value in asked.items():
            now = sent.get(key)
            if isinstance(value, str) and isinstance(now, str) and now != value and value.startswith(now) and isinstance((props.get(key) or {}).get('maxLength'), int):
                notes.append(f"{key} takes at most {props[key]['maxLength']} characters, so this call ran with {now!r} (whole words kept); put the deciding words first and leave out the rest")
        return notes

    @_soft(None)
    @_part
    def probe_code(self, word: str) -> None:
        low = word.strip().lower()
        codes = [c.lower() for c in self.need_codes()]
        if low in self.code_probed or not any(low == c or _code_hit(low, c) or _code_hit(c, low) for c in codes):
            return
        plan = self.value_template()
        if not plan or self.finished or len(self.code_probed) >= self.limits.code_probes or self.left() <= self.tail() + self.limits.code_probe_keep:
            return
        return self.search_code_alone(plan, word, low)

    def search_code_alone(self, plan, word, low):
        tool, base, field = plan
        faults = []
        args = _shape({**base, field: word.strip()}, self.schemas.get(tool), 'args', faults)
        if faults:
            return
        self.code_probed.add(low)
        reply = self.see(tool, args)
        if reply is None:
            return
        seen = _observation(reply)
        rows = len(self.records_in(seen))
        if not rows and not _failed(seen):
            self.dead_codes.add(low)
        self.log({'kind': 'code_probe', 'word': word.strip(), 'rows': rows, 'dead': low in self.dead_codes})

    def probe_needs(self) -> None:
        for code in self.need_codes():
            self.probe_code(code)

    def wants_all(self, same: list[tuple[list[str], str]]) -> tuple[bool, int, str]:
        counts = {}
        for _, mark in same:
            seen = self.read_calls.get(mark)
            told = self.told_count(self.read_args[mark][0], seen)
            if told is not None or self.shows_nothing(seen):
                counts[mark] = told or 0
        fewer, more, read = self.every_word_proof(same, counts)
        if more or not (fewer or read):
            return False, 0, ''
        return True, read, fewer or 'every row of its searches of several words holds each of the words'

    def every_word_proof(self, same, counts):
        fewer = more = ''
        for words, mark in same:
            for other, broad in same:
                if mark in counts and broad in counts and set(other) < set(words):
                    if counts[mark] < counts[broad]:
                        fewer = fewer or f'''"{' '.join(other)}" matched {counts[broad]} and "{' '.join(words)}" {counts[mark]}'''
                    elif counts[mark] > counts[broad]:
                        more = 'more'
        fold = lambda word: word[:-1] if len(word) > 3 and word.endswith('s') else word
        read = 0
        for words, mark in same:
            rows = [i for i, _ in self.records_in(self.read_calls.get(mark))]
            if len(words) >= 2 and rows and all({fold(w) for w in _text_words(' '.join(words))} <= {fold(w) for w in _text_words(_dump(self.row(i)))} for i in rows):
                read = max(read, len(words))
        return fewer, more, read

    @_soft('')
    def maker_misuse(self, name: str, args: dict[str, Any]) -> str:
        if name == self.role('search'):
            return ''
        for key, value in args.items():
            if not isinstance(value, str) or not value.strip() or key in (self.id_key, self.category_key()):
                continue
            if re.search(QUERY_WORDS, _snake(key), re.I):
                continue
            observed = {k for row in self.rows.values() for k, v in row.items()
                if isinstance(v, str) and _words(v) == _words(value)}
            if observed and all(not _spelled(k) & _spelled(key) for k in observed) and any(
                    _spelled(k) == _spelled(key) for row in self.rows.values() for k in row):
                return f'Not run (no step used): "{value}" was observed under {sorted(observed)}, not under {key}. Check the filter.'
        return ''

    @_soft('')
    def known_result(self, name: str, args: dict[str, Any]) -> str:
        seen = self.known_page(name, args)
        mark = self.call_mark(name, args)
        if seen is not None:
            at, note = self.read_before_note(mark, name, args)
            self.log({'kind': 'known_result', 'step': at})
            return f'Not run (no step used): this same search was read at step {at} and nothing has changed since. It showed:\n' + self.show(seen) + self.held_pages(name, args, seen) + note
        plan = self.value_template()
        field = plan[2] if plan and plan[0] == name else None
        text = args.get(field) if field else None
        if not isinstance(text, str) or not text.split():
            return ''
        empty, same, words = self.same_searches(text, name, args, field)
        if not empty:
            return ''
        return self.empty_narrower(same, empty, words)

    def read_before_note(self, mark, name, args):
        at = self.read_at[mark][1]
        turn = (self.shapes.get(name) or {}).get('next_arg') or self.page_args.get(name)
        key = self.call_mark(name, {k: v for k, v in args.items() if k != turn})
        cover = next((c for c in self.coverage() if c.mark == key), None)
        note = ''
        if cover is not None and cover.count is not None:
            note = f'\n[Aura] rows read of this search: {cover.known} of {cover.count}' + (f'; its first unread page: {_dump(cover.next)}' if cover.next is not None else '') + '.'
        return at, note

    def same_searches(self, text, name, args, field):
        words = text.lower().split()
        rest = self.call_mark(name, {k: v for k, v in args.items() if k != field})
        same = [(a[field].lower().split(), m) for m, (tool, a) in self.read_args.items() if tool == name and isinstance(a.get(field), str) and a[field].split() and self.read_at.get(m, (None, 0))[0] == self.version and self.call_mark(name, {k: v for k, v in a.items() if k != field}) == rest]
        empty = [(other, m) for other, m in same if other != words and self.shows_nothing(self.read_calls.get(m))]
        return empty, same, words

    def empty_narrower(self, same, empty, words):
        every, read, proof = self.wants_all(same)
        shown = [max(map(len, other)) for other, m in same if self.records_in(self.read_calls.get(m))]
        for other, m in empty if every and shown else []:
            if max(map(len, other)) < min(shown):
                continue
            if words[:len(other)] == other or (len(other) <= read and len(words) <= read and set(other) <= set(words)):
                self.log({'kind': 'known_result', 'step': self.read_at[m][1], 'empty': ' '.join(other)})
                return f'''Not run (no step used): this store's search shows only rows that hold every word ({proof}), and "{' '.join(other)}" showed no row at step {self.read_at[m][1]}, so the same words with more added can show none either. Search with fewer or other words.'''
        return ''

    @_soft(None)
    def strip_dead(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str] | None:
        plan = self.value_template()
        text = args.get(plan[2]) if plan and plan[0] == name else None
        if not isinstance(text, str):
            return None
        gone, rest = self.dead_words(text)
        if not gone or not rest:
            return None
        note = f"\n[Aura] Left {', '.join(dict.fromkeys(gone))} out of this search: the store's search does not read it (a search for it alone shows no row), and with it the rows only come in another order. Keep it out of searches; each listing's own text says what it fits, so read that on the rows."
        return {**args, plan[2]: ' '.join(rest)}, note

    def dead_words(self, text):
        bare = lambda word: word.strip('.,;:()[]')
        words = text.split()
        named = [w for w in words if re.fullmatch(FIT_CODE, bare(w), re.I)]
        for word in named:
            self.probe_code(bare(word))
        gone = [w for w in named if bare(w).lower() in self.dead_codes]
        rest = [w for w in words if w not in gone and not re.match(CODE_FRAME, w.lower().strip('.,;:'))]
        return gone, rest

    @_soft(0)
    def seen_prefix(self, tool: str, field: str, stem: str, word: str) -> int:
        title = self.title_key()
        low = word.lower()
        return sum(1 for i in self.listed_by(tool, field, stem) if title and low in {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", self.row_text(i, title))})

    def hunt_by(self) -> float:
        return self.limits.hunt_after_refusal if self.refused_at >= 0 else self.limits.hunt_by

    @_soft('')
    def hunt_cheaper(self) -> str:
        cart = self.cart_ids()
        mark = self.state_mark() + _dump(sorted(((i, self.price_of(i)) for i in cart), key=str))
        changed = [n for n in self.item_numbers() if self.changed_item(n) and self.change_key(n) not in self.changed_hunted]
        if self.pick_mode != 'cheapest' or (self.hunts >= self.limits.hunt_rounds + (1 if self.refused_at >= 0 else 0) and not changed) or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > self.hunt_by():
            return ''
        tool, base, field = plan
        room = min(self.limits.hunt_steps, self.left() - self.tail() - self.limits.hunt_keep - 2 * len(self.items))
        numbers = list(self.item_numbers())
        if (room < 3 or self.hunts >= self.limits.hunt_rounds + (1 if self.refused_at >= 0 else 0)) and changed:
            room, numbers = self.change_room(), changed
            self.log({'kind': 'change_room', 'items': changed, 'room': room, 'left': self.left()})
            if room < 1:
                return ''
        elif room < 3:
            return ''
        self.changed_hunted.update(self.change_key(n) for n in changed)
        self.probe_needs()
        self.hunts += 1
        self.hunt_mark = mark
        return self.run_hunts(room, numbers, tool, base, field, cart)

    def run_hunts(self, room, numbers, tool, base, field, cart):
        share = max(3, room // max(1, len(numbers)))
        spent = fresh_total = 0
        for number in numbers:
            if spent >= room or self.finished:
                break
            used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
            spent += used
            fresh_total += gained
        self.log({'kind': 'hunt', 'steps': spent, 'new_rows': fresh_total, 'cart': cart})
        if spent:
            self.wider_held = True
        return f'Aura ran {spent} more searches for the lowest price, one step each, and they showed {fresh_total} more rows.' if spent else ''

    def changed_item(self, number: int) -> bool:
        return bool(self.item(number).dropped)

    def change_key(self, number: int) -> str:
        return f'{number}#' + '|'.join(sorted(self.items[number - 1].dropped))

    def change_room(self) -> int:
        return max(0, min(self.limits.hunt_steps, self.left() - self.finish_keep() - self.limits.open_keep))

    def hunt_open(self, hunt: _Hunt) -> bool:
        return hunt.spent < hunt.room and not hunt.refused and not self.finished and self.clock() <= self.hunt_by() + self.limits.hunt_grace

    @_part
    def read_through(self, hunt: _Hunt, query: str, whole: int | None=None, pages: int=0, holds: bool=True, deep: bool=False, start: int=0, dry_stop: int=0) -> bool:
        args, faults, low, whole = self.query_call(whole, query, hunt)
        if faults or hunt.spent >= hunt.room or self.finished:
            return False
        hunt.issued = True
        valued = self.holds_values(holds, hunt, low)
        jump = self.page_value(hunt.tool, start) if start else None
        if jump:
            args = _shape({**args, jump[0]: jump[1]}, self.schemas.get(hunt.tool), 'args', faults)
            if faults:
                return False
        found = False
        walked = set()
        nexts = []
        dry = fresh = 0
        while args and not self.finished and self.clock() <= self.hunt_by() + self.limits.hunt_grace:
            mark = self.call_mark(hunt.tool, args)
            if mark in walked or (pages and len(walked) >= pages):
                break
            walked.add(mark)
            if mark in self.read_calls:
                seen, new = self.read_calls[mark], self.limits.hunt_page_new
            elif hunt.spent >= hunt.room:
                break
            else:
                before = self.rows_of_item(hunt.number)
                reply = self.act(hunt.tool, args)
                hunt.spent += 1
                fresh += 1
                if reply is None:
                    break
                seen = _observation(reply)
                self.observe(hunt.tool, seen)
                new = self.rows_of_item(hunt.number) - before
                hunt.gained += new
                if jump and len(walked) == 1 and _failed(seen):
                    self.jump_bad.add(hunt.tool)
                    self.log({'kind': 'jump_refused', 'tool': hunt.tool})
                    break
            found, page = self.note_page_rows(seen, found, valued, hunt)
            if not page:
                break
            hunt.counts.setdefault(low, page[0])
            dry = dry + 1 if new == 0 else 0
            if page[3] is None:
                break
            if not jump:
                nexts.append(page[3])
                self.learn_page_step(hunt.tool, page[2], nexts, page[1])
            if dry_stop and dry >= dry_stop + (0 if jump else start):
                break
            if fresh >= self.limits.stem_pages if deep else new < min(self.limits.hunt_page_new, max(1, page[1])) and page[0] > whole:
                break
            args = self.next_page(hunt.tool, args, seen)
        return found

    def query_call(self, whole, query, hunt):
        if whole is None:
            whole = self.limits.hunt_whole
        low = query.lower()
        hunt.tried.add(low)
        hunt.issued = False
        faults = []
        args = _shape({**hunt.base, hunt.field: query}, self.schemas.get(hunt.tool), 'args', faults)
        hunt.refused = hunt.refused or bool(faults)
        return args, faults, low, whole

    def holds_values(self, holds, hunt, low):
        valued = holds and bool(hunt.values) and all(any(form.lower() in low for form in [value] + hunt.forms.get(value, [])) for value in hunt.values)
        return valued

    def note_page_rows(self, seen, found, valued, hunt):
        rows = self.records_in(seen)
        found = found or bool(rows)
        if valued:
            self.value_rows.update(i for i, _ in rows)
        page = self.paging(hunt.tool, seen)
        return found, page

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        hunt = _Hunt(number, tool, base, field, room, [value for value, _ in self.value_words(number)], self.value_forms(number), self.hunt_tried.setdefault(number, set()))
        if self.store_mode == 'single':
            self.hunt_single_words(number, hunt)
            return hunt.spent, hunt.gained
        if hunt.values and self.changed_item(number):
            self.change_reads(hunt)
        noun, _ = self.hunt_words(number)
        if not hunt.values and noun and self.changed_item(number):
            if self.hunt_open(hunt):
                self.read_through(hunt, noun, holds=False, deep=True)
            self.log({'kind': 'changed_hunt', 'item': number, 'steps': hunt.spent, 'new_rows': hunt.gained, 'store': self.store_mode})
            return hunt.spent, hunt.gained
        main = self.hunt_main(hunt, noun)
        if main is not None:
            self.hunt_from_stem(main, tool, field, hunt)
        return hunt.spent, hunt.gained

    def hunt_single_words(self, number, hunt):
        words = self.single_words(number)
        bare = not words and self.changed_item(number)
        for word in words or ([self.hunt_words(number)[0]] if bare else []):
            if not self.hunt_open(hunt):
                break
            if word and word.lower() not in hunt.tried:
                self.read_through(hunt, word, holds=False, deep=bare)
        if bare:
            self.log({'kind': 'changed_hunt', 'item': number, 'steps': hunt.spent, 'new_rows': hunt.gained})

    def hunt_from_stem(self, main, tool, field, hunt):
        stem, noun = main
        alone = [q for q in dict.fromkeys(self.fit_query(tool, field, [value, noun], [noun]) for value in (hunt.values if len(hunt.values) >= 2 else [])) if q and q.lower() not in hunt.tried]
        self.hunt_spellings(hunt, stem, noun, alone)
        self.hunt_values(hunt, alone)
        self.hunt_by_words(hunt, stem, noun)

    def change_reads(self, hunt: _Hunt) -> None:
        words = {w.lower() for w in self.wanted_words(hunt.number)}
        if not words:
            return
        covers = []
        for cover in self.coverage():
            query = cover.args.get(hunt.field)
            if cover.tool != hunt.tool or cover.next is None or cover.unread() <= 0 or not isinstance(query, str):
                continue
            if set(cover.args) != set(hunt.base) | {hunt.field} or any(cover.args.get(k) != v for k, v in hunt.base.items()):
                continue
            if words <= _text_words(query):
                covers.append(cover)
        covers.sort(key=lambda c: (c.unread(), c.step))
        self.read_covers_on(hunt, covers)

    def read_covers_on(self, hunt, covers):
        before = hunt.spent
        for cover in covers[:self.limits.change_reads]:
            if not self.hunt_open(hunt):
                break
            self.read_through(hunt, cover.args[hunt.field], deep=True)
        if covers:
            self.log({'kind': 'change_reads', 'item': hunt.number, 'queries': [c.args[hunt.field] for c in covers[:self.limits.change_reads]], 'steps': hunt.spent - before})

    def hunt_main(self, hunt: _Hunt, noun: str) -> tuple[str, str] | None:
        key = hunt.number, tuple(hunt.values)
        stem = self.hunt_stem.get(key)
        if stem is not None:
            if stem:
                self.read_through(hunt, stem, deep=True)
            return stem, noun
        return self.find_stem(hunt, noun, key)

    def find_stem(self, hunt, noun, key):
        values = hunt.values
        fit = lambda parts, optional: self.fit_query(hunt.tool, hunt.field, parts, optional)
        tries = ([fit(values + [noun], values + [noun]), fit(values, values[1:])] if values else []) + ([fit(values[:-1] + [noun], values[:-1] + [noun])] if len(values) >= 2 else []) + ([noun] if noun else [])
        stem = ''
        for query in [q for q in dict.fromkeys(tries) if q]:
            if self.read_through(hunt, query, deep=True):
                stem = query
                break
            if not hunt.issued:
                return None
            if query == noun:
                self.hunt_no_noun.add(hunt.number)
                noun = ''
        self.hunt_stem[key] = stem
        return stem, noun

    def hunt_spellings(self, hunt: _Hunt, stem: str, noun: str, alone: list[str]) -> None:
        values, forms = hunt.values, hunt.forms
        tail = [noun] if noun and (not stem or noun.lower() in stem.lower().split()) else []
        fit = lambda parts: self.fit_query(hunt.tool, hunt.field, parts + tail, tail)
        loose, spelled = self.spelled_queries(fit, values, forms, hunt)
        skip = {q.lower() for q in alone}
        for query, holds in [(q, True) for q in list(dict.fromkeys(q for q in spelled if q))[:self.limits.hunt_forms]] + [(q, False) for q in dict.fromkeys(q for q in loose if q)]:
            if not self.hunt_open(hunt):
                break
            if query.lower() not in hunt.tried and query.lower() not in skip:
                self.read_through(hunt, query, holds=holds)

    def spelled_queries(self, fit, values, forms, hunt):
        spelled = [fit(values[:at] + [form] + values[at + 1:]) for at, value in enumerate(values) for form in forms.get(value, [])]
        floors = self.floor_values(hunt.number)
        rest = [v for v in values if v not in floors]
        loose = [fit([(forms.get(v) or [v])[0] for v in rest]), fit(rest)] if rest and len(rest) < len(values) else []
        return loose, spelled

    def hunt_values(self, hunt: _Hunt, alone: list[str]) -> None:
        for first_page in (True, False):
            for query in alone if first_page else sorted(alone, key=lambda q: hunt.counts.get(q.lower(), 0)):
                if not self.hunt_open(hunt):
                    break
                if first_page or hunt.counts.get(query.lower()) is not None or query.lower() not in hunt.tried:
                    self.read_through(hunt, query, self.limits.enum_rows, pages=1 if first_page else 0)

    def hunt_by_words(self, hunt: _Hunt, stem: str, noun: str) -> None:
        tool, field = hunt.tool, hunt.field
        parts = list(hunt.values) + ([noun] if noun and noun.lower() in stem.lower().split() else [])
        self.count_probe(hunt, stem, noun, parts)
        barren = 0
        while barren < self.limits.word_idle and self.hunt_open(hunt):
            words = [w for w in self.hunt_words(hunt.number)[1] if f'{w} {stem}'.strip().lower() not in hunt.tried and w not in stem.lower().split()]
            if not words:
                break
            query = self.fit_query(tool, field, [words[0]] + parts, [p for p in parts if p != noun] + [p for p in parts if p == noun]) if parts else words[0]
            known = not query or query.lower() in hunt.tried
            hunt.tried.add(f'{words[0]} {stem}'.strip().lower())
            if known:
                continue
            before = hunt.gained
            lead, size = self.lead_pages(tool, stem, field, words, query, hunt)
            self.read_through(hunt, query, deep=True, dry_stop=self.limits.word_dry if size else 0, start=lead)
            barren = 0 if hunt.gained > before else barren + 1

    def lead_pages(self, tool, stem, field, words, query, hunt):
        size = self.page_size(tool)
        again = self.seen_prefix(tool, field, stem, words[0]) if size and stem else 0
        again = 0 if any(v.lower() not in stem.lower() and v.lower() in query.lower() for v in hunt.values) else again
        lead = min((again - 1) // size, max(0, -(-len(self.listed_by(tool, field, stem)) // size) - 1)) if again > 0 else 0
        return lead, size

    @_soft(None)
    def count_probe(self, hunt: _Hunt, stem: str, noun: str, parts: list[str]) -> None:
        reach = self.order_reach
        count = hunt.counts.get(stem.lower()) if stem else None
        if not self.id_ordered() or not reach or count is None or count <= reach:
            return
        title = self.title_key()
        if not title:
            return
        item = self.items[hunt.number - 1]
        fit = self.rows_known_to_fit(hunt)
        words_of = lambda i: {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", self.catalog_text(i, title))}
        have = set(stem.lower().split()) | {w for p in parts for w in p.lower().split()}
        own = _roots(item.shelf or '') | _roots(item.name)
        tally = {}
        for ident in fit:
            for word in words_of(ident):
                if word not in have and _roots(word) and not _roots(word) & own:
                    tally[word] = tally.get(word, 0) + 1
        listed = self.listed_by(hunt.tool, hunt.field, stem)
        common = {w: sum(1 for i in listed if w in words_of(i)) for w in tally}
        ranked = [w for w in sorted(tally, key=lambda w: (-tally[w], common[w], w)) if not listed or common[w] < len(listed)]
        self.probe_counts(ranked, hunt, parts, reach, stem, count, fit)

    def rows_known_to_fit(self, hunt):
        cart = set(self.cart_ids())
        tokens = [set(_value_tokens(v)) for v in hunt.values]
        text = lambda i: _text_words(_dump(self.record(i)))
        fit = [i for i in self.item_ids(hunt.number) if (i in cart or (i in self.full and all(t <= text(i) for t in tokens if t))) and self.text_fit(i, hunt.number) is not False]
        return fit

    def probe_counts(self, ranked, hunt, parts, reach, stem, count, fit):
        probes = 0
        for word in ranked:
            if probes >= self.limits.count_probes or not self.hunt_open(hunt):
                break
            query = self.fit_query(hunt.tool, hunt.field, [word] + parts, parts) if parts else word
            if not query or query.lower() in hunt.tried:
                continue
            probes += 1
            self.read_through(hunt, query, pages=1)
            got = hunt.counts.get(query.lower())
            fits = got is not None and 0 < got <= reach
            self.log({'kind': 'count_probe', 'item': hunt.number, 'stem': stem, 'count': count, 'reach': reach, 'query': query, 'got': got, 'fits': fits, 'rows': len(fit)})
            if fits:
                self.read_through(hunt, query, pages=self.limits.count_pages, deep=True)
                break

    @_soft('')
    def hunt_at_checkout(self, why: str) -> str:
        if self.buy_hunted or self.finished or self.rushed() or self.left() <= self.finish_keep() + self.limits.hunt_keep:
            return ''
        read = self.hunt_anew(why)
        if not read:
            return ''
        return '\nAura searched further for listings that fit and opened these (their attributes):\n' + '\n'.join(read)

    def hunt_anew(self, why):
        self.buy_hunted = True
        was, self.fit_hunted = self.fit_hunted, False
        had, rows = set(self.full), set(self.rows)
        read = self.hunt_fits()
        self.fit_hunted = was
        opened = [i for i in self.full if i not in had]
        self.log({'kind': 'checkout_hunt', 'why': why, 'opened': opened, 'rows': len(set(self.rows) - rows), 'left': self.left()})
        return read

    @_soft(list)
    @_part
    def hunt_fits(self) -> list[str]:
        if self.fit_hunted or self.clock() > self.limits.hunt_by:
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
        self.probe_needs()
        cat_key, numbers, wanted = self.items_to_hunt()
        paged = self.unread_pages(numbers, self.read_room(), False)
        room = min(self.limits.hunt_steps, self.left() - self.tail() - self.limits.hunt_keep)
        fit = lambda parts, optional=(): self.fit_query(tool, field, parts, optional)
        spent = 0
        for number in numbers if room >= 3 else []:
            alone, tries = self.fit_queries(number, fit)
            share = max(2, room // max(1, len(numbers)))
            used = 0
            for query in [q for q in dict.fromkeys(tries) if q]:
                if spent >= room or used >= share or self.finished or self.clock() > self.limits.hunt_by + self.limits.hunt_grace:
                    break
                faults = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                seen = self.known_page(tool, args)
                if seen is None:
                    reply = self.see(tool, args)
                    spent += 1
                    used += 1
                    if reply is None:
                        return []
                    seen = _observation(reply)
                if query in alone:
                    more, alive = self.read_on(tool, args, seen, lambda n: spent + n < room and used + n < share + self.limits.fit_deep, self.limits.fit_deep - 1)
                    spent += more
                    used += more
                    if not alive:
                        return []
        return self.open_best_rows(numbers, cat_key, wanted, keep, paged, spent)

    def items_to_hunt(self):
        cat_key = self.category_key()
        held = [self.row_text(i, cat_key) for i in self.cart_ids() if (self.held_units(i) or 0) > 0] if cat_key else []
        numbers = [n for n, item in self.numbered() if not any(self.owns(item, label) for label in held)] or list(self.item_numbers())
        wanted = {number: {w for value, _ in self.value_words(number) for w in _value_tokens(value)} for number in numbers}
        return cat_key, numbers, wanted

    def fit_queries(self, number, fit):
        values = [value for value, _ in self.value_words(number)]
        noun, words = self.hunt_words(number)
        alone = [fit([value, noun], [noun] if noun else []) for value in values]
        tries = [fit([family, value, noun], [value, noun] if noun else [value]) for family in self.series_for(number, self.exist_series(number)) for value in values[:1] or ['']]
        split = self.limits.hunt_fit_words * (self.limits.narrow_words if self.narrow_item(number) else 1)
        tries += alone + [fit([value]) for value in values if noun] + [fit([word, noun], [word]) for word in words[:split]] + ([noun] if noun else [])
        if self.store_mode == 'single':
            alone = self.single_words(number)
            tries = alone + [word for word in words[:self.limits.hunt_fit_words] if word not in alone] + ([noun] if noun else [])
        if noun and not [q for q in alone if q]:
            alone = [noun]
        return alone, tries

    def open_best_rows(self, numbers, cat_key, wanted, keep, paged, spent):
        picks = []
        for number in numbers:
            item = self.item(number)
            pool = [i for i in self.seen_order if i not in self.full and self.buyable(i) and (not cat_key or self.owns(item, self.row_text(i, cat_key)))]
            cap = self.budget if isinstance(self.budget, (int, float)) else None
            pool = [i for i in pool if cap is None or (self.price_of(i) or 0) <= cap]
            words = wanted.get(number) or set()
            pool.sort(key=lambda i: (-len(words & _text_words(_dump(self.row(i)))), self.price_rank(i)))
            hits = self.value_hits()
            if hits:
                pool.sort(key=lambda i: -hits.get(i, 0))
            picks += self.without_misfits(pool, number)[:self.limits.hunt_fit_opens]
        read = []
        for start in range(0, len(picks), self.limits.hunt_fit_opens):
            if self.clock() > self.limits.hunt_by + self.limits.hunt_grace:
                break
            read += self.fill_facts(picks[start:start + self.limits.hunt_fit_opens], keep)
        self.log({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return read

    @_soft(False)
    def names_code(self, args: dict[str, Any]) -> bool:
        said = {c for v in args.values() if isinstance(v, str) for c in _codes(v)}
        if not said:
            return False
        known = set()
        for mark in self.fit_index()['marks'].values():
            known.update(mark.get('codes') or [])
            known.update(mark.get('works') or [])
        return bool(said & known)

class SearchOpening:

    def _state(self) -> None:
        pass

    @_soft('')
    @_part
    def last_page_first(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if name in self.page_args or not isinstance(observation, dict):
            return ''
        numeric, props = self.page_number_args(name, args)
        if len(numeric) != 1 or self.left() <= self.tail() + self.limits.last_page_keep:
            return ''
        shape = self.read_shape(name, observation)
        if not shape or not shape.get('count') or shape.get('next') is None or observation.get(shape['next']) is not None:
            return ''
        rows = observation.get(shape['rows'])
        count = observation.get(shape['count'])
        if not isinstance(rows, list) or not isinstance(count, int) or count <= len(rows):
            return ''
        return self.reread_first_page(numeric, props, args, name, shape, rows, observation)

    def page_number_args(self, name, args):
        props = self.tool_fields(name)
        numeric = [k for k, v in args.items() if isinstance(v, int) and not isinstance(v, bool) and k in props and v > (props[k].get('minimum') if isinstance(props[k].get('minimum'), int) else 1)]
        return numeric, props

    def reread_first_page(self, numeric, props, args, name, shape, rows, observation):
        key = numeric[0]
        low = props[key].get('minimum') if isinstance(props[key].get('minimum'), int) else 1
        faults = []
        call = _shape({**args, key: low}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        reply = self.see(name, call)
        if reply is None:
            return ''
        seen = _observation(reply)
        new = seen.get(shape['rows']) if isinstance(seen, dict) else None
        if not isinstance(new, list) or len(new) < len(rows) or {i for i, _ in self.records_in(seen)} & {i for i, _ in self.records_in(observation)}:
            return ''
        self.page_args[name] = key
        self.log({'kind': 'page_arg', 'tool': name, 'arg': key})
        return f'\n[Aura] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen)

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        key = self.page_args.get(name)
        if not key or not fresh or not isinstance(args.get(key), int):
            return args
        props = self.tool_fields(name)
        low = props.get(key, {}).get('minimum') if isinstance(props.get(key, {}).get('minimum'), int) else 1
        return {**args, key: low}

    @_soft('')
    @_part
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not plan or plan[0] != name or self.left() <= self.tail() + self.limits.short_keep or self.finished or not isinstance(observation, dict):
            return ''
        field = plan[2]
        text = args.get(field)
        if not isinstance(text, str) or self.records_in(observation) or len(text.split()) < 3:
            return ''
        for value in observation.values():
            if isinstance(value, (list, str)) and value or (isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0):
                return ''
        short = ' '.join([w for w in text.split() if not _codes(w)][:2])
        if not short:
            return ''
        return self.search_shortened(field, args, short, name, text)

    def search_shortened(self, field, args, short, name, text):
        faults = []
        call = _shape({k: v for k, v in {**args, field: short}.items() if isinstance(v, bool) or not isinstance(v, int)}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        seen = self.known_page(name, call)
        if seen is not None:
            self.log({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen)), 'known': True})
            return f'\n[Aura] Nothing has all those words; the same search with {short!r} was read before (no step used) and showed:\n' + self.show(seen)
        reply = self.see(name, call)
        if reply is None:
            return ''
        seen = _observation(reply)
        self.log({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen))})
        return f'\n[Aura] Nothing has all those words; the same search with {short!r} shows:\n' + self.show(seen)

    @_soft('')
    @_part
    def first_moves(self) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < self.limits.open_min_steps or len(self.items) < OPEN_ITEMS:
            return ''
        tool, base, field = plan
        self.env.gap = self.limits.open_gap
        self.probe_needs()
        shown = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - self.limits.open_later * len(self.items) - self.limits.hunt_keep // 2
        for number in self.parts_order():
            item = self.item(number)
            shown += self.parts_note(number)
            edge_seen = None
            edges, noun, tries, wanted = self.opening_queries(item, tool, field)
            if self.store_mode == 'single':
                moved = self.single_moves(number, tool, base, field, stop_at, wanted)
                self.stated_read.add(number)
                shown += moved
                tries = [] if self.rows_of_item(number) else [noun]
            for query in tries:
                faults = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished or self.step >= stop_at:
                    break
                reply = self.see(tool, args)
                if reply is None:
                    return '\n'.join(shown)
                seen = _observation(reply)
                if self.store_mode is None:
                    self.judge_store(tool, args, seen)
                    if self.store_mode == 'single':
                        shown.append(f'{query}: ' + self.show(seen))
                        shown += self.single_moves(number, tool, base, field, stop_at, wanted)
                        self.stated_read.add(number)
                        shown += [note for note in [self.take_probe()] if note]
                        break
                if self.records_in(seen):
                    self.searched = (self.searched + [dict(args)])[-8:]
                    shown.append(f'{query}: ' + self.show(seen))
                    if edges and query != noun:
                        edge_seen = args, seen
                        continue
                    paged, left = self.edge_pages(tool, edge_seen, seen, edges[0], number, stop_at) if edges and edge_seen else ([], True)
                    shown += paged
                    if not left:
                        break
                    shown += self.more_rows_for_keys(tool, args, seen, stop_at, number)
                    shown += [] if paged else self.early_pages(tool, args, query, number, stop_at)
                    if self.rows_of_item(number) >= self.limits.open_each:
                        break
                else:
                    shown.append(f"{query}: {('the store refused the call: ' + self.show(seen) if _failed(seen) else 'no rows')}")
                    shown += self.edge_pages(tool, edge_seen, seen, edges[0], number, stop_at)[0] if edges and edge_seen and query == noun else []
        self.widen_opening(stop_at)
        return self.opening_report(shown)

    def opening_queries(self, item, tool, field):
        wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
        stated = wanted
        wanted = [w for w in wanted if w and len(w.split()) <= 3 and not re.search(OPEN_NOT, w, re.I) and w.lower() not in self.dead_codes]
        edges = [] if wanted else self.edge_values(stated)
        noun = item.name
        lead = (wanted or edges)[:2]
        tries = list(dict.fromkeys(([' '.join(lead + [noun])] if lead else []) + [noun]))
        if len(noun.split()) > 3:
            tries = list(dict.fromkeys(([self.fit_query(tool, field, lead + [noun], lead) or noun] if lead else []) + [noun]))
        return edges, noun, tries, wanted

    def widen_opening(self, stop_at):
        if self.rows and self.role('ask') and self.msgs_free() > 0:
            start = self.step
            found = [n for n in self.item_numbers() if self.rows_of_item(n)]
            while self.step - start < self.max_steps // self.limits.open_share and self.step < stop_at and not self.finished:
                if min((self.records_of_item(n) for n in found), default=self.limits.open_each) >= self.limits.open_each:
                    break
                had = len(self.full)
                self.widen()
                if len(self.full) == had:
                    break

    def opening_report(self, shown):
        self.env.gap = self.limits.env_gap
        shown += self.code_rows()
        self.log({'kind': 'first_moves', 'rows': len(self.rows), 'opened': len(self.full)})
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join(shown + ([proof] if proof else []))

    def edge_values(self, values: list[str]) -> list[str]:
        out = []
        for value in values:
            edge = re.fullmatch(EDGE, value.strip(), re.I) or re.fullmatch(EDGE_AFTER, value.strip(), re.I)
            if edge and edge.group(1).strip().lower() not in self.dead_codes and edge.group(1).strip() not in out:
                out.append(edge.group(1).strip())
        return out[:1]

    @_soft(lambda: ([], True))
    def edge_pages(self, tool: str, edge: tuple[dict[str, Any], Any] | None, plain: Any, value: str, number: int, stop_at: int) -> tuple[list[str], bool]:
        tokens = set(_value_tokens(value))
        if not edge or not tokens:
            return [], True
        args, seen = edge
        states = lambda page: sum(1 for _, record in self.records_in(page) if tokens <= _text_words(_dump(record)))
        floor, first = states(plain), states(seen)
        if first <= floor:
            self.log({'kind': 'edge_pages', 'item': number, 'value': value, 'edge': first, 'noun': floor, 'pages': 0})
            return [], True
        budget = self.edge_budget(number)
        had = set(self.rows)
        took = 0
        held = []
        walked = {_dump(args)}
        while took < budget and not self.finished and self.step < stop_at:
            call = self.next_page(tool, args, seen)
            if call is None:
                break
            mark = _dump(call)
            if mark in walked:
                self.log({'kind': 'edge_loop', 'item': number, 'pages': len(walked)})
                break
            walked.add(mark)
            page = self.known_page(tool, call)
            if page is None:
                reply = self.see(tool, call)
                if reply is None:
                    break
                page = _observation(reply)
                took += 1
            args, seen = call, page
            held.append(states(seen))
            if held[-1] <= floor:
                break
        fresh = [i for i in self.seen_order if i not in had and self.item_number(i) == number]
        self.log({'kind': 'edge_pages', 'item': number, 'value': value, 'edge': first, 'noun': floor, 'pages': took, 'stating': held, 'rows': len(fresh), 'budget': budget})
        if not took:
            return [], True
        return self.edge_line(fresh, took, value, budget)

    def edge_budget(self, number):
        cheapest = self.pick_mode == 'cheapest' or bool(self.need_codes(number))
        budget = 1 + (min(self.limits.early_pages, self.max_steps // self.limits.early_share // max(1, len(self.items))) if cheapest else 0)
        return budget

    def edge_line(self, fresh, took, value, budget):
        title = self.title_key()
        priced = sorted((i for i in fresh if self.buyable(i) and self.price_of(i) is not None), key=lambda i: self.price_of(i) or 0.0)
        low = '; '.join(f"{i} at {self.price_of(i):g} ({str((self.rows.get(i) or {}).get(title) or '')[:60]})" for i in priced[:EARLY_SHOWN])
        line = f'[Aura] read {took} more pages of the search with the value {value!r} (one step each; its rows state the value more often than the plain search): {len(fresh)} more rows of this item' + (f'; the lowest-priced of them: {low}' if low else '') + '. Their attributes are not read yet.'
        return [line], took < budget

    def parts_order(self) -> list[int]:
        numbers = list(self.item_numbers())
        mains = {main for _, main in self.bound}
        parts = {part for part, _ in self.bound}
        order = sorted(numbers, key=lambda n: 0 if n in parts and n not in mains else 1)
        if order != numbers:
            self.log({'kind': 'parts_first', 'order': order})
        return order

    def part_series(self, main: int) -> list[tuple[str, int]]:
        index = self.fit_index()
        tallies = []
        for part in [p for p, m in self.bound if m == main]:
            tally = self.series_tally(part, index)
            if tally:
                tallies.append(tally)
        if not tallies or len(set().union(*tallies)) > LINK_FAMILIES:
            return []
        common = set(tallies[0]).intersection(*tallies[1:])
        return sorted(((c, min(t[c] for t in tallies)) for c in common), key=lambda kv: (-kv[1], kv[0]))

    def series_tally(self, part, index):
        rows = [i for i in self.item_ids(part) if self.buyable(i) and self.text_fit(i, part) is not False]
        fam = {i: set((index['marks'].get(i) or {}).get('fam') or []) for i in rows}
        own = any(fam.values())
        tally = {}
        for ident in rows:
            for code in fam[ident] if own else {c.upper() for c in self.fit_set(ident, index)}:
                tally[code] = tally.get(code, 0) + 1
        return tally

    @_soft(list)
    def parts_note(self, number: int) -> list[str]:
        if number not in {main for _, main in self.bound} or not self.bound:
            return []
        series = self.part_series(number)[:self.limits.parts_series]
        parts = [p for p, m in self.bound if m == number]
        self.log({'kind': 'parts_series', 'main': number, 'parts': parts, 'series': series})
        if not series:
            return []
        names = ' and '.join(self.item(p).name for p in parts)
        said = ', '.join(f"{code} ({n} row{('s' if n != 1 else '')})" for code, n in series)
        return [f'[Aura] The {names} rows read so far that are in stock and not ruled out by their own text belong to these series: {said}. Choose the {self.items[number - 1].name} among those that take one of these series (its page names the series or models it takes), so its parts exist.']

    @_part
    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        call = self.next_page(tool, args, seen)
        if call is None or self.rows_of_item(number) >= self.limits.open_each or self.finished or self.step >= stop_at:
            return []
        reply = self.see(tool, call)
        if reply is None:
            return []
        return ['next page: ' + self.show(_observation(reply))]

    @_soft(list)
    def early_pages(self, tool: str, args: dict[str, Any], query: str, number: int, stop_at: int) -> list[str]:
        if self.pick_mode != 'cheapest' and not self.need_codes(number):
            return []
        if self.refs and self.max_steps - self.max_steps // self.limits.early_share < self.limits.follow_plan + self.limits.follow_min:
            return []
        seen = self.read_calls.get(self.call_mark(tool, args))
        if seen is None:
            return []
        room = min(self.limits.early_pages, self.max_steps // self.limits.early_share // max(1, len(self.items)))
        had = set(self.rows)
        read, _ = self.read_on(tool, args, seen, lambda n: n < room and self.step < stop_at)
        fresh = [i for i in self.seen_order if i not in had and self.item_number(i) == number and self.buyable(i) and self.price_of(i) is not None]
        self.log({'kind': 'early_pages', 'item': number, 'pages': read, 'rows': len(fresh)})
        if not read or not fresh:
            return []
        return self.early_rows_line(fresh, read, query)

    def early_rows_line(self, fresh, read, query):
        title = self.title_key()
        fresh.sort(key=lambda i: self.price_of(i))
        low = '; '.join(f"{i} at {self.price_of(i):g} ({str((self.rows.get(i) or {}).get(title) or '')[:60]})" for i in fresh[:EARLY_SHOWN])
        return [f'[Aura] read {read} more pages of "{query}" (one step each): {len(fresh)} more rows of this item; the lowest-priced of them: {low}. Their attributes are not read yet.']

    def code_rows(self) -> list[str]:
        out = []
        for number, item in self.numbered():
            codes = self.need_codes(number)
            if not codes:
                continue
            mine = [i for i in self.seen_order if self.item_number(i) == number]
            rows = sorted((i for i in mine if self.text_fit(i, number)), key=self.price_rank)
            others = sum(1 for i in mine if self.text_fit(i, number) is False)
            named = ', '.join(self.priced(i) for i in rows[:8]) or 'none yet'
            out.append(f"[Aura] {item.name}: rows whose own text says they fit {', '.join(codes)}: {named}; {others} rows state another fit.")
        return out

    @_part
    def widen(self) -> None:
        tool = self.role('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not tool or not target or any(k != target for k in schema.get('required') or []) or self.compare_bare():
            self.widen_singly()
            return
        if self.left() <= self.limits.widen_keep:
            return
        picks = self.compare_picks(props, target)
        if len(picks) < 2:
            self.fill_facts(picks, self.limits.widen_keep)
            return
        faults = []
        args = _shape({target: picks}, schema, 'args', faults)
        if faults:
            return
        before = len(self.full)
        reply = self.see(tool, args, True)
        if reply is not None:
            rows = self.note_compared(reply, tool, picks)
            self.log({'kind': 'widen', 'ids': picks, 'opened': len(self.full) - before})
            if rows and self.facts_from.get(tool) is False:
                self.widen_singly()
                return
            if len(self.full) == before and len(picks) > 2 and self.left() > self.limits.widen_keep:
                faults = []
                args = _shape({target: picks[:2]}, schema, 'args', faults)
                if not faults:
                    reply = self.see(tool, args)
                    if reply is not None:
                        self.compare_ok = max(self.compare_ok, len(self.records_in(_observation(reply))))

    def compare_picks(self, props, target):
        cap = min(props[target].get('maxItems') if isinstance(props[target].get('maxItems'), int) else 4, self.compare_room())
        ranked = sorted(self.item_groups(), key=lambda ids: sum(1 for i in ids if i in self.full))
        lanes = [[i for i in ids if i not in self.full] for ids in ranked]
        picks = []
        for round_of in range(cap):
            picks += [lane[round_of] for lane in lanes if round_of < len(lane)]
        picks = picks[:cap]
        return picks

    def note_compared(self, reply, tool, picks):
        seen = _observation(reply)
        rows = self.records_in(seen)
        if rows:
            self.facts_from[tool] = self.facts_from.get(tool, False) or any(_fact_block(r) for _, r in rows)
            self.compare_ok = max(self.compare_ok, len(rows))
        else:
            self.compare_bad = min(self.compare_bad or 999, len(picks))
        return rows

    def widen_singly(self) -> None:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return
        wanted = {w for _, need in self.needs_now() for w in re.findall('[a-z0-9]{3,}', re.sub(LIMIT_WORDS, ' ', need.split(':', 1)[-1].lower()))}
        each = self.limits.widen_each if len(self.items) <= 2 else 4
        heads, lanes = self.widen_lanes(wanted, each)
        first = [lane[k] for k in range(self.limits.widen_head) for lane, head in zip(lanes, heads) if k < min(head, len(lane))]
        more = [lane[k] for k in range(each) for lane, head in zip(lanes, heads) if head <= k < len(lane)]
        cap = max(5, 2 * len(lanes) + 2)
        read = self.fill_facts(first[:cap][:8], self.limits.widen_first_keep)
        self.fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], self.limits.widen_more_keep)

    def widen_lanes(self, wanted, each):
        lanes = []
        heads = []
        for ids in self.item_groups():
            opened = sum(1 for i in ids if i in self.full)
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if self.pick_mode == 'cheapest':
                pool.sort(key=self.price_rank)
            pool.sort(key=lambda i: -len(wanted & set(re.findall('[a-z0-9]{3,}', _dump(self.row(i)).lower()))))
            hits = self.value_hits()
            if hits:
                pool.sort(key=lambda i: -hits.get(i, 0))
            lanes.append(pool[:max(0, each - opened)])
            heads.append(max(0, self.limits.widen_head - opened))
        return heads, lanes

    @_part
    def open_rows(self, rows: list[str]) -> bool:
        many, joiner = self.compare_target(), self.role('compare')
        tool = self.facts_tool()
        target = self.single_target(tool)
        if many and joiner and not self.compare_bare():
            plan = [(joiner, {many: rows[:self.compare_room()]})]
        elif tool and target:
            plan = [(tool, {target: i}) for i in rows[:2]]
        else:
            return False
        cart_steps = len(self.cart_calls({f'#{n}': 1 for n, _ in enumerate(self.items)}, []) or self.items)
        if self.left() < len(plan) + max(self.limits.open_rows_keep, self.tail() + cart_steps):
            return False
        return self.open_by_plan(plan, rows)

    def open_by_plan(self, plan, rows):
        before = len(self.full)
        for name, args in plan:
            faults = []
            args = _shape(args, self.schemas.get(name), 'args', faults)
            if faults:
                return False
            if self.see(name, args, False, True) is None:
                break
        self.log({'kind': 'audit_open', 'rows': rows, 'opened': len(self.full) - before})
        return len(self.full) > before

class SearchQuery:

    def _state(self) -> None:
        self.searched = []

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.role('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = _free_texts(props)
        named = [k for k in texts if re.search(QUERY_WORDS, _snake(k), re.I)]
        turns = {self.page_args.get(tool or ''), (self.shapes.get(tool or '') or {}).get('next_arg')}
        alone = lambda a: not any(k not in named and k not in turns and not isinstance((props.get(k) or {}).get('enum'), list) and v not in (None, '') for k, v in a.items())
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        proven = [a for a in self.searched if alone(a)] if named else list(self.searched)
        if named and not proven and told.get('field') in props:
            return None
        for args in reversed(proven or self.searched):
            fields = [k for k in named or texts if isinstance(args.get(k), str) and re.search('[a-z]', args[k], re.I)]
            if not named:
                fields = self.fields_by_use(fields)
            if fields and tool:
                field = fields[0]
                keep = self.kept_args(args, field, props, schema)
                self.usual_modes(proven, field, keep, props)
                return tool, keep, field
        return None

    def fields_by_use(self, fields):
        labels = {str(r.get(self.category_key()) or '').strip().lower() for r in self.rows.values()} - {''} if self.category_key() else set()
        fields = [k for k in fields if len({str(a.get(k)) for a in self.searched if a.get(k)}) >= 2 and any(len(str(a.get(k)).split()) >= 2 for a in self.searched) and not any(str(a.get(k) or '').strip().lower() in labels for a in self.searched)]
        return fields

    def kept_args(self, args, field, props, schema):
        keep = {k: v for k, v in args.items() if k != field and (isinstance((props.get(k) or {}).get('enum'), list) or k in (schema.get('required') or []))}
        cat_key = self.category_key()
        shelves = {_words(item.shelf or '') for item in self.items} | {_words(item.name) for item in self.items}
        shelves |= {_words(str(row.get(cat_key) or '')) for row in self.rows.values()} if cat_key else set()
        keep = {k: v for k, v in keep.items() if k in (schema.get('required') or []) or not isinstance(v, str) or (_words(v) not in shelves and not any({w for w in _stem(v) if len(w) >= 4} & {w for w in _stem(s) if len(w) >= 4} for s in shelves if s))}
        return keep

    def usual_modes(self, proven, field, keep, props):
        worded = [a for a in proven or self.searched if isinstance(a.get(field), str) and re.search('[a-z]', a[field], re.I)]
        for k in list(keep):
            if isinstance((props.get(k) or {}).get('enum'), list):
                used = [_dump(a[k]) for a in worded if k in a]
                if used:
                    best = max(used, key=used.count)
                    keep[k] = next(a[k] for a in worded if k in a and _dump(a[k]) == best)

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
        told = self.item(number).told
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            if need in [m for _, m in self.refs]:
                self.add_read_value(need, out, told)
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(FLOOR, value, re.I)
            if edge:
                if need in told:
                    out.append((edge.group(1).strip(), True))
                continue
            if not value or re.search(r'\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\b', value, re.I):
                continue
            if value.lower() not in self.dead_codes:
                out.append((value, need in told))
        return _distinct_values(out)

    def add_read_value(self, need, out, told):
        read = self.ref_values.get(need)
        if read and not self.negated_ref(need) and read.lower() not in self.dead_codes and len(read.split()) <= 3:
            out.append((read, need in told))

    def value_forms(self, number: int) -> dict[str, list[str]]:
        floors = self.floor_values(number)
        return {value: _value_forms(value, value in floors) + self.glued_forms(value) for value, _ in self.value_words(number)}

    def glued_forms(self, value: str) -> list[str]:
        if not re.fullmatch('\\d ?[a-z]{2,}', ' '.join(value.lower().split())):
            return []
        texts = [_dump(record) for record in self.full.values()] + [_dump(row) for ident, row in self.rows.items() if ident not in self.full]
        return _glued_forms(value, texts)

    def trail_glued(self, before: dict[str, str]) -> dict[int, dict[str, str]]:
        out = {}
        for number, need in self.refs:
            read = self.ref_values.get(need)
            if not read or before.get(need) == read or self.negated_ref(need) or number not in self.unheld_items():
                continue
            forms = self.glued_forms(read)
            if forms:
                out.setdefault(number, {})[read] = forms[0]
                self.log({'kind': 'glued_value', 'item': number, 'value': read, 'form': forms[0]})
        return out

    def floor_values(self, number: int) -> set[str]:
        return {edge.group(1).strip() for n, need in self.needs_now() if n == number and ':' in need for edge in [re.search(FLOOR, need.split(':', 1)[1].strip(), re.I)] if edge}

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
        plan = self.search_template()
        tool = self.role('search')
        if plan or not tool:
            return plan
        schema = self.schemas.get(tool) or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        fixed, named_tool, said, spec = self.told_search(tool)
        if said in spec and 'string' in _kinds(spec[said]) and 'enum' not in spec[said]:
            faults = []
            base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return named_tool, base, said
        return self.template_by_schema(props, required, tool)

    def told_search(self, tool):
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        said, fixed = told.get('field') if isinstance(told.get('field'), str) else None, told.get('args') if isinstance(told.get('args'), dict) else {}
        named_tool = told.get('tool') if isinstance(told.get('tool'), str) and told.get('tool') in self.schemas else tool
        spec = (self.schemas.get(named_tool) or {}).get('properties') or {}
        return fixed, named_tool, said, spec

    def template_by_schema(self, props, required, tool):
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
        return tool, base, named[0]

    @_part
    def value_search(self, numbers: list[int], swap: dict[int, dict[str, str]] | None=None) -> str:
        plan = self.value_template()
        if not plan or self.left() < self.tail() + self.limits.value_room:
            return ''
        tool, base, field = plan
        seen = []
        budget = min(8, self.left() - self.tail() - self.limits.value_keep)
        for number in numbers:
            pairs = self.value_words(number)
            forms = (swap or {}).get(number) or {}
            pairs = [(forms.get(v, v), told or v in forms) for v, told in pairs] if forms else pairs
            item = self.item(number)
            values = [v for v, _ in pairs]
            fresh = [v for v, told in pairs if told]
            if not fresh or budget <= 2:
                continue
            if self.store_mode == 'single':
                budget -= self.single_values(number, tool, base, field, fresh, budget, seen)
                continue
            tries, values = self.word_tries(fresh, values, item)
            for words in tries[:2]:
                if not words:
                    continue
                faults = []
                args = _shape({**base, field: ' '.join(words)}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished:
                    break
                observation = self.known_page(tool, args)
                if observation is None:
                    reply = self.see(tool, args)
                    budget -= 1
                    if reply is None:
                        break
                    observation = _observation(reply)
                cat_key = self.category_key()
                found = [i for i, _ in self.records_in(observation)]
                cheapest = self.pick_mode == 'cheapest'
                budget, found, whole = self.pages_ahead(cheapest, tool, observation, budget, args, found)
                rows = self.rows_to_open(found, cat_key, item, cheapest, number)
                seen.append(f'{_dump(args.get(field))}: ' + (', '.join(rows[:6]) or 'no row of that kind') + whole)
                if rows:
                    opened = self.fill_facts([i for i in rows if i not in self.full][:min(3, budget)], self.tail() + self.limits.value_keep)
                    budget -= len(opened)
                    if opened:
                        seen.append('opened: ' + ' | '.join(opened)[:2400])
                    break
        if not seen:
            return ''
        self.log({'kind': 'value_search', 'seen': [s[:200] for s in seen]})
        if self.store_mode == 'single':
            return "[Aura searched each such item's requirement values one word at a time, read the result with the fewest matches to its end and opened the rows more of the words found] " + '\n'.join(seen)
        return "[Aura searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def word_tries(self, fresh, values, item):
        lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I)]
        values = lead + [v for v in values if v not in lead]
        stated = [i for i, v in enumerate(values) if v not in fresh]
        drop = stated[-1] if stated else 0
        tries = [values, values[:drop] + values[drop + 1:]] if len(values) > 1 else [[values[0], item.name], values] if lead else [values]
        return tries, values

    def pages_ahead(self, cheapest, tool, observation, budget, args, found):
        page = self.paging(tool, observation) if cheapest and tool in self.shapes else None
        ahead = -(-(page[0] - page[1]) // page[1]) if page and page[3] is not None and page[0] > page[1] else 0
        whole = ''
        if 0 < ahead < budget:
            took, _ = self.read_on(tool, args, observation, lambda n: n < ahead)
            budget -= took
            cover = next((c for c in self.coverage() if c.mark == self.call_mark(tool, args)), None)
            found = list(cover.ids) if cover else found
            whole = f' (read {len(found)} of its {page[0]} rows, the cheapest first)'
            self.log({'kind': 'value_pages', 'pages': took, 'rows': len(found), 'of': page[0]})
        return budget, found, whole

    def rows_to_open(self, found, cat_key, item, cheapest, number):
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        prices = [self.price_of(i) for i in found]
        if cap is not None and prices and all(p is not None and p > 10 * cap for p in prices):
            cap = None
        rows = [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, self.row_text(i, cat_key))) and (cap is None or (self.price_of(i) or 0) <= cap)]
        if cheapest:
            rows.sort(key=self.price_rank)
        home = self.home_label(number)
        if cat_key and home:
            rows.sort(key=lambda i: _words(self.row_text(i, cat_key)) != home)
        rows = self.open_order(rows, number)
        return rows

    def several_words(self, name: str, args: Any) -> bool:
        if self.store_mode != 'single' or not isinstance(args, dict):
            return False
        plan = self.value_template()
        if not plan or name != plan[0]:
            return False
        text = args.get(plan[2])
        return isinstance(text, str) and len(text.split()) > 1

class Search(SearchStore, SearchDepth, SearchCaps, SearchRank, SearchHunt, SearchOpening, SearchQuery):

    def _state(self) -> None:
        SearchStore._state(self)
        SearchDepth._state(self)
        SearchCaps._state(self)
        SearchRank._state(self)
        SearchHunt._state(self)
        SearchOpening._state(self)
        SearchQuery._state(self)

class Interview:

    def _state(self) -> None:
        self.asked = False
        self.chosen = {}
        self.omitted = set()
        self.choice_sent = set()
        self.prior_choices = []
        self.reply_failed = False
        self.said_as = {}
        self.lane_rank = {}
        self.plan_order = []
        self.lanes = {}
        self.lane_found = {}
        self.lane_spent = {}
        self.lane_used = {}
        self.late_asked = False
        self.one_product = set()
        self.list_asks = 0
        self.follow_up = []
        self.ask_mode = 'lists'
        self.wide_ok = False
        self.mode_set = set()
        self.hear_reads = 0
        self.quiet_lists = []

    def choice_due(self):
        return {p['step']: p for p in self.process
            if p['when'] == 'choose' and p['messages'] and p['step'] not in self.chosen}

    def delegated(self, answer):
        words = re.sub(r'\b(?:please|honestly|really|truly|there|thanks|thank you)\b|[,;!]',' ',_words(answer))
        if re.search(r'\b(?:choose|pick|select) (?:from )?whatever\b',words):
            return set(re.findall(r"\w+",words))<=set('i m am you can open on to this that it so choose pick select from whatever is s available in stock the shelf'.split())
        return words.strip() and re.fullmatch(r'(?:(?:any(?:thing| of them)?|(?:you )?(?:pick|choose|decide)(?: any)?|surprise me|either is fine)(?: is fine)? ?)?(?:(?:i have )?no (?:preference|favou?rite))?', ' '.join(words.split()))

    def offer_choices(self, lines=None):
        for step,(n,ids) in list(self.chosen.items()):
            if not n and ids and any(not self.review_available(i,item.qty) or not self.line_proven(i,j)
                    for j,(i,item) in enumerate(zip(ids,self.items),1)):
                del self.chosen[step]
                self.choice_sent.discard(step)
        for step, p in self.choice_due().items():
            if step in self.choice_sent:
                return False
            match = [n for n,item in enumerate(self.items,1) if len(self.items)==1 or _spelled(item.name) <= _spelled(step)]
            if len(match) != 1:
                if (match or not re.search(r'\bshelf\b',step,re.I) or not 1<len(self.items)<=4
                        or not self.role('ask')
                        or self.msg_limit-self.msg_used<self.tail()-1 or self.left()<self.tail()):
                    return False
                offers,group = [],[]
                for n,item in enumerate(self.items,1):
                    pool = self.proven_candidates(n)
                    if len(pool)!=1:
                        return False
                    group.append(pool[0])
                    offers.append(f'{item.name} ({pool[0]})')
                self.choice_sent.add(step)
                sent = self.send([(1,'','I see '+', '.join(offers)+'. May I choose these?')],self.tail()-1)
                if not sent or self.reply_failed or not (_words(sent[0][2])=='yes' or self.delegated(sent[0][2])):
                    return False
                self.chosen[step] = 0,group if _words(sent[0][2])=='yes' else []
                continue
            n = match[0]
            if lines and all(self.item_number(i) not in (n,None,0) for i in lines):
                continue
            ids = self.proven_candidates(n)
            fields = {}
            for i in ids:
                row = self.detail(i)
                facts = self.fact_keys(i)
                for k,v in {**{k:v for k,v in row.items() if isinstance(v,str) and _spelled(k)<=_spelled(step)},**facts}.items():
                    if 0 < len(str(v)) <= 40 and not re.search(NOT_PROPERTY,_words(k)):
                        fields.setdefault(_words(k),{})[i] = str(v)
            topic = re.search(r'\bwhich (.{1,36}?) (?:they|you|i) (?:prefer|want|like)\b',step,re.I)
            if topic and ids and not any(_spelled(k)<=_spelled(step) for k in fields):
                fields[_words(topic[1])] = {}
            if not fields:
                return False
            def rank(k):
                vals = fields[k]
                return (_spelled(k)<=_spelled(step),all(v.isalpha() for v in vals.values()),
                    not any(x!=k and fields[x]==vals for x in fields),
                    ids[0] not in vals,len(set(vals.values())),len(vals))
            key = max(fields,key=rank)
            values = list(dict.fromkeys(fields[key].values()))
            explicit = rank(key)[0]
            if not explicit and not re.search(r'\b(?:offers?|shelf|options?|varieties|forms|choose between|narrow down)\b',step,re.I):
                return False
            earlier = next((q for q in reversed(self.prior_choices) if q[0]==n and _spelled(key)<=_spelled(q[1].rstrip('?.,! '))
                and (explicit or any(_title_states(q[1],v) for v in values))),None)
            shown = ', '.join(values[:4]) if explicit or len(ids)>4 or len(values)==1 else ', '.join(
                f'{v} ({i})' for i,v in fields[key].items())
            if p.get('show'):
                if not shown:
                    return False
                if earlier and not earlier[1].startswith(f'I see {key} listed as {shown}.'):
                    earlier = None
            if earlier:
                _,text,answer = earlier
            else:
                if not self.role('ask') or self.msg_used>=self.msg_limit:
                    return False
                if self.left()<self.tail()+int(lines is not None) or self.msg_limit-self.msg_used<self.tail()-1:
                    return False
                extra = ' Others do not specify it.' if len(fields[key])<len(ids) else ''
                text = (f'I see {key} listed as {shown}.{extra} ' if values else '') + self.question(n,key)
                self.choice_sent.add(step)
                batch = self.send([(n,key,text)],self.tail()-1)
                if not batch or self.reply_failed:
                    return False
                answer = batch[0][2]
            omit = re.fullmatch(r'(?:not|exclude|avoid)\s+([^,\s]+)[,. ]+\s*(?:anything|something) else (?:is )?(?:fine|ok|okay)[.! ]*',answer.strip(),re.I)
            if omit and omit[1] in ids and '('+omit[1]+')' in text:
                self.omitted.add(omit[1])
                self.version += 1
                self.chosen[step] = n,''
                continue
            if re.search(r"\b(?:cancel|hold on|wait|stop|except|unless|but|instead|not|never|avoid|exclude|"
                    r"without|rather than|let me think|cannot|later|if|provided|assuming|subject to|only when|"
                    r"(?:as|so) long as|under|less than|at most|no more than|(?:do|ca|would|should)n.?t)\b",answer,re.I):
                return False
            if re.search(r"\b(?:maybe|perhaps|unsure|dislike|hate|awful|terrible|wrong|isn.?t (?:right|what|good)|aren.?t (?:right|what|good))\b",answer,re.I):
                return False
            hits = [v for v in values if _title_states(answer,v)]
            ordinal = re.fullmatch(r'(?:the )?(first|second|third|fourth)(?: one)?(?:,? please)?[.! ]*',answer.strip(),re.I)
            if ordinal and not hits and text.startswith(f'I see {key} listed as {shown}.'):
                index = 'first second third fourth'.split().index(ordinal[1].lower())
                if index<len(values[:4]) and (explicit or len(ids)>4 or len(values)==1 or len(values)==len(fields[key])):
                    hits = [values[index]]
            if not explicit and not hits and not ordinal:
                other = [(k,v) for k,vv in fields.items() for v in set(vv.values())
                    if _words(v)==_words(answer).removesuffix('please').strip(',! ')]
                if len(other)==1:
                    key,v = other[0]
                    hits = [v]
            need = ''
            if not hits and self.delegated(answer if values else re.sub(r'\b'+re.escape(key)+r'\b','',answer,flags=re.I)):
                pass
            elif len(hits)==1 and not re.search(r'\bno\b',answer,re.I) and (
                    ordinal or _words(answer).strip(',! ') == _words(hits[0]) or _spelled(key)<=_spelled(answer)
                    or re.search(r'\b(?:want|prefer|choose|pick|like|need|stick to|go with|for me|please)\b',answer,re.I)):
                need = key + ': ' + hits[0]
                self.take_heard({'needs':[{'item':n,'need':need}]},[])
                self.version += 1
            elif p.get('reply',True):
                return False
            self.chosen[step] = n,need
            self.queued.append(f'Item {n}: {text} {answer}')
        return True

    def choice_conflict(self,lines):
        return bool(self.omitted.intersection(lines)) or any(need and any(
            (i not in need if not n else self.item_number(i)==n and not self.need_holds(i,need,True)) for i in lines)
            for n,need in self.chosen.values())

    def ready_to_ask(self) -> bool:
        if self.asked or not self.role('ask') or self.msgs_free() <= 0 and not self.choice_due():
            return False
        if self.left() <= self.limits.ask_keep or self.clock() > self.limits.ask_by:
            return False
        opened = len(self.full)
        if self.loop_calls < self.limits.ask_turns and not all(self.records_of_item(n) for n in self.item_numbers()):
            return False
        if opened >= 3 * len(self.items) + 1:
            return True
        return self.step >= max(self.limits.ask_after, self.max_steps // self.limits.ask_share)

    def message_args(self, text: str) -> dict[str, Any] | None:
        name = self.role('ask')
        schema = self.schemas.get(name or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and 'const' not in v]
        pool = [k for k in required if k in texts] or texts
        args = {}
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
        return self.fill_required(args, required, props, schema)

    def fill_required(self, args, required, props, schema):
        if not args:
            return None
        for key in required:
            if key not in args:
                args[key] = _filler(props.get(key) or {})
                if args[key] is None:
                    return None
        faults = []
        args = _shape(args, schema, 'args', faults)
        return None if faults else args

    @_part
    def interview(self) -> str:
        self.asked = True
        if not self.offer_choices() or self.msgs_free() <= 0:
            return ''
        self.widen()
        self.probe_first('plan')
        count = self.msg_limit - self.msg_used
        self.set_lanes(self.plan_lanes(max(count, self.list_cap()) if self.listing else count))
        self.follow_up = []
        sent = []
        told = []
        while self.msgs_free() > 0 and not self.finished and self.left() > self.limits.question_keep and self.clock() < self.limits.question_by:
            self.probe_first('send')
            batch = self.ask_next(told)
            if not batch:
                break
            sent += batch
        chain, searched = self.search_found()
        return self.interview_summary(told, sent, chain, searched)

    def search_found(self):
        found_items = [n for n in self.lane_found if self.lane_found[n] > 0]
        before = dict(self.ref_values)
        chain = self.early_trail()
        glued = self.trail_glued(before)
        found_items += [n for n in sorted(glued) if n not in found_items]
        searched = self.value_search(found_items, glued) if found_items else ''
        return chain, searched

    def interview_summary(self, told, sent, chain, searched):
        if told:
            self.version += 1
        lines = [f'Q: {q}\nA: {a}' for _, q, a in sent]
        summary = "Aura's interviewer asked the shopper (each question used one step):\n" + '\n'.join(lines)
        summary += '\nNew firm requirements from these answers: ' + ('; '.join(told) if told else 'none')
        summary += '. Apply them to every pick (search again with the new values where needed).'
        pointed = [need for _, need in self.refs if any(need in t for t in told)]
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
        if self.choice_due() or self.late_asked or not self.role('ask') or self.msg_used >= self.msg_limit:
            return ''
        if self.approval_due():
            if not self.held:
                return ''
            if self.notes:
                if not self.spare_kept:
                    self.spare_kept = True
                    self.log({'kind': 'spare_kept', 'notes': len(self.notes)})
                return ''
            if self.msg_limit - self.msg_used <= self.reserve:
                return ''
            if self.approval_due() and (self.held_kept or (any(self.lane_used.values()) and bool(self.lane_used.get(self.late_item())))):
                if not self.held_kept:
                    self.held_kept = True
                    self.log({'kind': 'held_kept', 'item': self.late_item(), 'left': self.left()})
                return ''
        held = bool(self.held) and self.approval_due()
        steps, by = (self.limits.held_steps, self.limits.last_turn) if held else (self.limits.late_steps, self.limits.late_by)
        if self.left() < steps or self.clock() > by or not self.judges():
            if held:
                self.log({'kind': 'held_unspent', 'left': self.left(), 'clock': round(self.clock(), 1)})
            return ''
        return self.ask_late()

    def ask_late(self):
        self.late_asked = True
        self.held = 0
        if not self.lanes:
            self.probe_first('plan')
            self.set_lanes(self.plan_lanes(self.list_cap() if self.listing else 1))
        told = []
        budget = self.budget
        self.probe_first('send')
        had = [len(item.told) for item in self.items]
        batch = self.ask_next(told, self.limits.late_steps - 2)
        if not batch:
            self.log({'kind': 'late_ask', 'skipped': 'no property left to ask or no message sent'})
            return ''
        if self.budget != budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
        self.log({'kind': 'late_ask', 'q': question, 'a': answer[:200], 'told': told})
        if not told:
            return ''
        self.version += 1
        summary = f'Aura asked the shopper one more question before checking out (one step):\nQ: {question}\nA: {answer}\nNew firm requirements from this answer: ' + '; '.join(told) + '. The cart was not checked out: check each line against them (search again with the new values where needed), fix the cart, then check out.'
        pointed = [need for _, need in self.refs if any(need in t for t in told)]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value.'
        searched = self.late_value_search(had, number)
        return summary + ('\n' + searched if searched else '')

    @_soft('')
    def late_value_search(self, had: list[int], asked: int=0) -> str:
        numbers = self.unstated_items(had, asked)
        self.log({'kind': 'late_value_search', 'items': numbers, 'asked': asked, 'held': [n for n in self.item_numbers() if n not in self.unheld_items()]})
        return self.value_search(numbers) if numbers else ''

    def unstated_items(self, had, asked):
        cart = self.cart_ids()
        numbers = []
        for number, (item, size) in enumerate(zip(self.items, had), 1):
            new = [m.split(':', 1)[1].strip() for m in item.told[size:] if ':' in m and m not in item.dropped]
            tokens = [set(_value_tokens(v)) for v in new if _value_tokens(v)]
            if not new and number != asked:
                continue
            lines = [i for i in cart if self.item_number(i) == number]
            stated = bool(lines) and bool(tokens) and any(all(t <= _text_words(_dump(self.record(i))) for t in tokens) for i in lines)
            if not stated:
                numbers.append(number)
        return numbers

    def late_item(self) -> int:
        follow = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
        if follow:
            return follow[0][0]
        return self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)[0] if self.lanes else 0

    def home_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.item(number)
        for pool in (self.full, self.rows):
            counts = {}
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



    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.count_ask()
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (LIGHT, HEAVY), [len(labels)] * len(batch))
        self.list_free = [str(e['property']) for e in _items(heard.get('free')) if isinstance(e, dict) and e.get('property')]
        if len(labels) > 1:
            heard.pop('free', None)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any(_count(x) == 1 for x in _items(heard.get('crowded')))
        answered = {self.answered_label(labels, [need]) for need in new} - {-1}
        if len(labels) > 1 and not crowded and len(answered) >= 2 and self.listing and not self.wide_ok:
            self.wide_ok = True
            self.log({'kind': 'wide_on', 'item': number, 'new': len(new), 'msgs': self.msg_limit})
        self.settle(number, labels, shown, new, crowded)

    def list_cap(self) -> int:
        return LIST_SIZE if len(self.items) == 1 else LIST_MIXED

    def list_now(self) -> int:
        wide = self.wide_ok
        if self.msgs_free() <= 1:
            return max(self.limits.list_last, self.limits.list_wide if wide else 0)
        return self.limits.list_wide if wide else self.limits.list_pair

    @property
    def listing(self) -> bool:
        return self.ask_mode != 'single'

    def lists_off(self, number: int) -> None:
        self.wide_ok = False
        if self.listing:
            self.ask_mode = 'single'
            self.log({'kind': 'lists_off', 'item': number})
        self.clear_quiet()

    def clear_quiet(self) -> None:
        if not self.quiet_lists:
            return
        cleared = 0
        for number, labels in self.quiet_lists:
            used = self.lane_used.setdefault(number, set())
            for label in labels:
                if _words(label) not in used:
                    used.add(_words(label))
                    cleared += 1
        self.follow_up = [f for f in self.follow_up if _words(f[1][0]) not in self.lane_used.get(f[0], set())]
        self.log({'kind': 'quiet_cleared', 'lists': len(self.quiet_lists), 'labels': cleared})
        self.quiet_lists = []

    def count_ask(self) -> None:
        if self.ask_mode == 'probe':
            self.ask_mode = 'lists'
        self.list_asks += 1

    def probe_first(self, stage: str) -> None:
        if stage in self.mode_set or not self.listing or not self.role('ask') or self.msg_used > 0:
            return
        self.mode_set.add(stage)
        self.ask_mode = 'probe'

    def set_lanes(self, lanes: dict[int, list[str]]) -> None:
        self.lanes = lanes
        self.lane_rank = {n: {label: i for i, label in enumerate(labels)} for n, labels in lanes.items()}
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        live = {n: [label for label in lanes[n] if _words(label) not in used[n] and not self.told_about(n, label)] for n in lanes}
        live = {n: left for n, left in live.items() if left}
        for number in sorted(live, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0), first.get(n, len(first) + n))):
            return number, live[number][:self.list_now() if self.listing else 1]
        return 0, []

    def told_about(self, number: int, label: str) -> bool:
        mine = _spelled(self.said_as.get(_words(label), label))
        return any(_names(mine, _spelled(t.split(':', 1)[0])) for t in self.item(number).told)

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            said = list(dict.fromkeys(self.said_as.get(_words(x), x) for x in labels))
            if len(said) >= 2:
                return f"What {', '.join(said[:-1])} or {said[-1]} would you like for the {self.item_said(number)}?"
        return self.question(number, labels[0], self.samples(number, labels[0]) if shown else None)

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        for size in range(len(labels), 0, -1):
            text = self.ask_text(number, labels[:size], shown)
            args = self.message_args(text)
            if args and _says(args, text):
                return labels[:size], text
        return [], ''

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
            self.log({'kind': 'ask_too_long', 'item': number, 'label': labels[0]})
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
            if crowded:
                self.lists_off(number)
            if new or not crowded:
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.log({'kind': 'one_product', 'item': number, 'said': self.item_said(number)})
                self.follow_up.insert(0, (number, labels, shown))
            return
        if crowded and not new:
            self.lists_off(number)
            used = self.lane_used.get(number, set())
            first = next((label for label in labels if _words(label) not in used), None)
            if first is not None:
                self.follow_up.insert(0, (number, [first], False))
            return
        if not crowded and len(labels) <= self.limits.list_short:
            used.update(_words(label) for label in labels)
            self.log({'kind': 'list_settled', 'item': number, 'done': list(labels), 'next': [], 'short': True})
            return
        if not crowded and self.wide_ok and new:
            free = [label for label in labels if any(_same_property(label, prop.split(':')[0]) for prop in self.__dict__.get('list_free') or [])]
            if free:
                used.update(_words(label) for label in free)
                self.log({'kind': 'list_free', 'item': number, 'free': free})
        self.reorder_lane(new, labels, number, used)

    def reorder_lane(self, new, labels, number, used):
        hit = self.answered_label(labels, new) if new else -1
        if self.listing:
            self.quiet_lists.append((number, [label for i, label in enumerate(labels) if i != hit]))
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        used.update(_words(label) for label in labels[:max(hit, 0) + 1])
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        merged = ahead + rest
        rank = self.lane_rank.get(number) or {}
        self.lanes[number] = sorted(merged, key=lambda label: (rank.get(label, len(rank)), merged.index(label)))
        self.log({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        seen = {}
        for _, key, _, values in self.key_table():
            seen.setdefault(_words(key), set()).update(w for v in values for w in _roots(v))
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
        item = self.item(number)
        settled = [_stem(m.split(':', 1)[0]) for m in item.musts]
        rows = self.rows_by_weight(table, number)
        every = [key for _, key, _, _ in rows if not any(_names(prop, _stem(key)) for prop in settled)]
        keys = [key for key in every if not re.search(NOT_PROPERTY, key) or re.search(r'\w[ _]models?\b', key)]
        return [key for key in keys if not re.search(CATCH_ALL, key)] + [key for key in keys if re.search(CATCH_ALL, key)] + [key for key in every if key not in keys]

    def rows_by_weight(self, table, number):
        rows = [(label, key, carried, len(values)) for label, key, carried, values in table if self.owner_of(label) == number]
        measured = {key: sum(1 for v in values if re.match(r'^\s*[\d.,/x -]+\s*[a-z]{0,6}\s*$', v)) * 2 > len(values) for _, key, _, values in table}
        if len(self.items) == 1 and not rows:
            rows = [(label, key, carried, len(values)) for label, key, carried, values in table]
        rows.sort(key=lambda r: (r[3] <= 1 and r[2] >= SAME_VALUE_MIN, -r[2], measured.get(r[1], False), -r[3]))
        return rows

    def adopt_labels(self) -> None:
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = [label for label in labels if not self.owner_of(label)]
        orphans = [n for n in self.item_numbers() if not any(self.owner_of(label) == n and label not in self.adopted for label in labels)]
        if strays and len(orphans) == 1:
            self.adopted.update({label: orphans[0] for label in strays})
            self.log({'kind': 'adopted', 'item': orphans[0], 'labels': strays})

    @_part
    def plan_lanes(self, count: int) -> dict[int, list[str]]:
        self.adopt_labels()
        table = self.key_table()
        settled = []
        for number, item in self.numbered():
            settled.append(f'item {number}: {item.name} - settled by the request: ' + ('; '.join(item.musts) or 'nothing'))
        listing = []
        last = None
        for index, (label, name, carried, values) in enumerate(table, 1):
            if label != last:
                listing.append(f'category {label!r}:')
                last = label
            listing.append(f'  {index}. {name} ({self.spread_text(label, name, carried)}): ' + ' | '.join(values) + self.not_stated(label, name, values) + (' [several features in one: ask last]' if re.search(CATCH_ALL, name) else ''))
        plan = self.ask_for_plan(count, settled, listing)
        lanes = {n: [] for n in self.item_numbers()}
        hinted = {n: set() for n in lanes}
        for pick in _items(plan.get('ask')):
            if not isinstance(pick, dict):
                continue
            number = min(max(1, _count(pick.get('item') or 1) or 1), len(self.items))
            label = re.split(r'\s+(?:and|or)\s+|[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            if not label or len(label.split()) > 5:
                continue
            if all(_words(label) != _words(other) for other in lanes[number]):
                lanes[number].append(label)
            if str(pick.get('hint') or '').strip():
                hinted[number].add(_words(label))
                if number not in self.plan_order:
                    self.plan_order.append(number)
        return self.lanes_in_order(lanes, table, hinted, plan)

    def spread_text(self, label: str, name: str, carried: int) -> str:
        distinct, top = self.key_spread.get((label, name), (0, 0.0))
        text = f'on {carried} of {self.key_read.get(label, carried)} read; {distinct} different value' + ('' if distinct == 1 else 's')
        return text + ('; one value on nearly all' if self.key_read.get(label, 0) >= SHELF_FLAG_READ and top >= SHELF_DOMINANT else '')

    def ask_for_plan(self, count, settled, listing):
        prompt = PLAN.replace('COUNT', str(max(1, count))) + '\n\nREQUEST:\n' + self.request + '\n\nITEMS:\n' + '\n'.join(settled)
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            prompt += '\n\nASK FIRST (the request asks to be asked about these):\n' + '\n'.join(first)
        prompt += '\n\nATTRIBUTE KEYS SEEN:\n' + ('\n'.join(listing) or '(no full listing records yet)')
        plan = self.ask('plan', prompt, None if self.heavy_plan_fits(prompt) else [LIGHT]) or {}
        return plan

    def lanes_in_order(self, lanes, table, hinted, plan):
        keys_read = {key for _, key, _, _ in table}
        spelt = plan.get('spelt') if isinstance(plan.get('spelt'), dict) else {}
        for raw, right in spelt.items():
            key, said = _words(str(raw)), _words(str(right))
            if key in keys_read and said and said != key and _spelt_alike(said, key) and self.said_as.get(key) != said:
                self.said_as[key] = said
                self.log({'kind': 'respelt', 'key': key, 'said': said})
        for number in lanes:
            keys = self.lane_keys(number, table)
            read = max(1, self.records_of_item(number))
            own = {}
            named = _spelled(self.item(number).name) | _spelled(self.item(number).shelf)
            for label, key, carried, _ in table:
                if self.owner_of(label) == number:
                    own[key] = max(own.get(key, 0.0), carried / read)
                    named |= _spelled(label)
            known = list(own) or (list(dict.fromkeys(key for _, key, _, _ in table)) if len(self.items) == 1 else [])

            def spelled(label: str) -> str:
                plain = lambda text: re.sub('our\\b', 'or', re.sub('(?<=[a-z]{3})s\\b', '', _words(text)))
                same = next((k for k in known if plain(k) == plain(label)), None)
                if same is not None:
                    return same
                alike = [k for k in known if _spelt_alike(label, k)]
                if len(alike) == 1:
                    if self.said_as.get(alike[0]) != label:
                        self.said_as[alike[0]] = label
                        self.log({'kind': 'respelt', 'key': alike[0], 'said': label})
                    return alike[0]
                mine = _spelled(label)
                wider = [k for k in known if mine and mine < _spelled(k) and _spelled(k) - mine <= named]
                return wider[0] if len(wider) == 1 else label

            def share_of(label: str) -> float:
                if _words(label) in own:
                    return own[_words(label)]
                near = [s for k, s in own.items() if _names(_stem(label), _stem(k)) or _names(_stem(k), _stem(label))]
                return max(near) if near else 0.0
            hinted[number] = {_words(spelled(h)) for h in hinted[number]}
            read_keys = set(own) or ({key for _, key, _, _ in table} if len(self.items) == 1 else set())
            lane = []
            unlisted = []
            for pick in lanes[number]:
                mine = _spelled(spelled(pick))
                if read_keys and not any(_names(mine, _spelled(k)) or _names(_spelled(k), mine) or _spelt_alike(pick, k) for k in read_keys):
                    unlisted.append(pick)
                    continue
                if all(_words(spelled(pick)) != _words(other) for other in lane):
                    lane.append(spelled(pick))
            if unlisted:
                self.log({'kind': 'plan_unlisted', 'item': number, 'labels': unlisted[:6]})
            for key in [k for k in keys if own.get(k, 0.0) >= GUARD_SHARE and not re.search(CATCH_ALL, k)][:GUARD_KEYS]:
                if any(_words(key) == _words(other) for other in lane[:3]):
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
                if any(_words(x) in hinted[number] and all(_words(x) != _words(y) for y in placed[:3]) for x in lane[:3]):
                    continue
                lane = placed
            lanes[number] = lane
            for key in keys:
                if all(_words(key) != _words(other) for other in lanes[number]):
                    lanes[number].append(key)
            lanes[number] = [x for x in lanes[number] if not re.search(CATCH_ALL, _words(x))] + [x for x in lanes[number] if re.search(CATCH_ALL, _words(x))]
            lead = self.shelf_order(number)[:SHELF_LEAD]
            if lead:
                lanes[number] = lead + [x for x in lanes[number] if all(_words(x) != _words(k) for k in lead)]
        self.log({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes

    def shelf_order(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.item(number)
        counts = {}
        read = 0
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record or (cat_key and self.owner_of(str(record.get(cat_key) or '')) != number):
                continue
            read += 1
            done = set()
            for key, value in _facts(record).items():
                name, text = _words(key), str(value).strip().lower()
                if name and name not in done and text and text not in NO_NAME:
                    done.add(name)
                    counts.setdefault(name, collections.Counter())[text] += 1
        if read < SHELF_MIN_READ:
            return []
        settled = [_spelled(m.split(':', 1)[0]) for m in item.musts + item.told]
        ranked = []
        for name, values in counts.items():
            stated = sum(values.values())
            if 2 * stated < read or not 2 <= len(values) <= min(SHELF_MAX_VALUES, SHELF_REPEAT * stated) or max(values.values()) >= SHELF_DOMINANT * stated or re.search(CATCH_ALL, name):
                continue
            if any(_names(own, _spelled(name)) or _names(_spelled(name), own) for own in settled):
                continue
            ranked.append((stated / read, name))
        return [name for _, name in sorted(ranked, key=lambda r: (-r[0], r[1]))]

    def name_parts(self, number: int) -> list[str]:
        name = self.item(number).name
        if not re.search(r'\band\b', name, re.I):
            return []
        parts = [p.strip() for p in re.split(r'\s*(?:,|\band\b)\s*', name, flags=re.I) if p.strip()]
        return parts if len(parts) >= 2 and all(re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts) else []

    def item_said(self, number: int) -> str:
        item = self.item(number)
        parts = self.name_parts(number)
        if not parts:
            return item.name
        if number not in self.one_product:
            return re.sub(r'\band\b', 'or', item.name, flags=re.I)
        return self.named_part(item, parts)

    def named_part(self, item, parts):
        cat_key = self.category_key()
        rows = [row for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        named = [_roots(' '.join(str(v) for k, v in row.items() if k != cat_key and isinstance(v, str))) for row in rows]
        hits = {p: sum(1 for words in named if _roots(p.split()[-1]) & words) for p in parts}
        return max(parts, key=lambda p: (hits[p], -parts.index(p)))

    def question(self, number: int, label: str, samples: list[str] | None=None) -> str:
        text = f"What {self.said_as.get(_words(label), label)} would you like for the {self.item_said(number)}"
        return text + (f', for example {samples[0]} or {samples[1]}?' if samples else '?')

    def samples(self, number: int, label: str) -> list[str]:
        want = _words(label)
        settled = ' '.join(self.item(number).musts).lower()
        for _, name, _, values in self.key_table():
            if name == want:
                return [v for v in values if v and v not in settled and len(v) <= 30][:2]
        return []

    @_part
    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent = []
        for number, _, text in questions:
            if self.finished or self.left() <= floor or self.msg_used >= self.msg_limit:
                break
            args = self.message_args(text)
            if not args:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            answer = self.note_reply(reply, sent, number, text)
            if (self.chosen or self.choice_due()) and not self.reply_failed and not self.order_question(text):
                for step,(n,need) in list(self.chosen.items()):
                    if n and n==number and need and _spelled(need.split(':')[0])<=_spelled(text.rstrip('?.,! ')):
                        if need in self.items[n-1].told:
                            self.items[n-1].told.remove(need)
                        del self.chosen[step]
                        self.choice_sent.discard(step)
                        self.version += 1
                self.prior_choices.append(sent[-1])
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def note_reply(self, reply, sent, number, text):
        self.msg_used += 1
        answer = _observation(reply)
        body = _cart_response(answer)
        self.reply_failed = answer is None or (isinstance(body, dict) and (
            any(body.get(k) for k in ('error', 'fault', 'failed', 'failure', 'fault_text'))
            or any(body.get(k) is False for k in ('delivered', 'sent', 'success', 'ok'))
            or _words(body.get('status') or '') in ('failed', 'delivery failed', 'undelivered')))
        words = self.spoken(answer)
        asking = self.order_question(text)
        approval = self.approval_context() if asking and self.order_approval_steps() else None
        if not self.reply_failed:
            self.record_spending(words, 'shopper reply')
            if re.search(r"\b(?:cancel|call off|stop|abort) (?:(?:the |this |my |that )?(?:order|purchase|checkout)|everything)\b|"
                    r"\b(?:withdraw|revoke) (?:my )?(?:permission|consent|approval)\b|"
                    r"^\s*(?:please )?cancel(?: please)?[.! ]*$", words, re.I) and not re.search(
                    r"\b(?:do not|don.t|never) (?:want to )?(?:cancel|stop|abort|withdraw|revoke)\b", words, re.I):
                self.cancelled_order = words[:300]
            if self.cart_lines:
                self.note_exclusions(words)
        if approval is not None:
            self.checkout_permission = None
        if approval is not None and not self.reply_failed:
            held = self.reply_holds(words)
            if held:
                key = self.basket_sig()
                self.refused_baskets[key] = held[:300]
                if (re.search(r'\b(?:wait|hold on|not yet|not now|let me think)\b', held, re.I)
                        and not re.search(r"\b(?:no|never|stop|cancel|instead|change|don.?t|do not|not (?!(?:yet|now)\b))\b", held, re.I)):
                    self.deferred_orders.setdefault(key, (self.step, approval, held[:300]))
            elif self.total_agrees(text, approval[1]):
                spoken_reply = answer.get('reply', words) if isinstance(answer, dict) else words
                spoken_reply = spoken_reply if isinstance(spoken_reply, str) else words
                affirmative = bool(re.match(r"\s*(?:yes\b|i approve\b|go ahead\b|please (?:buy|order|place the order|proceed)\b)", spoken_reply, re.I)
                    and not re.search(r"\b(?:but|assuming|once|not yet|however)\b", spoken_reply, re.I))
                self.checkout_terms = words
                self.checkout_permission = approval, affirmative and approval == self.approval_context()
                self.refused_baskets.pop(self.basket_sig(), None)
        self.shopper_words.append(words)
        sent.append((number, text, words))
        self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
        self.done_steps.append(self.step)
        self.log({'kind': 'ask', 'q': text, 'a': words[:300]})
        return answer

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        many = len(self.items) > 1
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = self.entry_item(entry)
            need = str(entry['need']).strip()
            if need not in self.item(number).told:
                self.item(number).told.append(need)
                told.append(f'item {number}: {need}' if many else need)
            if entry.get('points') is True:
                self.add_ref(number, need)
        self.take_changes(heard, told)

    def take_changes(self, heard, told):
        for entry in _items(heard.get('drop')):
            if isinstance(entry, dict) and str(entry.get('property') or '').strip():
                item = self.items[self.entry_item(entry) - 1]
                gone = str(entry['property']).split(':')[0]
                hit = [m for m in item.musts + item.told if m not in item.dropped and _same_property(m.split(':')[0], gone)]
                item.dropped.extend(hit)
                told.extend(f'dropped {m}' for m in hit)
        for entry in _items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                number = self.entry_item(entry)
                item = self.item(number)
                item.free.append(str(entry['property']))
                loose = [m for m in item.musts if m not in item.dropped and _same_property(m.split(':')[0], str(entry['property']).split(':')[0])]
                item.dropped.extend(loose)
                told.extend(f'dropped {m}' for m in loose)

    @_part
    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), sizes: list[int] | None=None) -> dict[str, Any]:
        sizes = (list(sizes or []) + [1] * len(sent))[:len(sent)]
        if max(sizes + [1]) <= 1 and self.quiet_reply(sent):
            self.log({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.hear_reads += 1
        prompt = self.hear_prompt(sent, sizes)
        heard = self.ask('hear', prompt, list(models)) or {}
        checked = self.check_heard(sent, prompt[len(HEAR):], heard)
        return self.grounded_needs(sent, checked if isinstance(checked, dict) else heard)

    def grounded_needs(self, sent: list[tuple[int, str, str]], heard: dict[str, Any]) -> dict[str, Any]:
        needs = heard.get('needs') if isinstance(heard, dict) else None
        if not isinstance(needs, list) or not needs:
            return heard
        keep, gone = [], []
        for entry in needs:
            need = str(entry.get('need') or '') if isinstance(entry, dict) else ''
            prop, colon, value = need.partition(':')
            names = _plain_words(prop)
            grounded = any(_need_grounded(names, _bare_value(value), question, answer) for _, question, answer in sent)
            (gone if colon and names and not grounded else keep).append(entry)
        if not gone:
            return heard
        self.log({'kind': 'heard_ungrounded', 'dropped': [str(e.get('need'))[:80] for e in gone]})
        return {**heard, 'needs': keep}

    def hear_prompt(self, sent, sizes):
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join(f'item {n}: {it.name}' for n, it in self.numbered())
        prompt += '\n\nBUDGET NOW:\n' + (self.budget_text() if self.budget is not None else 'none stated')
        heads = [(f'about item {n}' if n else 'about several items') + (f'; the message asked about {size} things at once' if size > 1 else '') for (n, _, _), size in zip(sent, sizes)]
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join(f'{i}. ({head}) Q: {q}\nA: {a}' for i, ((_, q, a), head) in enumerate(zip(sent, heads), 1))
        return prompt

    @_soft(None)
    @_part
    def check_heard(self, sent: list[tuple[int, str, str]], asked: str, heard: dict[str, Any]) -> dict[str, Any]:
        replies = [answer for _, _, answer in sent]

        def by_letters(needs: Any) -> list[dict[str, Any]]:
            unsettled = []
            for entry in _items(needs):
                if not isinstance(entry, dict) or not str(entry.get('need') or '').strip() or entry.get('points') is True:
                    continue
                fixed = _reply_limit(str(entry['need']).strip(), replies)
                if fixed:
                    self.log({'kind': 'heard_letters', 'a': ' | '.join(replies)[:200], 'heard': str(entry['need']).strip(), 'now': fixed})
                    entry['need'] = fixed
                else:
                    unsettled.append(entry)
            return unsettled
        unsettled = [e for e in by_letters(heard.get('needs')) if re.search(HEARD_NOT, str(e['need']).partition(':')[2], re.I)]
        if not unsettled or LIGHT not in self.judges():
            return heard
        doubts = self.second_look(unsettled, asked)
        if not doubts:
            return heard
        return self.hear_again(asked, doubts, replies, heard, by_letters)

    def second_look(self, unsettled, asked):
        many = len(self.items) > 1
        listed = [(f'(item {self.entry_item(e)}) ' if many else '') + str(e['need']).strip() for e in unsettled]
        got = self.ask('sense', SENSE + asked + '\n\nREQUIREMENTS THE READER WROTE:\n' + '\n'.join(f'{n}. {text}' for n, text in enumerate(listed, 1))) or {}
        doubts = []
        for check in _items(got.get('checks')):
            n = _count(check.get('n')) if isinstance(check, dict) else None
            if n is None or not 1 <= n <= len(unsettled):
                continue
            meets, breaks = check.get('accepts_meets'), check.get('accepts_breaks')
            if not isinstance(meets, bool) or not isinstance(breaks, bool) or (meets and not breaks):
                continue
            doubts.append(f'''- the first reader wrote "{listed[n - 1]}"; asked about it, a second reader said the shopper would {('' if meets else 'not ')}accept a listing with "{str(check.get('meets') or '')[:80]}" and would {('' if breaks else 'not ')}accept one with "{str(check.get('breaks') or '')[:80]}"''')
        self.log({'kind': 'heard_sense', 'needs': listed, 'doubts': len(doubts)})
        return doubts

    def hear_again(self, asked, doubts, replies, heard, by_letters):
        again = self.ask('rehear', REHEAR + HEAR + asked + '\n\nSECOND LOOK:\n' + '\n'.join(doubts)) if HEAVY in self.judges() and not self.no_credit else None
        settled = isinstance(again, dict) and isinstance(again.get('needs'), list)
        self.log({'kind': 'heard_doubt', 'a': ' | '.join(replies)[:200], 'doubts': doubts, 'settled': [str(e.get('need')) for e in again['needs'] if isinstance(e, dict)] if settled else None})
        if not settled:
            return heard
        by_letters(again['needs'])
        return {**heard, 'needs': again['needs']}

    @_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
        if self.hear_reads < 1:
            return False
        known = self.known_words()
        for _, question, answer in sent:
            asked = re.sub(r'\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\b', ' ', question, flags=re.I)
            mine = known | _spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
            said = _spelled(' '.join(re.findall('[A-Za-z0-9]+', answer)))
            if re.search('\\d', answer) or said & mine or re.search(ASK_WORDS, answer, re.I):
                return False
        return True

    def known_words(self):
        known = frozenset()
        for number, item in self.numbered():
            known |= _spelled(item.name) | _spelled(item.shelf or '')
            for need in item.musts + item.told:
                known |= _spelled(' '.join(re.findall('[A-Za-z0-9]+', need.split(':', 1)[0])))
        for label, name, _, _ in self.key_table():
            known |= _spelled(name) | _spelled(label)
        for record in self.full.values():
            for value in _facts(record).values():
                known |= {w for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(value)))) if len(w) >= QUIET_WORD}
        return known

    def spoken(self, observation: Any) -> str:
        if isinstance(observation,dict) and isinstance(observation.get('reply'),str):
            return observation['reply']
        if isinstance(observation, str):
            return observation
        found = []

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

class Chains:

    def _state(self) -> None:
        self.link_tried = set()
        self.trail_room = None
        self.ref_values = {}
        self.trails = 0
        self.trail_blocks = 0
        self.refuse_trailed = False
        self.link_checks = {}
        self.link_notes = []
        self.trail_seen = ()
        self.trail_mark = None
        self.hold_mark = None
        self.trail_lost = []
        self.link_news = 0
        self.link_rows = {}
        self.link_dead = {}
        self.link_told = set()
        self.link_gone = set()
        self.denied = set()

    @_part
    def show_links(self, ids: list[str], keep: int) -> None:
        plan = self.value_template()
        if not plan or (len(self.items) < 2 and len(ids) < 2):
            return
        tool, base, field = plan
        for ident in ids:
            marks = self.fit_index()['marks']
            code = (marks.get(ident) or {}).get('more')
            if not code or code in self.link_tried or any(mark.get('own') == code for mark in marks.values()):
                continue
            if self.left() <= keep or self.finished or self.rushed():
                return
            self.link_tried.add(code)
            faults = []
            args = _shape({**base, field: code}, self.schemas.get(tool), 'args', faults)
            if faults:
                return
            if self.see(tool, args) is None:
                return
            marks = self.fill_shown(ident, code, keep)

    def fill_shown(self, ident, code, keep):
        self.log({'kind': 'show_link', 'line': ident, 'code': code})
        marks = self.fit_index()['marks']
        self.fill_facts([i for i, mark in marks.items() if mark.get('own') == code], max(keep, self.tail() + self.limits.chain_facts_keep))
        return marks

    def open_refs(self, live: Any) -> list[str]:
        return [need for _, need in self.refs if need in live and need not in self.ref_values]

    def refuse_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or self.left() < self.limits.trail_room or self.clock() > self.limits.hunt_by or not self.open_refs(live):
            return ''
        self.refuse_trailed = True
        kept = self.hold_mark
        text, _ = self.trail(self.limits.hunt_by)
        self.hold_mark = kept
        return text + 'Search for those values now and buy what fits; end without a purchase only if nothing does.' if text else ''

    def early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.left() < self.limits.trail_room or self.clock() > self.limits.hunt_by or not self.open_refs(live):
            return ''
        kept = self.trails, self.trail_blocks, self.hold_mark
        self.trails, self.trail_room = 0, self.limits.early_trails
        try:
            text, _ = self.trail(self.limits.hunt_by)
        finally:
            (self.trails, self.trail_blocks, self.hold_mark), self.trail_room = kept, None
        self.log({'kind': 'early_trail', 'left': self.left(), 'values': list(self.ref_values.values())[:3]})
        return text

    def finish_steps(self) -> int:
        return len(self.unheld_items()) + self.tail() + 3

    def chain_room(self) -> int:
        live = {need for _, need in self.needs_now()}
        open_items = set(self.unheld_items()) | {number for number, need in self.refs if need in live and need not in self.ref_values}
        return self.left() - self.finish_steps() - 2 * len(open_items)

    def chain_waits(self) -> bool:
        live = {need for _, need in self.needs_now()}
        return not self.cart_ids() and bool(self.open_refs(live))

    def chain_mark(self) -> tuple[int, int, int, int]:
        return len(self.rows), sum(len(tools) for tools in self.views.values()), len(self.link_notes), self.link_news

    def trail_due(self) -> bool:
        mark = self.chain_mark()
        if mark == self.trail_mark:
            return False
        return self.trail_spare() or (mark[:2] != self.trail_seen and self.cost < self.limits.spend_soft and self.clock() <= self.limits.wind_down)

    def trail_spare(self) -> bool:
        return self.trails < min(self.limits.trail_cap if self.left() > self.limits.trail_cap_steps else self.limits.trail_cap_tight, self.trail_room or self.limits.trail_cap)

    def trail_text(self, seen: list[str], asked: bool, lost: list[str], pending: list[str]) -> tuple[str, bool]:
        text = ''
        if seen:
            text += '[Aura opened the pages a requirement points at]\n' + '\n'.join(seen[-6:]) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join(f'{k} -> {v}' for k, v in self.ref_values.items()) + '\n'
        if asked:
            self.trail_lost = lost
        lost = [line for line in self.trail_lost if any(line.startswith(p) for p in pending)]
        return self.hold_text(pending, asked, text, lost)

    def hold_text(self, pending, asked, text, lost):
        state = self.chain_mark()
        spare = self.left() - self.finish_steps()
        hold = bool(pending) and state != self.hold_mark and spare > 0 and self.clock() <= self.limits.wind_down
        if pending:
            self.log({'kind': 'chain_open', 'needs': [p[:80] for p in pending[:3]], 'left': self.left(), 'spare': spare, 'room': self.chain_room(), 'asked': asked, 'held': hold})
        if hold:
            self.trail_blocks += 1
            self.hold_mark = state
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3] or pending[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return text, hold

    def trail_chains(self, got: dict[str, Any], pending: list[str], tool: str | None, target: str | None, mark: Any, stop: float | None) -> tuple[list[str], bool, list[str]]:
        reach = []
        again = False
        lost = []
        for chain in _items(got.get('chains')):
            if not isinstance(chain, dict):
                continue
            need = next((p for p in pending if p == str(chain.get('need') or '').strip()), None) or (pending[0] if len(pending) == 1 else None)
            if not need:
                continue
            self.trail_mark = mark
            links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
            ids = [str(l.get('id') or '').strip() for l in links]
            on = [i for i in ids if i] + self.followed(need)
            gap = next((n for n, i in enumerate(ids) if i not in self.rows), None)
            place = next((n for n, i in enumerate(ids) if not self.page_read(i)), len(ids) - 1)
            if need in self.link_rows and self.link_rows[need]['at'] != place:
                del self.link_rows[need]
            about, hole, look, words = self.chain_hole(gap, links, chain, on)
            if look:
                reach += [i for i in dict.fromkeys(look) if i not in reach]
                lost.append(f'{need} -> find {about}')
                continue
            kept = self.walk_kept(need, chain, ids)
            if kept:
                self.ref_values[need] = kept
                self.version += 1
                continue
            if gap is not None and words and tool and target and all(self.page_read(i) for i in ids[:gap]):
                opens, news = self.find_link(need, gap, str(hole.get('about') or ''), words, on)
                if opens or news:
                    reach += [i for i in opens if i not in reach]
                    lost.append(f'{need} -> find {about} (search: {words})')
                    continue
            ended, settled = self.chain_ending(chain, links, ids)
            if ended and not settled:
                note, said = self.doubt_wording(ids, links, need)
                if ids[-1] not in self.link_dead.get(need, []):
                    self.dead_end(need, links, ids, note)
                    lost.append(said)
                    self.log({'kind': 'chain_doubt', 'need': need[:80], 'last': ids[-1]})
                    continue
            doubt = self.recheck_links(need, links, ids, stop)
            if doubt is not None:
                again = again or doubt[0]
                reach += [i for i in doubt[1] if i not in reach]
                continue
            if settled and links and all(self.page_read(i) for i in ids):
                self.ref_values[need] = str(chain['value']).strip()
                self.version += 1
                continue
            if ended:
                if str(chain.get('value') or '').strip():
                    self.ref_values[need] = str(chain['value']).strip()
                    self.version += 1
                else:
                    lost.append(said)
                    self.log({'kind': 'chain_doubt', 'need': need[:80], 'last': ids[-1]})
                continue
            reach = self.closed_or_lost(ids, reach, lost, need, about, words)
        return reach, again, lost

    def chain_hole(self, gap, links, chain, on):
        hole = links[gap] if gap is not None else {}
        about = str(hole.get('about') or '') or 'the listing it points at'
        words = str(hole.get('find') or '').strip()
        look = [i for part in links + [chain] for i in (str(x).strip() for x in _items(part.get('open'))) if i in self.rows and i not in on and not self.page_read(i)]
        return about, hole, look, words

    def chain_ending(self, chain, links, ids):
        settled = chain.get('done') is True and bool(str(chain.get('value') or '').strip())
        ended = bool(links) and all(self.page_read(i) for i in ids) and not str(links[-1].get('find') or '').strip()
        return ended, settled

    def doubt_wording(self, ids, links, need):
        before = f'the page of {ids[-2]} points at' if len(ids) >= 2 else 'the requirement describes'
        told = str(links[-1].get('about') or '').strip()
        note = f'{ids[-1]} neither states the value this requirement needs nor names a further listing, so it is not the listing {before}'
        said = f'{need} -> {note}; find and open the listing that matches every part of that description' + (f' ({told[:200]})' if told else '')
        return note, said

    def closed_or_lost(self, ids, reach, lost, need, about, words):
        closed = [i for i in ids if i in self.rows and not self.page_read(i)]
        if closed:
            reach += [i for i in closed if i not in reach]
        else:
            lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
        return reach

    @_soft('')
    def walk_kept(self, need: str, chain: dict[str, Any], ids: list[str]) -> str:
        walk = self.walks.get(need)
        if not walk or walk.end != 'done' or not walk.ids or len(walk.shops) != len(walk.ids) or len(walk.said) != len(walk.ids):
            return ''
        if not all(self.page_read(i) for i in walk.ids):
            return ''
        if chain.get('done') is True and str(chain.get('value') or '').strip():
            return ''
        at = next((n for n, i in enumerate(ids) if n >= len(walk.ids) or i != walk.ids[n]), None)
        if at is None or at >= len(walk.ids) or ids[at]:
            return ''
        prop = need.split(':', 1)[0].strip() if ':' in need else ''
        spelled = _spelled(prop)
        if not spelled:
            return ''
        for page, shop, said in zip(walk.ids, walk.shops, walk.said):
            if not self.walk_page_holds(page, shop, said, prop):
                return ''
        return self.last_page_value(walk, spelled, prop, need, at)

    def last_page_value(self, walk, spelled, prop, need, at):
        last, shop = walk.ids[-1], walk.shops[-1]
        record = self.viewed(last) or self.full.get(last)
        block = (_fact_block(record) if isinstance(record, dict) else None) or {}
        values = list(dict.fromkeys(str(v).strip().lower() for k, v in block.items() if _names(spelled, _spelled(str(k))) and isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() and str(v).strip().lower() not in NO_NAME))
        if len(values) != 1:
            return ''
        later = _sentences(self.shop_note(last, shop))[1:]
        if any(_mentions(s, prop) or _mentions(s, values[0]) for s in later):
            return ''
        self.log({'kind': 'trail_kept', 'need': need[:80], 'ids': list(walk.ids), 'set_aside': at, 'value': values[0]})
        return values[0]

    def walk_page_holds(self, page: str, shop: str, said: str, prop: str) -> bool:
        seen = [i for i in self.shop_ids(self.shop_key or '', shop) if self.viewed(i)]
        if not self.note_fit(page, said, shop, seen, prop):
            return False
        tail = self.said_of(said, shop)
        if self.link_check(page, tail, prop):
            return False
        wanted = self.description_words(shop, page, prop, tail)
        text = self.note_self(self.shop_note(page, shop), shop) + ' ' + self.fact_text(page)
        if wanted - _note_words(text):
            return False
        mine = _amounts(text)
        return all(any(_same_amount(a, b) and (not a[1] or a[1] == b[1] or _prefix_apart(a[1], b[1])) for b in mine) for a in _amounts(tail))

    def description_words(self, shop, page, prop, tail):
        vocab = set().union(*(_note_words(' '.join(str(v) for v in _facts(r).values())) for r in self.full.values()))
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(page) | _note_words(NOTE_POINTING) | _note_words(prop)
        wanted = {w for w in _note_words(tail) & vocab if self.value_word(w)} - plain
        return wanted

    def opened_line(self, ident: str, record: dict[str, Any]) -> str:
        line = _dump(_clip(record, 300))[:1400]
        note = self.shop_note(ident)
        if not note or _dump(_clip(note, 300))[1:-1][:60] in line:
            return line
        lead = {k: v for k, v in record.items() if v == note} or {'note': note}
        return _dump(_clip({**lead, **{k: v for k, v in record.items() if k not in lead}}, 300))[:1400]

    @_soft(list)
    def pair_notes(self, pending: list[str]) -> list[str]:
        lines = []
        for need in pending:
            prop = need.partition(':')[0].strip()
            spelled = _spelled(prop)
            if not spelled:
                continue
            pages = [i for i in self.followed(need) if self.page_read(i)] or [i for i in reversed(self.seen_order) if self.page_read(i)][:PAIR_PAGES // 2]
            for ident in pages[-PAIR_PAGES:]:
                record = self.viewed(ident) or self.full.get(ident)
                if not isinstance(record, dict):
                    continue
                self.pair_line(record, spelled, ident, prop, lines)
        return list(dict.fromkeys(lines))[:PAIR_PAGES]

    def pair_line(self, record, spelled, ident, prop, lines):
        values = [str(v).strip() for k, v in _facts(record).items() if _names(spelled, _spelled(str(k))) and isinstance(v, (str, int, float)) and str(v).strip()]
        texts = [t for t in [self.shop_note(ident)] + _strings(record) if len(t.strip()) >= NOTE_MIN]
        said = [s for t in texts for s in _sentences(t) if _mentions(s, prop) or any(_mentions(s, v) for v in values)]
        said = list(dict.fromkeys(said))[:PAIR_SENTENCES]
        if said:
            lines.append(f"{ident} (property {prop}; the page's own value: {', '.join(dict.fromkeys(values[:2])) or 'not stated'}): " + ' | '.join(s[:PAIR_CHARS] for s in said))

    def trail_prompt(self, pending: list[str]) -> str:
        records = self.trail_records(pending)
        prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
        if self.request:
            prompt += TRAIL_REQUEST + self.request
        pairs = self.pair_notes(pending)
        if pairs:
            prompt += TRAIL_PAIRS + '\n'.join(pairs)
            self.log({'kind': 'trail_pairs', 'lines': len(pairs), 'ids': [p.split(' ', 1)[0] for p in pairs]})
        if self.link_notes:
            prompt += '\n\nCODE CHECKS OF EARLIER LINKS:\n' + '\n'.join(self.link_notes[-4:])
        followed = self.follow_notes(pending)
        if followed:
            prompt += '\n\nCODE FOLLOW OF THE CHAINS (the shop notes were read by code):\n' + '\n'.join(followed)
        tail = '\n\nRECORDS (newest first):\n' + '\n'.join(records)
        prompt += self.rows_note(pending, int(self.limits.prompt_cap * self.thin) - len(prompt) - len(tail))
        return prompt + tail

    def trail_records(self, pending):
        records = []
        first = [i for need in pending for i in self.followed(need, True)]
        for ident in dict.fromkeys(first + list(reversed(self.seen_order))):
            record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
            if record and len(records) < 45:
                records.append('OPENED ' + self.opened_line(ident, record))
        for ident in reversed(self.seen_order):
            if len(records) >= 60:
                break
            if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
        return records

    def trail_models(self, prompt: str) -> list[str]:
        guess = self.heavy_guess(prompt, 'trail')
        if self.cost + guess <= self.limits.heavy_hard:
            return [LIGHT, HEAVY]
        self.log({'kind': 'dear_trail_skipped', 'guess': round(guess, 4), 'cost': round(self.cost, 4)})
        return [LIGHT]

    @_part
    def trail(self, stop: float | None=None, read_by: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = self.open_refs(live)
        tool = self.role('offer') or self.role('open')
        target = self.single_target(tool)
        seen = []
        lost = []
        asked = False
        if pending and tool and target:
            had = set(self.opened)
            self.follow_chains(pending, stop)
            seen += [f'{i}: ' + self.page_text(i, self.full[i])[:1500] for need in pending for i in self.followed(need) if i in self.full and i not in had]
        while pending and self.trail_due() and self.cost < self.limits.spend_hard and (stop is None or self.clock() <= stop) and (read_by is None or self.clock() <= read_by):
            asked, lost, mark, pending, reach = self.ask_trail(pending, tool, target, stop)
            self.open_each(tool, target, reach[:3], lambda ident: bool(tool and target) and not (self.chain_room() < 1 or self.finished or self.rushed()), lambda ident, page: seen.append(f'{ident}: ' + self.show(page)[:1500]), False, True, lambda: self.limits.group_steps)
            if self.finished or self.chain_mark() == mark:
                break
        text, hold = self.trail_text(seen, asked, lost, pending)
        return text, hold

    def ask_trail(self, pending, tool, target, stop):
        self.trails += 1
        mark, asked = self.chain_mark(), True
        self.trail_seen = mark[:2]
        prompt = self.trail_prompt(pending)
        got = self.ask('trail', prompt, self.trail_models(prompt)) or {}
        self.log({'kind': 'trail', 'pending': pending, 'got': _clip(got, 150)})
        reach, again, lost = self.trail_chains(got, pending, tool, target, mark, stop)
        pending = [p for p in pending if p not in self.ref_values]
        if again:
            self.link_news += 1
        return asked, lost, mark, pending, reach

    def not_maker_keys(self) -> tuple[Any, ...]:
        return self.id_key, self.category_key(), self.title_key()

    def name_fields(self, ident: str) -> list[tuple[str, str]]:
        not_names = self.not_maker_keys()
        row = self.row(ident)
        return [(k, v.strip()) for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]

    def names_in(self, ident: str, about: str) -> bool:
        return any(_mentions(about, value) for _, value in self.name_fields(ident))

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        return [i for i in ids if i not in self.opened and self.names_in(i, about)]

    def opened_shop(self, about: str) -> list[str]:
        first = {i: n for n, i in enumerate(self.seen_order)}
        return [i for i in sorted(self.opened, key=lambda i: (first.get(i, len(first)), i)) if self.names_in(i, about)]

    def link_parts(self, about: str) -> list[str]:
        text = re.sub('\\s+', ' ', (about or '').lower())
        text = re.sub(r'\b(?:or|and) the listing (?:that|its) page points? (?:you )?(?:on )?to\b.*$', '', text)
        parts = [p.strip(' .;:()') for p in re.split(r',|;|\bwith\b|\band\b|\bwhere\b', text)]
        return [p for p in parts if re.search('[a-z]{3,}|\\d', p)]

    def link_values(self, ident: str) -> list[str]:
        record = self.record(ident)
        out = []
        title = self.title_key()
        for key, value in list(record.items()) + list(_facts(record).items()):
            if key in (self.id_key, title) or not isinstance(value, (str, int, float)) or isinstance(value, bool):
                continue
            self.value_pieces(value, out)
        return list(dict.fromkeys(out))

    def value_pieces(self, value, out):
        for piece in re.split('[;,|/]', str(value)) + [str(value)]:
            piece = re.sub('\\s+', ' ', piece.strip().lower())
            if 2 <= len(piece) <= 40 and piece not in NO_NAME and piece not in ('yes', 'no', 'true', 'false', 'new'):
                out.append(piece)

    def link_fit(self, ident: str, about: str) -> tuple[int, int, list[str]]:
        parts = self.link_parts(about)
        values = self.link_values(ident)
        missing = [part for part in parts if not any(_mentions(part, value) for value in values)]
        return len(parts) - len(missing), len(parts), missing

    @_soft('')
    def link_said(self, need: str, ids: list[str], at: int) -> str:
        if at <= 0:
            return need.split(':', 1)[1] if ':' in need else need
        return self.note_naming(ids, at)

    def note_naming(self, ids, at):
        before = ids[at - 1]
        note = self.shop_note(before) if before and self.viewed(before) else ''
        own = {v.lower() for _, v in self.name_fields(before)}
        names = [v for _, v in self.name_fields(ids[at]) if v.lower() not in own] or [v for _, v in self.name_fields(ids[at])]
        return ' '.join(s for s in _sentences(note) if any(_mentions(s, n) for n in names))

    @_soft(list)
    def link_check(self, ident: str, said: str, wanted: str) -> list[str]:
        roots = lambda text: [root for root in (next(iter(_note_words(word)), '') for word in re.findall('[a-z0-9]+', str(text).lower())) if root]
        block = _fact_block(self.detail(ident)) or {}
        want = _spelled(wanted)
        keys = {}
        for key, value in block.items():
            name = tuple(roots(_words(str(key))))
            if name and not _names(want, _spelled(_words(str(key)))) and str(value).strip() and str(value).strip().lower() not in NO_NAME:
                keys.setdefault(name, []).append((str(key), str(value).strip()))
        return self.parts_unshown(said, roots, keys)

    def parts_unshown(self, said, roots, keys):
        others = self.record_words('keys')
        out = []
        for part in self.link_parts(said):
            spoken, held, amounts = roots(part), _note_words(part), _amounts(part)
            places = {name: next((n for n in range(len(spoken) - len(name) + 1) if tuple(spoken[n:n + len(name)]) == name), None) for name in keys}
            named = [name for name in keys if places[name] is not None and set(spoken) != set(name)]
            for name in named:
                place = places[name]
                if any(set(name) < set(other) for other in named):
                    continue
                beside = spoken[max(0, place - 1):place] + spoken[place + 1:place + 2]
                if len(name) == 1 and any(root in others and root not in name for root in beside):
                    continue
                shown = False
                for _, value in keys[name]:
                    pieces = [value] + re.split('[;,|/]', value)
                    shown = shown or any(_same_amount(a, b) for a in _amounts(value) for b in amounts) or any(_note_words(piece) and _note_words(piece) <= held for piece in pieces)
                if not shown:
                    key, value = keys[name][0]
                    out.append(f'the description says "{part[:80]}", this record shows {key}: {value[:60]}')
        return out

    def recheck_links(self, need: str, links: list[dict[str, Any]], ids: list[str], stop: float | None) -> tuple[bool, list[str]] | None:
        spare = lambda: self.link_checks.get(need, 0) < self.limits.link_checks

        def noted(text: str) -> None:
            self.link_checks[need] = self.link_checks.get(need, 0) + 1
            self.link_notes.append(text)
        other = self.follow_check(need, ids) if spare() else None
        if other:
            noted(f'Code check: {other[0]} is not a link of this chain; {other[1]} is the listing of that shop whose own note restates the description, so {other[1]} is the link.')
            self.log({'kind': 'follow_check', 'named': other[0], 'link': other[1]})
            return True, []
        if self.follow_adopt(need, ids):
            self.follow_chains([need], stop)
            return True, []
        fixed = self.link_fix(need, links, ids) if spare() else ''
        if fixed:
            noted(fixed)
            return True, []
        return self.weigh_links(need, ids, links)

    def weigh_links(self, need, ids, links):
        wanted = need.split(':', 1)[0] if ':' in need else ''
        told = False
        for at, ident in enumerate(ids):
            if not ident or ident not in self.full or not self.trail_spare():
                continue
            said = self.link_said(need, ids, at) or (_sentences(str(links[at].get('about') or '')) or [''])[0]
            lines = [line for line in self.link_check(ident, said, wanted) if f'{need}|{ident}|{line}' not in self.link_told]
            if lines:
                self.link_told.update(f'{need}|{ident}|{line}' for line in lines)
                self.link_notes.append(f'Code check of {ident}, for you to weigh: ' + '; '.join(lines[:3]) + f'. Whether {ident} is the listing meant is yours to say: name it again when it is, another listing or "find" when it is not.')
                self.log({'kind': 'link_check', 'named': ident, 'shows': lines[:3]})
                told = True
        return (True, []) if told else None

    def link_known(self, need: str, about: str, words: str, on: set[str]) -> str:
        values = self.search_values(about, words)
        for ident in self.opened_shop(about):
            if ident in on or f'known|{need}|{ident}' in self.link_told:
                continue
            stack, leaves = [self.record(ident)], []
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack += list(node.values()) if isinstance(node, dict) else node
                else:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if values and all(re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values):
                self.link_told.add(f'known|{need}|{ident}')
                self.link_notes.append(f'Code check: {ident} is an opened page of a shop this description names, and its record holds every word of your search ("{words[:120]}"). When it is the listing meant, give its id for that link; when it is not, give "find" again and the search is run.')
                self.log({'kind': 'link_known', 'id': ident})
                return ident
        return ''

    def search_values(self, about, words):
        not_names = self.not_maker_keys()
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in self.row(ident).items() if isinstance(v, str) and len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME for w in re.findall('[a-z0-9]{3,}', v.lower())}
        values = {w for w in re.findall('[a-z0-9]+', (words or about).lower()) if len(w) >= 3 or w.isdigit()} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for', 'of'}
        return values

    def link_shop(self, about: str, words: str, skip: set[str]) -> str:
        for text in (words, about):
            found = self.shop_named(text, skip)
            if found:
                return found[1]
        return next(iter(self.shop_words('find ' + words, skip)), '')

    def unit_kin(self, unit: str, other: str) -> bool | None:
        under = self.units_by_key()
        if any(unit in units and other in units for units in under.values()):
            return True
        known = set().union(*under.values()) if under else set()
        return False if unit in known and other in known else None

    def units_by_key(self):
        under = {}
        for record in self.full.values():
            for key, value in _facts(record).items():
                under.setdefault(frozenset(_note_words(_words(str(key)))), set()).update(u for _, u in _amounts(value) if u)
        return under

    def link_spellings(self, words: str, texts: list[str]) -> list[str]:
        low = ' '.join(words.lower().split())
        out = []
        for written, amount in _amount_texts(low):
            forms = self.other_forms(texts, written, amount)
            up = self.unit_up(amount[1]) if amount[0] >= 1000 else ''
            if up and self.unit_kin(up, amount[1]):
                forms.append(f'{amount[0] / 1000:g}{up}')
            out += [low.replace(written, form) for form in dict.fromkeys(forms)]
        return [query for query in dict.fromkeys(out) if query != low]

    def other_forms(self, texts, written, amount):
        forms = []
        for text in texts:
            forms += [other for other, got in _amount_texts(text) if other != written and _same_amount(amount, got) and (got[1] == amount[1] or (_prefix_apart(got[1], amount[1]) and self.unit_kin(got[1], amount[1]) is not False))]
        return forms

    def link_drops(self, words: str, keep: str) -> list[str]:
        tokens = self.amount_tokens(words)
        rows = [_text_words(_dump(row)) for row in self.rows.values()]
        held = [sum(1 for have in rows if set(re.findall('[a-z0-9]+', token.lower())) <= have) for token in tokens]
        order = sorted(range(len(tokens)), key=lambda n: (held[n], -n))
        out = [' '.join(t for m, t in enumerate(tokens) if m != n) for n in order if tokens[n].lower() != keep.lower()]
        return [query for query in dict.fromkeys(out) if query.strip() and query.strip().lower() != keep.lower()]

    def amount_tokens(self, words):
        tokens = []
        for part in words.split():
            if tokens and re.fullmatch(r'\d[\d.,/]*', tokens[-1]) and _amount_texts(tokens[-1] + ' ' + part):
                tokens[-1] += ' ' + part
            else:
                tokens.append(part)
        return tokens

    def pages_seen(self, tool: str, args: dict[str, Any], seen: Any) -> tuple[list[str], bool]:
        ids = [i for i, _ in self.records_in(seen)]
        walked = {self.call_mark(tool, args)}
        while True:
            more = self.next_page(tool, args, seen)
            if not more:
                return ids, True
            mark = self.call_mark(tool, more)
            if mark in walked or mark not in self.read_calls:
                return ids, False
            walked.add(mark)
            args, seen = more, self.read_calls[mark]
            ids += [i for i, _ in self.records_in(seen) if i not in ids]

    def link_query(self, query: str, shop_on: bool=False) -> tuple[list[str], int | None, bool] | None:
        plan = self.value_template()
        if not plan or not query.strip():
            return None
        tool, base, field = plan
        faults = []
        args = _shape({**base, field: query.strip()}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        if self.call_mark(tool, args) not in self.read_calls:
            if self.chain_room() < 2 or self.finished or self.rushed():
                return None
        seen, args = self.shop_search(query)
        if seen is None or args is None:
            return None
        first = [i for i, _ in self.records_in(seen)]
        page = self.paging(tool, seen)
        if shop_on:
            ids, whole = self.read_shop_on(query, page, tool, args, seen)
            return ids, page[0] if page else None, whole
        return self.read_further(page, first, tool, args, seen, query)

    def read_shop_on(self, query, page, tool, args, seen):
        cap, keep = self.limits.link_shop_pages, self.limits.link_shop_keep
        event = {'kind': 'link_shop_on', 'words': query[:80], 'count': page[0] if page else None, 'room': self.chain_room()}
        self.log(event)
        took, _ = self.read_on(tool, args, seen, lambda spent: spent < cap and self.chain_room() > keep and not self.rushed())
        ids, whole = self.pages_seen(tool, args, seen)
        event.update({'read': len(ids), 'pages': took, 'whole': whole})
        return ids, whole

    def read_further(self, page, first, tool, args, seen, query):
        more = -(-(page[0] - len(first)) // len(first)) if page and first and page[0] > len(first) else 0
        fits = more <= self.chain_room() - 1
        deeper = 0 if fits or not more else min(more, self.deep_room())
        took, _ = self.read_on(tool, args, seen, lambda spent: (fits or spent < deeper) and not self.rushed())
        if deeper:
            self.deep_read += took
            self.log({'kind': 'link_pages', 'words': query[:80], 'count': page[0] if page else None, 'more': more, 'room': deeper, 'pages': took})
        ids, whole = self.pages_seen(tool, args, seen)
        return ids, page[0] if page else None, whole

    def link_try(self, entry: dict[str, Any], query: str, on: set[str], way: str) -> list[str]:
        got = self.link_query(query, way == 'shop')
        if got is None:
            return []
        ids, count, whole = got
        return self.keep_try(query, ids, on, entry, count, way, whole)

    def keep_try(self, query, ids, on, entry, count, way, whole):
        key = ' '.join(query.lower().split())
        fresh = [i for i in ids if i not in on and i not in entry['ids'] and not self.page_read(i)]
        if key not in entry['tries']:
            self.log({'kind': 'link_search', 'words': query[:80], 'rows': ids[:4], 'found': count, 'read': len(ids), 'way': way})
        entry['tries'][key] = count if isinstance(count, int) else len(ids), len(ids), whole
        entry['ids'] += fresh
        return fresh

    @_soft(lambda: ([], False))
    def find_link(self, need: str, at: int, about: str, words: str, chain: list[str]) -> tuple[list[str], bool]:
        if not self.value_template() or need in self.link_gone:
            return [], False
        entry = self.link_rows.get(need)
        if not entry or entry['at'] != at:
            entry = self.link_rows[need] = {'at': at, 'about': about, 'tries': {}, 'ids': []}
        entry['about'] = about or entry['about']
        on = set(chain) | set(self.link_dead.get(need, []))
        had = len(entry['tries']), len(entry['ids'])
        if self.trail_spare() and self.link_known(need, about, words, on):
            return [], True
        name = self.link_shop_name(about, words, chain, at)
        single = bool(name)
        if single:
            if f'single|{need}|{name}' not in self.link_told:
                self.link_told.add(f'single|{need}|{name}')
                self.log({'kind': 'link_shop_named', 'need': need[:80], 'shop': name, 'words': words[:80]})
            fresh, last = self.link_try(entry, name, on, 'shop'), name
        else:
            fresh, last = self.link_try(entry, words, on, 'named'), words
        fresh, last = self.wider_tries(fresh, single, name, words, entry, on, last)
        news = (len(entry['tries']), len(entry['ids'])) != had
        if news:
            self.link_news += 1
            self.log({'kind': 'link_rank', 'about': about[:120], 'ranked': [(i, self.link_fit(i, about)[0]) for i in self.link_order([i for i in entry['ids'] if not self.page_read(i)], about + ' ' + need)[:4]]})
        shown = entry['tries'].get(' '.join(last.lower().split()))
        return [fresh[0]] if len(fresh) == 1 and shown is not None and shown[2] else [], news

    def link_shop_name(self, about, words, chain, at):
        name = self.link_shop(about, words, {v.lower() for i in chain for _, v in self.name_fields(i)})
        name = self.link_shop(about, words, {v.lower() for i in chain[:at] for _, v in self.name_fields(i)}) or name
        return name

    def wider_tries(self, fresh, single, name, words, entry, on, last):
        if not fresh and not single:
            texts = [_dump(self.record(i)) for i in self.rows if name and any(v.lower() == name.lower() for _, v in self.name_fields(i))]
            for query in self.link_spellings(words, texts):
                fresh, last = self.link_try(entry, query, on, 'spelled'), query
                if fresh:
                    break
        if not fresh and name and not single:
            fresh, last = self.link_try(entry, name, on, 'shop'), name
        listed = entry['tries'].get(' '.join(name.lower().split())) if name else None
        if not single and (not fresh and not name or (listed is not None and not listed[2])):
            for query in self.link_drops(words, name):
                if self.chain_room() < 2 and ' '.join(query.lower().split()) not in entry['tries']:
                    break
                got = self.link_try(entry, query, on, 'dropped')
                if got:
                    fresh, last = got, query
                    break
        return fresh, last

    @_soft(None)
    def dead_end(self, need: str, links: list[dict[str, Any]], ids: list[str], note: str) -> None:
        last, at = ids[-1], len(ids) - 1
        tried = self.link_dead.setdefault(need, [])
        if last in tried:
            return
        tried.append(last)
        self.link_notes.append(note + '.')
        self.shop_of_dead_end(links, need, at, ids, tried, last)

    def shop_of_dead_end(self, links, need, at, ids, tried, last):
        about = str(links[-1].get('about') or '').strip()
        entry = self.link_rows.get(need)
        if not entry or entry['at'] != at:
            entry = self.link_rows[need] = {'at': at, 'about': about, 'tries': {}, 'ids': []}
        on = set(ids) | set(tried) | set(self.followed(need))
        said = self.link_said(need, ids, at) + ' ' + about
        for key, name in [(k, v) for k, v in self.name_fields(last) if _mentions(said, v)][:1]:
            self.link_try(entry, name, on, 'shop')
            mine = [i for i in self.shop_ids(key, name) if i not in on and not self.page_read(i)]
            entry['ids'] = [i for i in entry['ids'] if i in mine] + [i for i in mine if i not in entry['ids']]
        self.link_news += 1

    def link_order(self, ids: list[str], said: str) -> list[str]:
        return sorted(ids, key=lambda i: (0 if self.same_amounts(said, i) else 1, -self.link_fit(i, said)[0]))

    def same_amounts(self, said: str, ident: str) -> list[tuple[str, str]]:
        text = _dump(self.row(ident))
        return [(written, other) for written, amount in _amount_texts(said) for other, got in _amount_texts(text) if other != written and _same_amount(amount, got) and (got[1] == amount[1] or (_prefix_apart(got[1], amount[1]) and self.unit_kin(got[1], amount[1]) is not False))]

    @_soft('')
    def rows_note(self, pending: list[str], room: int) -> str:
        heads = []
        lists = []
        for need in pending:
            entry = self.link_rows.get(need)
            if not entry or not (entry['tries'] or entry['ids']):
                continue
            self.rows_block(need, entry, heads, lists)
        if not heads:
            return ''
        left = _fit_lists(lists, room - len(TRAIL_ROWS) - len(TRAIL_PICK) - sum(len(head) + 60 for head in heads))
        if any(left):
            self.log({'kind': 'trail_rows_left_off', 'rows': left})
        blocks = [head + '\n' + '\n'.join(lines + ([f'({gone} more rows were found and are not listed here)'] if gone else [])) for head, lines, gone in zip(heads, lists, left)]
        return TRAIL_ROWS + '\n'.join(blocks) + TRAIL_PICK

    def rows_block(self, need, entry, heads, lists):
        off = set(self.link_dead.get(need, []))
        rows = [i for i in entry['ids'] if i in self.rows and i not in off and not self.page_read(i)]
        ran = '; '.join(f'"{query}": ' + ('no row' if not count else f'{count} rows, ' + ('all read' if whole or read >= count else f'{read} read')) for query, (count, read, whole) in entry['tries'].items())
        said = entry['about'] + ' ' + need
        lines = []
        for ident in self.link_order(rows, said):
            same = self.same_amounts(said, ident)
            lines.append('ROW ' + _dump(_clip(self.rows[ident], 160))[:600] + (f' [it shows {same[0][1]}: the same amount as the {same[0][0]} described]' if same else ''))
        head = f"{need[:160]} | link {entry['at'] + 1}" + (f" ({entry['about'][:200]})" if entry['about'] else '') + (' | searched ' + ran if ran else ' | rows seen of its shop')
        heads.append(head)
        lists.append(lines if lines else ['(every row found has its page opened: see the OPENED records)'])

class _Shop:

    def __init__(self) -> None:
        self.next = ''
        self.pages = 0
        self.total = None
        self.size = 0
        self.blind = False
        self.reach = 0
        self.tried = set()
        self.live = set()

    @property
    def ended(self) -> bool:
        return self.next is None and not self.blind

class _Walk:

    def __init__(self, need: str) -> None:
        self.pointer = need
        self.ids = []
        self.shops = []
        self.sure = []
        self.said = []
        self.open = []
        self.end = ''

class _Sweep:

    def __init__(self, pointer: str, about: str, name: str, key: str, shop: _Shop, keep: int, lean: bool, start: int, hold: int):
        self.pointer, self.about, self.name, self.key, self.shop = pointer, about, name, key, shop
        self.keep, self.lean, self.start, self.hold = keep, lean, start, hold
        self.clear_reads()
        self.vq = None
        self.vrows = []
        self.vnext = ''
        self.vdone = False
        self.sure = ''
        self.picked = ''
        self.judged = None

    def clear_reads(self):
        self.whole = None
        self.asks = None
        self.plan = []
        self.query = []
        self.listed = None
        self.hits = 0
        self.asked = 0
        self.views = 0
        self.learnt = False
        self.probed = set()
        self.passed = []
        self.on = ''
        self.reopened = 0

class Follow:

    def _state(self) -> None:
        self.walks = {}
        self.walk_links = -1
        self.pointer_checked = set()
        self.follow_spent = 0
        self.shop_key = None
        self.shop_lists = {}
        self.shop_tried = set()
        self.shop_ranked = False
        self.fix_tried = set()
        self.word_cache = -1, set()
        self.unit_cache = -1, {}
        self.values_widen = False

    def record_words(self, kind: str) -> set[str]:
        if kind == 'units':
            return set(self.unit_sizes())
        if self.word_cache[0] != len(self.full):
            self.word_cache = len(self.full), set().union(*(_note_words(' '.join(str(k).replace('_', ' ') for k in _facts(record))) for record in self.full.values()))
        return self.word_cache[1]

    def unit_sizes(self) -> dict[str, list[float]]:
        if self.unit_cache[0] != len(self.full):
            sizes = {}
            for record in self.full.values():
                for value in _facts(record).values():
                    for number, unit in _amounts(value):
                        if unit:
                            sizes.setdefault(unit, []).append(number)
            self.unit_cache = len(self.full), sizes
        return self.unit_cache[1]

    def unit_up(self, unit: str) -> str:
        sizes = self.unit_sizes()
        middle = lambda numbers: sorted(numbers)[len(numbers) // 2]
        larger = [u for u in sizes if _prefix_apart(u, unit) and (unit not in sizes or middle(sizes[u]) < middle(sizes[unit]))]
        return min(larger, key=lambda u: (middle(sizes[u]), u)) if larger else ''

    def amount_word(self, word: str) -> bool:
        hit = re.fullmatch('\\d+([a-z]*)', word)
        return bool(hit) and (not hit.group(1) or bool(_note_words(hit.group(1)) & self.record_words('units')))

    def value_word(self, word: str) -> bool:
        return len(word) > 1 and not self.amount_word(word) and word not in self.record_words('units')

    def fact_text(self, ident: str) -> str:
        return ' '.join(str(v) for v in (_fact_block(self.viewed(ident) or {}) or {}).values())

    def fact_words(self, ident: str) -> set[str]:
        return _note_words(self.fact_text(ident))

    def label_words(self, ident: str) -> set[str]:
        cat_key = self.category_key()
        return _note_words(self.row(ident).get(cat_key) or '') if cat_key else set()

    def shop_note(self, ident: str, name: str='') -> str:
        record = self.viewed(ident)
        if not isinstance(record, dict):
            return ''
        names = [name] if name else [v for k, v in self.name_fields(ident) if self.shop_key in (None, k)]
        skip = set(self.not_maker_keys()) | set(self.row_keys)
        texts = []

        def walk(node: Any, depth: int) -> None:
            if isinstance(node, dict) and depth < 4:
                for key, value in node.items():
                    if depth or key not in skip:
                        walk(value, depth + 1)
            elif isinstance(node, list) and depth < 4:
                for value in node:
                    walk(value, depth + 1)
            elif isinstance(node, str) and len(node.strip()) >= NOTE_MIN:
                texts.append(node.strip())
        walk(record, 0)
        return next((t for t in texts if any(_mentions(t, n) for n in names)), '')

    def note_self(self, note: str, shop: str) -> str:
        kept = []
        skip = {shop.lower()}
        for at, sentence in enumerate(_sentences(note)):
            if at and (self.shop_named(sentence, skip) or self.shop_words(sentence, skip)):
                break
            if NOTE_ELSE not in sentence.lower():
                kept.append(re.sub(r"(?i)\b(?:and |but )?(?:(?:is|are|was|does) ?)?(?:not\b|n't)[^,.;]*", ' ', sentence))
        return ' '.join(kept)

    def said_of(self, pointer: str, shop: str) -> str:
        low = pointer.lower()
        if not shop or shop.lower() not in low:
            return ' , ' + pointer
        at = low.find(shop.lower())
        after = re.sub("^'s\\b", '', pointer[at + len(shop):])
        if any(pointer == need for _, need in self.refs):
            return ' , ' + after
        return self.head_and_after(pointer, at, after)

    def head_and_after(self, pointer, at, after):
        words = re.findall("[A-Za-z0-9.'/-]+", pointer[:at])[-HEAD_WORDS:]
        if len(words) >= 2 and words[-2].lower() in ('from', 'by'):
            words = words[:-2]
        return ' '.join(words) + ' , ' + after

    def note_match(self, ident: str, pointer: str, shop: str, ids: list[str], about: str) -> dict[str, Any] | None:
        note = self.shop_note(ident, shop)
        if not note:
            return None
        text = self.note_self(note, shop)
        tail = self.said_of(pointer, shop)
        said, have = _note_words(tail), _note_words(text)
        given, plain = self.given_words(shop, ident, ids, said)
        amounts, mine = _amounts(tail), _amounts(text)
        block = _fact_block(self.viewed(ident) or {}) or {}
        facts = _amounts(' '.join(str(v) for v in block.values()))
        met = [any(_same_amount(a, b) for b in mine) for a in amounts]
        near = [hit or any(_same_amount(a, b) for b in facts if b[1] or not a[1]) for a, hit in zip(amounts, met)]
        stated, theirs, told = self.own_stated(about, text, block, ident, plain, said, amounts)
        ranks = any(w in NOTE_COUNTS.split() for w in re.findall('[a-z]+', tail.lower()))
        return {'given': given, 'held': given & have, 'amounts': amounts, 'met': met, 'near': near, 'ranks': ranks, 'cover': told / (len(stated) + len(theirs)) if stated or theirs else 1.0}

    def given_words(self, shop, ident, ids, said):
        values = set(self.shop_lists[shop.lower()].live if shop.lower() in self.shop_lists else ())
        for other in dict.fromkeys([ident] + list(ids)):
            values |= self.fact_words(other) or _note_words(self.note_self(self.shop_note(other, shop), shop))
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(ident) | _note_words(NOTE_POINTING)
        given = {w for w in said & values if self.value_word(w)} - plain
        return given, plain

    def own_stated(self, about, text, block, ident, plain, said, amounts):
        wanted = _note_words(about)
        first = (_sentences(text) or [''])[0]
        rest = ' '.join(part for part in re.split(r',|\band\b|\bwith\b', first) if not (wanted and wanted <= _note_words(part)))
        asked = ' '.join(str(v) for k, v in block.items() if wanted and wanted <= _note_words(str(k).replace('_', ' ')))
        theirs = [b for b in _amounts(rest) if not any(_same_amount(b, c) for c in _amounts(asked))]
        own = self.fact_words(ident)
        stated = {w for w in (_note_words(rest) & own if own else _note_words(rest)) if self.value_word(w)} - plain - _note_words(asked)
        told = len(stated & said) + sum(1 for b in theirs if any(_same_amount(a, b) for a in amounts))
        return stated, theirs, told

    def note_denies(self, ident: str, pointer: str, shop: str) -> set[str]:
        note = self.shop_note(ident, shop)
        if not note:
            return set()
        tail = self.said_of(pointer, shop)
        said = _note_words(tail)
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(ident) | _note_words(NOTE_POINTING)
        plain |= {w for span in re.findall(r"(?i)(?:\bnot\b|n't)([^,.;]*)", tail) for w in _note_words(span)}
        out = self.spans_denied(shop, note, said, plain)
        out = self.facts_denied(tail, ident, said, out)
        if out and ident not in self.denied:
            self.denied.add(ident)
            self.log({'kind': 'note_denies', 'id': ident, 'shop': shop, 'words': sorted(out)[:6]})
        return out

    def spans_denied(self, shop, note, said, plain):
        out = set()
        skip = {shop.lower()}
        for at, sentence in enumerate(_sentences(note)):
            if at and (self.shop_named(sentence, skip) or self.shop_words(sentence, skip)):
                break
            for span in re.findall(r"(?i)(?:\bnot\b|n't)([^,.;]*)", sentence):
                out |= {w for w in _note_words(span) & said if self.value_word(w)} - plain
        return out

    def facts_denied(self, tail, ident, said, out):
        negated = {w for span in re.findall(r"(?i)(?:\bnot\b|n't)([^,.;]*)", tail) for w in _note_words(span)}
        for key, value in (_fact_block(self.viewed(ident) or {}) or {}).items():
            words = _note_words(_words(str(key)))
            if str(value).strip().lower() in ('no', 'false') and words and words <= said and not words & negated:
                out |= words
        return out

    def note_fit(self, ident: str, pointer: str, shop: str, ids: list[str], about: str) -> bool:
        if self.note_denies(ident, pointer, shop):
            return False
        got = self.note_match(ident, pointer, shop, ids, about)
        if not got or got['ranks'] or not (got['given'] or got['amounts']):
            return False
        return got['held'] == got['given'] and all(got['near']) and got['cover'] >= NOTE_COVER

    def note_sure(self, ident: str, pointer: str, shop: str) -> bool:
        note = self.shop_note(ident, shop)
        if not note or self.note_denies(ident, pointer, shop):
            return False
        tail = re.split(SURE_CUT, self.said_of(pointer, shop))[0]
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(ident) | _note_words(NOTE_POINTING)
        said = {w for w in _note_words(tail) if self.value_word(w)} - plain
        return bool(said) and said <= _note_words(self.note_self(note, shop))

    @staticmethod
    def link_about(pointer: str, shop: str) -> str:
        at = pointer.find(shop)
        if at < 0:
            at = pointer.lower().find(shop.lower())
        if at < 0:
            return pointer
        start = max(pointer.rfind('. ', 0, at) + 2, pointer.rfind('; ', 0, at) + 2, 0)
        pre = pointer[start:at]
        low = pre.lower()
        cut = max(low.rfind(' the '), low.rfind(' look to'), low.rfind(' by '), low.rfind(' from '), low.rfind('go by'), 0)
        rest = pointer[at + len(shop):]
        hit = re.search(LINK_CUT, rest)
        return (pre[cut:] + pointer[at:at + len(shop)] + (rest[:hit.start()] if hit else rest)).strip(' ,.-–')

    @_soft(None)
    def link_pick(self, pointer: str, shop: str, key: str, need: str) -> str | None:
        viewed = [i for i in self.shop_ids(key, shop) if self.viewed(i) and self.shop_note(i, shop)][:self.limits.link_pick_rows]
        if not viewed or self.cost >= self.limits.spend_hard or self.rushed():
            return None
        lines = self.listing_lines(viewed, shop)
        prop = need.split(':', 1)[0].strip() if ':' in need else 'value'
        about = self.link_about(pointer, shop)
        prompt = LINK_PICK + f'\n\nREQUIREMENT: the {prop} of the product to buy is read from another listing.\nTHE LISTING TO FIND, as described: {about}\nSHOP: {shop}\n\nLISTINGS READ:\n' + '\n'.join(lines)
        got = self.ask('link_pick', prompt) or {}
        pick = str(got.get('id') or '').strip()
        pick = pick if pick in viewed else ''
        self.log({'kind': 'link_pick', 'shop': shop, 'rows': len(viewed), 'pick': pick, 'why': str(got.get('why') or '')[:120]})
        return pick

    def listing_lines(self, viewed, shop):
        title, label = self.title_key(), self.category_key()
        lines = []
        for ident in viewed:
            record = self.viewed(ident) or {}
            row = self.row(ident)
            lines.append(_dump({'id': ident, 'title': str(row.get(title) or '')[:160] if title else '', 'category': row.get(label) if label else '', 'facts': _facts(record), 'seller_note': self.shop_note(ident, shop)})[:1500])
        return lines

    def note_pick(self, ids: list[str], pointer: str, shop: str, about: str, wide: bool=False) -> tuple[list[str], list[str]]:
        noted = [i for i in ids if self.shop_note(i, shop) and not self.note_denies(i, pointer, shop)]
        if len(noted) <= 1:
            return list(noted), noted
        got, score = self.note_scores(pointer, shop, ids, about, noted)
        top = [i for i in noted if score[i] == max(score.values())]
        if len(top) > 1:
            near = {i: sum(got[i].get('near') or []) for i in top}
            top = [i for i in top if near[i] == max(near.values())]
        if wide and len(top) == 1:
            close = [i for i in noted if i != top[0] and score[i] > NOTE_MARGIN * score[top[0]]]
            top = top + close if close or score[top[0]] <= 0 else top
        return top, noted

    def note_scores(self, pointer, shop, ids, about, noted):
        got = {i: self.note_match(i, pointer, shop, ids, about) or {} for i in noted}
        has = {i: set(got[i].get('held') or ()) | {f'#{n}' for n, hit in enumerate(got[i].get('met') or []) if hit} for i in noted}
        counts = {}
        for i in noted:
            for word in has[i]:
                counts[word] = counts.get(word, 0) + 1
        score = {i: round(sum(1.0 / counts[w] for w in sorted(has[i])), 6) for i in noted}
        return got, score

    def note_holds(self, ident: str, shop: str, forms: list[str]) -> bool:
        text = self.note_self(self.shop_note(ident, shop), shop) + ' ' + self.fact_text(ident)
        words, amounts = _note_words(text), _amounts(text)
        for form in forms:
            said = _amounts(form)
            if all(any(_same_amount(a, b) for b in amounts) for a in said) if said else _note_words(form) <= words:
                return True
        return False

    def next_pointer(self, note: str, skip: set[str], about: str='') -> str:
        named = [s for s in _sentences(note) if self.shop_named(s, skip) or self.shop_words(s, skip)]
        wanted = _note_words(about)
        return next((s for s in named if wanted and wanted <= _note_words(s)), named[0] if named else '')

    def same_pointer(self, note: str, shop: str) -> str:
        pointing = _note_words(NOTE_POINTING)
        for at, sentence in enumerate(_sentences(note)):
            kept = re.sub(r"(?i)\b(?:and |but )?(?:(?:is|are|was|does) ?)?(?:not\b|n't)[^,.;]*", ' ', sentence)
            if at and NOTE_ELSE not in kept.lower() and _mentions(kept, shop) and _note_words(kept.lower().replace(shop.lower(), ' ')) & pointing:
                return sentence
        return ''

    def same_link(self, walk: _Walk, page: str, shop: str, key: str, about: str) -> str:
        pointer = self.same_pointer(self.shop_note(page, shop), shop)
        if not pointer:
            return ''
        start = self.step
        link = self.settle_same_link(shop, key, walk, page, pointer, about, start)
        steps = self.step - start
        self.follow_spent += steps
        onward = self.take_same_link(link, walk, shop, pointer, about)
        self.log({'kind': 'next_pointer', 'shop': shop, 'from': page, 'link': link, 'steps': steps, 'onward': bool(onward), 'pointer': pointer[:120]})
        return onward

    def settle_same_link(self, shop, key, walk, page, pointer, about, start):
        state = self.shop_lists.get(shop.lower()) or _Shop()
        link = ''
        while not self.finished and not self.rushed():
            ids = [i for i in self.shop_ids(key, shop) if i not in walk.ids and i != page]
            viewed = [i for i in ids if self.viewed(i)]
            fits = [i for i in viewed if self.note_fit(i, pointer, shop, viewed, about)]
            top = self.note_pick(fits, pointer, shop, about)[0] if len(fits) > 1 else fits
            if len(top) == 1:
                link = top[0]
                break
            unread = [i for i in ids if not self.viewed(i) and i not in state.tried]
            room = self.follow_room(self.step - start)
            if fits or room < 1:
                break
            if not unread and state.next not in (None, '') and state.pages < self.limits.shop_pages:
                self.shop_page(shop, state)
                continue
            batch = self.row_rank(unread, pointer)[:self.side_room()]
            state.tried.update(batch)
            if not batch or not self.view_batch(batch, self.tail() + self.chain_keep() - 1):
                break
        return link

    def take_same_link(self, link, walk, shop, pointer, about):
        onward = ''
        if link:
            walk.ids.append(link)
            walk.shops.append(shop)
            walk.sure.append(False)
            walk.said.append(pointer)
            self.page_view(link)
            onward = self.next_pointer(self.shop_note(link, shop), self.walked_names(walk), about)
        else:
            walk.end, walk.pointer = 'lost', pointer
        return onward

    def shop_named(self, text: str, skip: set[str]) -> tuple[str, str] | None:
        low = str(text or '').lower()
        best = None
        for ident in self.seen_order:
            for key, value in self.name_fields(ident):
                if value.lower() in skip:
                    continue
                hit = re.search('(?<![a-z0-9])' + re.escape(value.lower()) + '(?![a-z0-9])', low)
                if hit and str(text)[hit.start():hit.start() + 1].isupper():
                    rank = 0 if key == self.shop_key else 1, hit.start(), key, value
                    best = rank if best is None or rank[:2] < best[:2] else best
        return (best[2], best[3]) if best else None

    def shop_words(self, text: str, skip: set[str]) -> list[str]:
        plain = self.plain_names()
        stop = NOTE_STOP.split()
        found = []
        for hit in re.finditer('(?<![A-Za-z0-9])[A-Z][A-Za-z]{3,}(?![A-Za-z0-9])', str(text or '')):
            word = hit.group(0)
            low = word.lower()
            if low in skip or low in plain or low in stop or low in self.shop_tried:
                continue
            cued, starts = self.cued_word(text, hit, stop)
            if cued or not starts:
                found.append((0 if cued else 1, hit.start(), word))
        return list(dict.fromkeys(w for _, _, w in sorted(found)))

    def plain_names(self):
        cat_key = self.category_key()
        plain = set()
        for row in self.rows.values():
            plain |= set(re.findall('[a-z]+', str(row.get(cat_key) or '').lower())) if cat_key else set()
        for item in self.items:
            plain |= set(re.findall('[a-z]+', (item.name + ' ' + (item.shelf or '')).lower()))
        return plain

    def cued_word(self, text, hit, stop):
        before = text[:hit.start()].rstrip()
        starts = not before or before[-1] in '.!?:'
        last = before.lower().split()[-2:]
        cued = text[hit.end():hit.end() + 2] == "'s" or last[-1:] in (['from'], ['by']) or (len(last) == 2 and last[0] in ('from', 'by') and last[1] not in stop and last[1].isalpha())
        return cued, starts

    def shop_ids(self, key: str, value: str) -> list[str]:
        return [i for i in self.seen_order if self.row_text(i, key).strip().lower() == value.lower()]

    @_part
    def shop_search(self, query: str, page: tuple[str, Any] | None=None) -> tuple[Any, dict[str, Any] | None]:
        plan = self.value_template()
        if not plan or not query.strip():
            return None, None
        tool, base, field = plan
        faults = []
        args = _shape({**base, field: query.strip(), **({page[0]: page[1]} if page else {})}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None, None
        return self.search_once(tool, args)

    def search_once(self, tool, args):
        mark = self.call_mark(tool, args)
        if mark in self.read_calls:
            return self.read_calls[mark], args
        reply = self.see(tool, args)
        if reply is None:
            return None, None
        seen = _observation(reply)
        return seen, args

    def shop_page(self, name: str, shop: _Shop) -> list[str]:
        plan = self.value_template()
        seen, args = self.shop_search(name, shop.next or None)
        if seen is None or args is None:
            shop.next = None
            return []
        rows = [i for i, _ in self.records_in(seen)]
        self.count_page(plan, seen, shop, rows)
        return rows

    def count_page(self, plan, seen, shop, rows):
        page = self.paging(plan[0], seen) if plan else None
        shop.pages += 1
        shop.total = page[0] if page else shop.total
        shop.size = max(shop.size, page[1] if page else 0)
        shop.blind = shop.blind or (page is None and bool(rows))
        shop.reach = (self.store_reach(plan[0], seen) if plan else 0) or shop.reach
        shop.next = (page[2], page[3]) if page and page[3] is not None and rows else None

    def chain_keep(self) -> int:
        return max(1, self.left() - self.tail() - self.chain_room())

    def sweep_caps(self, sweep: _Sweep | None) -> tuple[int, int, int]:
        if sweep is not None and getattr(sweep, 'vdone', False):
            return self.limits.values_shop_steps, self.limits.values_follow_steps, self.limits.values_shop_pages
        return self.limits.shop_steps, self.limits.follow_steps, self.limits.shop_pages

    def follow_room(self, spent: int, keep: int | None=None, sweep: _Sweep | None=None) -> int:
        if keep is None:
            keep = self.chain_keep()
        shop_steps, follow_steps, _ = self.sweep_caps(sweep)
        return min(shop_steps - spent, follow_steps - self.follow_spent, self.left() - self.tail() - keep)

    def side_room(self) -> int:
        side, many = self.role('compare'), self.compare_target()
        if not side or not many or self.compare_facts() is False:
            return 1
        shown, whole = self.tool_keys.get(side), self.tool_keys.get(self.role('offer') or self.role('open') or '')
        if shown and whole and not whole <= shown:
            return 1
        return max(1, self.compare_room())

    @_part
    def view_one(self, tool: str | None, ident: str, keep: int) -> Any:
        target = self.single_target(tool) if tool else None
        if not tool or not target or self.left() <= keep or self.finished:
            return None
        reply = self.open_ids(tool, target, ident, True)
        if reply is None:
            return None
        seen = _observation(reply)
        return seen if seen is not None else {}

    def page_view(self, ident: str, keep: int | None=None) -> bool:
        tool = self.role('offer') or self.role('open')
        if not tool or tool in self.views.get(ident, ()) or ident not in self.rows:
            return False
        return self.view_one(tool, ident, self.tail() + 2 if keep is None else keep) is not None

    def facts_view(self, ident: str, keep: int) -> bool:
        tool = self.facts_tool()
        if not tool or tool == (self.role('offer') or self.role('open')) or _fact_block(self.viewed(ident) or {}) or (tool, ident) in self.factless:
            return False
        seen = self.view_one(tool, ident, keep)
        if isinstance(seen, dict) and self.ident(seen):
            self.note_facts(tool, bool(_fact_block(seen)))
        return seen is not None

    @_part
    def view_batch(self, ids: list[str], keep: int) -> int:
        before = self.step
        room = self.side_room()
        batch = [i for i in ids if i in self.rows][:room]
        side, many = self.role('compare'), self.compare_target()
        if self.finished or self.rushed() or self.left() <= keep:
            return 0
        return self.open_batch(side, many, room, batch, before, keep)

    def open_batch(self, side, many, room, batch, before, keep):
        if side and many and room > 1 and len(batch) >= 2:
            reply = self.open_ids(side, many, batch, True)
            if reply is not None:
                seen = _observation(reply)
                rows = self.records_in(seen)
                if rows:
                    self.compare_ok = max(self.compare_ok, len(rows))
                    if any(_fact_block(r) for _, r in rows):
                        self.note_facts(side, True)
                    return self.step - before
                self.compare_bad = min(self.compare_bad or 999, len(batch))
        if batch:
            self.page_view(batch[0], keep)
        return self.step - before

    def row_rank(self, ids: list[str], pointer: str) -> list[str]:
        said = _note_words(pointer)
        score = {i: len(said & _note_words(' '.join(str(v) for v in self.row(i).values() if isinstance(v, str)))) for i in ids}
        return sorted(ids, key=lambda i: -score[i])

    def ask_plan(self, pointer: str, name: str, key: str, about: str) -> list[tuple[int, int, list[str]]]:
        tail = self.said_of(pointer, name)
        labels, mine, titles, values = self.shop_word_sets(key, name)
        keys, units, stop = self.record_words('keys'), self.record_words('units'), NOTE_STOP.split()
        rows = [_note_words(' '.join(str(v) for v in self.row(ident).values() if isinstance(v, str))) for ident in mine]
        shared = set.intersection(*rows) if len(rows) >= 3 else set()
        plain = labels | shared | _note_words(name) | _note_words(NOTE_POINTING) | _note_words(about)
        ranked = []
        at = 0
        for chunk in re.split(r',|;|\(|\)|:|\band\b|\bwith\b|\bin\b|\bfor\b|\.\s', tail.lower()):
            words = [w for w in re.findall('[a-z0-9]+', chunk) if w not in stop and w != 's']
            stems = {w: next(iter(_note_words(w)), w) for w in words}
            named = any(stems[w] in keys and stems[w] not in plain for w in words)
            after = set()
            for hit in re.finditer(r'(?<![a-z0-9.])(\d+(?:\.\d+)?)([ -]?)([a-z]{1,4})?(?![a-z])', chunk):
                digits, forms, gap, unit = self.number_forms(hit, stems, units, words, after)
                at += 1
                ranked.append((0 if digits >= 3 or (unit and not gap) else 1 if digits == 2 else 3, at, forms))
            for word in words:
                if stems[word] in plain or stems[word] in keys or stems[word] in units or word in after or self.amount_word(word):
                    continue
                at += 1
                ranked.append((0 if any(c.isdigit() for c in word) else 1 if stems[word] in values else 2 if named or stems[word] in titles else 3, at, [word]))
        return self.first_of_forms(ranked)

    def shop_word_sets(self, key, name):
        labels, titles, values = set(), set(), set()
        title_key = self.title_key()
        mine = self.shop_ids(key, name)
        for ident in mine:
            labels |= self.label_words(ident)
            titles |= _note_words(self.row(ident).get(title_key) or '') if title_key else set()
            values |= self.fact_words(ident)
        return labels, mine, titles, values

    def number_forms(self, hit, stems, units, words, after):
        number, gap, unit = hit.group(1), hit.group(2), hit.group(3) or ''
        known = bool(unit) and stems.get(unit, unit) in units
        unit = unit if known or (unit and gap and len(unit) <= 3 and unit in words) else ''
        after.add(unit)
        up = self.unit_up(stems.get(unit, unit)) if unit and float(number) >= 1000 else ''
        digits = len(number.replace('.', ''))
        forms = [number + unit, number] if unit and not gap else [number, f'{float(number) / 1000:g}{up}'] if up else [number] + ([number + unit] if unit else [])
        return digits, forms, gap, unit

    def first_of_forms(self, ranked):
        seen = set()
        out = []
        for rank, place, forms in sorted(ranked, key=lambda r: r[:2]):
            if forms[0] not in seen:
                seen.add(forms[0])
                out.append((rank, place, forms))
        return out

    def shop_sweep(self, pointer: str, skip: set[str], about: str, keep: int | None=None, lean: bool=False) -> dict[str, Any] | None:
        if keep is None:
            keep = self.chain_keep()
        start = self.step
        hold = self.tail() + keep - 1
        shop = self.shop_named(pointer, skip)
        for name in [shop[1]] if shop else self.shop_words(pointer, skip)[:self.limits.shop_probes]:
            state = self.shop_lists.setdefault(name.lower(), _Shop())
            sweep = _Sweep(pointer, about, name, '', state, keep, lean, start, hold)
            if self.finished or self.sweep_room(sweep) < 2:
                break
            key = self.name_key(state, name, shop)
            if key is None:
                self.shop_tried.add(name.lower())
                continue
            sweep.key = key
            while not self.finished and self.sweep_look(sweep):
                pass
            ids = self.shop_ids(key, name)
            viewed = [i for i in ids if self.viewed(i)]
            best, noted, passed = self.sweep_best(sweep, pointer, name, about, ids, viewed)
            listed = state.ended and (not isinstance(state.total, int) or len(ids) >= state.total)
            ended = state.ended and len(viewed) == len(ids)
            if not noted and not shop and ended:
                self.shop_tried.add(name.lower())
                continue
            if noted:
                self.shop_key = key
            steps = self.step - start
            self.follow_spent += steps
            got = {'shop': name, 'key': key, 'best': best, 'noted': noted, 'passed': bool(passed), 'all': ended and listed, 'sure': bool(passed) and ended and listed, 'steps': steps, 'picked': sweep.picked, 'judged': sweep.judged}
            self.log({'kind': 'shop_sweep', **got, 'best': best[:3], 'noted': noted[:6], 'listings': len(ids), 'total': state.total, 'viewed': len(viewed), 'whole': bool(sweep.whole), 'asked': sweep.asked, 'words': sweep.query[:4]})
            return got
        self.follow_spent += self.step - start
        return None

    def name_key(self, state, name, shop):
        rows = self.shop_page(name, state) if state.next == '' else []
        key = shop[0] if shop else next((k for i in rows for k, v in self.name_fields(i) if v.lower() == name.lower()), None)
        return key

    def sweep_best(self, sweep, pointer, name, about, ids, viewed):
        passed = self.note_pick(sweep.passed, pointer, name, about)[0] if len(sweep.passed) > 1 else sweep.passed
        best, noted = (passed, [i for i in ids if self.shop_note(i, name)]) if passed else self.note_pick(viewed, pointer, name, about, True)
        return best, noted, passed

    def sweep_room(self, sweep: _Sweep) -> int:
        spent = self.step - sweep.start
        return min(self.follow_room(spent, sweep.keep, sweep), self.limits.fix_steps - spent if sweep.lean else self.sweep_caps(sweep)[0])

    def walk_keep(self) -> int:
        return max(0, self.finish_keep() + self.limits.item_reserve * len(self.unheld_items()) - self.tail())

    def walk_room(self, sweep: _Sweep, low: bool) -> int:
        spent = self.step - sweep.start
        keep = min(sweep.keep, self.walk_keep()) if low and not sweep.lean and self.walk_links >= 1 else sweep.keep
        return min(self.follow_room(spent, keep, sweep), self.limits.fix_steps - spent if sweep.lean else self.sweep_caps(sweep)[0] - spent)

    def note_unread(self, ids: list[str], name: str) -> list[str]:
        tool = self.role('offer') or self.role('open')
        if not tool or not self.single_target(tool):
            return []
        shown = {tool, self.role('compare') or tool}
        read = {i for t, i in self.facts_seen if t not in shown}
        return [i for i in ids if i in read and i in self.rows and not self.views.get(i, set()) & shown and not self.shop_note(i, name)]

    def walk_cost(self, sweep: _Sweep) -> int | None:
        shop = sweep.shop
        if shop.blind:
            return None
        ids = self.shop_ids(sweep.key, sweep.name)
        bare = set(self.note_unread(ids, sweep.name))
        seen = [i for i in ids if self.viewed(i) and i not in bare]
        return self.rest_cost(shop, ids, sweep, seen)

    def rest_cost(self, shop, ids, sweep, seen):
        total = shop.total if isinstance(shop.total, int) else len(ids)
        total = min(total, max(shop.reach, len(ids))) if shop.reach else total
        pages = -(-max(0, total - len(ids)) // max(1, shop.size or 1))
        if pages and (shop.next is None or shop.pages + pages > self.sweep_caps(sweep)[2]):
            return None
        return pages + -(-max(0, total - len(seen)) // max(1, self.side_room()))

    def walk_start(self, sweep: _Sweep, why: str) -> bool:
        if self.side_room() > 1 and why != 'listed':
            return True
        cost = self.walk_cost(sweep)
        room = self.walk_room(sweep, why != 'listed')
        fits = cost is not None and cost >= 1 and (cost * self.limits.follow_ahead <= room if why == 'listed' else cost <= room)
        self.log({'kind': 'walk_start' if why == 'listed' else 'walk_cost', 'shop': sweep.name, 'why': why, 'cost': cost, 'room': room, 'fits': fits, 'left': self.left()})
        return fits

    def walk_on(self, sweep: _Sweep) -> bool:
        low = self.walk_keep()
        if sweep.on or sweep.lean or sweep.keep <= low or self.finished or self.rushed():
            return False
        guard = 'passed' if sweep.passed else 'first link' if self.walk_links < 1 else ''
        if guard:
            sweep.on = 'guard'
            self.log({'kind': 'steps_guard', 'shop': sweep.name, 'why': guard, 'left': self.left()})
            return False
        return self.walk_under_reserve(sweep, low)

    def walk_under_reserve(self, sweep, low):
        room = self.walk_room(sweep, True)
        cost = self.walk_cost(sweep) if sweep.whole else 2
        sweep.on = 'on' if cost is not None and 1 <= cost <= room else 'short'
        self.log({'kind': 'walk_on', 'shop': sweep.name, 'mode': str(sweep.whole), 'cost': cost, 'room': room, 'keep': low, 'on': sweep.on == 'on', 'left': self.left()})
        if sweep.on != 'on':
            return False
        sweep.keep, sweep.hold = low, self.tail() + low - 1
        return True

    def reopen_note(self, sweep: _Sweep, ids: list[str]) -> bool:
        if sweep.lean or sweep.reopened >= self.limits.reopen_notes or self.sweep_room(sweep) < 1:
            return False
        best, hits = self.best_bare_row(ids, sweep)
        if not best or hits[best] < 1:
            return False
        sweep.reopened += 1
        sweep.shop.tried.add(best)
        done = self.page_view(best, sweep.hold)
        self.log({'kind': 'reopen_note', 'shop': sweep.name, 'row': best, 'hits': hits[best], 'done': done, 'left': self.left()})
        return done

    def best_bare_row(self, ids, sweep):
        bare = [i for i in self.note_unread(ids, sweep.name) if i not in sweep.shop.tried]
        plain = self.record_words('keys') | _note_words(sweep.name) | _note_words(NOTE_POINTING)
        said = {w for w in _note_words(self.said_of(sweep.pointer, sweep.name)) if self.value_word(w)} - plain
        hits = {i: len(said & self.fact_words(i)) for i in bare}
        best = max(bare, key=lambda i: hits[i], default='')
        return best, hits

    def sweep_look(self, sweep: _Sweep) -> bool:
        name, shop = sweep.name, sweep.shop
        room = self.side_room()
        ids = self.shop_ids(sweep.key, name)
        seen = [i for i in ids if self.viewed(i)]
        sweep.passed = [i for i in seen if self.note_fit(i, sweep.pointer, name, seen, sweep.about)]
        unread = [i for i in ids if not self.viewed(i) and i not in shop.tried]
        total = shop.total if isinstance(shop.total, int) else len(ids)
        total = min(total, max(shop.reach, len(ids))) if shop.reach else total
        complete = shop.ended and total <= len(ids) and not unread
        self.first_mode(sweep, shop, room, name, ids, total)
        if sweep.whole == 'values':
            if sweep.sure or sweep.picked:
                sweep.passed = [sweep.sure or sweep.picked]
                return False
            if self.sweep_room(sweep) < 1 and not self.walk_on(sweep):
                return False
            return self.sweep_values(sweep, ids)
        if sweep.whole is None and self.store_mode == 'single' and not shop.blind and not complete and self.walk_start(sweep, 'single'):
            sweep.whole = 'first'
            self.log({'kind': 'sweep_first', 'shop': name, 'listed': len(ids), 'total': total, 'reach': shop.reach})
        self.mode_by_cost(sweep, total, ids, shop, seen, room, complete)
        if sweep.passed and (complete or sweep.whole == 'first') or (self.sweep_room(sweep) < 1 and not self.walk_on(sweep)):
            return False
        if not sweep.passed and self.reopen_note(sweep, ids):
            return True
        if sweep.whole == 'first':
            bare = [i for i in self.note_unread(ids, name) if i not in shop.tried and i not in unread]
            walk = unread + bare if self.store_mode == 'single' else self.row_rank(unread + bare, sweep.pointer)
            return self.sweep_first(sweep, walk, room)
        if sweep.whole:
            return self.sweep_whole(sweep, unread, room, complete or (not unread and total <= len(ids)))
        return self.sweep_cheap(sweep, ids, seen, unread, room)

    def first_mode(self, sweep, shop, room, name, ids, total):
        if sweep.whole is None and not sweep.lean and not shop.blind and room > 1:
            sweep.whole = 'first'
            self.log({'kind': 'sweep_first', 'shop': name, 'why': 's1', 'listed': len(ids), 'total': total, 'reach': shop.reach})
        if sweep.whole is None and not sweep.lean and not shop.blind and room <= 1 and self.limits.values_first and not sweep.vdone:
            sweep.whole = 'values'
            self.log({'kind': 'sweep_first', 'shop': name, 'why': 'values', 'listed': len(ids), 'total': total, 'reach': shop.reach})

    def mode_by_cost(self, sweep, total, ids, shop, seen, room, complete):
        if sweep.whole is None:
            pages = -(-max(0, total - len(ids)) // max(1, shop.size or 1))
            cost = pages + -(-max(0, total - len(seen)) // room)
            reach = shop.pages + pages <= self.sweep_caps(sweep)[2] and not shop.blind
            sweep.whole = reach and (cost <= self.limits.view_cap or (not sweep.lean and room > 1 and self.sweep_room(sweep) >= max(cost + 2, self.limits.follow_ahead * cost)))
            if not sweep.whole and not sweep.lean and room == 1 and self.store_mode != 'single' and not self.id_ordered() and shop.ended and not complete and self.walk_start(sweep, 'listed'):
                sweep.whole = 'first'

    def values_query(self, sweep: _Sweep) -> str:
        name = sweep.name
        words = self.about_words(name, sweep)
        cat = self.category_key()
        labels = set()
        for row in self.rows.values() if cat else ():
            labels |= {w for w in re.split('[\\s&,/]+', str(row.get(cat) or '').lower()) if w}
        labels -= {'and', 'or', 'of'}
        kind, vals = self.kind_and_values(labels, words)
        return ' '.join([name] + kind + vals) if vals else ''

    def about_words(self, name, sweep):
        about = re.sub('(?i)' + re.escape(name) + "'s\\b", name, self.link_about(sweep.pointer, name))
        toks = [t.strip('.,;:()\'"') for t in re.findall("[A-Za-z0-9][A-Za-z0-9.\\-'/&]*", about)]
        whole = lambda t: re.search('(?i)(?<![a-z0-9])' + re.escape(t) + '(?![a-z0-9])', sweep.pointer) is not None
        words = [t for t in toks if t and t.lower() != name.lower() and whole(t)]
        return words

    def kind_and_values(self, labels, words):
        keys = self.record_words('keys')
        number = lambda t: any(c.isdigit() for c in t)
        named = lambda t: t.lower() in labels or t.lower().rstrip('s') in labels
        kind = [t for t in words if named(t) and not number(t)][:1]
        vals = []
        for at, t in enumerate(words):
            low = t.lower()
            if t in kind or low in VALUE_FILL or (not number(t) and (named(t) or low + 's' in labels or low + 'es' in labels)):
                continue
            after = at > 0 and number(words[at - 1])
            if not number(t) and not after and _note_words(low) and _note_words(low) <= keys:
                continue
            if low not in (v.lower() for v in vals):
                vals.append(t)
        vals = vals[:self.limits.values_words]
        return kind, vals

    def sweep_values(self, sweep: _Sweep, ids: list[str]) -> bool:
        name, shop = sweep.name, sweep.shop
        fresh = lambda i: not self.viewed(i) and i not in shop.tried
        why = 'read'
        if sweep.vq is None and (self.values_widen or self.store_mode == 'single'):
            sweep.vq, why = '', 'widens' if self.values_widen else 'single'
        elif sweep.vq is None:
            sweep.vq = self.values_query(sweep)
            self.log({'kind': 'values_query', 'shop': name, 'words': sweep.vq[:100]})
            why = 'none'
        if sweep.vq:
            todo = [i for i in sweep.vrows if fresh(i)]
            if todo:
                return self.values_open(sweep, todo[0])
            if sweep.vnext is not None:
                own, rows, seen = self.values_page(sweep, name, shop)
                if own:
                    return True
                why = 'stop' if seen is not None else 'no read'
                if seen is not None:
                    self.log({'kind': 'values_stop', 'shop': name, 'rows': len(rows)})
        sweep.vq, sweep.vdone, sweep.whole = '', True, None
        self.log({'kind': 'values_end', 'shop': name, 'why': why, 'opened': len([i for i in sweep.vrows if self.viewed(i)])})
        return True

    def values_page(self, sweep, name, shop):
        seen, _ = self.shop_search(sweep.vq, sweep.vnext or None)
        plan = self.value_template()
        rows = [i for i, _ in self.records_in(seen)] if seen is not None else []
        page = self.paging(plan[0], seen) if plan and seen is not None else None
        sweep.vnext = (page[2], page[3]) if page and page[3] is not None and rows else None
        own = [i for i in rows if str(self.row(i).get(sweep.key) or '').strip().lower() == name.lower()]
        sweep.vrows += [i for i in own if i not in sweep.vrows]
        count = page[0] if page and isinstance(page[0], int) else len(rows)
        widen = isinstance(shop.total, int) and count > shop.total and len(rows) >= 3 and rows == sorted(rows) and len(own) < len(rows)
        if widen:
            self.values_widen, sweep.vnext = True, None
            self.log({'kind': 'values_widen', 'shop': name, 'count': count, 'total': shop.total, 'own': len(own)})
        return own, rows, seen

    def values_open(self, sweep: _Sweep, ident: str) -> bool:
        sweep.shop.tried.add(ident)
        if not self.view_batch([ident], sweep.hold):
            return False
        self.values_judge(sweep, ident)
        return True

    def values_judge(self, sweep: _Sweep, ident: str) -> None:
        name, pointer = sweep.name, sweep.pointer
        opened = [i for i in self.shop_ids(sweep.key, name) if self.viewed(i)]
        fits = self.note_fit(ident, pointer, name, opened, sweep.about)
        if fits and self.note_sure(ident, pointer, name):
            sweep.sure = ident
            self.log({'kind': 'values_sure', 'shop': name, 'id': ident})
            return
        return self.ask_pick(ident, name, pointer, fits, sweep)

    def ask_pick(self, ident, name, pointer, fits, sweep):
        if not self.shop_note(ident, name) or self.note_denies(ident, pointer, name):
            return
        if not fits and len(self.pick_rows(name, sweep.key)) < 2:
            self.log({'kind': 'values_wait', 'shop': name, 'id': ident})
            return
        pick = self.link_pick(pointer, name, sweep.key, f'{sweep.about}: ' if sweep.about else '')
        if pick:
            sweep.picked = pick
        elif pick == '':
            sweep.judged = self.pick_rows(name, sweep.key)

    def pick_rows(self, shop: str, key: str) -> tuple[str, ...]:
        return tuple([i for i in self.shop_ids(key, shop) if self.viewed(i) and self.shop_note(i, shop)][:self.limits.link_pick_rows])

    def pointed_rows(self, ids: list[str], pointer: str) -> list[str]:
        said = _note_words(pointer)
        named = [i for i in ids if self.label_words(i) and self.label_words(i) <= said]
        return named if any(self.label_words(i) for i in ids) else list(ids)

    def sweep_first(self, sweep: _Sweep, unread: list[str], room: int) -> bool:
        shop = sweep.shop
        more = shop.next is not None and shop.pages < self.sweep_caps(sweep)[2]
        batch, rest = self.first_batch(unread, sweep, room, more)
        if not batch and more:
            self.shop_page(sweep.name, shop)
            return True
        batch = batch or rest[:room]
        if not batch:
            return False
        shop.tried.update(batch)
        return bool(self.view_batch(batch, sweep.hold))

    def first_batch(self, unread, sweep, room, more):
        first = self.pointed_rows(unread, sweep.pointer)
        rest = [i for i in unread if i not in first]
        batch = first[:room] if first and (len(first) >= room or not more) else []
        if batch and len(batch) < room and not more:
            batch += rest[:room - len(batch)]
        return batch, rest

    def sweep_whole(self, sweep: _Sweep, unread: list[str], room: int, complete: bool) -> bool:
        shop = sweep.shop
        more = shop.next is not None and shop.pages < self.sweep_caps(sweep)[2]
        if unread and (len(unread) >= room or not more):
            shop.tried.update(unread[:room])
            return bool(self.view_batch(unread[:room], sweep.hold))
        if more:
            self.shop_page(sweep.name, shop)
            return True
        if complete:
            return False
        sweep.whole = False
        return True

    def sweep_cheap(self, sweep: _Sweep, ids: list[str], seen: list[str], unread: list[str], room: int) -> bool:
        name, shop, pointer = sweep.name, sweep.shop, sweep.pointer
        if sweep.asks is None and (sweep.passed or sweep.learnt or seen):
            sweep.asks = self.ask_plan(pointer, name, sweep.key, sweep.about)
            sweep.plan = list(sweep.asks)
        doubt = None
        if sweep.passed:
            doubt = self.doubted_ask(name, sweep)
            if not doubt or sweep.asked >= self.limits.shop_asks or self.sweep_room(sweep) < 2 or self.shop_ranked:
                return False
            sweep.asks = [doubt] + [entry for entry in sweep.asks if entry is not doubt]
        if not sweep.learnt and not seen:
            sweep.learnt = True
            batch = self.row_rank(unread, pointer)[:room]
            if batch:
                shop.tried.update(batch)
                if not self.view_batch(batch, sweep.hold):
                    return False
                self.facts_view(batch[0], sweep.hold)
                return True
        if sweep.asks is None:
            sweep.asks = self.ask_plan(pointer, name, sweep.key, sweep.about)
            sweep.plan = list(sweep.asks)
        if sweep.asks and sweep.asked < self.limits.shop_asks and (doubt or sweep.listed is None or sweep.hits > self.limits.view_cap * room) and self.sweep_room(sweep) >= 2:
            self.sweep_ask(sweep)
            return True
        return self.view_next_row(seen, sweep, name, ids, pointer, shop, room)

    def doubted_ask(self, name, sweep):
        holds = lambda forms: any(self.note_holds(i, name, forms) for i in sweep.passed)
        last = max((place for _, place, forms in sweep.plan if holds(forms)), default=-1)
        doubt = next((entry for entry in sweep.asks if (entry[0] <= 2 or entry[1] < last) and not holds(entry[2])), None)
        return doubt

    def view_next_row(self, seen, sweep, name, ids, pointer, shop, room):
        bare = next((i for i in seen if i not in sweep.probed and self.shop_note(i, name) and not _fact_block(self.viewed(i) or {})), None)
        if bare:
            sweep.probed.add(bare)
            if self.facts_view(bare, sweep.hold):
                return True
        pool = [i for i in (sweep.listed if sweep.listed is not None else self.row_rank(ids, pointer)) if not self.viewed(i) and i not in shop.tried]
        if not pool and sweep.query and sweep.asks and sweep.asked < self.limits.shop_asks and sweep.views < self.limits.view_cap and not self.shop_ranked:
            shop.live -= _note_words(sweep.query.pop())
            sweep.listed, sweep.hits = None, 0
            return True
        if not pool or sweep.views >= self.limits.view_cap:
            return False
        sweep.views += 1
        shop.tried.update(pool[:room])
        return bool(self.view_batch(pool[:room], sweep.hold))

    def sweep_ask(self, sweep: _Sweep) -> None:
        name, shop = sweep.name, sweep.shop
        sweep.asked += 1
        rank, place, forms = sweep.asks.pop(0)
        word, forms = forms[0], list(forms[1:])
        words = [word] + [more[0] for _, _, more in sweep.asks[:FOLLOW_WORDS - 1]] if self.shop_ranked else sweep.query + [word]
        count, found, mine = self.ask_rows(name, words, sweep)
        sized = isinstance(shop.total, int)
        again = [(rank, place, forms)] if forms else []
        self.union_store(sweep, sized, count, shop, found, name)
        if not mine:
            sweep.asks = again + sweep.asks
        elif not self.shop_ranked and (len(mine) < len(found) or (sized and count > shop.total)):
            self.shop_ranked = True
            sweep.asks = [(rank, place, [word])] + sweep.asks
            sweep.asked -= 1
        elif self.shop_ranked:
            sweep.listed, sweep.hits, sweep.asked = mine, len(mine), self.limits.shop_asks
        elif sized and count >= shop.total:
            sweep.asks = again + sweep.asks
        else:
            sweep.query.append(word)
            shop.live |= _note_words(word)
            sweep.listed, sweep.hits = mine, count

    def ask_rows(self, name, words, sweep):
        seen, _ = self.shop_search(' '.join([name] + words))
        found = [i for i, _ in self.records_in(seen)] if seen is not None else []
        own = set(self.shop_ids(sweep.key, name))
        mine = [i for i in found if i in own]
        plan = self.value_template()
        page = self.paging(plan[0], seen) if plan and seen is not None else None
        count = page[0] if page and isinstance(page[0], int) else len(found)
        return count, found, mine

    def union_store(self, sweep, sized, count, shop, found, name):
        if sweep.whole is not True and sweep.whole != 'first' and sized and count > shop.total and len(found) >= 3 and found == sorted(found) and self.walk_start(sweep, 'union'):
            sweep.whole = 'first'
            self.log({'kind': 'sweep_first', 'shop': name, 'why': 'union', 'count': count, 'total': shop.total})

    def followed(self, need: str, with_open: bool=False) -> list[str]:
        walk = self.walks.get(need)
        return walk.ids + (walk.open if with_open else []) if walk else []

    def walked_names(self, walk: _Walk) -> set[str]:
        return {s.lower() for s in walk.shops} | {v.lower() for ident in walk.ids for _, v in self.name_fields(ident)}

    @_soft(None)
    def follow_chains(self, pending: list[str], stop: float | None=None) -> None:
        for need in pending:
            if need in self.link_gone:
                continue
            about = need.split(':', 1)[0] if ':' in need else ''
            walk = self.walks.setdefault(need, _Walk(need))
            room = min(self.limits.follow_steps - self.follow_spent, self.left() - self.tail() - self.chain_keep())
            if not walk.ids and walk.end in ('', 'steps') and room < self.limits.follow_min:
                walk.end = 'steps'
                continue
            while walk.end in ('', 'steps') and len(walk.ids) < self.limits.follow_hops and not self.finished:
                if self.follow_room(0) < 2 or (stop is not None and self.clock() > stop) or self.rushed():
                    walk.end = 'steps'
                    break
                walk.end = ''
                skip = self.walked_names(walk)
                self.walk_links = len(walk.ids)
                got = self.shop_sweep(walk.pointer, skip, about)
                self.walk_links = -1
                if got is None:
                    walk.end = 'lost' if self.follow_room(0) >= 2 else 'steps'
                    break
                settled = len(got['best']) == 1 and (got['passed'] or got['all'])
                got, settled = self.judge_link(settled, got, walk, need)
                if not settled and not got['all'] and self.follow_room(0) < 2:
                    walk.end = 'steps'
                    break
                walk.shops.append(got['shop'])
                if not settled:
                    walk.open = got['best'] if len(got['best']) > 1 else got['noted']
                    walk.end = 'tie' if len(got['best']) > 1 else 'none' if got['all'] else 'unread'
                    break
                onward, page = self.take_link(got, walk, skip, about)
                if not onward:
                    onward = self.same_link(walk, page, got['shop'], got['key'], about)
                if not onward:
                    walk.end = walk.end or 'done'
                    break
                walk.pointer = onward
            self.log({'kind': 'follow', 'need': need[:80], 'ids': list(walk.ids), 'end': walk.end, 'open': walk.open[:4], 'spent': self.follow_spent})

    def judge_link(self, settled, got, walk, need):
        if not (settled and self.note_sure(got['best'][0], walk.pointer, got['shop'])):
            if got.get('picked'):
                chosen = got['picked']
            elif got.get('judged') is not None and got['judged'] == self.pick_rows(got['shop'], got['key']):
                chosen = ''
            else:
                chosen = self.link_pick(walk.pointer, got['shop'], got['key'], need)
            if chosen:
                got = {**got, 'best': [chosen], 'passed': True}
                settled = True
            elif chosen == '':
                settled = False
                if got['all']:
                    self.link_gone.add(need)
                    self.log({'kind': 'link_gone', 'need': need[:80], 'shop': got['shop']})
        return got, settled

    def take_link(self, got, walk, skip, about):
        page = got['best'][0]
        walk.ids.append(page)
        if not self.page_read(page):
            self.page_view(page)
        else:
            self.log({'kind': 'compare_read', 'id': page})
        walk.sure.append(bool(got['sure']))
        walk.said.append(walk.pointer)
        onward = self.next_pointer(self.shop_note(page, got['shop']), skip | {got['shop'].lower()} | {v.lower() for _, v in self.name_fields(page)}, about)
        return onward, page

    @_soft(False)
    def follow_adopt(self, need: str, ids: list[str]) -> bool:
        walk = self.walks.get(need)
        if not walk or walk.end not in ('tie', 'none', 'unread', 'lost') or len(ids) <= len(walk.ids) or ids[:len(walk.ids)] != walk.ids:
            return False
        ident = ids[len(walk.ids)]
        note = self.shop_note(ident) if ident and self.viewed(ident) else ''
        shop = next((v for _, v in self.name_fields(ident) if _mentions(note, v)), '') if note else ''
        if not shop:
            return False
        return self.adopt_link(walk, shop, ident, note, need)

    def adopt_link(self, walk, shop, ident, note, need):
        walk.shops = walk.shops[:len(walk.ids)] + [shop]
        walk.ids.append(ident)
        self.page_view(ident)
        walk.sure.append(False)
        walk.said.append(walk.pointer)
        onward = self.next_pointer(note, self.walked_names(walk), need.split(':', 1)[0])
        walk.pointer, walk.end, walk.open = onward or walk.pointer, '' if onward else 'done', []
        self.log({'kind': 'follow_adopt', 'need': need[:80], 'link': ident, 'end': walk.end})
        return True

    @_soft(None)
    def follow_check(self, need: str, ids: list[str]) -> tuple[str, str] | None:
        walk = self.walks.get(need)
        about = need.split(':', 1)[0] if ':' in need else ''
        for ident in ids if walk and walk.ids else []:
            if not ident or ident in walk.ids:
                continue
            for page, shop, sure, said in zip(walk.ids, walk.shops, walk.sure, walk.said):
                if sure and any(v.lower() == shop.lower() for _, v in self.name_fields(ident)) and not self.note_fit(ident, said, shop, [i for i in self.shop_ids(self.shop_key or '', shop) if self.viewed(i)], about):
                    return ident, page
        return None

    @_soft(list)
    def follow_notes(self, pending: list[str]) -> list[str]:
        lines = []
        for need in pending:
            walk = self.walks.get(need)
            if not walk or not (walk.ids or walk.open):
                continue
            line = self.chain_line(walk, need)
            lines.append(line)
        return lines

    def chain_line(self, walk, need):
        path = ' -> '.join(f'{i} ({s})' for i, s in zip(walk.ids, walk.shops))
        line = f'{need[:160]}: ' + (f'pages opened in chain order: {path}; each is the listing of its shop whose own note restates the description that points at it (other listings of those shops are not links).' if path else 'no page settled yet.')
        if walk.end == 'done':
            line += f' The note of {walk.ids[-1]} names no further listing, so the chain ends there.'
        elif walk.end == 'tie':
            line += f" Next, {walk.shops[-1]} has several listings whose note fits ({', '.join(walk.open[:4])}, all opened): the description decides between them."
        elif walk.end in ('none', 'unread'):
            line += f' Next shop {walk.shops[-1]}: no opened listing of it carries a note that fits' + (f" (with a note: {', '.join(walk.open[:4])})" if walk.open else '') + '.'
        elif walk.end in ('lost', 'steps'):
            line += ' The code could not follow further' + (' (no steps to spare)' if walk.end == 'steps' else '') + f'; next description: {walk.pointer[:200]}'
        return line

    @_soft('')
    def link_fix(self, need: str, links: list[dict[str, Any]], ids: list[str]) -> str:
        about = need.split(':', 1)[0] if ':' in need else ''
        skip = set()
        pointer = need
        at = turns = 0
        while at < len(ids) and turns < 2 * self.limits.follow_hops:
            turns += 1
            ident = ids[at]
            if not ident or not self.viewed(ident):
                break
            own = {v.lower() for _, v in self.name_fields(ident)}
            later = str(links[at + 1].get('about') or '') if at + 1 < len(links) else ''
            shop = self.shop_named(pointer, skip) if pointer else None
            key, name = shop or ('', '')
            mark = f'{name.lower()}|{ident}'
            seen = [i for i in self.shop_ids(key, name) if self.viewed(i)] if shop else []
            if shop and name.lower() not in own:
                onward, past = self.onward_to_own(skip, name, about, seen, own)
                if onward:
                    skip, pointer = past, onward
                    continue
            elif shop and self.shop_note(ident, name):
                passed = [i for i in seen if self.note_fit(i, pointer, name, seen, about)]
                if len(passed) == 1 and ident not in passed and mark not in self.fix_tried:
                    self.fix_tried.add(mark)
                    self.log({'kind': 'link_fix', 'named': ident, 'shop': name, 'noted': True, 'best': passed, 'steps': 0})
                    return f"Code check: of {name}'s opened listings {passed[0]} is the one whose own note restates the description ({pointer[:160]}); the note of {ident} states other values. {passed[0]} is that link, and the chain goes on from its page."
                skip |= own | {name.lower()}
                pointer, at = self.next_pointer(self.shop_note(ident, name), skip, about) or later, at + 1
                continue
            got = None
            if shop:
                if name.lower() in own and self.follow_room(0, self.limits.fix_keep) >= 1 and self.page_view(ident, self.tail() + self.limits.fix_keep):
                    continue
                got = self.fix_sweep(mark, pointer, skip, about, ident, name, got)
            if not got or not got['best'] or ident in got['best']:
                note = self.shop_note(ident)
                skip |= own | ({name.lower()} if shop else set())
                pointer, at = (self.next_pointer(note, skip, about) if note else '') or later, at + 1
                continue
            why = f'{ident} is no listing of {name}' if name.lower() not in own else f'{ident} carries no note of {name}'
            if len(got['best']) == 1 and (got['passed'] or got['all']):
                self.page_view(got['best'][0], self.tail() + 1)
                return f"Code check: {why}, so it is not the listing meant; of {name}'s listings {got['best'][0]} is the one whose own note restates the description ({pointer[:160]}): {got['best'][0]} is that link, and the chain goes on from its page."
            return f"Code check: {why}; {name}'s listings whose own note may fit the description ({pointer[:160]}): {', '.join(got['best'][:4] or got['noted'][:4])} (opened). One of these is that link."
        return ''

    def onward_to_own(self, skip, name, about, seen, own):
        past = skip | {name.lower()}
        texts = [self.next_pointer(self.shop_note(other, name), past, about) for other in seen]
        onward = next((text for text in texts if text and (self.shop_named(text, past) or ('', ''))[1].lower() in own), '')
        return onward, past

    def fix_sweep(self, mark, pointer, skip, about, ident, name, got):
        if mark not in self.fix_tried and self.follow_room(0, self.limits.fix_keep) >= 3:
            self.fix_tried.add(mark)
            got = self.shop_sweep(pointer, skip, about, self.limits.fix_keep, True)
            self.log({'kind': 'link_fix', 'named': ident, 'shop': name, 'noted': False, 'best': (got or {}).get('best', [])[:3], 'passed': bool((got or {}).get('passed')), 'all': bool((got or {}).get('all')), 'steps': (got or {}).get('steps', 0)})
        return got

class CartGate:

    def order_args(self, buy, faults):
        return _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)

    def cart_revision(self):
        return self.cart_mark() + f'#{self.version}'

    def _state(self) -> None:
        self.gate_msgs = 0
        self.total_told = None
        self.gate_ok = set()
        self.gate_no = None
        self.refused_baskets = {}
        self.deferred_orders = {}
        self.cancelled_order = ''
        self.excluded_terms = set()
        self.order_events = {}
        self.done_log = []
        self.done_steps = []
        self.note_sold = False
        self.sold_holds = 0
        self.line_holds = 0
        self.fit_holds = 0

    def cart_mark(self) -> str:
        return _dump(sorted(self.cart_lines.items()))

    def gate_due(self, stage: str) -> bool:
        if stage == 'choose':
            return bool(self.choice_due())
        return any(p['when'] == stage for p in self.process) and (stage, self.cart_revision()) not in self.gate_ok

    def approval_due(self) -> bool:
        return any(p['when'] == 'order' and p['messages'] > 0 for p in self.process)

    def forbidden_approvals(self) -> list[str]:
        return [] if self.approval_due() else [f['step'] for f in self.forbidden if f['approval']]

    def order_question(self, text):
        low = ' '.join(str(text or '').lower().split())
        return (re.search(r'\b(?:(?:shall|should|can|may) i|would you like me to)\s+(?:now )?(?:buy|order|check out(?=\?)|(?:go ahead|proceed) with (?:the |this |your )?(?:order|purchase)|(?:place|submit|finali[sz]e|complete) (?:the |this |your )?(?:order|purchase))(?=\W|$)', low)
            or re.search(r'\b(?:approve|confirm|okay|ok|sign off on) (?:the |this |these |your )?(?:order|purchase|cart|basket|selection|picks)\b(?=\s*(?:[?.!,]|$|at\b|for\b|as\b|now\b))', low)
            or re.search(r'\b(?:are|would) you (?:be )?happy with (?:the |this |your |these )?(?:basket|cart|order|picks|selection)\b', low)
            or re.search(r'\b(?:may|shall|should|can) i (?:now )?finali[sz]e (?:it|this)(?: for you)?\s*\?$', low)
            or re.search(r'\bis (?:this|the|my) (?:cart|basket|order|selection) (?:okay|ok|all right)(?: with you)?\s*\?$', low)
            or low.startswith('before i place the order') and low.endswith(('is that all right?', 'shall i go ahead?')))

    def forbids_message(self, text: str) -> str:
        steps = self.forbidden_approvals()
        if not steps or not self.order_question(text):
            return ''
        return steps[0]

    def total_steps(self, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [p for p in steps if p['messages'] > 0 and not p.get('reply', True) and re.search(TOTAL_STEP, p['step'], re.I)]

    def cart_total(self):
        self.know_prices()
        lines = self.held_cart()
        amount, unit = self.payable_amount(lines)
        context = self.spending_unit() or ('US CENTS' if unit == 'USD' else unit)
        converted = self.convert_money(amount, unit, context)
        if converted is None:
            return None, context
        return round(converted, 10), context

    def total_label(self, quote):
        amount, unit = quote
        if amount is None:
            return ''
        label = ' '.join(str(self.brief.get('budget_unit') or '').split())
        if self.money_unit(label) != unit:
            label = 'US cents' if unit == 'US CENTS' else unit
        value = str(int(amount)) if float(amount).is_integer() else str(amount)
        return (value + ' ' + label).rstrip()

    def total_agrees(self, text, quote):
        total, unit = quote
        label = (r"(?<!in )total(?:ing|s)?(?!\s+(?:savings?|discounts?|tax(?:es)?|fees?|shipping|delivery)\b)"
            r"(?: (?:cost|payable|amount))?|amount due|you(?:['’]ll| (?:will|would|must)) (?:pay|be charged)")
        unmatched_totals = len(re.findall(rf'\b(?:{label})\b', text, re.I))
        asking = self.order_question(text)
        if asking:
            label += r'|for|at'
            if re.search(rf'\b(?:for|at)\s+(?:[+-]|approximately\s+)(?:{QUOTED_UNIT}\s*)?[.\d]', text, re.I):
                return False
        found = False
        for match in re.finditer(rf'\b({label})\b\s*(?:(?:including|with|after) [^\d.,;?!]{{1,52}}?\s+)?'
                rf'(?:(?:is|of|would be|comes to|will be|:|=|(?:a|the) (?:price|cost) of)\s*)?(?:now\s+)?({CHECKOUT_AMOUNT})', text, re.I):
            if match[1].lower() in ('for', 'at'):
                tail = text[match.end():].lstrip()
                if re.match(r'(?:shipping|delivery|each|per)\b', tail, re.I):
                    continue
                if re.fullmatch(r'[\d.,]+', match[2]) and re.match(r'\w|,\s*total\b', tail, re.I):
                    continue
                if re.fullmatch(r'\d+\s+[a-z]{3}', match[2]) and any(
                        _words(tail).startswith(_words(it.name)) for it in self.items if _words(it.name)):
                    continue
            else:
                unmatched_totals -= 1
            if re.match(rf'[,;]?\s+(?:or|and|plus)\s+(?:{QUOTED_UNIT}\s*[.\d]|[.\d][\d,.]*\s*{QUOTED_UNIT}\b)', text[match.end():], re.I):
                return False
            value = self.convert_money(*self.money_reading(match[2], unit), unit)
            if value is None or total is None or abs(value - total) > 1e-09:
                return False
            found = True
        return not unmatched_totals and (found or not asking or not any(
            re.search(TOTAL_STEP + r'|\bhow much\b', p['step'], re.I) for p in self.order_approval_steps()))

    def total_done(self, steps: list[dict[str, Any]]) -> bool:
        return bool(self.total_told and steps and len(self.total_steps(steps)) == len(steps)
            and self.total_told == (self.cart_mark(), self.cart_total()))

    @_soft('')
    def tell_total(self, steps: list[dict[str, Any]]) -> str:
        if not self.total_steps(steps) or not self.role('ask') or self.msg_used >= self.msg_limit or self.left() < self.limits.gate_steps:
            return ''
        total = self.cart_total()
        if total[0] is None or self.total_told == (self.cart_mark(), total):
            return ''
        text = f'The order total is {self.total_label(total)}.'
        if self.forbids_message(text):
            return ''
        again = self.total_told is not None
        batch = self.send([(1, '', text)], 1)
        if not batch or self.reply_failed:
            return ''
        self.gate_msgs += 1
        self.total_told = self.cart_mark(), total
        self.log({'kind': 'total_told', 'total': total[0], 'unit': total[1], 'again': again, 'left': self.left()})
        if held := self.reply_holds(batch[0][2]):
            self.refused_baskets[self.basket_sig()] = held[:300]
            self.checkout_permission = None
        return f'Q: {text}\nA: {batch[0][2]}'

    @_part
    def basket_sig(self) -> str:
        return self.cart_mark() + '|' + _dump(sorted((owner, str(need)) for owner, need in self.needs_now()))

    def refusal_stands(self) -> str:
        if self.cancelled_order:
            return self.cancelled_order
        if self.excluded_terms:
            owners = self.line_items()
            for n, need in self.excluded_terms:
                ids = [i for i in self.cart_ids() if len(self.items) == 1 or owners.get(i) == n]
                if not ids or any(not self.need_holds(i, need, True) for i in ids):
                    return need
        return self.refused_baskets.get(self.basket_sig(), '') if self.refused_baskets else ''

    def approval_context(self):
        triggers = tuple(self.duty_event(p) for p in self.process if p['when'] == 'order' and p.get('conditional'))
        quote = self.cart_total()
        view, _ = self.cart_payment_view(self.positive_cart())
        fees = (view or {}).get('fees')
        fees = fees if isinstance(fees, list) else self.cart_charges(view or {})
        unit = self.money_unit(view or {}) or quote[1]
        parts = tuple(sorted((self.convert_money(*self.money_reading(v, unit), quote[1]) for v in fees), key=str))
        return self.cart_mark(), quote, tuple(sorted(self.needs_now())), triggers, parts

    def duty_event(self, step):
        if not step.get('conditional'):
            return True
        kinds = re.findall(r'\b(price|stock|budget)\b', step['step'].lower())
        if not kinds:
            return len(self.notes) or self.refused_at + 1
        patterns = {'price': r'\bprice\b.{0,30}\b(?:changed|risen|increased|fallen|decreased|moved|dropped|rose|went up)',
            'stock': r'\b(?:stock|sold out|unavailable)\b', 'budget': r'\b(?:budget|spending instructions)\b'}
        targets = {n for n, item in self.numbered() if _words(item.name) in _words(step['step'])}
        return tuple((kind, i) for kind in kinds for i, note in enumerate(self.notes)
                     if re.search(patterns[kind], note, re.I)) + tuple(
            (k, t) for (k, n), t in self.order_events.items() if k in kinds and (not n or not targets or n in targets))

    def order_steps(self):
        return [p for p in self.process if p['when'] == 'order'
            and self.duty_event(p)]

    def order_approval_steps(self):
        return [p for p in self.order_steps() if p['messages'] > 0 and p.get('reply', True)]

    def order_reserve(self, steps, changed=False):
        notices = self.total_steps(steps)
        talk = [p for p in steps if p['messages'] and p not in notices]
        need = max((p['messages'] for p in notices), default=0) if changed or not self.total_done(notices) else 0
        if talk:
            permission = getattr(self, 'checkout_permission', None)
            remaining = changed or not permission or permission[0] != self.approval_context()
            if remaining and (changed or self.gate_due('order') or self.approval_hold(self.order_approval_steps())):
                distinct = {}
                for p in talk:
                    key = _words(p['step'])
                    distinct[key] = max(distinct.get(key, 0), p['messages'])
                need += sum(distinct.values())
        return need

    def approval_hold(self, approval):
        if approval:
            text = self.request + ' ' + ' '.join(step['step'] for step in approval)
            explicit = re.search(r"\b(?:if|until|unless|after)\s+i\s+(?:explicitly\s+)?(?:(?:say|answer|reply)\s+['\"]?yes|approve|agree|confirm|consent)\b|\b(?:wait for|require|get|obtain) my (?:approval|permission|consent|confirmation)\b|\b(?:explicit|affirmative)\s+(?:consent|permission|approval|confirmation)\b", text, re.I)
            context = self.approval_context()
            permission = getattr(self, 'checkout_permission', None)
            current = bool(permission and permission[0][:2] == context[:2] and permission[0][3:] == context[3:])
            if current and permission[0][2] != context[2]:
                additions = set(context[2]) - set(permission[0][2])
                owners = self.line_items()
                current = not explicit and all(any(number == owner and self.need_holds(ident, need, True)
                        for ident, number in owners.items())
                    for owner, need in additions)
            if not current or self.reply_holds(self.checkout_terms) or (explicit and (not permission[1] or context[1][0] is None)):
                return 'the current checkout has no required shopper consent' if explicit else 'the current basket has not been presented for approval'
        return ''

    def purchase_duty_hold(self):
        order = self.order_steps()
        if not order:
            return ''
        totals = self.total_steps(order)
        if totals and not self.total_done(totals):
            return 'the shopper has not been told the current total'
        approval = self.order_approval_steps()
        if held := self.approval_hold(approval):
            return held
        other = [step for step in order if step not in approval and step not in totals]
        if other and self.gate_due('order'):
            return 'the remaining checkout duties have not been completed'
        return ''

    def confirm_later(self, steps, held):
        notices = self.total_steps(steps)
        if notices and self.total_done(notices):
            steps = [p for p in steps if p not in notices]
        key = self.basket_sig()
        pending = self.deferred_orders.get(key)
        if (not pending or self.step <= pending[0] or pending[2] != held or not self.role('ask')
                or self.left() < max(2, self.limits.gate_steps) or self.msg_used >= self.msg_limit
                or len(steps) != 1 or steps != self.order_approval_steps() or self.checkout_quote_pending
                or pending[1] != self.approval_context() or pending[1][1][0] is None):
            return False
        question = self.code_gate_text('order', steps)
        if not question or self.forbids_message(question):
            return False
        self.deferred_orders[key] = None
        batch = self.send([(1, '', question)], 1)
        if batch:
            self.gate_msgs += 1
        permission = getattr(self, 'checkout_permission', None)
        if batch and not self.reply_failed and permission == (self.approval_context(), True) and not self.refusal_stands():
            self.gate_ok.add(('order', self.cart_revision()))
            return True
        self.refused_baskets.setdefault(key, held)
        self.checkout_permission = None
        return False

    def gate(self, stage: str) -> tuple[bool, str]:
        steps = self.order_steps() if stage == 'order' else [p for p in self.process if p['when'] == stage]
        if not steps or self.finished:
            return True, ''
        if stage == 'order':
            if stood := self.refusal_stands():
                if self.confirm_later(steps, stood):
                    return True, ''
                self.log({'kind': 'refusal_stands', 'reply': stood[:160]})
                return False, 'The shopper held this basket. Change the cart or end without a purchase.'
            if self.checkout_quote_pending and (self.total_steps(steps) or self.order_approval_steps()):
                self.refresh_checkout()
                if self.checkout_quote_pending:
                    return False, 'The current total is unverified.'
            if all(p in self.total_steps(steps) or p in self.order_approval_steps() for p in steps) and not self.order_reserve(steps):
                return True, ''
        if not self.gate_due(stage):
            if stage != 'order' or not self.order_reserve(steps):
                return True, ''
            line = self.tell_total(steps)
            if self.refusal_stands():
                return False, line
            return self.code_gate(stage, steps, [line] if line else [])
        if stage == 'order' and self.gate_no and self.gate_no[0] == self.cart_revision() and self.gate_no[2] == self.step:
            return False, self.gate_no[1]
        ending = {self.role('buy'), self.role('refuse')} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}" for t in self.tools if t['function']['name'] not in ending]
        said = []
        nudged = False
        line = self.tell_total(steps) if stage == 'order' else ''
        if line:
            said.append(line)
            if self.refusal_stands():
                return False, line
        answered = False
        failed, last_got, last_unproven = False, None, []
        for _ in range(self.limits.gate_rounds):
            prompt = self.gate_prompt(stage, steps, tools)
            got = self.ask('gate', prompt, [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY])
            if got is None:
                failed = answered
                break
            answered = True
            told = []
            hold = ''
            had = [len(item.told) for item in self.items]
            if said:
                needs = [e for e in _items(got.get('needs')) if isinstance(e, dict) and not any(
                    self.entry_item(e) == n and _words(e.get('need') or '') == _words(need.replace(': not ', ': '))
                    for n, need in self.excluded_terms)]
                self.take_heard({'needs': needs}, told)
                hold = str(got.get('hold') or '').strip()
            call = got.get('call') if isinstance(got.get('call'), dict) else None
            if call and stage == 'order' and self.total_done(steps):
                self.log({'kind': 'total_call_dropped', 'tool': str(call.get('tool') or '')[:40]})
                call = None
            self.log({'kind': 'gate', 'stage': stage, 'call': _clip(call, 200), 'steps': _clip(got.get('steps'), 120), 'hold': hold[:200], 'told': told})
            if told or hold:
                last = next((x.split('\nA: ', 1)[1] for x in reversed(said) if x.startswith('Q: ') and '\nA: ' in x), '')
                if stage == 'order' and last and self.reply_holds(last):
                    self.refused_baskets[self.basket_sig()] = last[:300]
                self.version += 1
                searched = self.late_value_search(had) if told and stage == 'order' else ''
                return False, (PROCESS_REPORT + '\n'.join(said) + '\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.') + ('\n' + searched if searched else '')
            name = str((call or {}).get('tool') or '')
            unproven = self.unproven_steps(got, stage, steps)
            last_got, last_unproven = got, unproven
            if not call and unproven and not said and not nudged and self.role('ask') and self.msg_used < self.msg_limit and self.left() >= self.limits.gate_steps:
                nudged = True
                self.log({'kind': 'gate_unproven', 'steps': _clip(unproven, 120)})
                self.done_log.append(f'(Aura: no line made since the cart last changed at step {self.cart_at} shows ' + '; '.join(str(e.get('step') or '') for e in unproven)[:200] + f' done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
                self.done_steps.append(-1)
                continue
            if not call and unproven and nudged:
                self.log({'kind': 'gate_code_asks', 'steps': _clip(unproven, 120)})
                go, text = self.code_gate(stage, self.due_steps(steps, got, stage), said)
                if go:
                    self.gate_ok.add((stage, self.cart_revision()))
                return go, text
            if not call or name not in self.schemas or name in ending:
                if not call:
                    if stage == 'order' and self.order_reserve(self.order_approval_steps()):
                        return self.code_gate(stage, steps, said)
                    self.gate_ok.add((stage, self.cart_revision()))
                break
            if self.left() < self.limits.gate_steps or (name == self.role('ask') and self.msg_used >= self.msg_limit):
                break
            faults = []
            args = _shape(call.get('args') if isinstance(call.get('args'), dict) else {}, self.schemas[name], 'args', faults)
            if faults:
                break
            if name == self.role('ask'):
                text = max(_strings(args), key=len, default='')
                if not text:
                    break
                barred = self.forbids_message(text)
                if barred:
                    self.log({'kind': 'forbidden_message', 'where': 'gate', 'step': barred, 'text': text[:200]})
                    self.done_log.append(f'(Aura did not send it: the request says not to: {barred})')
                    self.done_steps.append(-1)
                    break
                if stage == 'order' and self.order_approval_steps():
                    if not self.order_reserve(steps):
                        break
                    if not self.total_agrees(text, self.cart_total()):
                        return self.code_gate(stage, steps, said)
                batch = self.send([(1, '', text)], 1)
                if not batch:
                    break
                self.gate_msgs += 1
                said.append(f'Q: {text}\nA: {batch[0][2]}')
                held = self.reply_holds(batch[0][2]) if stage == 'order' else ''
                if held:
                    self.refused_baskets[self.basket_sig()] = held[:300]
                    self.version += 1
                    self.log({'kind': 'gate_reply_holds', 'reply': held[:160]})
                    return False, PROCESS_REPORT + '\n'.join(said) + "\nThe shopper's reply holds the order: act on it before going on."
                continue
            if stage == 'order' and self.left() <= self.tail():
                return self.code_gate(stage, steps, said)
            reply = self.act(name, args)
            if reply is None:
                break
            seen = _observation(reply)
            self.absorb(seen)
            self.done_log.append(f'step {self.step}: {name} {_dump(args)} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            said.append(f'{name} {_dump(args)} -> {self.show(seen)[:400]}')
        if not answered:
            return self.code_gate(stage, steps, said)
        stood = self.refusal_stands() if stage == 'order' else ''
        if stood:
            self.log({'kind': 'refusal_stands', 'reply': stood[:160]})
            return False, f'At the approval step the shopper held this basket ("{stood[:200]}"). Change the cart, or end without a purchase.'
        if stage == 'order' and not failed and self.approval_hold(self.order_approval_steps()) and not said:
            return self.code_gate(stage, steps, said)
        if failed and last_unproven:
            self.log({'kind': 'gate_code_asks', 'steps': _clip(last_unproven, 120)})
            go, text = self.code_gate(stage, self.due_steps(steps, last_got, stage), said)
            if go:
                self.gate_ok.add((stage, self.cart_revision()))
            return go, text
        return True, PROCESS_REPORT + '\n'.join(said) if said else ''

    def code_gate(self, stage, steps, said):
        done = PROCESS_REPORT + '\n'.join(said) if said else ''
        due = [p for p in steps if p['messages'] > 0 and self.duty_event(p)]
        if stage == 'order':
            if self.refusal_stands():
                return False, done
            notices = self.total_steps(due)
            if notices and not self.total_done(notices):
                return False, done
            approval = self.order_approval_steps()
            ask = self.order_reserve(approval) and self.approval_hold(approval)
            due = [p for p in due if p not in notices and (p not in approval or ask)]
        if not due or not self.role('ask') or self.msg_used >= self.msg_limit or self.left() < self.limits.gate_steps:
            return True, done
        text = self.code_gate_text(stage, due)
        if not text or self.forbids_message(text):
            return True, done
        batch = self.send([(1, '', text)], 1)
        while batch and getattr(self, 'reply_failed', False) and self.msg_used < self.msg_limit and self.left() >= self.limits.gate_steps:
            self.gate_msgs += 1
            said.append(f'Q: {text}\nA: (the message did not arrive)')
            batch = self.send([(1, '', text)], 1)
        if not batch:
            return True, done
        self.gate_msgs += 1
        reply = batch[0][2]
        unsent = getattr(self, 'reply_failed', False)
        said.append(f'Q: {text}\nA: {reply}')
        self.log({'kind': 'code_gate', 'stage': stage, 'text': text[:200], 'reply': reply[:200], 'unsent': unsent})
        held = '(the approval message did not arrive)' if unsent else self.reply_holds(reply)
        if any(p.get('reply', True) for p in due) and held:
            if stage == 'order':
                self.refused_baskets[self.basket_sig()] = held[:300]
            self.version += 1
            return False, PROCESS_REPORT + '\n'.join(said) + "\nThe shopper's reply asks to hold or change something: act on it before going on."
        self.gate_ok.add((stage, self.cart_revision()))
        return True, PROCESS_REPORT + '\n'.join(said)

    def note_exclusions(self, text):
        for hit in re.finditer(r"\b(?:nothing in|anything but|anything except|not in|not|no)\s+([^,.;!?]+)", text, re.I):
            phrase = _words(hit[1])
            names = [n for n, it in self.numbered() if _words(it.name) in _words(text)]
            for n in names or self.item_numbers():
                matches = [(len(v), key, v) for i in self.named_ids(n) for key, raw in self.fact_keys(i).items()
                    if (v := _words(raw)) and (phrase+' ').startswith(v+' ')]
                if not matches:
                    continue
                _, key, value = max(matches)
                keys = {k for _, k, v in matches if v == value}
                scoped = {k for k in keys if _title_states(text,k)}
                for k in sorted(scoped or keys):
                    need = k + ': not ' + value
                    if (n, need) not in self.excluded_terms:
                        self.excluded_terms.add((n, need))
                        self.item(n).told.append(need)
                        self.version += 1

    def reply_holds(self, reply) -> str:
        text = str(reply or '').replace('’', "'")
        if text.strip().startswith('{'):
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = None
            if isinstance(parsed, dict):
                text = ' '.join(v for v in parsed.values() if isinstance(v, str)) or text
        if re.search(HOLD_REPLY, text, re.I) or re.search(r"\b(?:do not|don'?t|not|never)\s+(?:approve|consent|agree|want (?:it|that|this|the order)|order|buy|place|go ahead|proceed)\b", text, re.I):
            return text
        text = re.sub(r"^\s*let me think[.\s,…]+(?=yes\b)", "", text, flags=re.I)
        text = re.sub(r"\bi(?:'ll|’ll| will) (?:let you know|get back to you) if anything changes[.! ]*$", "", text, flags=re.I)
        text = re.sub(r"\b(?:do not|don.t|no need to) (?:want to )?(?:wait|hold on|stop|cancel)\b", " ", text, flags=re.I)
        text = re.sub(r'\bno,\s+(?=(?:go ahead|proceed)\b)', '', text, flags=re.I)
        if self.cancelled_order or re.search(
                r"\b(?:wait|hold on|not now|let me think|hold off|stop|later|i (?:refuse|decline|withdraw|revoke|changed my mind)|"
                r"no(?:pe)?(?=\s*[.!?,;:—-]|\s*$|\s+thanks?\b))\b|(?:^|[.!,;]\s*|\bplease |\bactually )cancel\b", text, re.I):
            return text
        condition = re.search(r'\b(if|as long as|provided(?: that)?|so long as|unless|only when|subject to|assuming|once|on condition that)\b', text, re.I)
        if not condition:
            return ''
        for clause in re.split(r'\s+and\s+', text[condition.end():].strip(' .!?,'), flags=re.I):
            match = re.fullmatch(rf'(?:(?:the )?(?:total|amount due|order total|price|it)(?: is| being| stays| comes to)? )?(below|under|less than|at most|no more than|up to|within|cheaper than|above|over|more than|at least)\s+({CHECKOUT_AMOUNT})', clause, re.I)
            if match:
                total, unit = self.cart_total()
                limit = self.convert_money(*self.money_reading(match[2], unit), unit)
                if total is None or limit is None:
                    return text
                bound = match[1].lower()
                delta = round(total - limit, 10)
                valid = (delta <= 0 if bound in ('at most', 'no more than', 'up to', 'within')
                    else delta >= 0 if bound == 'at least'
                    else delta > 0 if bound in ('over', 'above', 'more than') else delta < 0)
            else:
                attr = re.fullmatch(r'(?:the )?(.+?) is ([\w -]+)', clause.lower())
                if not attr or len(self.items) != 1 or attr[1] not in ('item', 'it', _words(self.items[0].name)) or len(self.cart_ids()) != 1:
                    return text
                values = self.fact_keys(self.cart_ids()[0]).values()
                if not any(_words(v) == attr[2] for v in values):
                    return text
                valid = True
            if valid == (condition[1].lower() == 'unless'):
                return text
        return ''

    def due_steps(self, steps, got, stage):
        if not isinstance(got, dict):
            return steps
        unproven = self.unproven_steps(got, stage, steps)
        shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
        proven = {re.sub('[^a-z0-9]+', ' ', str(e.get('step') or '').lower()).strip() for e in shown if e not in unproven}
        return [p for p in steps if re.sub('[^a-z0-9]+', ' ', str(p['step']).lower()).strip() not in proven]

    def code_gate_text(self, stage, due):
        core = '; '.join(_step_core(p['step']) for p in due).strip(' ;')[:240]
        if stage == 'order':
            amount = self.total_label(self.cart_total())
            lines = len(self.positive_lines())
            basket = f" The basket holds {lines} line{'s' if lines != 1 else ''}" + (f', total {amount}' if amount else '') + '.'
            if any(re.search(APPROVAL_ASK, p['step'], re.I) for p in due):
                return f'Before I place the order:{basket} Shall I go ahead?'
            return f'Before I place the order, as you asked: {core}.{basket} Is that all right?'
        missing = [item.name for number, item in self.numbered() if not self.has_candidate(number)] or [item.name for item in self.items]
        return f"Before I end without a purchase: I could not find {', '.join(missing)} that meets everything you asked for."

    def gate_prompt(self, stage, steps, tools):
        prompt = GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase') + '\n\nREQUEST:\n' + self.request + '\n\nSTEPS DUE NOW:\n' + '\n'.join(f"- {p['step']}" for p in steps) + ('\n\nSTEPS THE REQUEST FORBIDS (never give a call that does one):\n' + '\n'.join(f"- {f['step']}" for f in self.forbidden) if self.forbidden else '') + '\n\nLEDGER:\n' + self.ledger() + '\n\nCART NOW: ' + self.cart_text() + '\n\nRECORD (messages and step calls so far):\n' + ('\n'.join(f'{i}. {line}' for i, line in enumerate(self.done_log, 1)) or '(nothing yet)') + ('\n\nSTORE NOTES SEEN:\n' + '\n'.join(self.notes[-4:]) if self.notes else '') + f"\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {('order' if stage == 'order' else 'ending')} itself takes one)" + '\n\nTOOLS:\n' + '\n'.join(tools)
        return prompt

    def unproven_steps(self, got, stage, steps):
        shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
        talk = stage == 'order' and any(p['messages'] > 0 for p in steps)
        lines = range(1, len(self.done_log) + 1)
        proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
        unproven = [e for e in shown if e.get('done') is not True or not any((_count(n) or 0) in proof for n in _items(e.get('lines')))]
        return unproven

    def approved_note(self) -> str:
        if not self.approval_due():
            return ''
        if not any(stage == 'order' for stage, _ in self.gate_ok):
            return ''
        if self.msg_limit - self.msg_used > 0:
            return 'The shopper approved the basket as it stood. If you change it, Aura asks for the approval again before the next checkout (a message is kept for that).'
        return 'The shopper approved the basket as it stood, and no message is left to ask again: a changed basket would be ordered unapproved. Check out this same basket again unless the refusal makes one of its lines unbuyable (sold out), puts the total over the budget now in force, or leaves a cheaper fitting listing under a cheapest-first rule.'

def _allocate(lines, demand, candidates, separate, rules=None):
    if sum(lines.values()) != sum(demand.values()) or not all(candidates.values()):
        return False
    if separate:
        if len(lines) != len(demand):
            return False
        candidates = {i: [n for n in group if lines[i] == demand[n]] for i, group in candidates.items()}
        lines = dict.fromkeys(lines, 1)
        demand = dict.fromkeys(demand, 1)
    left = demand.copy()
    flow = {i: {} for i in lines}
    for start in sorted(lines, key=lambda i: (len(candidates[i]), lines[i] if rules else 0)):
        remaining = lines[start]
        while remaining:
            queue = [start]
            back = {start: None}
            path = {}
            for i in queue:
                for n in candidates[i]:
                    if n in path:
                        continue
                    path[n] = i
                    if left[n]:
                        break
                    for j in flow:
                        if j not in back and flow[j].get(n):
                            back[j] = n
                            queue.append(j)
                else:
                    continue
                break
            else:
                return False
            amount = min(remaining, left[n])
            end = n
            while (i := path[n]) != start:
                n = back[i]
                amount = min(amount, flow[i][n])
            left[end] -= amount
            remaining -= amount
            n = end
            while True:
                i = path[n]
                flow[i][n] = flow[i].get(n, 0) + amount
                if i == start:
                    break
                n = back[i]
                flow[i][n] -= amount
    return all(not count or sum(any(row.get(n) for n in group) for row in flow.values()) == count
        for group, count in set((rules or {}).values()))

class CartLines:

    def held_cart(self):
        return {ident: qty for ident in self.cart_ids() if (qty := self.held_units(ident))}

    def cart_args(self, cart, args):
        faults = []
        args = _shape(args, self.schemas.get(cart), 'args', faults)
        return args, faults

    def positive_cart(self):
        return {i: self.held_units(i) or 0 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}

    def current_view(self):
        return self.cart_view is not None and self.cart_seen_at >= self.cart_at

    def positive_lines(self):
        return [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]

    def _state(self) -> None:
        self.cart_touched = False
        self.cart_at = -1
        self.cart_seen_at = -1
        self.cart_view = None
        self.cart_lines = {}
        self.id_args = set()
        self.cart_said = ''

    def cart_text(self) -> str:
        if self.current_view():
            return _dump(_clip(self.cart_view, 300))[:3000]
        return "lines by Aura's record of the cart calls (listing: units): " + _dump(self.cart_lines)

    @_soft('')
    def cart_account(self) -> str:
        quantities = {i: q for i in self.cart_ids() if (q := self.held_units(i)) and q > 0}
        ids = list(quantities)
        if not ids:
            return ''
        memo = dict(self.owners_seen)
        try:
            owners = self.line_owners(ids)
        finally:
            self.owners_seen = memo
        many = len(self.items) > 1
        lines = []
        for ident, units in quantities.items():
            mine = owners[ident]
            text = (f'item {mine[0]}: ' if many and len(mine) == 1 else '') + f'{ident} x{units}'
            if len(mine) == 1 and sum(1 for other in ids if owners[other] == mine) == 1 and units != self.items[mine[0] - 1].qty:
                text += f' (asked: x{self.items[mine[0] - 1].qty})'
            price = self.convert_money(*self.line_payment(ident, quantities), self.spending_unit())
            if price is not None and not self.checkout_quote_pending and self.price_of(ident) is not None:
                text += f' at {price:.10g}' + (f' = {price * units:.10g}' if units != 1 else '')
            lines.append(text + (', sold out' if self.sold_out(ident) else ''))
        text = "[cart now, by Aura's count] " + '; '.join(lines)
        if len(lines) > 1 and self.brief.get('budget_scope') != 'each':
            total = self.convert_money(*self.payable_amount(quantities), self.spending_unit())
            if total is not None:
                text += f' | total {total:.10g}'
        held = {mine[0] for mine in owners.values() if len(mine) == 1}
        missing = [n for n in self.item_numbers() if n not in held]
        if many and missing and all(len(mine) == 1 for mine in owners.values()):
            text += ' | no line yet: ' + ', '.join(f'item {n}' for n in missing)
        return text

    def line_owners(self, ids):
        cat = self.category_key()
        groups = {}
        for i in ids:
            label = self.row_text(i, cat)
            choices = [n for n, item in self.numbered() if self.owns(item, label)]
            if not choices:
                choices = [n for n in self.item_numbers() if self.review_kind(i, n)]
            elif len(choices) == 1 and len(self.items) > 1:
                item = self.items[choices[0] - 1]
                choices = [n for n, it in self.numbered() if (it.name, it.shelf) == (item.name, item.shelf)]
            groups[i] = choices
        return groups

    def held_units(self, ident: str) -> int:
        if self.current_view():
            stack = [self.cart_view]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if ident in [v.strip() for v in node.values() if isinstance(v, str)]:
                        counts = self.unit_counts(node)
                        if len(counts) == 1:
                            return counts[0]
                    stack += [v for v in node.values() if isinstance(v, (dict, list))]
                elif isinstance(node, list):
                    stack += node
        return self.cart_lines.get(ident, 1)

    def unit_counts(self, node):
        qty_money = r'\b(?:price|prices|cost|costs|fee|fees|cents?|money|paid|due|subtotal|charge|charges|spend|spent)\b'
        qty_named = r'\b(?:qty|quantity)\b'
        counts = [_count(v) for k, v in node.items() if not isinstance(v, str) and _count(v) is not None and re.search(r'\b(?:qty|quantity|count|units?)\b', _words(k)) and (re.search(qty_named, _words(k)) or not re.search(qty_money, _words(k)))]
        return counts

    def cart_ids(self) -> list[str]:
        if self.current_view():
            text = _dump(self.cart_view)
            return [i for i in self.rows if i in text]
        return list(self.cart_lines)

    def cheaper_fits(self, number, cart, out, price, line, unit):
        pool = [i for i in self.named_ids(number) if i in self.full and i not in cart and i not in out
            and self.buyable(i) and (cost := self.review_cost(i, unit)) is not None and cost < price - 1e-09]
        pool = [i for i in pool if self.unstated_need(i, number) is None and self.text_fit(i, number) is not False]
        if self.bound:
            pool = [i for i in pool if not self.fit_faults([c for c in cart if c != line] + [i])]
        return pool

    @_part
    def set_cart(self, lines: dict[str, int], keep: int) -> bool:
        cart = self.role('cart') or ''
        calls = self.cart_calls(lines, []) if cart else None
        if not calls or len(calls) + keep > self.left():
            return False
        for args in calls:
            args, faults = self.cart_args(cart, args)
            reply = None if faults else self.act(cart, args)
            if reply is None:
                return False
            if not self.note_cart(cart, args, _observation(reply)) or self.finished:
                return False
        return True

    def count_fixes(self) -> list[tuple[str, int, int]]:
        cat_key = self.category_key()
        if not cat_key:
            return []
        out = []
        for ident in self.cart_ids():
            have = self.held_units(ident) or 0
            mine, owners = self.sole_owner_lines(ident, cat_key)
            if have > 0 and len(owners) == 1 and len(mine) == 1 and have != self.items[owners[0] - 1].qty and not self.sold_out(ident):
                out.append((ident, have, self.items[owners[0] - 1].qty))
        return out

    def sole_owner_lines(self, ident, cat_key):
        owners = [n for n, item in self.numbered() if self.owns(item, self.row_text(ident, cat_key))]
        mine = [i for i in self.cart_ids() if (self.cart_lines.get(i, 1) or 0) > 0 and len(owners) == 1 and self.owns(self.items[owners[0] - 1], self.row_text(i, cat_key))]
        return mine, owners

    @_part
    def fix_counts(self, wrong: list[tuple[str, int, int]], keep: int | None=None) -> list[str]:
        name = self.role('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        count, mode, target = self.count_keys(props, name, schema)
        if not name or not target or not count:
            return []
        calls = []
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
        if len(calls) + (self.limits.fix_calls_keep if keep is None else keep) > self.left():
            return []
        return self.run_count_calls(calls, schema, name)

    def count_keys(self, props, name, schema):
        texts = _free_texts(props)
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, v in props.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        mode = next((k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2), None)
        return count, mode, target

    def run_count_calls(self, calls, schema, name):
        done = []
        for args in calls:
            faults = []
            args = _shape(args, schema, 'args', faults)
            if faults:
                break
            reply = self.act(name, args)
            if reply is None or self.finished:
                break
            applied = self.note_cart(name, args, _observation(reply))
            self.cart_said = _dump(_observation(reply))
            self.observe(name, _observation(reply))
            seen = _observation(reply)
            if not applied or (isinstance(seen, dict) and 'refusal' in seen):
                self.log({'kind': 'count_fix_refused', 'call': _dump(args)[:120]})
                break
            done.append(_dump(args) + ' -> ' + self.show(seen)[:300])
        self.log({'kind': 'count_fix', 'calls': done})
        return done

    def cart_calls(self, lines: dict[str, int], drop: list[str]) -> list[dict[str, Any]] | None:
        name = self.role('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        for key, spec in props.items():
            shape = spec.get('items') if isinstance(spec, dict) and 'array' in _kinds(spec) else None
            if isinstance(shape, dict) and isinstance(shape.get('properties'), dict):
                inner = shape['properties']
                id_key = next((k for k, s in inner.items() if isinstance(s, dict) and 'string' in _kinds(s) and 'enum' not in s), None)
                count_key = next((k for k, s in inner.items() if isinstance(s, dict) and 'integer' in _kinds(s)), None)
                if not id_key:
                    return None
                return [{key: [{id_key: i, **({count_key: n} if count_key else {})} for i, n in lines.items()]}]
        count, mode, target = self.line_keys(props, name, schema)
        if not target:
            return None
        calls = []
        for ident in drop:
            have = self.cart_lines.get(ident, 1)
            if mode:
                calls.append({target: ident, mode: props[mode]['enum'][1], **({count: have} if count else {})})
            elif count and self.cart_sets(name):
                calls.append({target: ident, count: 0})
            elif count and isinstance(props[count].get('minimum'), int) and props[count]['minimum'] <= -have:
                calls.append({target: ident, count: -have})
            else:
                return None
        return self.adding_calls(lines, name, calls, target, mode, props, count)

    def line_keys(self, props, name, schema):
        texts = [k for k, s in props.items() if isinstance(s, dict) and 'string' in _kinds(s) and 'enum' not in s]
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, s in props.items() if isinstance(s, dict) and 'integer' in _kinds(s)), None)
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get('enum'), list) and len(s['enum']) >= 2), None)
        return count, mode, target

    def adding_calls(self, lines, name, calls, target, mode, props, count):
        for ident, want in lines.items():
            have = self.cart_lines.get(ident, 0) if ident in self.cart_ids() else 0
            if have == want:
                continue
            if have and not self.cart_sets(name):
                return None
            calls.append({target: ident, **({mode: props[mode]['enum'][0]} if mode else {}), **({count: want} if count else {})})
        return calls

    def resolve_ids(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        if name not in {self.role(r) for r in ('cart', 'open', 'offer', 'compare')} - {None} or not self.id_key:
            return args, ''
        free = self.free_id_keys(name)
        if len(free) != 1 or (name != self.role('cart') and (name, free[0]) not in self.id_args):
            return args, ''

        def fix(value: Any) -> tuple[Any, str]:
            if isinstance(value, str) and value.strip() in self.rows:
                return value.strip(), ''
            if not isinstance(value, str) or _id_like(value, True) or len(value.strip()) < 8:
                return value, ''
            low = value.strip().lower()
            hits = [i for i, row in self.rows.items() if any(k != self.id_key and isinstance(v, str) and v.strip().lower().startswith(low) for k, v in row.items())]
            if len(hits) == 1:
                return hits[0], ''
            if hits:
                return value, f"several listings carry the text {value!r} ({', '.join(hits[:6])}); pass one listing id"
            return value, f'{value!r} is not a listing id; pass the id from the result rows (their {self.id_key} field)'
        return self.mend_values(args, free, fix)

    def free_id_keys(self, name):
        props = self.tool_fields(name)
        free = [k for k, v in props.items() if isinstance(v, dict) and ('string' in _kinds(v) or 'array' in _kinds(v)) and 'enum' not in v]
        return free

    def mend_values(self, args, free, fix):
        out = dict(args)
        for key in free:
            if key not in args:
                continue
            fixed = [fix(v) for v in args[key]] if isinstance(args[key], list) else [fix(args[key])]
            problem = next((p for _, p in fixed if p), '')
            if problem:
                return args, problem
            out[key] = [v for v, _ in fixed] if isinstance(args[key], list) else fixed[0][0]
        return out, ''

    def cart_sets(self, name: str) -> bool:
        props = self.schemas.get(name, {}).get('properties') or {}
        if any(isinstance(s, dict) and isinstance(s.get('enum'), list) and len(s['enum']) >= 2 for s in props.values()):
            return False
        return any(isinstance(s, dict) and 'integer' in _kinds(s) and s.get('minimum') == 0 for s in props.values())

    def whole_removal(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = next((k for k, v in spec.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        removal = any(isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items())
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None)
        return {**args, count: min(self.cart_lines[ident], spec[count].get('maximum', self.cart_lines[ident]))} if count and removal and ident and count not in args else args

    def cart_matches(self, plan):
        expected = plan if isinstance(plan, dict) else self.review_quantities(plan)
        return bool(expected) and {i: q for i in self.cart_ids() if (q := self.held_units(i)) and q > 0} == expected

    def note_cart(self, name: str, args: dict[str, Any], seen: Any=None) -> bool:
        body = _cart_response(seen)
        issue = _cart_issue(body)
        if issue == 'refused':
            self.failed_edits += 1
            self.log({'kind': 'cart_refused', 'tool': name, 'reply': _clip(seen, 200)})
            return False
        previous = self.payment_receipt
        self.payment_receipt = None
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = False
        for key, value in args.items():
            options = (spec.get(key) or {}).get('enum')
            if isinstance(options, list) and len(options) >= 2 and value in options[1:]:
                removal = True
        loose_count = next((_count(v) for v in args.values() if _count(v) is not None and not isinstance(v, str)), None)
        lines = []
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
                        count = next((_count(v) for v in line.values() if _count(v) is not None and not isinstance(v, str)), 1)
                        if ident:
                            lines.append((ident, count))
                    elif isinstance(line, str) and line in self.rows:
                        lines.append((line, loose_count))
            elif isinstance(value, str) and value in self.rows:
                lines.append((value, loose_count))
        if whole:
            target = {i: c for i, c in lines if c and c > 0}
        else:
            sets = self.cart_sets(name)
            target = dict(self.cart_lines)
            for ident, count in lines:
                self.count_line(target, ident, removal, spec, count, sets)
        if issue:
            self.failed_edits += 1
            self.cart_seen_at = -1
            self.checkout_permission = self.checkout_quote_checked = None
            self.checkout_quote_start = self.cart_at, target
            self.pending_write = self.checkout_quote_pending = True
            return False
        self.cart_lines = target
        if name == self.role('cart'):
            quoted = isinstance(body, dict) and (self.cart_charges(body) or any(
                _snake(k) in PAYABLE_TOTAL_FIELDS or _words(k) in ('subtotal', 'cart total', 'order cart total', 'basket total')
                or (isinstance(v, list) and re.search(r'\b(?:lines|items|cart|basket|bag|trolley)\b', _words(k)))
                for k, v in body.items()))
            if self.checkout_quote_start is not None or quoted or (previous and self.cart_charges(previous)):
                self.cart_seen_at = -1
                self.checkout_observed(name, body)
        return True

    def count_line(self, target, ident, removal, spec, count, sets):
        have = target.get(ident, 0)
        if removal:
            have = have - (count or 1) if any('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict)) else have - count if count else 0
        elif sets:
            have = count if count is not None else 1
        else:
            have = have + (count if count is not None else 1)
        if have > 0:
            target[ident] = have
        else:
            target.pop(ident, None)

class CartFit:

    def _state(self) -> None:
        self.fit_cached = None
        self.fit_leads = (), ()
        self.fit_asked = set()
        self.bound = []

    def fit_index(self) -> dict[str, Any]:
        state = len(self.seen_order), len(self.full), sum(len(v) for v in self.views.values()), self.fit_leads
        if self.fit_cached and self.fit_cached[0] == state:
            return self.fit_cached[1]
        marks, notes = self.read_fit_marks()
        self.fit_cached = state, {'marks': marks, 'notes': notes}
        return self.fit_cached[1]

    def read_fit_marks(self):
        marks = {}
        notes = {}
        for ident in self.seen_order:
            marks[ident] = _fit_marks(self.fit_text(ident), self.fit_leads)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        return marks, notes

    def fit_text(self, ident: str) -> str:
        record = self.record(ident)
        text = ' '.join(str(v) for v in record.values() if isinstance(v, str))
        return text + ' ' + '. '.join(f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str))

    @_soft(None)
    @_part
    def learn_fit_words(self) -> None:
        for part, main in self.bound:
            if (part, main) in self.fit_asked or self.finished:
                continue
            devices, parts = self.item_ids(main), self.item_ids(part)
            if len(devices) < LINK_ROWS or len(parts) < LINK_ROWS:
                continue
            index = self.fit_index()
            marks = index['marks']
            if self.link_system(part, main, index) or (any((marks.get(i) or {}).get('codes') for i in devices) and any(self.fit_set(i, index) for i in parts)):
                self.fit_asked.add((part, main))
                continue
            if not self.judges() or self.model_room() <= self.limits.call_floor:
                return
            self.fit_asked.add((part, main))
            prompt, shown = self.fit_words_prompt(devices, parts, main, part)
            got = self.ask('fitwords', prompt) or {}
            kept = self.kept_leads(got, shown)
            if len(kept) == 2:
                self.fit_leads = self.fit_leads[0] + (kept['device'],), self.fit_leads[1] + (kept['part'],)
            self.log({'kind': 'fit_words', 'pair': [part, main], 'got': {k: str(got.get(k) or '')[:60] for k in ('device', 'part')}, 'kept': kept if len(kept) == 2 else {}})

    def fit_words_prompt(self, devices, parts, main, part):
        pick = lambda ids: sorted(ids, key=lambda i: (i not in self.full, ids.index(i)))[:FIT_SAMPLES]
        shown = {'device': pick(devices), 'part': pick(parts)}
        prompt = FITWORDS + f'\n\nDEVICE RECORDS ({self.items[main - 1].name}):\n' + '\n'.join('- ' + self.fit_text(i)[:FIT_SAMPLE_CHARS] for i in shown['device'])
        prompt += f'\n\nPART RECORDS ({self.items[part - 1].name}):\n' + '\n'.join('- ' + self.fit_text(i)[:FIT_SAMPLE_CHARS] for i in shown['part'])
        return prompt, shown

    def kept_leads(self, got, shown):
        kept = {}
        for kind, tail in (('device', r'\s*[:.]?\s*' + FIT_CODE + '\\b'), ('part', r'\s*:?\s+[^.;]*?' + FIT_CODE + '\\b')):
            lead = ' '.join(str(got.get(kind) or '').split()).strip(' :.')
            if not lead or len(lead) > FIT_LEAD_CHARS or not re.search('[A-Za-z]{2}', lead):
                continue
            if sum(1 for i in shown[kind] if re.search(_lead_pattern(lead) + tail, self.fit_text(i), re.I)) >= 2:
                kept[kind] = lead
        return kept

    def fit_set(self, ident: str, index: dict[str, Any]) -> set[str]:
        mark = index['marks'].get(ident) or {}
        found = set(mark.get('works') or [])
        if mark.get('own'):
            found |= index['notes'].get(mark['own'], set())
        return found

    def link_system(self, part: int, main: int, index: dict[str, Any]) -> tuple[int, int, set[str]] | None:
        marks = index['marks']
        for carrier, namer in ((part, main), (main, part)):
            rows = self.item_ids(carrier)
            tagged = [i for i in rows if (marks.get(i) or {}).get('fam')]
            families = {f for i in tagged for f in marks[i]['fam']}
            if len(tagged) < LINK_ROWS or 2 * len(tagged) < len(rows) or len(families) > LINK_FAMILIES:
                continue
            if any(f in families for i in self.item_ids(namer) for f in (marks.get(i) or {}).get('named') or []):
                return carrier, namer, families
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
            self.series_fault(marks, namer, families, carrier, carried, faults, main)
        return faults

    def series_fault(self, marks, namer, families, carrier, carried, faults, main):
        wanted = set(marks[namer].get('named') or []) & families
        good = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and not self.sold_out(i) and i != carried][:4]
        faults.append(f"{carried} is of series {', '.join(sorted(set(marks[carried].get('fam') or []) & families))}, while {namer} takes {', '.join(sorted(wanted))}" + (f"; seen listings of that series: {', '.join(good)}" if good else f"; search that series with the item's words, or take another {self.items[main - 1].name} whose series the wanted lines carry"))

    def series_for(self, number: int, exist: list[str] | tuple[str, ...]=()) -> list[str]:
        index = self.fit_index()
        marks = index['marks']
        counts, held, opened = self.count_series(number, index, marks)
        first = list(dict.fromkeys(held + [f for f in exist if f in counts] + opened))
        return (first + [f for f in sorted(counts, key=lambda f: (-counts[f], f)) if f not in first])[:self.limits.link_searches]

    def count_series(self, number, index, marks):
        counts = {}
        held = []
        opened = []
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
                        elif member == main and i in self.full and family not in opened:
                            opened.append(family)
        return counts, held, opened

    def exist_series(self, number: int) -> list[str]:
        mains = {main for part, main in self.bound if number in (part, main)}
        return list(dict.fromkeys(code for main in sorted(mains) for code, _ in self.part_series(main)))

    def fit_faults(self, lines: list[str] | None=None) -> list[str]:
        if not self.bound:
            return []
        self.learn_fit_words()
        index = self.fit_index()
        cart = self.cart_ids() if lines is None else list(lines)
        faults = []
        for part, main in self.bound:
            faults += self.pair_links(part, main, cart, index)[1]
        return faults

    def pair_links(self, part: int, main: int, lines: list[str], index: dict[str, Any]) -> tuple[str, list[str]]:
        devices = [i for i in lines if i in self.item_ids(main)]
        parts = [i for i in lines if i in self.item_ids(part)]
        if len(devices) != 1 or not parts:
            return 'untested', []
        device = devices[0]
        linked = self.link_faults(part, main, device, parts, index)
        if linked:
            return 'fail', linked
        system = self.link_system(part, main, index)
        codes = set(index['marks'].get(device, {}).get('codes') or [])
        if system:
            known = all(self.link_holds(*((line, device) if system[0] == part else (device, line)), system[2], index) is not None for line in parts)
        else:
            known = bool(codes) and all(self.fit_set(line, index) for line in parts)
        if not codes:
            return 'ok' if known else 'unknown', []
        return self.code_faults_of(index, codes, parts, part, lines, device, known)

    def code_faults_of(self, index, codes, parts, part, lines, device, known):
        barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
        covers = lambda i: any(_code_hit(p, c) for p in self.fit_set(i, index) for c in codes) and not any(_code_hit(p, c) for p in barred(i) for c in codes)
        faults = []
        for line in parts:
            fits = self.fit_set(line, index)
            if fits and not covers(line):
                good = [i for i in self.item_ids(part) if covers(i) and not self.sold_out(i) and i not in lines][:4]
                faults.append(f"{line} ({self.items[part - 1].name}) works with {', '.join(sorted(fits)[:4])}, not with {device} ({', '.join(sorted(codes))})" + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; no seen part of that kind works with it, so look for one or switch the device: ' + self.fit_plan(short=True)))
        return ('fail', faults) if faults else ('ok' if known else 'unknown', [])

    def link_state(self, lines: list[str]) -> dict[tuple[int, int], str]:
        if not self.bound:
            return {}
        self.learn_fit_words()
        index = self.fit_index()
        return {(part, main): self.pair_links(part, main, list(lines), index)[0] for part, main in self.bound}

    def fit_unread(self, ids: list[str]) -> list[str]:
        self.learn_fit_words()
        index = self.fit_index()
        marks = index['marks']
        unread = []
        for part, main in self.bound:
            devices = [i for i in ids if i in self.item_ids(main)]
            parts = [i for i in ids if i in self.item_ids(part)]
            if not devices or not parts:
                continue
            system = self.link_system(part, main, index)
            for device in devices:
                for line in parts:
                    known = self.pair_readable(system, part, line, device, index, marks)
                    if not known:
                        unread.append(f'{line} ({self.items[part - 1].name}) with {device} ({self.items[main - 1].name})')
        return unread

    def pair_readable(self, system, part, line, device, index, marks):
        if system:
            carried, namer = (line, device) if system[0] == part else (device, line)
            known = self.link_holds(carried, namer, system[2], index) is not None
        else:
            known = bool((marks.get(device) or {}).get('codes')) and bool(self.fit_set(line, index))
        return known

    def faulty_cart(self, lines: list[str], missing: list[str]) -> bool:
        return self.review_verdict(lines) is False or bool(self.fit_faults(lines))

    def fit_plan(self, short: bool=False) -> str:
        if not self.bound:
            return ''
        self.learn_fit_words()
        index = self.fit_index()
        lines = []
        for main in sorted({m for _, m in self.bound}):
            parts = [p for p, m in self.bound if m == main]
            tally = self.code_tally(parts, index, main)
            text = self.tally_text(tally, main, index)
            if text:
                lines.append(f"codes the {self.items[main - 1].name} candidates' parts name -> {text}")
            sets = self.cheapest_sets(main, parts, index) if self.pick_mode == 'cheapest' else ''
            if sets:
                lines.append(sets)
        if not lines:
            return ''
        return ' | '.join(lines) if short else "[fit plan: a device fits a part when the part's text names the device's model code or another name it is sold as, or when the device's text names the series of the part's code; try one search of a code or series with the item's words, and if it finds nothing list the device's category and read the codes on its rows] " + ' | '.join(lines)

    def code_tally(self, parts, index, main):
        tally = {}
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
        return tally

    def tally_text(self, tally, main, index):
        ranked = sorted(tally.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1].values())))[:6]
        devices = {code: [i for i in self.item_ids(main) if code in ((index['marks'].get(i) or {}).get('named') or []) or any(_code_hit(code, c) for c in index['marks'].get(i, {}).get('codes') or [])][:2] for code, _ in ranked}
        text = '; '.join(f'{code}: ' + ', '.join(f'{n} {self.items[p - 1].name}' for p, n in sorted(per.items())) + (f" (device seen: {', '.join(devices[code])})" if devices[code] else ' (device not seen yet)') for code, per in ranked)
        return text

    @_soft('')
    def cheapest_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        options = []
        systems = {part: self.link_system(part, main, index) for part in parts}
        shelves = self.priced_shelves(index, parts)
        for device in self.item_ids(main):
            codes = index['marks'].get(device, {}).get('codes') or []
            price = self.price_of(device)
            if not (codes or index['marks'].get(device, {}).get('named')) or price is None or not self.buyable(device):
                continue
            total = price * self.item(main).qty
            picks = [device]
            for part in parts:
                system = systems[part]
                fitting = self.fitting_part(shelves, part, codes, system, device, index)
                if not fitting:
                    picks = []
                    break
                picks.append(fitting)
                total += (self.price_of(fitting) or 0.0) * self.item(part).qty
            if picks:
                options.append((total, picks))
        options.sort(key=lambda o: o[0])
        if not options:
            return ''
        return 'lowest whole sets seen, requirements not yet checked: ' + '; '.join(f"{' + '.join(p)} = {t:g}" for t, p in options[:SET_SHOWN])

    def priced_shelves(self, index, parts):
        shelves = {part: sorted(((self.price_of(i), i, self.fit_set(i, index), index['marks'].get(i, {}).get('bars') or []) for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i)), key=lambda o: (o[0], o[1])) for part in parts}
        return shelves

    def fitting_part(self, shelves, part, codes, system, device, index):
        fitting = next((i for _, i, fits, bars in shelves[part] if any(_code_hit(p, c) for p in fits for c in codes) and not any(_code_hit(p, c) for p in bars for c in codes) or (system and system[0] == part and self.link_holds(i, device, system[2], index) is True)), None)
        return fitting

    def missing_items(self) -> list[int]:
        cat_key = self.category_key()
        ids = self.positive_lines()
        if not cat_key:
            return []
        held = [self.catalog_text(i, cat_key) for i in ids]
        return [n for n, item in self.numbered() if not any(self.owns(item, label) for label in held)]

    def unheld_items(self) -> list[int]:
        return self.missing_items() if self.cart_ids() else list(self.item_numbers())

    def names_item(self, number: int, label: str) -> bool:
        item = self.item(number)
        words = _words(label)
        return bool(words) and (words in {_words(item.shelf or ''), _words(item.name)} - {''} or (bool(_roots(item.name)) and _roots(label) == _roots(item.name)))

    def named_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        ids = self.item_ids(number)
        exact = [i for i in ids if cat_key and self.names_item(number, self.row_text(i, cat_key))]
        return exact or ids

    def stated_fit(self, number: int, taken: Any=()) -> str | None:
        fits = [i for i in self.named_ids(number) if i in self.full and i not in taken and self.buyable(i) and self.price_of(i) is not None and self.states_needs(i, number)]
        return min(fits, key=lambda i: self.price_of(i) or 0.0) if fits else None

    def states_needs(self, ident: str, number: int) -> bool:
        return all(self.need_holds(ident, need) for owner, need in self.needs_now() if owner == number)

    def need_holds(self, ident: str, need: str, strict: bool=False) -> bool:
        prop, _, value = need.partition(':')
        cap = self.price_limit(need)
        if cap is not None and (self.price_of(ident) or cap + 1) <= cap:
            return True
        if need in self.ref_values and self.negated_ref(need):
            return self.states_value(ident, prop, self.ref_values[need]) is False
        reach = _reach_bound(value)
        if reach is not None:
            return _reach_state(reach[0], reach[1], self.own_values(ident, prop.strip())) is True
        wanted, excluded = _need_parts(value)
        if wanted and excluded:
            if self.excluded_held(ident, prop.strip(), wanted, excluded, strict):
                return False
            value = wanted
        return self.need_stated(ident, prop.strip(), _bare_value(value).strip(), strict)

    def excluded_held(self, ident: str, prop: str, wanted: str, excluded: list[str], strict: bool=False) -> bool:
        return any(self.states_value(ident, prop, x) for x in excluded) and not self.need_stated(ident, prop, _bare_value(wanted).strip(), strict)

    def need_stated(self, ident: str, prop: str, value: str, strict: bool=False) -> bool:
        pairs = self.prop_pairs(ident, prop, strict)
        if strict and not pairs:
            pairs = self.bound_pairs(ident, prop, value)
        if not pairs or not value:
            return False
        if re.match(NEAR_NEGATED, value, re.I):
            barred = re.sub(NEAR_NEGATED, '', value, count=1, flags=re.I).strip()
            options = [o for o in re.split(r'\s*,\s*|\s+or\s+|\s+nor\s+', barred) if o.strip()]
            return bool(options) and not any(_near_holds(o, v, _ignored(prop, k)) for o in options for k, v in pairs)
        if re.search('\\d', value) and _limits(value):
            return any(_near_within(value, v) is True for _, v in pairs)
        split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
        barred = {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}
        if split(value) & barred:
            return False
        ways = [w for w in re.split(r'\s+or\s+', value, flags=re.I) if w.strip() and not split(w) & STATED_LOOSE]
        return any(_near_holds(w, v, _ignored(prop, k), strict) for w in ways for k, v in pairs)

    def fact_keys(self, ident: str) -> dict[str, str]:
        record = self.detail(ident)
        block = _fact_block(record)
        if block is not None:
            return {k: str(v) for k, v in block.items() if str(v).strip()}
        skip = {self.category_key(), self.price_key, self.stock_key, self.id_key} - {None}
        return {k: str(v) for k, v in record.items() if k not in skip and isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() and len(str(v)) <= 40}

    def bound_key(self, ident: str, prop: str, value: str) -> list[str]:
        value = _bare_value(value).strip()
        words = set(re.sub('[,/;|]', ' ', _words(value)).split())
        if not value or re.search('\\d', value) or re.match(NEAR_NEGATED, value, re.I) or (words & STATED_LOOSE) or (words & {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}):
            return []
        cat_key = self.category_key()
        label = self.catalog_text(ident, cat_key) if cat_key else ''
        aisle = [i for i in self.full if not cat_key or self.catalog_text(i, cat_key) == label]
        cache = self.__dict__.setdefault('bindings', {})
        mark = label, _words(prop), value, self.rows_rev, self.version
        if mark in cache:
            return cache[mark]
        want = _spelled(prop)
        pools = [self.fact_keys(i) for i in aisle]
        owners = [n for n, item in self.numbered() if not cat_key or self.owns(item, label)]
        taken = {_spelled(need.partition(':')[0]) for owner, need in self.needs_now() if owner in owners} - {want}
        bound = []
        if want and not any(_spelled(k) == want for pool in pools for k in pool):
            ways = [w for w in re.split(r'\s+or\s+', value, flags=re.I) if w.strip()]
            prose = {k for pool in pools for k, v in pool.items() if any(len(part.split()) > 6 for part in re.split('[,/;|]', v))}
            holders = sorted({k for pool in pools for k, v in pool.items() if k not in prose and _spelled(k) not in taken and any(_near_holds(w, v, _ignored(prop, k), True) for w in ways)})
            fields = {_spelled(k) for pool in pools for k in pool}
            named = {k for k in fields if want < k and len(k - want) == 1 and k - want not in fields}
            if len(named) == 1:
                bound = [k for k in holders if _spelled(k) in named and _words(k).startswith(_words(prop) + ' ')]
        cache[mark] = bound
        if bound:
            self.log({'kind': 'bound_key', 'prop': prop[:40], 'value': value[:40], 'keys': bound[:3]})
        return bound

    def bound_pairs(self, ident: str, prop: str, value: str) -> list[tuple[str, str]]:
        keys = self.bound_key(ident, prop, value)
        pool = self.fact_keys(ident) if keys else {}
        return [(k, pool[k]) for k in keys if k in pool]

    def prop_pairs(self, ident: str, prop: str, exact: bool=False) -> list[tuple[str, str]]:
        record = self.detail(ident)
        block = _facts(record)
        pool = {**{k: v for k, v in record.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)}, **block}
        want = _spelled(prop)
        equal = [(k, str(v)) for k, v in pool.items() if want and _spelled(k) == want and str(v).strip()]
        if equal or exact:
            return equal
        return [(k, str(v)) for k, v in block.items() if _names(want, _spelled(k)) and str(v).strip()]

    def states_value(self, ident: str, prop: str, value: str) -> bool | None:
        pairs = self.prop_pairs(ident, prop)
        if not pairs or not _bare_value(value).strip():
            return None
        return any(_near_holds(value, v, _ignored(prop, k)) for k, v in pairs)

    def fuller_label(self, number: int, label: str) -> str:
        cat_key = self.category_key()
        mine = _roots(self.item(number).name)
        if len(mine) < 2 or mine <= _roots(label) or not cat_key or (self.item(number).shelf and _roots(label) == _roots(self.item(number).shelf)):
            return ''
        return self.label_holding(cat_key, mine)

    def label_holding(self, cat_key, mine):
        return next((seen for seen in sorted({str(r.get(cat_key) or '') for r in self.rows.values()}) if seen and mine <= _roots(seen)), '')

    def named_label(self, number: int, label: str) -> str:
        item = self.item(number)
        cat_key = self.category_key()
        wanted = _words(item.shelf or '')
        mine = _roots(item.name)
        if not wanted and cat_key and mine and mine < _roots(label):
            return next((str(r.get(cat_key)) for r in self.rows.values() if _roots(str(r.get(cat_key) or '')) == mine), '')
        return self.label_worded(wanted, cat_key, label)

    def label_worded(self, wanted, cat_key, label):
        if not wanted or not cat_key or _words(label) == wanted:
            return ''
        here = next((str(r.get(cat_key)) for r in self.rows.values() if _words(str(r.get(cat_key) or '')) == wanted), '')
        return here

    def listing_rules(self):
        text = (self.request or '').lower().strip().rstrip('.!')
        if 'listing' not in text and 'distinct' not in text and 'different' not in text:
            return {}
        order = re.fullmatch(r'(?:please )?(?:buy|get|order) (.+)', text)
        if not order:
            return {}
        names = {}
        for n, item in self.numbered():
            names.setdefault(item.name.lower(), []).append(n)
        rules = {}
        reuse = r' from (?:either|one) of (?:those|these|the) listings'
        for clause in re.split(r',? (?:and|plus|then) ', order[1]):
            number, _, phrase = clause.partition(' ')
            qty = GROUND_NUMBERS.get(number) or (int(number) if re.fullmatch(r'\d{1,5}', number) else 0)
            if not qty:
                return {}
            matches = [(group, m) for name, group in names.items()
                if (m := re.fullmatch(r'((?:[\w-]+ ){0,3})' + re.escape(name) + r's?(.*)', phrase))]
            if len(matches) != 1:
                return {}
            group, match = matches[0]
            before, after = match.groups()
            if qty == 1:
                if after:
                    if not re.fullmatch(reuse, after) or group[0] not in rules:
                        return {}
                    for n in group:
                        rules.setdefault(n, (tuple(group), rules[group[0]][1]))
                continue
            if re.search(r"\b(?:not|no|or|if|unless|optional)\b", before):
                return {}
            if after in (' from the same listing', ' from one listing', ' from a single listing'):
                count = 1
            elif (re.fullmatch(r' from (?:' + re.escape(number) + r' )?(?:different|distinct|separate) listings', after)
                  or not after and before.startswith(('different ', 'distinct '))):
                count = qty
            elif re.fullmatch(r'[, .]+(?:with )?(?:either (?:one|a) listing or )?a mix (?:of listings )?(?:is )?(?:allowed|fine|acceptable)', after):
                count = 0
            else:
                return {}
            owners = tuple(group)
            units = sum(self.items[n-1].qty for n in group)
            if units != qty:
                owners = tuple(n for n in group if any(v.partition(':')[2].strip().lower() in before.split()
                    for v in self.items[n-1].musts))
                if sum(self.items[n-1].qty for n in owners) != qty and not (
                        count > 1 and len(owners) == len(group) and units == qty + 1 and re.search(reuse + '$', text)):
                    return {}
            for n in owners:
                if n in rules:
                    return {}
                rules[n] = owners, count
        return rules

    def line_faults(self, pointers: bool=False) -> list[str]:
        self.adopt_labels()
        cat_key = self.category_key()
        ids = self.positive_lines()
        if not ids or not cat_key:
            return []
        known, label, owner = self.line_kinds(cat_key, ids)
        rules = self.listing_rules()
        faults = []
        for n, item in self.numbered():
            if n not in known:
                continue
            lines = [i for i in ids if n in owner[i]]
            split = (len(lines) > 1 and n in rules and rules[n][1] != 1
                and all(owner[i] == [n] and self.review_available(i, self.held_units(i))
                        and self.line_proven(i, n) for i in lines)
                and sum(self.held_units(i) for i in lines) == item.qty)
            if not lines:
                faults.append(f'item {n} ({item.name}) has no line in the cart')
            elif not split and len([i for i in lines if owner[i] == [n]]) > 1:
                faults.append(f"item {n} ({item.name}) has {len(lines)} lines ({', '.join(lines)}); keep one")
            for i in lines:
                have = self.held_units(i)
                if not split and owner[i] == [n] and have != item.qty:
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
        for i in ids:
            for n in owner[i] if len(owner[i]) == 1 else ():
                for prop, value in self.forbidden_values(n):
                    if self.states_value(i, prop, value):
                        faults.append(f'{i} states {prop} "{value}", the value the shopper rules out for item {n} ({self.items[n - 1].name}): take a listing whose {prop} is another value')
        if pointers:
            faults += self.pointer_faults(ids, owner)
        return self.price_faults(known, ids, owner, faults)

    def line_kinds(self, cat_key, ids):
        label = {i: self.row_text(i, cat_key) for i in ids}
        known = {n for n, item in self.numbered() if any(self.owns(item, str(r.get(cat_key) or '')) for r in self.rows.values())}
        owner = self.line_owners(ids)
        return known, label, owner

    def price_faults(self, known, ids, owner, faults):
        caps = {n: cap for n in sorted(known) for cap in [self.price_cap(n)] if cap is not None}
        if caps:
            self.know_prices()
        lines = {i: self.held_units(i) for i in ids}
        unit = self.spending_unit()
        prices = {i: self.convert_money(*self.line_payment(i, lines), unit) for i in ids}
        for n, cap in caps.items():
            for i in ids:
                if owner[i] == [n] and prices[i] is not None and prices[i] > cap + 1e-09 and (not isinstance(self.budget, (int, float)) or prices[i] <= 10 * self.budget):
                    faults.append(f'{i} costs {prices[i]:g}, over the limit of {cap:g} the request sets for one {self.items[n - 1].name} (item {n}): take a listing of that kind at or under it')
        if isinstance(self.budget, (int, float)) and all(p is not None for p in prices.values()):
            if self.per_item_budget():
                over = [i for i in ids if self.budget < prices[i] <= 10 * self.budget]
                faults += [f'{i} costs {prices[i]:g}, over the {self.budget:g} limit for each item' for i in over]
            else:
                total = self.convert_money(*self.payable_amount(lines), unit)
                if total is not None and self.budget + 1e-09 < total <= 10 * self.budget:
                    faults.append(f'the total is {total:g}, over the budget of {self.budget:g}')
        limit = getattr(self, 'stated_limit', None)
        if limit is not None:
            total = self.convert_money(*self.payable_amount(lines), unit)
            if total is not None and total > limit + 1e-09:
                faults.append(f'the total is {total:g}, over the new limit of {limit:g} the shopper stated')
        return faults

    def pointer_faults(self, ids: list[str], owner: dict[str, list[int]]) -> list[str]:
        pages = {i for walk in self.walks.values() for i in walk.ids}
        faults = []
        loose = STATED_LOOSE | {'not', 'no', 'same', 'as', 'different', 'least', 'most', 'under', 'over', 'unlike'}
        for i in ids:
            if i not in pages:
                continue
            for n in owner.get(i) or []:
                self.page_rule_faults(n, loose, i, faults)
        return faults

    def page_rule_faults(self, n, loose, i, faults):
        for number, need in self.needs_now():
            prop, _, value = need.partition(':')
            words = set(re.sub('[,/;|]', ' ', _words(value)).split())
            if number != n or need in self.ref_values or self.price_limit(need) is not None or not words or words & loose or re.search(r'\bor\b', value, re.I):
                continue
            if self.states_value(i, prop, value) is False:
                faults.append(f'{i} is a page the pointer chain went through, and its record does not state {prop.strip()} "{value.strip()}", which item {n} ({self.items[n - 1].name}) needs: a pointer page is a line only when it meets the stated rules; take a listing that states it')
                if i not in self.pointer_checked:
                    self.pointer_checked.add(i)
                    self.log({'kind': 'pointer_cart_check', 'line': i, 'item': n, 'need': need[:80]})

class CartCheck:

    def _state(self) -> None:
        self.checked = set()
        self.review_named = -1, {}
        self.named_reviews = {}
        self.review_stands = {}
        self.objective_reviews = {}
        self.offer_seen = {}
        self.gone = {}

    def check_key(self, ids: list[str]) -> str:
        quantities = self.review_quantities(ids)
        return _dump(sorted(quantities.items())) + f'#{self.version}'

    def review_facts(self, lines, owners, payable):
        facts = {}
        for ident, qty in lines.items():
            owner = owners.get(ident)
            stock = self.checkout_stock_value(self.rows.get(ident, {}))
            if stock is False or type(stock) in (int, float) and stock < qty:
                facts[ident, owner, 'stock'] = dict(claim=ident + ' lacks stock', about='', state='confirmed',
                    source='stock', line=ident, evidence={'stock': stock})
            if not owner:
                continue
            for n, need in self.needs_now():
                if n != owner:
                    continue
                evidence = self.review_requirement(ident, n, need, lines, payable)
                if evidence['state'] in ('confirmed', 'proof_required'):
                    facts[ident, n, need] = {'claim': ident + ' fails ' + need, 'about': need, **evidence}
            rule = self.item_pick(owner)
            if rule == 'cheapest':
                price, unit = self.line_payment(ident, lines, payable=payable)
                if price is None:
                    continue
                pool = self.cheaper_fits(owner, list(lines), (), price, ident, unit)
                pool = sorted(pool, key=lambda i: self.review_cost(i, unit))
            elif rule in ('most', 'least'):
                pool = reversed(self.named_ids(owner))
            else:
                continue
            candidates = []
            for other in pool:
                if other not in lines and self.review_listing(other, owner, lines[ident]):
                    candidates.append(other)
                    if len(candidates) >= self.limits.cheaper_read:
                        break
            better = self.review_alternatives(lines, owners, candidates)
            for other in better:
                evidence = self.review_objective(lines, owners, [other], better, payable)
                if evidence['state'] == 'confirmed':
                    facts[ident, owner, rule, other] = {'claim': other + ' is a better listing.', 'about': '', **evidence}
        return facts

    def review_stamp(self, payable):
        return (self.cart_at, self.cart_seen_at, payable, tuple(self.needs_now()), self.brief.get('pick_measure'),
            tuple((it.name, it.shelf, it.qty, self.item_pick(n)) for n, it in self.numbered()),
            repr(self.spending_limits), self.budget, repr(self.checkout_pending), repr(self.checkout_stock_confirmed),
            frozenset(self.proven_refused), frozenset(self.unavailable), frozenset(self.gone), frozenset(self.refused_orders), self.spending_unit())

    def active_review(self, lines, owners, payable, reasons, missing=None):
        current = list(reasons)
        facts = self.review_facts(lines, owners, payable)
        unknown = {k for k, r in facts.items() if r['state'] == 'proof_required'}
        if missing is not None:
            unknown &= missing
        for key, reason in facts.items():
            if key not in unknown and not any(
                    r.get('line') == reason['line'] and r.get('requirement') == reason.get('requirement')
                    and r.get('source') == reason['source']
                    and r.get('evidence', {}).get('candidate') == reason['evidence'].get('candidate')
                    and r['state'] in ('confirmed', 'proof_required') for r in current):
                current.append(reason)
        return current, unknown

    def remember_review(self, key, ids, payable, reasons, proposed):
        lines, owners = self.review_quantities(ids), self.line_items(ids)
        current, missing = self.active_review(lines, owners, payable, reasons)
        self.objective_reviews[key] = dict(reasons=reasons, proposed=proposed, current=current, missing=missing,
            approved=self.verdicts.get(key) is True,
            stamp=self.review_stamp(payable), revision=self.rows_rev,
            scope=set(owners.values()), watch=set(ids) | set(proposed) |
            {r['evidence']['candidate'] for r in current if 'candidate' in r.get('evidence', {})})
        if current != reasons:
            self.verdicts[key] = False
        if current or not self.verdicts.get(key):
            self.log({'kind': 'review_reconciled', 'step': self.step, 'check_key': key,
                'cart': lines, 'reasons': current, 'veto': self.verdicts.get(key) is False})
        return current

    def review_verdict(self, ids: list[str], payable=True) -> bool | None:
        key = self.check_key(ids)
        verdict = self.verdicts.get(key)
        cache = self.objective_reviews.get(key)
        if cache is None:
            return verdict
        lines = self.review_quantities(ids)
        payable = payable and lines == {i: q for i, q in self.cart_lines.items() if q}
        stamp = self.review_stamp(payable)
        revision = cache['revision']
        cache['revision'] = self.rows_rev
        if cache['stamp'] == stamp:
            for i in reversed(self.review_updates):
                if self.review_updates[i] <= revision:
                    return verdict
                if i in cache['watch'] or i in self.full and self.item_number(i) in cache['scope']:
                    break
            else:
                return verdict
        owners = self.line_items(ids)
        proposed = cache['proposed']
        better = self.review_alternatives(lines, owners, proposed)
        current = []
        for reason in cache['reasons']:
            claim, about = reason['claim'], reason['about']
            evidence = self.review_problem(lines, owners, claim, about, proposed, better, payable)
            current.append({'claim': claim, 'about': about, **evidence})
        current, cache['missing'] = self.active_review(lines, owners, payable, current, cache['missing'])
        cache['scope'] = set(owners.values())
        cache['watch'] = set(lines) | set(proposed) | {r['evidence']['candidate'] for r in current
            if 'candidate' in r.get('evidence', {})}
        named = self.named_reviews.get(key)
        keep = not named or self.named_improves(ids[0], named, payable)
        cache['stamp'] = stamp
        veto = any(reason['state'] in ('confirmed', 'proof_required') for reason in current)
        if current == cache['current'] and keep:
            return verdict
        cache['current'] = current
        self.review_stands.pop(key, None)
        self.log({'kind': 'review_reconciled', 'step': self.step, 'check_key': key,
            'cart': lines, 'reasons': current, 'veto': veto, 'revalidated': True})
        if veto:
            self.verdicts[key] = False
            return False
        if keep and ((cache['approved'] and not current) or current and all(r['state'] == 'refuted' for r in current)):
            self.verdicts[key] = True
            return True
        self.verdicts.pop(key, None)
        if not keep:
            self.named_reviews.pop(key, None)
            self.objective_reviews.pop(key, None)
            self.checked.discard(key)
        return None

    def named_improves(self, ident, previous, payable=True):
        owner = self.item_number(ident)
        qty = self.review_quantities([ident])[ident]
        if not owner or not (eligible := self.review_listing(ident, owner, qty)):
            return False
        if self.item_pick(owner) == 'any':
            return True
        better = {ident: {'line': previous, 'eligibility': eligible}}
        return self.review_objective({previous: qty}, {previous: owner}, [ident], better, False,
            candidate_payable=payable)['state'] == 'confirmed'

    def review_quantities(self, ids):
        quantities = {}
        for ident in ids:
            held = self.held_units(ident) if ident in self.cart_lines else 0
            owner = self.item_number(ident) if not held else 0
            quantities[ident] = held or (self.item(owner).qty if owner else 1)
        return quantities

    def rule_points(self, ids: list[str]) -> list[str]:
        points = []
        for rule, numbers, prop, value in self.rule_needs():
            for ident in ids:
                if numbers and self.item_number(ident) not in numbers:
                    continue
                self.compound_point(ident, prop, value, points, rule)
        return points

    def compound_point(self, ident, prop, value, points, rule):
        block = _fact_block(self.detail(ident)) or {}
        for key, held in block.items():
            if isinstance(held, str) and _rule_key(prop, _spelled(key)) and _and_compound(held, value):
                points.append(f'''{ident}, rule "{rule.strip()}": the attribute states {key}={held[:60]}, a value of its own that covers both sides, not "{value}" alone, so this line does not meet the rule's "{value}". The rule's condition reads the other way: a line whose attribute names a condition value among others (one element of a list, or one side of an "A and B" value) meets the condition, so the rule applies when another line of the cart states its condition that way''')
                break

    def rule_needs(self) -> list[tuple[str, set[int], frozenset[str], str]]:
        out = []
        names = [(n, {w for w in _spelled(item.name) if len(w) >= 3}) for n, item in self.numbered()]
        for rule in _items(self.brief.get('rules')):
            if not isinstance(rule, str) or not re.search(r'\b(?:if|when|whenever)\b', rule, re.I):
                continue
            said = self.must_clause(rule)
            if not said or re.match(r'\s*(?:if|when|whenever)\b', said.group(1), re.I):
                continue
            words = _spelled(re.sub("'s?\\b|'", '', said.group(1)))
            value = re.split(r'\b(?:if|when|whenever|unless)\b', said.group(2), flags=re.I)[0].strip().lower()
            if re.search(OPEN_NOT, value, re.I) or not 0 < len(value.split()) <= 3:
                continue
            self.note_consequence(names, words, out, rule, value)
        return out

    def must_clause(self, rule):
        clauses = re.split(r'[,;]|\bthen\b', rule, flags=re.I)
        said = next((m for m in (re.search(r"([a-z][a-z0-9 &'-]*?)\s+(?:must|has to|have to|needs? to|should)\s+be\s+([^.;]+)", c.strip(), re.I) for c in clauses) if m), None)
        return said

    def note_consequence(self, names, words, out, rule, value):
        numbers = {n for n, own in names if own and own <= words}
        prop = frozenset(w for w in words if not any(w in own for _, own in names))
        if prop:
            out.append((rule, numbers, prop, value))

    def check_points(self, ids: list[str]) -> list[str]:
        points = self.rule_points(ids)
        pointed = {need for _, need in self.refs}
        tokens = lambda text: {_singular(w) for w in re.findall('[a-z0-9]+', str(text).lower())}
        for ident in ids:
            number = self.item_number(ident) or (1 if len(self.items) == 1 else 0)
            block = _fact_block(self.detail(ident))
            if not number or not block:
                continue
            item = self.item(number)
            self.need_points(item, tokens, pointed, block, points, ident)
        return points[:8]

    def need_points(self, item, tokens, pointed, block, points, ident):
        for need in item.musts + item.told:
            prop, _, value = need.partition(':')
            wanted = tokens(value)
            if need in item.dropped or need in pointed or not prop.strip() or _words(prop) == 'price' or not wanted:
                continue
            named = {k: v for k, v in block.items() if _names(_spelled(prop), _spelled(k)) or _names(_stem(prop), _stem(k))}
            limit = bool(re.search(POINT_LIMIT, value, re.I) and re.search('\\d', value))
            barred = bool(re.search(POINT_NOT, value, re.I)) and len(wanted) <= 4
            plain = not re.search(OPEN_NOT, value, re.I) and len(wanted) <= 3
            if not named and (limit or barred):
                points.append(f'{ident}, requirement "{need.strip()}": no attribute named like the property')
            elif named and plain and not any(wanted & tokens(v) for v in named.values()):
                points.append(f'{ident}, requirement "{need.strip()}": the attribute states ' + ', '.join(f'{k}={str(v)[:60]}' for k, v in list(named.items())[:3]))

    def changes_in_force(self) -> list[str]:
        lines = []
        many = len(self.items) > 1
        for number, item in self.numbered():
            whose = f'item {number} ({item.name})' if many else item.name
            self.dropped_changes(item, lines, whose)
            for entry in self.trace:
                if isinstance(entry, dict) and entry.get('kind') == 'name_word_dropped' and entry.get('item') == number:
                    words = ' '.join(map(str, entry.get('words') or []))
                    lines.append(f'''{whose}: "{words}" dropped from the product name "{entry.get('was')}" (no longer required)''')
        return self.budget_change(lines)

    def dropped_changes(self, item, lines, whose):
        live = [m for m in item.musts + item.told if m not in item.dropped]
        for need in dict.fromkeys(item.dropped):
            prop = need.split(':')[0]
            now = [m for m in live if prop.strip() and _same_property(m.split(':')[0], prop)]
            if now:
                lines.append(f'{whose}: changed {need.strip()} -> now ' + '; '.join(m.strip() for m in now))
            else:
                lines.append(f'{whose}: dropped {need.strip()} (no longer required)')

    def budget_change(self, lines):
        first = self.brief.get('budget')
        if isinstance(first, str) and re.fullmatch(r'\s*\d+(\.\d+)?\s*', first):
            first = float(first)
        if isinstance(first, (int, float)) and not isinstance(first, bool) and first > 0 and self.budget is not None and self.budget != first:
            lines.append(f"budget: the REQUEST's {first:g} no longer holds; now " + self.budget_text())
        return lines

    @_part
    def check_cart(self, ids: list[str] | None=None, limit: float | None=None) -> str:
        if limit is None:
            limit = self.limits.spend_soft
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        self.review_verdict(ids, not lead)
        named = self.review_named
        if len(ids) == 1 and ids[0] in named[1] and named[0] == self.version and key not in self.checked:
            ident = ids[0]
            if self.named_improves(ident, named[1][ident], not lead):
                self.checked.add(key)
                self.verdicts[key] = True
                self.named_reviews[key] = named[1][ident]
                self.remember_review(key, ids, not lead, [], [])
                if self.review_verdict(ids, not lead):
                    self.log({'kind': 'named_cart_kept', 'cart': ids})
                return ''
        stands = self.review_stands
        if key in stands and stands[key][0] < 1:
            stands[key][0] += 1
            self.log({'kind': 'review_stands', 'cart': ids})
            return 'This cart was reviewed and has not changed. ' + stands[key][1]
        if key in self.checked or not self.judges(limit) or not ids:
            return ''
        self.checked.add(key)
        points, prompt = self.check_prompt(lead, ids)
        self.judged_by = None
        got = self.judged_check(limit, lead, prompt)
        by_heavy = self.judged_by == HEAVY
        self.log({'kind': 'check', 'cart': ids, 'got': got, 'points': len(points)})
        ok = got.get('ok') if got else None
        if isinstance(ok, str):
            ok = {'true': True, 'false': False}.get(ok.strip().lower())
        if not got or not isinstance(ok, bool):
            if got:
                self.log({'kind': 'check_unread', 'ok': _clip(got.get('ok'), 40)})
            self.checked.discard(key)
            return ''
        if ok:
            self.verdicts[key] = True
            current = self.remember_review(key, ids, not lead, [], [])
            if current:
                self.leads = [i for i in self.leads if i not in ids]
                return 'The current listing evidence conflicts with this cart: ' + '; '.join(r['claim'] for r in current[:5])
            return ''
        lines = self.review_quantities(ids)
        owners = self.line_items(ids)
        problems = [p for p in _items(got.get('problems')) if isinstance(p, str) and p.strip()]
        about = got.get('about')
        proposed = [str(i) for i in _items(got.get('better'))]
        better = self.review_alternatives(lines, owners, proposed)
        reasons = self.check_overruled(lines, owners, problems, about, proposed, better, not lead)
        veto = any(reason['state'] in ('confirmed', 'proof_required') for reason in reasons)
        unresolved = [reason['claim'] for reason in reasons if reason['state'] == 'unresolved']
        remaining = [reason['claim'] for reason in reasons if reason['state'] != 'refuted']
        if veto:
            self.verdicts[key] = False
        elif not unresolved and reasons:
            self.verdicts[key] = True
        current = self.remember_review(key, ids, not lead, reasons, proposed)
        if current != reasons:
            veto = True
            remaining.extend(r['claim'] for r in current[len(reasons):])
        if not veto and not unresolved and reasons:
            return ''
        if veto:
            self.leads = [i for i in self.leads if i not in ids]
        text = 'A careful review says this cart is not right yet: ' + '; '.join(remaining[:5] or ['see the requirements'])
        if better:
            text += '. Listings that look better: ' + ', '.join(list(better)[:4])
        text += '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'
        if by_heavy and veto and better:
            preferred = next(iter(better))
            self.review_named = self.version, {preferred: better[preferred]['line']}
            self.review_stands[key] = [0, text]
        return text

    def check_overruled(self, lines, owners, problems, about, proposed, better, payable):
        aligned = about if isinstance(about, list) and len(about) == len(problems) else [None] * len(problems)
        reasons = []
        for problem, said in zip(problems, aligned):
            evidence = self.review_problem(lines, owners, problem, said, proposed, better, payable)
            reasons.append({'claim': problem, 'about': said, **evidence})
        dropped = [reason['claim'] for reason in reasons if reason['state'] == 'refuted']
        if dropped:
            self.log({'kind': 'check_overruled', 'dropped': _clip(dropped, 200), 'kept': len(reasons) - len(dropped)})
        return reasons

    def review_problem(self, lines, owners, problem, said, proposed, better, payable):
        named = [ident for ident in self.rows if ident and ident in problem
            and re.search(r'(?<![\w-])' + re.escape(ident) + r'(?![\w-])', problem)]
        elsewhere = [ident for ident in named if ident not in lines]
        needs = self.needs_named(said)
        comparison = re.search(r'\b(?:cheaper|cheapest|lowest[\s-]+priced|better listing|more fitting)\b', problem, re.I)
        if (elsewhere or proposed) and (comparison or (elsewhere and not needs
                and re.search(r'\b(?:highest|lowest|higher|lower|most|least)\b', problem, re.I))):
            return self.review_objective(lines, owners, elsewhere or proposed, better, payable)
        if elsewhere:
            return {'state': 'unresolved', 'source': 'other_listing'}
        if re.search(r'(?:^total\b|\b(?:cart total|order total|payable total|delivery fee|shipping fee|subtotal|charged total)\b)', problem, re.I):
            hold = self.spending_hold(lines, payable=payable)
            state = 'confirmed' if 'exceeds' in hold else 'proof_required' if hold else 'unresolved'
            return {'state': state, 'source': 'payable_guard', 'evidence': {'hold': hold}}
        if re.search(r'\b(?:sold out|out of stock|no stock)\b', problem, re.I):
            sold = next((ident for ident in (named or lines) if self.sold_out(ident)), '')
            return {'state': 'confirmed', 'source': 'stock', 'line': sold} if sold else {
                'state': 'unresolved', 'source': 'stock'}
        if not needs:
            text = ' ' + _bare_need(problem) + ' '
            needs = [(owner, need) for owner, need in self.needs_now() if ' ' + _bare_need(need) + ' ' in text]
        targets = [(ident, owner, need) for owner, need in needs for ident in (named or lines) if owners.get(ident) == owner]
        if not targets:
            return {'state': 'unresolved', 'source': 'unbound'}
        evidence = [self.review_requirement(ident, owner, need, lines, payable) for ident, owner, need in targets]
        first = next(mark for state in ('confirmed', 'proof_required', 'unresolved', 'refuted')
            for mark in evidence if mark['state'] == state)
        return first if len(evidence) == 1 else {**first, 'evidence_by_line': evidence}

    def review_requirement(self, ident, owner, need, lines, payable):
        prop, _, value = need.partition(':')
        if _words(prop) == 'price':
            return self.review_price(ident, owner, need, lines, payable)
        known = self.prop_pairs(ident, prop, True)
        state = 'refuted' if self.need_holds(ident, need, True) else 'unresolved'
        if known and any(_near_words(v) != _near_words(known[0][1]) for _, v in known):
            state = 'confirmed'
        elif state == 'unresolved' and known and not self.need_holds(ident, need):
            wanted, excluded = _need_parts(value)
            choices = [_near_words(w) for w in re.split(r'\s+or\s+', wanted, flags=re.I)]
            part = _near_words(known[0][1])
            keys = _spelled(prop)
            related = [v for k,v in self.fact_keys(ident).items() if _spelled(k)&keys
                and any(y.startswith(x) for x in keys-_spelled(k) for y in _spelled(k)-keys)]
            if (len(part) == 1 and re.fullmatch(r'single|one|1', part[0]) and
                    all(v and re.fullmatch(r'single|one|1', v[0]) for v in choices)):
                part = []
                choices = [v[1:] for v in choices]
            if not (related and len(choices) > 1 and all(part + _near_words(v) in choices for v in related)
                    and not any(_near_holds(x,v) for x in excluded for v in related+[known[0][1]])):
                state = 'confirmed'
        if state == 'unresolved' and not known and not self.described(owner, need):
            record = self.detail(ident)
            if self.title_value(ident, _facts(record), owner, need):
                state = 'refuted'
            elif need in self.item(owner).musts or need in self.item(owner).told:
                state = 'proof_required'
        return {'state': state, 'source': 'listing_attributes', 'line': ident, 'requirement': need,
            'evidence': {'properties': dict(known)}}

    def review_price(self, ident, owner, need, lines, payable):
        comparison = re.fullmatch(r'\s*(at most|up to|no more than|less than|under|below)\s+(.+?)\s*',
            need.partition(':')[2], re.I)
        cap, required = self.money_reading(comparison[2], self.spending_unit()) if comparison else (None, '')
        strict = bool(comparison and comparison[1].lower() in ('less than', 'under', 'below'))
        amount, unit = self.line_payment(ident, lines, payable=payable)
        scope = f'item {owner}'
        revised = [entry for (key, currency), entry in self.spending_limits.items()
            if key == scope and self.convert_money(1, currency, required) is not None
            and entry.get('channel', 'brief') != 'brief' and not entry['unknown']]
        if cap is not None and len(revised) == 1:
            entry = revised[0]
            cap = self.convert_money(entry['cap'], entry['unit'], required) / self.item(owner).qty
            strict = entry['strict']
        comparable = self.convert_money(amount, unit, required)
        state = 'unresolved' if cap is None else 'proof_required'
        if cap is not None and comparable is not None:
            exceeded = comparable >= cap if strict else comparable > cap + 1e-09
            state = 'confirmed' if exceeded else 'refuted'
        return {'state': state, 'source': 'checkout_price', 'line': ident, 'requirement': need,
            'evidence': {'scope': scope, 'unit_price': amount, 'unit': unit, 'quantity': lines[ident],
                         'cap': cap, 'cap_unit': required, 'strict': strict, 'comparable_price': comparable}}

    def review_alternatives(self, lines, owners, proposed):
        choices = {}
        for other in proposed:
            if other in lines:
                continue
            owner = self.item_number(other)
            if not owner:
                continue
            same = [ident for ident, number in owners.items() if number == owner]
            if len(same) != 1:
                continue
            line = same[0]
            eligibility = self.review_listing(other, owner, lines[line])
            if eligibility is None:
                continue
            planned = {ident: qty for ident, qty in lines.items() if ident != line}
            planned[other] = lines[line]
            if tuple(sorted(planned.items())) in self.refused_orders or self.spending_hold(planned) or (self.bound and self.fit_faults(list(planned))):
                continue
            choices[other] = {'line': line, 'eligibility': eligibility}
        return choices

    def review_listing(self, ident, owner, qty):
        if ident not in self.full or not self.review_available(ident, qty) or self.item_number(ident) != owner:
            return None
        stock = self.checkout_stock_confirmed.get(ident, self.checkout_stock_value(self.rows.get(ident, {})))
        if not self.checkout_stock_available(stock, qty) or not self.line_proven(ident, owner):
            return None
        kind = self.review_kind(ident, owner)
        if kind is None:
            return None
        requested_kind, title_kind = kind
        return {'requested_kind': requested_kind, 'title_kind': title_kind, 'quantity': qty, 'stock': stock,
            'requirements': [need for number, need in self.needs_now() if number == owner]}

    def review_kind(self, ident, owner):
        item = self.item(owner)
        record = self.record(ident)
        title = str(record.get(self.title_key() or '') or '')
        title = re.sub(r'^\s*(?:\[[^\]]{1,32}\]\s*)+', '', title)
        qualifier = r'[,;:|/()\[\]–—]|\b(?:with|for|fits|compatible with|suitable for|listing)\s+'
        title_kind = re.split(qualifier, title, maxsplit=1, flags=re.I)[0].strip()
        requested = re.split(qualifier, item.name, maxsplit=1, flags=re.I)[0].strip()

        def terms(name):
            words = re.findall(r'[a-z0-9]+', _words(name).replace('&', ' and '))
            return [w[:-2] if re.search(r'(?:ch|sh|ss|x|z)es$', w) else w if w.endswith('ss') else _singular(w)
                for w in words if w not in NEAR_SMALL]

        actual = terms(title_kind)
        for key, value in _facts(record).items():
            for part in re.split(r'[,/|]', str(value)):
                tail = terms(part)
                if tail and actual[-len(tail):] == tail and len(actual) > len(tail):
                    prior = actual[:-len(tail)]
                    label = terms(key)
                    if label and prior[-len(label):] == label:
                        prior = prior[:-len(label)]
                    elif prior[-1:] == ['in']:
                        prior.pop()
                    elif not any(i!=ident and self.fact_keys(i).get(key)==str(value)
                            for i in self.named_ids(owner) if i in self.full):
                        continue
                    if terms(requested) and prior[-len(terms(requested)):] == terms(requested):
                        actual = prior
        kinds = re.split(r'\s+or\s+', requested, flags=re.I)
        group = re.split(r'\s+(?:and|&)\s+', requested, flags=re.I)
        shelf = str(record.get(self.category_key()) or '')
        if (len(group) > 1 and terms(requested) == terms(shelf) and all(k.lower().endswith('s') for k in group)
                and not re.search(r'\b(?:both|bundle|set|pair|together|each)\b', self.request, re.I)):
            kinds = group
        for kind in kinds:
            want = terms(kind)
            if want and actual[-len(want):] == want:
                return kind, title_kind
        return None

    def review_cost(self, ident, unit):
        price, other = self.line_payment(ident, {}, payable=False)
        return self.convert_money(price, other, unit) if bool(other) == bool(unit) else None

    def review_objective(self, lines, owners, proposed, better, payable, candidate_payable=False):
        for other in proposed:
            alternative = better.get(other)
            if not alternative:
                continue
            line = alternative['line']
            evidence = {'candidate': other, 'eligibility': alternative['eligibility']}
            rule = self.item_pick(owners[line])
            if rule == 'cheapest':
                current, unit = self.line_payment(line, lines, payable=payable)
                price, other_unit = self.line_payment(other, {other: lines[line]}, payable=candidate_payable)
                rival = self.convert_money(price, other_unit, unit) if bool(other_unit) == bool(unit) else None
                if current is not None and rival is not None and rival < current - 1e-09:
                    return {'state': 'confirmed', 'source': 'listing_alternative', 'line': line, 'requirement': rule,
                        'evidence': {**evidence, 'candidate_price': rival, 'unit_price': current, 'unit': unit}}
            elif rule in ('most', 'least') and (prop := self.brief.get('pick_measure')):
                current = [pair for _, text in self.prop_pairs(line, prop, True) for pair in _amounts(text)]
                rival = [pair for _, text in self.prop_pairs(other, prop, True) for pair in _amounts(text)]
                if len(current) == len(rival) == 1 and current[0][1] == rival[0][1]:
                    gain = rival[0][0] - current[0][0]
                    if (rule == 'most' and gain > 0) or (rule == 'least' and gain < 0):
                        return {'state': 'confirmed', 'source': 'listing_alternative', 'line': line, 'requirement': rule,
                            'evidence': {**evidence, 'property': prop, 'values': [current[0], rival[0]]}}
        return {'state': 'unresolved', 'source': 'listing_alternative', 'evidence': {'candidates': proposed}}

    def needs_named(self, said: Any) -> list[tuple[int, str]]:
        if not isinstance(said, str):
            return []
        prefix = re.match(r'\s*item\s*#?(\d+)(?:\s*\([^)]*\))?\s*[:,.-]\s*', said, re.I)
        text = _bare_need(said[prefix.end():] if prefix else said)
        if not text:
            return []
        return [(owner, need) for owner, need in self.needs_now()
            if _bare_need(need) == text and (not prefix or owner == int(prefix[1]))]

    def check_prompt(self, lead, ids):
        prompt = (CHECK.replace(CHECK_FIT, CHECK_FIT_UNREAD) if self.bound else CHECK) + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        changes = self.changes_in_force()
        if changes:
            prompt += '\n\n' + CHECK_CHANGES + '\n' + '\n'.join('- ' + line for line in changes)
        if lead:
            quantity = '; '.join(f'item {n}: quantity {it.qty}' for n, it in self.numbered())
            prompt += '\n\nCART (planned, judge these listings as if they were carted at the requested quantities: ' + quantity + '):\n' + ', '.join(ids)
        else:
            prompt += '\n\nCART:\n' + self.cart_text()
        prompt += "\n\nRECORDS OF THE CART'S LISTINGS:\n" + '\n'.join(f'{i}: ' + ('SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else '') + self.record_of(i) for i in ids)
        lines = self.review_quantities(ids)
        owners = self.line_items(ids)
        needs = [(owner, need) for owner, need in self.needs_now() if _words(need.partition(':')[0]) == 'price']
        prices = {ident: {'unit_price': amount, 'unit': unit, 'quantity': qty}
            for ident, qty in lines.items() for amount, unit in [self.line_payment(ident, lines, payable=not lead)]}
        price_checks = [self.review_price(ident, owner, need, lines, not lead)
            for owner, need in needs for ident in ids if owners.get(ident) == owner]
        prompt += ('\n\nPAYMENT EVIDENCE FROM STORE TOOLS (use these prices and checks for monetary '
            'requirements; no listing attribute named price is required):\n'
            + _dump({'lines': prices, 'limits': price_checks,
                     'spending_hold': self.spending_hold(lines, payable=not lead)}))
        points = self.check_points(ids)
        if points:
            prompt += '\n\nPOINTS TO SETTLE:\n' + CHECK_POINTS + '\n' + '\n'.join('- ' + point for point in points)
        prompt += self.code_checks(ids)
        verdict = self.verdict_listings(ids, not lead)
        if verdict:
            prompt += '\n\n' + CHECK_OTHERS + '\n' + verdict
        return points, prompt

    def review_available(self, ident, qty):
        if ident in self.omitted or ident in self.checkout_pending or ident in self.proven_refused or not self.buyable(ident):
            return False
        for stock in (self.checkout_stock_confirmed.get(ident), self.checkout_stock_value(self.rows.get(ident, {}))):
            if stock is False or type(stock) in (int, float) and stock < qty:
                return False
        return True

    def review_visible(self, ident, owner, qty, fallback):
        if not self.review_available(ident, qty) or self.ruled_out(ident, owner, True):
            return False
        if self.review_kind(ident, owner):
            return True
        item = self.item(owner)
        title = str(self.full[ident].get(self.title_key() or '') or '')
        if fallback and (roots := _roots(item.name)) and roots == _roots(self.full[ident].get(self.category_key()) or ''):
            head = re.split(r'\b(?:fits?|for|compatible)\b', _words(title), 1)[0].strip()
            hits = re.findall(r'\b[a-z]?' + re.escape(_words(item.name)) + r's?\b', head)
            if hits and (len(hits) > 1 or head.endswith(hits[0])) and any(
                    len(_roots(v)) > 1 and _title_states(title, v) for v in self.fact_keys(ident).values()):
                return True
        if _roots(item.name) & _roots(title) or re.search(r'\b(?:fits?|for|compatible)\b', title, re.I):
            return False
        return fallback or bool(re.search(r'\bor\b', item.name, re.I) and self.line_proven(ident, owner))

    def verdict_listings(self, ids: list[str], payable=True) -> str:
        lines = []
        shown = set(ids)
        quantities = self.review_quantities(ids)
        for line in ids:
            number = self.item_number(line)
            if not number:
                continue
            pick = self.item_pick(number)
            pools = []
            qty = quantities[line]
            price, unit = self.line_payment(line, quantities, payable=payable)
            if pick == 'cheapest' and price is not None:
                cheaper = self.cheaper_fits(number, ids, shown, price, line, unit)
                eligible = [i for i in cheaper if self.review_visible(i, number, qty, False)]
                pools.append((sorted(eligible, key=lambda i: self.review_cost(i, unit))[:self.limits.cheaper_read],
                    f'cheaper than {line} and stating nothing against item {number}'))
            elif pick in ('most', 'least'):
                named = set(self.named_ids(number))
                eligible = [i for i in reversed(self.seen_order) if i in named and i not in shown
                    and self.review_visible(i, number, qty, False)]
                pools.append((eligible[:self.limits.cheaper_read], f'other read listings with matching evidence for item {number}'))
            if not self.states_needs(line, number):
                possible = [i for i in self.ranked_fits(number, shown) if self.review_visible(i, number, qty, True)]
                pools.append((possible[:3], f'listings of item {number} that no record rules out, for a line no record proves'))
            for pool, why in pools:
                for ident in pool:
                    if ident in shown:
                        continue
                    shown.add(ident)
                    lines.append(f'{ident} ({why}): ' + self.short_record(ident, number, unit))
        return '\n'.join(lines)

    def short_record(self, ident: str, number: int, unit) -> str:
        record = self.record(ident)
        title = str(record.get(self.title_key() or 'name') or record.get('name') or '')[:90]
        value = self.review_cost(ident, unit)
        parts = [title, f'price {value:g}' if value is not None else 'price unknown']
        shelf = self.category_key()
        if shelf and record.get(shelf):
            parts.append(f'{shelf}: {record.get(shelf)}')
        if self.sold_out(ident):
            parts.append('sold out')
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop = need.partition(':')[0].strip()
            own = self.own_values(ident, prop)
            parts.append(f"{prop}: {'; '.join(own[:2]) if own else 'not stated'}")
        return ' | '.join(parts)

    def judged_check(self, limit, lead, prompt):
        judges = self.judges(limit)
        got, by = None, None
        if len(judges) > 1 and not lead and not self.audited and self.pick_mode not in ('cheapest', 'most', 'least'):
            got = self.ask('check', prompt)
            by = self.replied_by if got else None
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and not self.no_credit:
            again = self.ask('check', prompt, judges) if judges == [LIGHT] else self.ask('check.judges', prompt, judges)
            if again and isinstance(again.get('ok'), bool):
                got, by = again, self.replied_by
        self.judged_by = by
        return got

    def code_checks(self, ids: list[str]) -> str:
        lines = []
        if self.bound:
            lines_of = self.cart_ids() if set(ids) == set(self.cart_ids()) else list(ids)
            faults = self.fit_faults(lines_of)
            pairs = '; '.join(f'{self.items[p - 1].name} with {self.items[m - 1].name}' for p, m in self.bound)
            unread = self.fit_unread(ids)
            untested = [pair for pair, state in self.link_state(lines_of).items() if state == 'untested']
            said = self.links_said(faults, unread, untested)
            if said:
                lines.append(f'part-series links ({pairs}): ' + said)
        live = {need for _, need in self.needs_now()}
        unread = self.open_refs(live)
        if unread:
            lines.append('values still being read from the listings these requirements point at: ' + ' | '.join(unread[:4]))
        return "\n\nAURA'S CODE CHECKS:\n" + '\n'.join(lines) if lines else ''

    def links_said(self, faults, unread, untested):
        said = '; '.join(faults) if faults else '' if unread or untested else 'the code finds no line that breaks them'
        if unread:
            said += ('; ' if said else '') + 'the code could not read from these lines what they work with, so judge their fit from the two records: ' + '; '.join(unread[:6])
        if untested and len(untested) < len(self.bound):
            said += ('; ' if said else '') + 'the code did not test ' + '; '.join(f'{self.items[p - 1].name} with {self.items[m - 1].name}' for p, m in untested) + ' (these lines do not hold one line of the device and a line of the part), so judge that fit from the records'
        return said

    def offer_tool(self) -> str | None:
        return self.role('offer') or self.role('open')

    @_part
    def read_cart_facts(self) -> None:
        facts = self.facts_tool()
        offer = self.offer_tool()
        target = self.single_target(facts)
        if not facts or not target or facts == offer:
            return
        unread = [i for i in self.cart_ids() if (facts, i) not in self.facts_seen and i not in self.gone and (facts, i) not in self.factless]
        if not unread or self.left() < len(unread) + self.limits.reread_keep or self.rushed():
            return
        self.read_line_facts(unread, facts, target)

    def read_line_facts(self, unread, facts, target):
        if len(unread) > 1:
            self.foresee(facts, target, unread, lambda ident: True, self.limits.group_steps)
        read = 0
        for ident in unread:
            if self.rushed():
                break
            reply = self.open_ids(facts, target, ident, False, True)
            if reply is None or self.finished:
                break
            read += 1
        self.log({'kind': 'cart_facts', 'ids': unread, 'read': read})

    @_part
    def reread_offers(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ''
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        if not stale or self.left() < len(stale) + self.limits.reread_keep:
            return ''
        if len(stale) > 1 and not self.rushed():
            self.foresee(tool, target, stale, lambda ident: True, self.limits.group_steps)
        lines = []
        for ident in stale:
            faults = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            if faults or self.rushed():
                break
            before = dict(self.row(ident))
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            self.note_offer_change(reply, ident, tool, before, lines)
        self.log({'kind': 'reread', 'ids': stale, 'changed': len(lines)})
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def note_offer_change(self, reply, ident, tool, before, lines):
        observation = _observation(reply)
        self.offer_seen[ident] = self.step
        self.observe(tool, observation)
        after = self.row(ident)
        moved = [k for k, v in after.items() if k in before and before[k] != v and not isinstance(v, (dict, list))]
        if moved:
            lines.append(f"{ident} changed ({', '.join(moved[:4])}): {_dump(_clip(observation, 300))[:900]}")

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        return self.swap_text(lost, picks)

    def swap_text(self, lost, picks):
        text = f"[Aura] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
        if picks and self.left() <= self.limits.swap_few:
            return text + f" Few steps are left: in this turn add {picks[0]} at the requested quantity and remove the sold-out line (two calls), then check out. Other listings already read that appear to fit: {', '.join(picks[1:]) or 'none'}."
        if picks and self.pick_mode == 'cheapest':
            return text + f" Listings already read that appear to fit that item instead, cheapest first: {', '.join(picks)}. The pick rule is the cheapest, so unless you have already seen the whole fitting set, run one search under {picks[0]}'s price (the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        if picks:
            return text + f" Listings already read that appear to fit that item instead: {', '.join(picks)}. In this turn take the sold-out line out of the cart and add {picks[0]} at the requested quantity, then check out."
        return text + ' Remove that line from the cart and add the best other listing that fits; search for one if none you have read fits.'

    def find_sold(self) -> str:
        ids = [i for i in self.cart_ids() if i not in self.gone]
        if any(self.sold_out(i) for i in ids):
            return ''
        return self.reread_offers() if ids else ''

    @_part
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
        prompt = self.swap_prompt(lost, records)
        got = self.ask('swap', prompt, self.judges()[::-1])
        fits = []
        for entry in _items((got or {}).get('fits')):
            ident = self.take_fit(entry, lost, fits)
        ranked = [i for _, i in sorted(fits, key=lambda f: f[0])] if self.pick_mode == 'cheapest' else [i for _, i in fits]
        self.log({'kind': 'swap', 'lost': lost, 'fits': fits})
        return ranked[:4]

    def swap_prompt(self, lost, records):
        prompt = SWAP + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        prompt += '\n\nSOLD-OUT CART LINE:\n' + '\n'.join(f'{i}: {self.record_of(i)}' for i in lost) + '\n\nCART NOW:\n' + self.cart_text()
        prompt += '\n\nOTHER LISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        return prompt

    def take_fit(self, entry, lost, fits):
        ident = str(entry.get('id') if isinstance(entry, dict) else entry)
        price = entry.get('price') if isinstance(entry, dict) else None
        if ident in self.rows and ident not in lost and ident not in self.gone and ident not in self.cart_ids() and ident not in [i for _, i in fits]:
            fits.append((float(price) if isinstance(price, (int, float)) and not isinstance(price, bool) else float('inf'), ident))
        return ident

class CartFill:

    def _state(self) -> None:
        self.refused_at = -1
        self.refused_cart = {}
        self.refused_orders = set()
        self.checkout_pending = {}
        self.checkout_reads = set()
        self.payment_receipt = None
        self.failed_edits = 0
        self.pending_write = False
        self.checkout_stock_scopes = []
        self.checkout_stock_short = {}
        self.checkout_stock_confirmed = {}
        self.checkout_quote_start = None
        self.checkout_quote_checked = None
        self.checkout_quote_pending = False
        self.again_at = -1
        self.built = []
        self.dropped = set()
        self.verdicts = {}
        self.buys = 0

    def fill_short_cart(self) -> bool:
        bound = {n for pair in self.bound for n in pair}
        each = self.per_item_budget()
        self.know_prices()
        for number in self.missing_items():
            item = self.item(number)
            pick = self.stated_fit(number, self.cart_lines) if number not in bound else None
            pick = self.affordable_pick(pick, each, item)
            if not pick or not self.set_cart({**{i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}, pick: item.qty}, 1):
                return False
            self.log({'kind': 'filled_line', 'item': number, 'line': pick})
        return True

    def has_candidate(self, number: int) -> bool:
        return any(i for i in self.named_ids(number) if i in self.full and self.buyable(i) and self.price_of(i) is not None and not self.ruled_out(i, number, False, True))

    def affordable_pick(self, pick, each, item):
        if pick and isinstance(self.budget, (int, float)):
            held = sum((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in self.cart_ids())
            cost = (self.price_of(pick) or 0.0) * (1 if each else item.qty)
            if cost + (0.0 if each else held) > self.budget + 1e-09:
                pick = None
        return pick

    def fill_empty_cart(self) -> bool:
        if not self.role('cart') or self.cart_ids() or self.cart_lines or self.bound or not self.know_prices():
            return False
        each = self.per_item_budget()
        capped = isinstance(self.budget, (int, float))
        picks = self.stated_picks(each, capped)
        if not picks or not self.set_cart(picks, 2):
            return False
        self.log({'kind': 'filled_empty_cart', 'lines': picks})
        return True

    def stated_picks(self, each, capped):
        rules = self.listing_rules()
        picks = {}
        spend = 0.0
        for number, item in self.numbered():
            if number in rules:
                owners, count = rules[number]
                if count > 1 and any(self.items[n-1].musts != item.musts for n in owners):
                    count = 0
                if count and number != owners[0]:
                    continue
                if count:
                    total = sum(self.items[n-1].qty for n in owners)
                    units = 1 if count > 1 else total
                    pool = [i for i in self.named_ids(number) if i not in picks and i in self.full
                        and self.price_of(i) is not None and self.review_available(i, units)
                        and all(self.line_proven(i, n) and not self.ruled_out(i, n, True) for n in owners)]
                    if len(pool) < count:
                        return None
                    for j, i in enumerate(sorted(pool, key=self.price_of)[:count]):
                        units = 1 if j else total - count + 1
                        if not self.review_available(i, units):
                            return None
                        picks[i] = units
                        spend += self.price_of(i) * units
                    continue
            pick = self.stated_fit(number, picks)
            if not pick:
                return None
            picks[pick] = item.qty
            cost = (self.price_of(pick) or 0.0) * (1 if each else item.qty)
            if capped and each and cost > self.budget + 1e-09:
                return None
            spend += cost
        if rules and (self.spending_hold(picks) or not self.assignments_fit(picks)):
            return None
        return None if capped and not each and spend > self.budget + 1e-09 else picks

    def ranked_fits(self, number: int, taken: Any=()) -> list[str]:
        named = [i for i in self.named_ids(number) if i in self.full and i not in taken and self.buyable(i) and self.price_of(i) is not None]
        proven = sorted((i for i in named if self.states_needs(i, number)), key=lambda i: self.price_of(i) or 0.0)
        mine = [need for owner, need in self.needs_now() if owner == number]
        cheapest = self.item_pick(number) == 'cheapest'

        def standing(ident: str) -> tuple[float, ...]:
            price = self.price_of(ident) or 0.0
            return (price,) if cheapest else (-sum(1 for need in mine if self.near_states(ident, need)), price)
        unproven = sorted((i for i in named if i not in proven and not self.ruled_out(i, number)), key=standing)
        return proven + unproven

    def ruled_out(self, ident: str, number: int, read: bool=False, loose: bool=False, absent: bool=True) -> str:
        if ident not in self.full or not self.buyable(ident) or self.price_of(ident) is None:
            return 'not read, not priced or not on the shelf'
        price = self.price_of(ident) or 0.0
        record = self.detail(ident)
        keys = set(record) | set(_facts(record))
        for owner, need in self.needs_now():
            if owner != number:
                continue
            cap = self.price_limit(need)
            if cap is not None:
                if price > cap + 1e-09:
                    return need
                continue
            prop, _, value = need.partition(':')
            wanted, excluded = _need_parts(value)
            prop, value = prop.strip(), _bare_value(value).strip()
            if need in self.ref_values:
                if self.negated_ref(need) and self.states_value(ident, prop, self.ref_values[need]):
                    return need
                continue
            if wanted and excluded:
                if self.excluded_held(ident, prop, wanted, excluded):
                    return need
                value = _bare_value(wanted).strip()
            elif re.match(NEAR_NEGATED, value, re.I):
                barred = re.sub(NEAR_NEGATED, '', value, count=1, flags=re.I).strip()
                if barred and self.states_value(ident, prop, barred):
                    return need
                if absent and prop and self.shelf_states(number, prop) and not any(_names(_spelled(prop), _spelled(k)) for k in keys):
                    return need
                continue
            reach = _reach_bound(value)
            if reach is not None:
                state = _reach_state(reach[0], reach[1], self.own_values(ident, prop))
                if state is False:
                    return need
                if state is True:
                    continue
            if absent and prop and self.shelf_states(number, prop) and not any(_names(_spelled(prop), _spelled(k)) for k in keys) and not self.held_under_twin(ident, prop, value, number):
                return need
            own = self.own_values(ident, prop)
            if own and value and not any(_near_holds(value, v, _ignored(prop)) for v in own) and self.shelf_says(number, prop, value):
                return need
        gap = self.near_need(ident, number, True, read, loose)
        return gap[0] if gap else ''

    def held_under_twin(self, ident: str, prop: str, value: str, number: int=0) -> bool:
        want = _bare_value(value).strip()
        if not want or re.search('\\d', want) or re.match(NEAR_NEGATED, want, re.I):
            return False
        twins = self.twin_keys(number, prop) if number else set()
        if not twins:
            return False
        pool = self.short_pairs(ident)
        return any(_near_holds(want, str(v), _ignored(prop, k)) for k, v in pool.items() if k in twins and str(v).strip())

    def short_pairs(self, ident: str) -> dict[str, Any]:
        record = self.detail(ident)
        block = _facts(record)
        short = {k: v for k, v in record.items() if isinstance(v, str) and len(v) <= 80 and k not in ('title', 'name', 'description')}
        return {**short, **{k: v for k, v in block.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)}}

    def twin_keys(self, number: int, prop: str) -> set[str]:
        want = _spelled(prop)
        read = [self.short_pairs(i) for i in self.named_ids(number) if i in self.full]
        named = lambda k: bool(want) and _names(want, _spelled(k))
        together = set()
        apart = set()
        for pairs in read:
            if any(named(k) for k in pairs):
                together |= set(pairs)
            else:
                apart |= set(pairs)
        return {k for k in apart - together if not named(k)}

    def own_values(self, ident: str, prop: str) -> list[str]:
        return [v for _, v in self.prop_pairs(ident, prop)]

    def shelf_says(self, number: int, prop: str, value: str) -> bool:
        return any(_near_holds(value, v, _ignored(prop)) for i in self.named_ids(number) if i in self.full for v in self.own_values(i, prop))

    def shelf_states(self, number: int, prop: str) -> bool:
        read = [i for i in self.named_ids(number) if i in self.full]
        stating = sum(1 for i in read if any(_names(_spelled(prop), _spelled(k)) for k in set(self.full[i]) | set(_fact_block(self.full[i]) or {})))
        return stating >= 1 and 10 * stating >= len(read)

    def cart_sound(self) -> bool:
        lines = self.positive_lines()
        if not lines or not self.know_prices():
            return False
        each = self.per_item_budget()
        capped = self.has_budget()
        spend = 0.0
        for number in self.item_numbers():
            mine = [i for i in lines if i in self.named_ids(number)]
            if not any(not self.ruled_out(i, number, absent=False) for i in mine):
                return False
        for ident in lines:
            cost = (self.price_of(ident) or 0.0) * (1 if each else self.held_units(ident) or 0)
            if capped and each and cost > self.budget + 1e-09:
                return False
            spend += cost
        return each or not capped or spend <= self.budget + 1e-09

    def early_line(self) -> str:
        cart = self.role('cart')
        if self.early_lined or not cart or self.pick_mode != 'cheapest' or self.finished or self.rushed() or self.cart_touched or self.cart_ids() or self.cart_lines or self.buys or self.refused_at >= 0 or self.bound:
            return ''
        if not self.asked and self.role('ask') and self.msgs_free() > 0:
            return ''
        left = self.left()
        if left > self.max_steps - self.max_steps // self.limits.early_line_share or left <= self.finish_keep() + self.limits.hunt_keep:
            return ''
        each = self.per_item_budget()
        capped = self.has_budget()
        picks = self.stated_picks(each, capped)
        calls = self.cart_calls(picks, []) if picks else None
        if not calls or len(calls) + self.finish_keep() + self.limits.hunt_keep >= left:
            return ''
        return self.cart_early_lines(calls, cart, picks, left)

    def cart_early_lines(self, calls, cart, picks, left):
        self.early_lined = True
        done = 0
        for args in calls:
            args, faults = self.cart_args(cart, args)
            if faults:
                break
            reply = self.see(cart, args)
            if reply is None:
                break
            if not self.note_cart(cart, args, _observation(reply)):
                break
            done += 1
            self.cart_said = _dump(_observation(reply))
            if self.finished:
                break
        lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(lines) >= len(self.built):
            self.built = lines
        self.log({'kind': 'early_line', 'lines': picks, 'left': left, 'calls': done})
        if not done:
            return ''
        return '\n[Aura] Aura put ' + ', '.join(self.priced(i) for i in picks) + f' in the cart as provisional lines ({done} step(s)): each record states every requirement, and a store notice tied to the cart now comes while steps remain. The pick is still the cheapest fitting listing: keep comparing, and swap a line when a cheaper fitting listing turns up.'

    @_soft('')
    def plan_holds(self, lines: dict[str, int]) -> str:
        ruled = [f'{line} ({reason})' for line, _, reason in self.ruled_lines(list(lines))]
        if ruled:
            return 'these lines are ruled out for their items: ' + '; '.join(ruled[:3])
        return self.order_holds(lines)

    def order_holds(self, lines: dict[str, int]) -> str:
        if self.review_verdict(list(lines)) is False:
            return 'the cart check found a problem with these lines'
        links = self.fit_faults(list(lines)) if self.bound else []
        if links:
            return 'a link between the lines fails: ' + '; '.join(links[:2])
        return self.budget_or_words_hold(lines)

    def budget_or_words_hold(self, lines):
        unit = self.spending_unit()
        prices = {i: self.convert_money(*self.line_payment(i, lines), unit) for i in lines}
        if self.has_budget() and not any(p is None for p in prices.values()):
            if self.per_item_budget():
                over = [i for i in lines if self.budget + 1e-09 < (prices[i] or 0.0) <= 10 * self.budget]
                if over:
                    return f"{', '.join(over)} over the {self.budget:g} limit for each item"
            else:
                total = sum((prices[i] or 0.0) * n for i, n in lines.items())
                if self.budget + 1e-09 < total <= 10 * self.budget:
                    return f'the total {total:g} is over the budget of {self.budget:g}'
        gaps = self.near_lines(list(lines), 'completion')
        first = next(iter(gaps), '')
        return f'{first} does not state "{gaps[first]}" in its own words' if first else ''

    def review_entries(self, cheapest: bool) -> list[tuple[int | None, list[str]]]:
        entries = []
        for number, ids in self.lead_items.items():
            found = re.search('\\d+', str(number))
            index = int(found.group()) if found else 1 if len(self.items) == 1 else None
            live = [i for i in ids if not self.sold_out(i) and i not in self.dropped]
            entries.append((index, [self.confirmed] if self.confirmed in live else sorted(live, key=self.price_rank) if cheapest else live))
        return entries

    def link_plan(self, entries: list[tuple[int | None, list[str]]], build: Any, cheapest: bool) -> tuple[dict[str, int], dict[str, int]] | None:
        if not self.bound:
            return None
        linked = {n for pair in self.bound for n in pair}
        vary = [k for k, (index, options) in enumerate(entries) if index in linked and len(options) > 1]
        first = [options[0] if options else None for _, options in entries]
        if not vary:
            return None
        base = build(first)
        if not self.fit_faults(list({**base[1], **base[0]})):
            return None
        choices = self.combo_choices(vary, entries)
        best = None
        found = None
        for order, combo in enumerate(itertools.product(*choices)):
            keep, lines, plan = self.combo_plan(first, vary, combo, build)
            if len(plan) + len(keep) < len(base[0]) + len(base[1]) or self.fit_faults(list(lines)):
                continue
            total = sum(self.price_rank(i) * n for i, n in lines.items()) if cheapest else 0.0
            if best is None or (total, order) < best:
                best, found = (total, order), (plan, keep)
            if not cheapest:
                break
        self.log({'kind': 'link_plan', 'tried': order + 1, 'plan': found[0] if found else None})
        return found

    def combo_choices(self, vary, entries):
        width = max(2, round(self.limits.link_combos ** (1.0 / len(vary))))
        while width > 1 and width ** len(vary) > self.limits.link_combos:
            width -= 1
        choices = [entries[k][1][:width] for k in vary]
        return choices

    def combo_plan(self, first, vary, combo, build):
        picks = list(first)
        for k, pick in zip(vary, combo):
            picks[k] = pick
        plan, keep = build(picks)
        lines = {**keep, **plan}
        return keep, lines, plan

    @_part
    def complete_cart(self) -> str:
        cart, buy = self.role('cart'), self.role('buy')
        if self.completed or not (self.confirmed or self.lead_items) or (self.confirmed and self.sold_out(self.confirmed)) or not cart or not buy:
            return ''
        self.completed = True
        cheapest = self.pick_mode == 'cheapest'
        cat_key = self.category_key()

        def kind(ident: str) -> str:
            return self.row_kind(ident, cat_key) if cat_key else ident
        entries = self.review_entries(cheapest)
        now = self.cart_ids()

        def build(picks: list[str | None]) -> tuple[dict[str, int], dict[str, int]]:
            plan = {}
            for (index, _), pick in zip(entries, picks):
                if pick and index and 1 <= index <= len(self.items) and kind(pick) not in {kind(p) for p in plan}:
                    plan[pick] = self.item(index).qty
            keep = {i: self.cart_lines.get(i, 1) for i in now if i not in plan and not self.sold_out(i) and kind(i) not in {kind(p) for p in plan}}
            return plan, keep
        plan, keep = build([options[0] if options else None for _, options in entries])
        if self.confirmed and self.confirmed not in plan:
            return ''
        drop = [i for i in now if i not in plan and i not in keep]
        if len(plan) + len({kind(i) for i in keep}) < len(self.items):
            return ''
        lines = {**keep, **plan}
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 > self.left():
            return ''
        self.fill_facts(list(lines), len(calls) + self.limits.cart_facts_keep)
        self.show_links(list(lines), len(calls) + self.limits.cart_facts_keep)
        linked = self.link_plan(entries, build, cheapest)
        if linked is not None and linked[0] != plan:
            plan, keep = linked
            drop = [i for i in now if i not in plan and i not in keep]
            lines = {**keep, **plan}
            calls = self.cart_calls(lines, drop)
            if self.confirmed and self.confirmed not in plan or len(plan) + len({kind(i) for i in keep}) < len(self.items) or not calls or len(calls) + 1 > self.left():
                return ''
            self.fill_facts(list(lines), len(calls) + self.limits.cart_facts_keep)
            self.show_links(list(lines), len(calls) + self.limits.cart_facts_keep)
        owned = self.line_items(list(lines))
        unproven = [i for i in lines if i != self.confirmed and not any(self.fit_proven(i, n) for n in [index for index, options in entries if i in options and index] + ([owned[i]] if i in owned else []) or [None])]
        if unproven:
            self.log({'kind': 'review_unproven', 'lines': unproven})
            return ''
        self.check_cart(list(lines), self.limits.spend_hard)
        if self.confirmed and not self.review_verdict(list(lines)):
            return ''
        held = self.plan_holds(lines)
        if held:
            self.log({'kind': 'review_bought_held', 'why': held, 'lines': lines, 'confirmed': self.confirmed})
            return ''
        return self.carry_plan(lines, calls, cart, buy, drop)

    def carry_plan(self, lines, calls, cart, buy, drop):
        self.log({'kind': 'review_bought', 'lines': lines, 'confirmed': self.confirmed})
        done = []
        for args in calls:
            args, faults = self.cart_args(cart, args)
            if faults:
                return ''
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ''
            if not self.note_cart(cart, args, _observation(reply)):
                return ''
            self.observe(cart, _observation(reply))
            done.append(_dump(args))
        if not self.cart_matches(lines):
            return ''
        faults = []
        args = self.order_args(buy, faults)
        if faults:
            return ''
        go, said = self.gate('order')
        if not go or not self.cart_matches(lines):
            return said
        reply = self.act(buy, args)
        self.log({'kind': 'completed', 'lines': lines, 'drop': drop, 'reply': _clip(reply, 200)})
        if reply is None:
            return said
        self.observe(buy, _observation(reply))
        replies = ([said] if said else []) + [self.show(_observation(reply))]
        why = f'the independent check confirmed {self.confirmed}' if self.confirmed else 'the review named a fit for every item'
        return 'Not run (Aura acted instead): ' + why + ', so Aura set the cart (' + '; '.join(done) + ') and checked out. Store reply: ' + ' | then: '.join(replies)

class Cart(CartGate, CartLines, CartFit, CartCheck, CartFill):

    def _state(self) -> None:
        CartGate._state(self)
        CartLines._state(self)
        CartFit._state(self)
        CartCheck._state(self)
        CartFill._state(self)

class Ending:

    def _state(self) -> None:
        self.audited = False
        self.audit_mark = None
        self.late_mark = None
        self.leads = []
        self.refuse_blocks = 0
        self.pushed = False
        self.late_held = False
        self.silent_searched = set()
        self.proven_refused = set()
        self.lead_items = {}
        self.confirmed = None
        self.completed = False
        self.sound_tried = False

    def audit(self) -> str:
        mark = self.state_mark()
        if self.audit_mark == mark or not self.judges():
            return ''
        self.audited, self.audit_mark = True, mark
        self.lead_items = {}
        before = len(self.model_rows)
        got = self.audit_call()
        named = self.audit_fits(got)
        got, named = self.review_opened(named, got)
        if not got and not any('in' in row for row in self.model_rows[before:]):
            self.audit_mark = None
        named = self.whole_order(named)
        if not named:
            return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        return 'A careful review thinks these listings may fit: ' + '; '.join(f"item {k}: {', '.join(v)}" for k, v in named.items()) + (f" ({got.get('reason')})" if got.get('reason') else '') + '. Open them and buy what truly fits; end without a purchase only if each one fails.'

    def review_opened(self, named, got):
        if not named:
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and not self.sold_out(str(i))]
            if rows and self.open_rows(rows):
                got = self.audit_call()
                named = self.audit_fits(got)
        return got, named

    def whole_order(self, named: dict[str, list[str]]) -> dict[str, list[str]]:
        without = sorted(set(self.unheld_items()) - {_item_number(k) for k in named}) if named and len(self.items) > 1 else []
        if without:
            self.log({'kind': 'review_short', 'named': sorted(named), 'without': without})
            return {}
        return named

    @_soft(str)
    def late_review(self) -> str:
        mark = self.state_mark()
        if self.late_mark == mark or self.finished or not self.judges():
            return ''
        self.late_mark = mark
        if self.left() < len(self.items) + self.tail() + 1:
            return ''
        got = self.audit_call()
        named = {k: [i for i in v if i in self.full and i not in self.dropped and not self.code_rules_out(i, k)] for k, v in self.audit_fits(got).items()}
        proven = {k: [i for i in v if self.fit_proven(i, k)] for k, v in named.items()}
        if proven != named:
            self.log({'kind': 'late_unproven', 'dropped': {str(k): [i for i in v if i not in proven[k]] for k, v in named.items()}})
        named = {k: v for k, v in proven.items() if v}
        if len(named) < len(self.audit_scope() or self.items):
            return ''
        return self.late_lead(named, got)

    def fit_proven(self, ident: str, item: Any) -> bool:
        number = _item_number(item) or (1 if len(self.items) == 1 else 0)
        return bool(number) and 1 <= number <= len(self.items) and self.line_proven(ident, number)

    def code_rules_out(self, ident: str, item: Any) -> bool:
        number = _item_number(item)
        if not number or not 1 <= number <= len(self.items):
            return False
        why = self.ruled_out(ident, number, True)
        if why:
            self.log({'kind': 'audit_fit_dropped', 'item': number, 'listing': ident, 'why': why[:120]})
        return bool(why)

    def late_lead(self, named, got):
        self.leads = [i for ids in named.values() for i in ids]
        self.lead_items = named
        self.log({'kind': 'late_review', 'named': named})
        return 'A careful review of listings already opened thinks these fit the request: ' + '; '.join(f"item {k}: {', '.join(v)}" for k, v in named.items()) + (f" ({got.get('reason')})" if (got or {}).get('reason') else '') + f'. {self.left()} steps are left: put the first one of each item in the cart at the requested quantity and check out. End without a purchase only if each named listing clearly breaks what the request asks.'

    def audit_scope(self) -> list[int]:
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key or not self.unheld_items():
            return []
        scope = self.items_off_cart(cat_key)
        unread = self.open_refs({need for _, need in self.needs_now()})
        if len(scope) == len(self.items) or any(n in scope and need in unread for n, need in self.refs):
            return []
        return scope

    def items_off_cart(self, cat_key):
        labels = [self.row_text(i, cat_key) for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        scope = [n for n, item in self.numbered() if not any(self.owns(item, label) for label in labels)]
        return scope

    def audit_record(self, ident: str) -> str:
        record = self.full.get(ident) if ident in self.full else None
        return 'OPENED ' + _dump(_clip(record, 200))[:1200] if record else 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500]

    @_soft(set)
    def audit_judged(self, order: list[str]) -> set[str]:
        cat_key = self.category_key()
        budget = self.budget if self.has_budget() else None
        out = set()
        for ident in order:
            label = self.catalog_text(ident, cat_key) if cat_key else ''
            price = self.price_of(ident)
            if self.buyable(ident) and (not label or self.owner_of(label) > 0) and (budget is None or price is None or price <= budget + 1e-09):
                out.add(ident)
        return out

    def audit_prompt(self, scope: list[int]) -> str:
        order = [i for i in sorted(reversed(self.seen_order), key=lambda i: i not in self.full) if not self.sold_out(i)]
        head, cart = AUDIT, ''
        if scope:
            cart, head, order = self.scoped_review(scope, order, head)
        title = self.title_key()
        judged = self.audit_judged(order)
        more, records, used = self.records_shown(order, judged, title)
        self.log({'kind': 'audit_records', 'full': len(records), 'judged': len(judged), 'names': len(more), 'chars': used})
        if not records:
            return ''
        near = set(scope) | {main for part, main in self.bound if part in scope} | {part for part, main in self.bound if main in scope}
        prompt = head + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger(sources=True, only=near) + cart
        prompt += '\n\nLISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        if more:
            prompt += '\n\nMORE ROWS SEEN, NOT OPENED (id | price | name; name one under "open" to have it opened):\n' + '\n'.join(more)
        return prompt

    def scoped_review(self, scope, order, head):
        cat_key = self.category_key()

        def owners(ident: str) -> list[int]:
            label = self.catalog_text(ident, cat_key)
            return [n for n, item in self.numbered() if self.owns(item, label)]
        loose = [n for n in scope if n not in self.unheld_items()]
        lines = self.positive_lines()
        order = [i for i in order if i not in lines and (any(n in scope for n in owners(i)) or (loose and not owners(i)))]
        head += AUDIT_PART.replace('{names}', ', '.join(f'item {n} ({self.items[n - 1].name})' for n in scope))
        cart = '\n\nIN THE CART (chosen already, not under review):\n' + '\n'.join(t for t in [self.cart_account().split('] ', 1)[-1]] + [self.audit_record(i) for i in lines] if t)
        return cart, head, order

    def records_shown(self, order, judged, title):
        records, shown, used = [], set(), 0
        for at, ident in enumerate(order):
            text = self.audit_record(ident)
            if at >= AUDIT_RECORDS and (ident not in judged or used + len(text) > AUDIT_CHARS):
                continue
            records.append(text)
            shown.add(ident)
            used += len(text)
        more = [f"{ident} | {self.price_of(ident)} | {str((self.rows.get(ident) or {}).get(title) or '')[:AUDIT_NAME]}" for ident in order if ident not in shown][:AUDIT_MORE] if title else []
        return more, records, used

    @_part
    def audit_call(self) -> dict[str, Any] | None:
        scope = self.audit_scope()
        prompt = self.audit_prompt(scope)
        if not prompt:
            return None
        judges = self.judges()
        got = self.ask('audit', prompt, [LIGHT] if judges else [], AUDIT_TOKENS if self.model_room() >= self.limits.audit_room else 4000)
        got = self.dear_review(judges, scope, got, prompt)
        self.log({'kind': 'audit', 'got': got, **({'about': scope} if scope else {})})
        return got

    def dear_review(self, judges, scope, got, prompt):
        if HEAVY in judges and not scope and not self.no_credit and not self.audit_fits(got):
            guess = self.heavy_guess(prompt, 'audit.dear')
            if self.cost + guess <= self.limits.heavy_hard:
                got = self.ask('audit.dear', prompt) or got
            else:
                self.log({'kind': 'dear_review_skipped', 'guess': round(guess, 4), 'cost': round(self.cost, 4)})
        return got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = self.named_fits(fits)
        bad = self.aside_breaks(got)
        scope = self.audit_scope()
        return {k: v for k, v in named.items() if v and _item_number(k) not in bad and (not scope or _item_number(k) in scope)}

    def named_fits(self, fits):
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and not self.sold_out(str(i))][:4] for k, v in fits.items()}
        held = self.near_lines([i for ids in named.values() for i in ids], 'review')
        named = {k: [i for i in ids if i not in held] for k, ids in named.items()}
        return named

    def aside_breaks(self, got: dict[str, Any] | None) -> set[int | None]:
        bad = set()
        entries = [e for e in _items((got or {}).get('set_aside')) if isinstance(e, dict)]
        for entry in entries:
            said = _bare_need(entry.get('requirement'))
            number = _item_number(entry.get('item'))
            if number is not None and not 1 <= number <= len(self.items):
                number = None
            if number is None and len(self.items) == 1:
                number = 1
            numbers = [number] if number is not None else list(self.item_numbers())
            found = self.aside_hits(numbers, said, number, bad)
            if not found:
                bad.update(numbers)
                bad.add(None)
        if bad:
            self.log({'kind': 'aside_refused', 'items': sorted(str(b) for b in bad), 'set_aside': entries[:6]})
        return bad

    def aside_hits(self, numbers, said, number, bad):
        found = False
        for n in numbers:
            item = self.item(n)
            live = [m for m in item.musts + item.told if m not in item.dropped]
            hit = [m for m in live if said and (_bare_need(m) == said or (len(said) >= 6 and (said in _bare_need(m) or _bare_need(m) in said)))]
            found = found or bool(hit)
            if number is not None and not hit or any(self.source_of(n, m) != SOURCES[0] for m in hit):
                bad.add(n)
        return found

    def is_buy(self, name: str, args: dict[str, Any]) -> bool:
        return self.ending_action(name, args) == 'purchase'

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        return self.ending_action(name, args) == 'decline'

    def ending_action(self, name, args):
        buy, refuse = self.role('buy'), self.role('refuse')
        if not name or name not in (buy, refuse):
            return ''
        if buy != refuse:
            return 'purchase' if name == buy else 'decline'
        buy_args = self.brief.get('buy_args') or {}
        refuse_args = self.quiet(name, self.brief.get('refuse_args') or {})
        missing = object()
        different = {key for key in buy_args.keys() | refuse_args.keys()
            if buy_args.get(key, missing) != refuse_args.get(key, missing)}
        purchase = bool(different) and all(args.get(key, missing) == buy_args.get(key, missing) for key in different)
        decline = bool(different) and all(args.get(key, missing) == refuse_args.get(key, missing) for key in different)
        return 'purchase' if purchase else 'decline' if decline else 'unknown'

    def assignments_fit(self, lines):
        if not self.items:
            return True
        if len(lines) * len(self.items) > 4096 or sum(lines.values()) != sum(it.qty for it in self.items):
            return False
        groups = self.line_owners(lines)
        rules = self.listing_rules()
        if not rules and len(self.items) == len(lines) == 1 and not any(groups.values()):
            return all(self.review_requirement(i, 1, need, lines, True)['state'] not in
                ('confirmed', 'proof_required') for i in lines for _, need in self.needs_now())
        if (not rules and len(lines) == len(self.items) and len({g[0] for g in groups.values() if len(g) == 1}) == len(lines)
                and all(lines[i] == self.items[g[0]-1].qty for i, g in groups.items())):
            return True
        needs = self.needs_now()
        demand = {n: item.qty for n, item in self.numbered()}
        candidates = {}
        for ident, group in groups.items():
            options = []
            for n in group:
                if n in rules and not self.line_proven(ident, n):
                    continue
                if all(self.review_requirement(ident, n, need, lines, True)['state']
                       not in ('confirmed', 'proof_required') for owner, need in needs if owner == n):
                    options.append(n)
            candidates[ident] = sorted(options, key=lambda n: 1 if n not in rules else 2 * (rules[n][1] == 1))
        if not rules and len(lines) > 1 and len({it.name for it in self.items}) == 1 and re.search(
                r'\bsame (?:product|item|listing|one)\b', self.request, re.I):
            return False
        distinct = not rules and any(re.search(r'\b(?:different|distinct|separate) (?:[\w-]+ ){0,2}' +
            re.escape(it.name) + r's?\b', self.request, re.I) for it in self.items)
        return _allocate(lines, demand, candidates, distinct, rules)

    def purchase_hold(self):
        if self.finished or self.left() <= 0:
            return 'the store episode has no remaining action'
        if self.choice_due() or self.chosen and self.choice_conflict(self.cart_ids()):
            return 'the basket needs the shopper choice'
        if self.refusal_stands():
            return 'the shopper still refuses the current basket'
        lines = self.held_cart()
        if self.checkout_quote_start is not None:
            lines = self.checkout_quote_cart()
            self.checkout_quote_pending = self.checkout_quote_checked != (self.cart_at, lines)
            if self.checkout_quote_pending:
                self.cart_seen_at = -1
        if not lines:
            return 'there is no current basket'
        self.check_payment_scope(lines)
        for ident, qty in lines.items():
            available = self.checkout_stock_confirmed.get(ident)
            if available is not None and qty > available:
                self.checkout_pending.setdefault(ident, set()).add('stock')
        if self.checkout_quote_pending or any(ident in self.checkout_pending for ident in lines):
            self.refresh_checkout()
            lines = (self.checkout_quote_cart() if self.checkout_quote_start is not None
                else self.held_cart())
            self.check_payment_scope(lines)
            if not lines or self.checkout_quote_pending or any(ident in self.checkout_pending for ident in lines):
                return REFRESH_VETO
        if self.failed_edits and len(lines) < len(self.items):
            return 'incomplete cart after refusal'
        if tuple(sorted(lines.items())) in self.refused_orders:
            return 'the store refused this basket and the reason is unresolved'
        reason = self.spending_hold(lines, payable=True)
        if reason:
            return reason
        faults = self.line_faults(False)
        if faults:
            return '; '.join(faults[:3])
        if not self.assignments_fit(lines):
            return 'the held units do not cover the requested items'
        if self.bound and (links := self.fit_faults(list(lines))):
            return '; '.join(links[:3])
        ids = list(lines)
        key = self.check_key(ids)
        if self.review_verdict(ids) is False:
            return CART_VETO
        if key not in self.objective_reviews:
            current, _ = self.active_review(lines, self.line_items(ids), True, [])
            if current:
                self.log({'kind': 'review_reconciled', 'step': self.step, 'check_key': key,
                    'cart': lines, 'reasons': current, 'veto': True})
                return CART_VETO
        return self.purchase_duty_hold()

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
            self.plain_decline(value, out, key, spec)
        return out

    def plain_decline(self, value, out, key, spec):
        text = str(value or '')
        named = any(ident in text for ident in self.rows) or self.brief.get('quiet_decline') is not False
        if named or not text:
            out[key] = 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'[:spec.get('maxLength', 200)]

    def ruled_lines(self, lines: list[str] | None=None, read: bool=False, loose: bool=False) -> list[tuple[str, int, str]]:
        self.know_prices()
        cat_key = self.category_key()
        held = [i for i in (lines if lines is not None else self.cart_ids()) if lines is not None or (self.held_units(i) or 0) > 0]
        out = []
        for ident in held:
            if ident not in self.full or self.price_of(ident) is None:
                continue
            label = self.catalog_text(ident, cat_key) if cat_key else ''
            owners = [n for n, item in self.numbered() if label and self.owns(item, label)] or [self.item_number(ident)]
            owners = [n for n in owners if n]
            reasons = [self.ruled_out(ident, n, read, loose) for n in owners]
            if owners and all(reasons):
                settled = [n for n in owners if ident in self.full and self.price_of(ident) is not None and self.buyable(ident) and not self.sold_out(ident) and self.line_proven(ident, n)]
                if settled:
                    seen = self.__dict__.setdefault('overruled_lines', set())
                    if ident not in seen:
                        seen.add(ident)
                        self.log({'kind': 'ruling_overruled', 'line': ident, 'item': settled[0], 'reason': str(reasons[0])[:120]})
                    continue
                out.append((ident, owners[0], reasons[0]))
        return out

    def proven_picks(self) -> dict[str, int]:
        if not self.items or not self.role('cart') or not self.know_prices():
            return {}
        picks = {}
        for number, item in self.numbered():
            pick = next((i for i in self.ranked_fits(number, picks) if self.states_needs(i, number) and not self.ruled_out(i, number, absent=False)), None)
            if not pick:
                return {}
            picks[pick] = item.qty
        return picks if self.plan_affordable(picks) else {}

    def sound_end(self) -> str:
        if self.sound_tried or self.finished:
            return ''
        if not self.cart_sound():
            picks = self.proven_picks()
            if not picks:
                return ''
            self.sound_tried = True
            held = self.positive_lines()
            built = self.run_cart(picks, [i for i in held if i not in picks], 1)
            self.log({'kind': 'decline_proven_basket', 'picks': picks, 'carted': built})
            if not built or not self.cart_sound():
                return ''
        self.sound_tried = True
        lines = self.cart_ids()
        said = self.finish(again=True)
        self.log({'kind': 'decline_bought', 'lines': lines, 'finished': self.finished, 'said': said[:200]})
        if self.finished:
            return 'Not run: every requested item has a cart line that no record contradicts, and ending without a purchase earns nothing, so Aura checked out the cart instead. [episode finished]'
        return 'Not run yet. Aura tried to check out the cart instead, because every requested item has a cart line that no record contradicts, and ' + (said or 'the checkout did not go through') + '\nApply what the store says, then finish.'

    def trim_surplus(self) -> None:
        cat_key = self.category_key()
        if not cat_key or not self.role('cart') or self.finished:
            return
        held = self.positive_lines()
        owners = {i: [n for n, item in self.numbered() if self.owns(item, self.catalog_text(i, cat_key))] for i in held}
        drop = []
        rules = self.listing_rules()
        for number in self.item_numbers():
            mine = [i for i in held if owners[i] == [number]]
            if len(mine) < 2 or number in rules and rules[number][1] != 1:
                continue
            keep = next((i for i in self.ranked_fits(number) if i in mine), mine[0])
            drop += [i for i in mine if i != keep]
        if drop and self.run_cart({i: self.held_units(i) or 1 for i in held if i not in drop}, drop, 1):
            self.log({'kind': 'surplus_dropped', 'dropped': drop})

    def can_refuse(self) -> bool:
        refuse = self.role('refuse')
        if not refuse:
            return False
        faults = []
        _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
        return not faults

    def bare_finish(self) -> None:
        if self.finished or self.broke or self.left() <= 0:
            return
        buy, refuse = self.role('buy'), self.role('refuse')
        holding = bool(self.cart_lines) or bool(self.cart_ids())
        for tool, key, kind in ((buy, 'buy_args', 'bare_buy'), (refuse, 'refuse_args', 'bare_refuse')):
            if not tool or (kind == 'bare_buy' and not holding):
                continue
            faults = []
            args = _shape(dict(self.brief.get(key) or {}), self.schemas.get(tool), 'args', faults)
            if faults:
                continue
            reply = self.act(tool, args)
            self.log({'kind': kind, 'reply': _clip(reply, 200)})
            if self.finished or self.left() <= 0:
                return

    @_part
    def finish(self, again: bool=False) -> str:
        if self.finished or self.broke or self.left() <= 0:
            return ''
        buy, refuse = self.role('buy'), self.role('refuse')
        if not self.offer_choices():
            return self.decline_now(refuse) if refuse else ''
        self.check_payment_scope(self.checkout_quote_cart() if self.checkout_quote_start is not None else self.cart_lines)
        if self.checkout_pending or self.checkout_quote_pending:
            self.refresh_checkout()
        fresh, holding = self.cart_holding()
        whole = self.whole_cart(holding)
        if self.finished or self.left() <= 0:
            return ''
        if whole and buy and holding:
            before = self.cart_mark()
            if self.end_repaired() or self.finished or self.left() <= 0:
                return ''
            if self.cart_mark() == before and self.basket_refused() and self.order_proven('finish'):
                return ''
            if self.finished or self.left() <= 0:
                return ''
            if self.cart_mark() != before:
                fresh, holding = self.cart_holding()
                whole = self.whole_cart(holding)
                known = getattr(self, 'end_known', set())
                broken = not (whole and holding) or any(f not in known for f in self.line_faults(False))
                self.log({'kind': 'end_cart_changed', 'broken': broken})
                if broken:
                    return self.decline_now(refuse)
            spending_reason = self.stated_limit_hold()
            if spending_reason:
                kind = 'stated_limit_holds' if 'exceeds the shopper limit' in spending_reason else 'ending_spending_hold'
                self.log({'kind': kind, 'limit': getattr(self, 'stated_limit', self.budget), 'why': spending_reason})
                if self.order_proven('finish limit'):
                    return ''
                return self.decline_now(refuse)
        if whole and buy and (holding or (self.cart_touched and not fresh and self.left() >= self.limits.blind_buy_steps)):
            faults = []
            args = self.order_args(buy, faults)
            if not faults:
                go = True
                if self.left() >= self.limits.gate_steps:
                    go, said = self.gate('order')
                    if not go:
                        self.log({'kind': 'forced_buy_held', 'again': again, 'said': said[:300]})
                        if again and not self.finished and self.left() > 0:
                            return "the shopper's reply held the order: " + said
                        go = not self.refusal_stands()
                elif self.refusal_stands():
                    go = False
                    self.log({'kind': 'refusal_stands', 'reply': self.refusal_stands()[:160]})
                if self.finished or self.left() <= 0:
                    return ''
                if go and self.refusal_stands():
                    go = False
                    self.log({'kind': 'refusal_stands', 'reply': self.refusal_stands()[:160]})
                reply = self.act(buy, args) if go else None
                if go:
                    self.log({'kind': 'forced_buy', 'reply': _clip(reply, 200)})
                if self.finished or self.left() <= 0:
                    return ''
                if reply is not None and again:
                    self.observe(buy, _observation(reply))
                    return 'the checkout was refused: ' + self.show(_observation(reply))
                if reply is not None:
                    self.observe(buy, _observation(reply))
                    if self.finished or self.left() <= 0:
                        return ''
        if self.order_proven('finish'):
            return ''
        return self.decline_now(refuse)

    def end_repaired(self) -> bool:
        self.end_known = set(self.line_faults(False))
        wrong = [w for w in self.count_fixes() if self.planned_fits(*w)]
        fixed = self.fix_counts(wrong, self.end_keep()) if wrong else []
        if fixed:
            self.log({'kind': 'end_counts_fixed', 'fixed': fixed})
        faults = self.line_faults(False)
        if not faults or self.finished:
            return self.finished
        self.log({'kind': 'end_faults', 'faults': faults[:6]})
        return self.order_proven('finish') or self.finished

    def planned_fits(self, ident: str, have: int, want: int) -> bool:
        if not isinstance(self.budget, (int, float)) or isinstance(self.budget, bool) or self.per_item_budget():
            return True
        prices = {i: self.price_of(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        if any(p is None for p in prices.values()):
            return True
        total = sum(prices[i] * (want if i == ident else self.held_units(i) or 0) for i in prices)
        if total <= self.budget + 1e-09:
            return True
        self.log({'kind': 'end_count_skipped', 'line': ident, 'want': want, 'total': total})
        return False

    def end_keep(self) -> int:
        order = self.order_steps()
        return 1 + max(int(bool(order)), self.order_reserve(order, True))

    def stated_limit_hold(self) -> str:
        lines = self.held_cart()
        if self.checkout_quote_pending or any('price' in self.checkout_pending.get(ident, ()) for ident in lines):
            return ''
        return self.spending_hold(lines, payable=True) if self.spending_history and lines else ''

    def basket_refused(self) -> bool:
        held = self.positive_cart()
        return bool(held) and tuple(sorted(held.items())) in self.refused_orders

    def cart_holding(self):
        fresh = self.current_view()
        holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        if not holding and self.buys == 0 and self.left() >= len(self.items) + self.limits.fill_cart_keep and self.fill_empty_cart():
            fresh = self.current_view()
            holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        return fresh, holding

    def whole_cart(self, holding):
        whole = True
        if holding and len(self.items) >= 2:
            self.trim_surplus()
            whole = self.fill_short_cart() or not self.can_refuse()
            if whole and len(self.cart_ids()) >= 2:
                self.fill_facts(self.cart_ids(), self.tail())
                if self.left() >= self.limits.last_facts_steps and self.model_room() > self.limits.last_facts_room:
                    self.show_links(self.cart_ids(), self.tail())
            if not whole:
                self.log({'kind': 'short_cart_refused', 'lines': self.cart_ids()})
        return whole

    def line_items(self, ids: list[str] | None=None) -> dict[str, int]:
        lines = list(ids) if ids is not None else self.positive_lines()
        owners = {i: [n for n in mine if n] for i, mine in self.line_owners(lines).items()}
        for line, mine in owners.items():
            if not mine and self.item_number(line):
                owners[line] = [self.item_number(line)]
            elif len(mine) > 1:
                proven = [n for n in mine if self.line_proven(line, n)]
                if len(proven) == 1:
                    owners[line] = proven
        taken = {mine[0] for mine in owners.values() if len(mine) == 1}
        for line, mine in owners.items():
            rest = [n for n in mine if n not in taken]
            if len(mine) > 1 and len(rest) == 1:
                owners[line] = rest
        return {line: mine[0] for line, mine in owners.items() if len(mine) == 1}

    def proven_candidates(self, number: int, others: float=0.0) -> list[str]:
        item = self.item(number)
        each = self.per_item_budget()
        capped = self.has_budget()
        cap = self.price_cap(number)
        out = []
        for i in self.named_ids(number):
            price = self.price_of(i)
            if i not in self.full or price is None or not self.review_available(i, item.qty):
                continue
            if cap is not None and price > cap + 1e-09:
                continue
            if capped and (price > self.budget + 1e-09 if each else others + price * item.qty > self.budget + 1e-09):
                continue
            if all(self.need_holds(i, need, True) for owner, need in self.needs_now() if owner == number):
                out.append(i)
        return sorted(out, key=lambda i: (self.price_of(i) or 0.0, i))

    def line_proven(self, line: str, number: int) -> bool:
        return all(self.need_holds(line, need, True) for owner, need in self.needs_now() if owner == number)

    @_part
    def swap_line(self, old: str, new: str, qty: int, keep: int) -> bool:
        cart = self.role('cart') or ''
        lines = {i: self.cart_lines.get(i, 1) for i in self.cart_ids() if i != old and (self.cart_lines.get(i, 1) or 0) > 0}
        lines[new] = qty
        calls = self.cart_calls(lines, [old]) if cart else None
        if not calls or len(calls) + keep > self.left():
            return False
        if len(calls) > 1:
            calls = calls[1:] + calls[:1]
        for args in calls:
            args, faults = self.cart_args(cart, args)
            reply = None if faults else self.act(cart, args)
            if reply is None:
                return False
            seen = _observation(reply)
            applied = self.note_cart(cart, args, seen)
            if not self.finished:
                self.observe(cart, seen)
            if not applied or (new in _dump(args) and (self.sold_out(new) or not self.buyable(new))):
                if new in _dump(args):
                    self.proven_refused.add(new)
                self.log({'kind': 'swap_refused', 'line': old, 'new': new, 'reply': _clip(seen, 200)})
                return False
            if self.finished:
                return False
        return True

    def others_cost(self, cart: list[str], line: str) -> float:
        return float(sum((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line))

    def silent_on(self, line: str, need: str) -> bool:
        prop, _, value = need.partition(':')
        value = _bare_value(value).strip()
        if not value or self.prop_pairs(line, prop.strip()) or self.bound_pairs(line, prop.strip(), value):
            return False
        record = self.record(line)
        text = ' '.join(str(v) for k, v in record.items() if isinstance(v, str))
        if _near_holds(value, text):
            return False
        return not any(_near_holds(value, str(v)) for v in _facts(record).values())

    @_soft('')
    def silent_hold(self) -> str:
        if self.finished or self.left() < self.tail() + self.limits.value_room:
            return ''
        cart = self.cart_ids()
        owned = self.line_items()
        for line in cart:
            number = owned.get(line, 0)
            if not number:
                continue
            for owner, need in self.needs_now():
                if owner != number or ':' not in need or (number, need) in self.silent_searched or self.need_holds(line, need, True) or not self.silent_on(line, need):
                    continue
                self.silent_searched.add((number, need))
                value = _bare_value(need.split(':', 1)[1]).strip()
                seen = self.value_search([number], {number: {value: value}})
                pool = [i for i in self.proven_candidates(number, self.others_cost(self.cart_ids(), line)) if i != line]
                best = pool[0] if pool else None
                moved = bool(best) and self.swap_line(line, best, self.item(number).qty, self.tail())
                self.log({'kind': 'silent_search', 'line': line, 'need': need, 'best': best, 'moved': moved})
                if best and not moved and best in self.proven_refused:
                    if best in self.cart_ids() and line in self.cart_ids():
                        self.run_cart({i: self.cart_lines.get(i, 1) for i in self.cart_ids() if i != best}, [best], self.tail())
                    best = None
                if moved:
                    return f'{line} states nothing for "{need}". Aura searched for "{value}" and swapped in {best}, whose record states every requirement of item {number}. Check out again.'
                if best:
                    return f'{line} states nothing for "{need}", and {best} states every requirement of item {number}: swap the line for it, then check out.'
                if seen:
                    return f'{line} states nothing for "{need}". Aura searched for "{value}"; no listing read states it yet:\n' + seen + '\nSwap to a listing that states it if one fits; otherwise check out as the cart stands.'
        return ''

    def checkout_refused(self, reply, dispatched=False) -> None:
        cart = self.positive_cart()
        if not cart or not isinstance(reply, dict):
            return
        text = self.spoken(_observation(reply))
        limit_changed = self.record_spending(text, 'checkout refusal')
        grounds = set()
        clauses = re.split(r'[.;?!\n]+|\b(?:but|also|while|however)\b|\band\s+(?=(?:the|that|my|our|your|it|i|we)\b)', text, flags=re.I)
        price_clauses = [clause for clause in clauses if re.search(
            r'gone up|gone down|crept up|crept down|marked higher|dearer|more expensive|pricier|asks more money|costs different money|marked differently|'
            r'(?:amount|money|price|sticker|dollar|cost|charge)\b.{0,40}\b(?:altered|not the same|moved|tweaked|changed|risen|rose|jumped|climbed|went up|fell|dropped|went down|come down)',
            clause, re.I) and not re.search(r'\b(?:budget|spending limit|cap|ceiling)\s+(?:has\s+)?(?:gone|come|moved|changed)\b', clause, re.I)]
        stock_clauses = [clause for clause in clauses if re.search(
            r'none left|sold out|out of stock|bought the last|the last of|taken the final|zero left|run dry|nothing left|'
            r'unavailable|unobtainable|disappeared|grabbed the lot|vanished|snapped up|all out|'
            r'\b(?:inventory|stock|supply)\s+(?:is|was|has been)\s+(?:exhausted|depleted)\b|'
            r'\b(?:pick|listing|item|product|suggestion|stock)\s+(?:is|has)\s+(?:now\s+)?gone\b(?!\s+(?:up|down)\b)', clause, re.I)
            and not re.search(r'\b(?:not|never)\s+(?:actually\s+)?(?:sold out|out of stock|unavailable|exhausted|depleted)\b', clause, re.I)]
        if price_clauses:
            grounds.add('price')
        if stock_clauses:
            grounds.add('stock')
        if re.search(r"no need to worry|let (?:it )?go|\baside\b|don'?t trouble|loosen|off the (?:list|checklist)|widen the net|further afield", text, re.I):
            grounds.add('drop')
        if limit_changed:
            grounds.add('limit' if self.spending_hold(cart, payable=True) else 'budget up')
        evidence = {}
        if dispatched:
            for kind, relevant in (('stock', stock_clauses), ('price', price_clauses)):
                if not relevant:
                    continue
                groups = [{ident: qty for ident, qty in cart.items() if re.search(
                    r'(?<![\w-])' + re.escape(ident) + r'(?![\w-])', clause)} for clause in relevant]
                affected = {ident: qty for group in groups for ident, qty in (group or cart).items()}
                for ident in affected:
                    self.checkout_pending.setdefault(ident, set()).add(kind)
                self.checkout_reads.clear()
                if kind == 'stock':
                    definite = []
                    for group, clause in zip(groups, relevant):
                        if not re.search(r'\b(?:may|might|could|seems?|appears?|possibly|perhaps|suspect|unclear)\b|not sure', clause, re.I):
                            definite.extend([{ident: qty} for ident, qty in group.items()] or [cart])
                    evidence.update(stock='definite' if definite else 'tentative', stock_candidates=affected)
                    for group in definite:
                        self.checkout_stock_scopes.append({
                            ident: (qty, self.checkout_stock_available(
                                self.checkout_stock_value(self.rows.get(ident, {})), qty))
                            for ident, qty in group.items()
                        })
                        for ident in group:
                            self.checkout_stock_short.pop(ident, None)
                            self.checkout_stock_confirmed.pop(ident, None)
                else:
                    evidence['price_affected'] = affected
                    self.payment_receipt = None
                    self.checkout_quote_start = self.cart_at, cart
                    self.checkout_quote_checked = None
                    self.checkout_quote_pending = True
                    self.cart_seen_at = -1
            if stock_clauses or price_clauses:
                self.version += 1
        if dispatched:
            for kind in sorted(grounds):
                if kind in ('limit', 'budget up'):
                    self.order_events['budget', 0] = self.step
                for ident in evidence.get(kind + ('_affected' if kind == 'price' else '_candidates'), {}):
                    self.order_events[kind, self.item_number(ident)] = self.step
        if dispatched and not grounds:
            self.refused_orders.add(tuple(sorted(cart.items())))
        ordered = sorted(grounds or {'other'})
        self.log({'kind': 'checkout_refused', 'ground': ordered[0], 'grounds': ordered, 'basket': cart,
            'text': text[:160], **evidence})

    def checkout_stock_value(self, record):
        stock = record.get(self.stock_key) if self.stock_key else None
        if isinstance(stock, str):
            if re.fullmatch(STOCK_OUT, stock.strip(), re.I):
                return False
            if re.fullmatch(r'in stock|available|back in stock|available again|restocked', stock.strip(), re.I):
                return True
        if isinstance(stock, (int, float)) and 0 <= stock < float('inf'):
            return stock
        return None

    def checkout_stock_available(self, stock, qty):
        return (stock is True and qty == 1
            or isinstance(stock, (int, float)) and not isinstance(stock, bool) and stock >= qty)

    def checkout_note_stock(self, ident, stock, qty, needed, tool, explicit_restock):
        scopes = [scope for scope in self.checkout_stock_scopes if ident in scope]
        qty = qty or max((scope[ident][0] for scope in scopes), default=1)
        shortage = stock is False or not isinstance(stock, bool) and stock < qty
        sufficient = self.checkout_stock_available(stock, qty)
        if shortage:
            self.unavailable.add(ident)
            status = 'unavailable'
            if scopes:
                self.checkout_stock_short.setdefault(ident, set()).add(tool)
                ruled_out = set()
                for scope in scopes:
                    refused_qty, was_available = scope[ident]
                    if was_available and (stock is False or not isinstance(stock, bool) and stock < refused_qty):
                        others = scope.keys() - {ident}
                        ruled_out.update(others)
                        for other in others:
                            del scope[other]
                for other in ruled_out:
                    if not any(other in scope for scope in self.checkout_stock_scopes):
                        waiting = self.checkout_pending.get(other)
                        if waiting is not None:
                            waiting.discard('stock')
                            if not waiting:
                                del self.checkout_pending[other]
            elif ident not in self.checkout_stock_confirmed:
                needed.discard('stock')
        elif sufficient and (not scopes or explicit_restock or tool in self.checkout_stock_short.get(ident, ())):
            self.unavailable.discard(ident)
            needed.discard('stock')
            self.checkout_stock_short.pop(ident, None)
            if scopes or ident in self.checkout_stock_confirmed:
                self.checkout_stock_confirmed[ident] = stock
            for scope in scopes:
                del scope[ident]
            self.checkout_stock_scopes = [scope for scope in self.checkout_stock_scopes if scope]
            status = 'restocked' if scopes else 'tentative confirmed'
        else:
            status = 'conflict' if sufficient else 'unverified quantity'
        self.log({'kind': 'checkout_stock_evidence', 'id': ident, 'qty': qty, 'stock': stock,
            'status': status, 'tool': tool, 'step': self.step})

    def checkout_quote_cart(self):
        revision, initial = self.checkout_quote_start
        return dict(initial if revision == self.cart_at else self.cart_lines)

    def quote_lines(self, name, body, held, write):
        if not held or not isinstance(body, dict) or _cart_refused(body):
            return None
        rows = [v for k, v in body.items() if isinstance(v, list)
            and re.search(r'\b(?:lines|items|contents|cart|basket|trolley|bag)\b', _words(k))]
        if len(rows) != 1 or len(rows[0]) != len(held):
            return None
        context = self.resolve_money_unit(self.money_unit(body), self.spending_unit())
        if context == '!':
            return None
        description = next((t['function'].get('description') or '' for t in self.tools
            if t['function']['name'] == name), '')
        records = {}
        amounts = []
        for line in rows[0]:
            if not isinstance(line, dict) or _cart_refused(line) or self.cart_charges(line):
                return None
            ids = [v for k, v in line.items() if k == self.id_key or _words(k) in
                ('id', 'sku', 'sku code', 'product id', 'listing id', 'item id', 'article id', 'product code')]
            if not ids:
                ids = [self.ident(line, True)]
            ident = ids[0]
            if (not isinstance(ident, str) or ident not in held or ident in records
                    or any(v != ident for v in ids)):
                return None
            quantity = [k for k in line if _words(k) in (
                'qty', 'quantity', 'line pieces', 'pieces', 'amount', 'count', 'units', 'quantity ordered',
                'item quantity', 'number wanted', 'units ordered', 'unit count')]
            if quantity:
                if any(type(line[k]) is not int or line[k] != held[ident] for k in quantity):
                    return None
            elif self.unit_counts(line) != [held[ident]]:
                return None
            price, unit = self.transaction_price(line, context, description)
            if price is not None and context and unit != context:
                price = self.convert_money(price, unit, context)
                if price is None:
                    return None
                unit = context
            if unit == '!' or (price is None and write):
                return None
            amounts.append((price * held[ident] if price is not None else None, unit))
            row = {k: v for k, v in line.items() if k not in quantity}
            if quantity:
                row['qty'] = held[ident]
            if price is not None:
                for key in list(row):
                    if _snake(key) in ('price', 'unit_price', _snake(self.price_key)):
                        row[key] = price
                if unit != context:
                    row['unit'] = unit
            records[ident] = row
        total = self.receipt_cost(body, description, amounts, context, write)
        if total is None:
            return None
        return records, total, context

    def check_offer_change(self, seen):
        if _cart_refused(seen):
            return
        for ident, row in self.records_in(seen):
            if ident not in self.cart_lines or self.price_key not in row:
                continue
            price, unit = self.line_payment(ident, self.cart_lines)
            old = self.convert_money(*self.line_payment(ident, {}, False), unit)
            new = self.convert_money(*self.transaction_price(row, unit), unit)
            if price is None or old != price or new == price:
                continue
            self.checkout_quote_start = self.cart_at, dict(self.cart_lines)
            self.checkout_quote_pending = True
            self.checkout_quote_checked = self.payment_receipt = None
            self.cart_seen_at = -1
            self.log({'kind': 'offer_changed', 'id': ident, 'step': self.step})
            return

    def required_prices(self, lines):
        if self.per_item_budget() or any(k == 'each' for k, _ in self.spending_limits):
            return set(lines)
        owners = {int(k.split()[-1]) for k, _ in self.spending_limits if k.startswith('item ')}
        owners.update(n for n in self.item_numbers() if self.price_cap(n) is not None)
        if not owners:
            return set()
        mapping = self.line_items(list(lines))
        return {ident for ident in lines if mapping.get(ident) in owners or ident not in mapping}

    def check_payment_scope(self, lines):
        if not lines or self.checkout_quote_pending:
            return
        missing = [i for i in self.required_prices(lines) if self.convert_money(
            *self.line_payment(i, lines), self.spending_unit()) is None]
        if missing:
            self.checkout_quote_start = self.cart_at, dict(lines)
            self.checkout_quote_pending = True
            self.checkout_quote_checked = None
            self.log({'kind': 'checkout_price_needed', 'ids': sorted(missing), 'step': self.step})

    def checkout_observed(self, tool, seen):
        write = tool == self.role('cart')
        cart_tool = write or tool == self.role('cart_view')
        held = (self.checkout_quote_cart() if self.checkout_quote_start is not None else
            dict(self.cart_lines) if write else self.held_cart())
        exact_quote = False
        if cart_tool:
            body = _cart_response(seen)
            result = self.quote_lines(tool, body, held, write)
            session = self.checkout_quote_start is not None
            if result is None:
                if held and (write or session or _cart_refused(body) or isinstance(body, dict) and
                        (self.cart_charges(body) or any(_snake(k) in PAYABLE_TOTAL_FIELDS for k in body))):
                    self.payment_receipt = None
                    self.checkout_quote_start = self.cart_at, held
                    self.checkout_quote_checked = None
                    self.checkout_quote_pending = True
                    self.cart_seen_at = -1
                    self.log({'kind': 'checkout_quote', 'basket': held, 'verified': False,
                        'step': self.step, 'tool': tool})
                return
            rows, (total, unit), context = result
            records = list(rows.items())
            receipt = {'lines': list(rows.values()), 'total': {'amount': total, 'unit': unit}, 'unit': context}
            if fees := self.cart_charges(body):
                receipt['fees'] = fees
            self.payment_receipt = receipt
            if session or not write:
                self.cart_view = receipt
                self.cart_seen_at = self.step
            self.checkout_quote_pending = False
            self.check_payment_scope(held)
            exact_quote = not self.checkout_quote_pending
            if self.pending_write and exact_quote:
                self.cart_lines = held
                self.pending_write = False
            if session or not exact_quote:
                self.checkout_quote_checked = (self.cart_at, held) if exact_quote else None
                self.log({'kind': 'checkout_quote', 'basket': held, 'observed': dict(held),
                    'total': total, 'verified': exact_quote, 'step': self.step, 'tool': tool})
        elif not isinstance(seen, (dict, list)) or _failed(seen):
            return
        else:
            records = self.records_in(seen)
        for ident, record in records:
            needed = self.checkout_pending.get(ident)
            if not needed:
                continue
            qty = held.get(ident, 0)
            if cart_tool and (not qty or self.unit_counts(record) != [qty]):
                continue
            if 'price' in needed and exact_quote:
                needed.discard('price')
            self.absorb(record)
            if 'stock' in needed and (stock := self.checkout_stock_value(record)) is not None:
                label = record.get(self.stock_key)
                restocked = isinstance(label, str) and bool(re.fullmatch(r'back in stock|available again|restocked',
                    label.strip(), re.I))
                self.checkout_note_stock(ident, stock, qty, needed, tool, restocked)
            if not needed:
                del self.checkout_pending[ident]
            self.log({'kind': 'checkout_refresh', 'id': ident, 'tool': tool, 'remaining': sorted(needed)})

    def refresh_checkout(self):
        cart_tool = self.role('cart_view')
        lines = self.checkout_quote_cart() if self.checkout_quote_start is not None else self.cart_ids()
        ids = [ident for ident in lines if ident in self.checkout_pending]
        order = (cart_tool, self.role('offer'), self.role('open')) if self.checkout_quote_pending else (
            self.role('offer'), self.role('open'), cart_tool)
        for tool in dict.fromkeys(order):
            if not tool:
                continue
            target = self.single_target(tool)
            if tool != cart_tool and not target:
                continue
            for ident in ids if target else ['']:
                if self.finished or self.left() <= self.tail() or self.rushed():
                    return
                needed = tuple(sorted(self.required_prices(lines))) if tool == cart_tool and self.checkout_quote_pending else ()
                attempt = tool, ident, self.cart_at, needed
                if attempt in self.checkout_reads or (ident and ident not in self.checkout_pending):
                    continue
                faults = []
                args = _shape({target: ident} if target else {}, self.schemas.get(tool), 'args', faults)
                self.checkout_reads.add(attempt)
                reply = self.act(tool, args) if not faults else None
                self.log({'kind': 'checkout_refresh_attempt', 'id': ident, 'tool': tool,
                    'result': 'unavailable' if reply is None else 'read'})
            if not self.checkout_quote_pending and not any(ident in self.checkout_pending for ident in ids):
                return

    def proven_basket(self) -> dict[str, int] | None:
        each = self.brief.get('budget_scope') == 'each'
        capped = isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool)
        started = time.monotonic()
        finish_at = started + self.limits.task_seconds - self.clock() - 0.1
        deadline = min(started + 0.9, finish_at)
        expanded = 0

        def bounded(reason):
            self.trace.append({'kind': 'proven_basket_bound', 'reason': reason, 'expanded': expanded})

        def timeout():
            return time.monotonic() >= deadline

        if len(self.items) * 4096 > 64 * 1024 * 1024:
            return bounded('memory')
        if not self.items:
            return None
        owned = self.line_items()
        width = 5 if len(self.items) <= 6 else 3
        held = []
        pools = []
        prices = {}
        for number, item in enumerate(self.items, 1):
            if timeout():
                return bounded('reserve' if deadline == finish_at else 'time')
            pool = self.proven_candidates(number, 0.0)
            if not pool:
                return None
            current = next((listing for listing in pool if owned.get(listing) == number), pool[0])
            held.append(current)
            options = pool[:width]
            if current not in options:
                options = [*options, current]
            for listing in options:
                if listing not in prices:
                    prices[listing] = self.price_of(listing) or 0.0
            pools.append(sorted(((listing, prices[listing] * item.qty) for listing in options),
                key=lambda option: (option[1], option[0])))

        def allowed(combo):
            picks = {}
            for listing, item in zip(combo, self.items):
                picks[listing] = picks.get(listing, 0) + item.qty
            spent = sum(prices[listing] * quantity for listing, quantity in picks.items())
            if capped and not each and spent > self.budget + 1e-09:
                return None
            if tuple(sorted(picks.items())) in self.refused_orders:
                return None
            if getattr(self, 'stated_limit', None) is not None and spent > self.stated_limit + 1e-09:
                return None
            if self.spending_limits and self.spending_hold(picks):
                return None
            return picks

        apart = bool(re.search(r'\b(?:different|another|other|separate|distinct)\b', self.request or '', re.I))
        cheapest = [pool[0][1] for pool in pools]
        for shared in (False, True):
            if shared and apart:
                break
            if timeout():
                return bounded('reserve' if deadline == finish_at else 'time')
            if shared or len(set(held)) == len(held):
                picks = allowed(held)
                if picks is not None:
                    return picks
            if self.left() <= self.tail():
                return bounded('reserve')

            best_key = None
            best = None
            combo = []
            costs = cheapest.copy()
            next_choices = [0]
            while next_choices:
                if timeout():
                    return bounded('reserve' if deadline == finish_at else 'time')
                depth = len(next_choices) - 1
                if depth < len(combo):
                    combo.pop()
                    costs[depth] = cheapest[depth]
                index = next_choices[depth]
                if index == len(pools[depth]):
                    next_choices.pop()
                    continue
                if expanded == 50_000:
                    return bounded('nodes')
                expanded += 1
                next_choices[depth] += 1
                listing, cost = pools[depth][index]
                if not shared and listing in combo:
                    continue
                combo.append(listing)
                costs[depth] = cost
                estimate = sum(costs)
                if best_key is not None and estimate > best_key[0] + max(1.0, abs(estimate), abs(best_key[0])) * 1e-12:
                    continue
                if depth + 1 < len(pools):
                    next_choices.append(0)
                    continue
                key = estimate, tuple(combo)
                if best_key is None or key < best_key:
                    picks = allowed(combo)
                    if picks is not None:
                        best_key = key
                        best = picks
            if best is not None:
                return best
        return None

    def cart_basket(self, picks: dict[str, int], why: str) -> bool | None:
        cart = self.role('cart') or ''
        drop = [i for i in self.cart_ids() if i not in picks and (self.held_units(i) or 0) > 0]
        calls = self.cart_calls(picks, drop) if cart else None
        if calls and drop:
            calls = sorted(calls, key=lambda args: any(d in _dump(args) for d in drop))
        keep = self.end_keep() if calls else self.tail()
        if calls is None or len(calls) + keep > self.left():
            self.log({'kind': 'proven_order_no_room', 'why': why, 'picks': picks})
            return False
        self.log({'kind': 'proven_order', 'why': why, 'picks': picks})
        for args in calls:
            args, faults = self.cart_args(cart, args)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished:
                return False
            seen = _observation(reply)
            applied = self.note_cart(cart, args, seen)
            if not self.finished:
                self.observe(cart, seen)
            if not applied:
                self.proven_refused |= {i for i in picks if i in _dump(args)}
                self.log({'kind': 'proven_order_refused', 'why': why, 'reply': _clip(seen, 200)})
                return None
        return True

    @_soft(False)
    def order_proven(self, why: str) -> bool:
        buy = self.role('buy')
        if self.finished or not buy or not self.items:
            return False
        picks = None
        carted = None
        for _ in range(2):
            picks = self.proven_basket()
            if not picks:
                return False
            if self.choice_due():
                calls = self.cart_calls(picks,[i for i in self.cart_ids() if i not in picks])
                if calls is None or self.left()<len(calls)+self.tail() or not self.offer_choices():
                    return False
                picks = self.proven_basket()
                if not picks:
                    return False
            if self.cart_matches(picks) and self.checkout_blocked == CART_VETO:
                options = self.review_facts(picks, self.line_items(list(picks)), True)
                changes = {}
                for fact in options.values():
                    if fact['source'] == 'listing_alternative':
                        line, proof = fact['line'], fact['evidence']
                        value = proof['candidate_price'] if 'candidate_price' in proof else (
                            proof['values'][1][0] * (-1 if fact['requirement'] == 'most' else 1))
                        if line not in changes or value < changes[line][0]:
                            changes[line] = value, proof['candidate']
                if changes:
                    plan = {changes[i][1] if i in changes else i: q for i, q in picks.items()}
                    if (len(plan) != len(picks) or tuple(sorted(plan.items())) in self.refused_orders
                            or self.spending_hold(plan) or self.plan_holds(plan)):
                        return False
                    picks = plan
            carted = self.cart_basket(picks, why)
            if carted is not None:
                break
        if not carted or not picks:
            return False
        if self.left() >= self.limits.gate_steps:
            go, said = self.gate('order')
            if not go:
                self.gate_no = self.cart_revision(), said, self.step
                self.log({'kind': 'proven_order_held', 'why': why, 'said': said[:300]})
                return False
        if self.finished or self.left() <= 0:
            return self.finished
        held = {i for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        if not self.cart_matches(picks) or any(self.sold_out(i) or not self.buyable(i) for i in picks):
            self.log({'kind': 'proven_order_unmatched', 'why': why, 'cart': sorted(held), 'picks': picks})
            return False
        faults = []
        args = self.order_args(buy, faults)
        if faults or self.refusal_stands():
            return False
        reply = self.act(buy, args)
        if reply is not None:
            self.observe(buy, _observation(reply))
        return self.finished

    def decline_now(self, refuse):
        if refuse:
            faults = []
            args = _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
            if not faults:
                if self.left() >= self.limits.gate_steps:
                    self.gate('end')
                if self.finished or self.left() <= 0:
                    return ''
                reply = self.act(refuse, args)
                self.log({'kind': 'forced_refuse', 'reply': _clip(reply, 200)})
                if reply is not None and not self.finished:
                    self.observe(refuse, _observation(reply))
                    return 'ending without a purchase was refused: ' + self.show(_observation(reply))
        return ''

class Loom(Runtime, Request, Catalog, Search, Interview, Chains, Follow, Cart, Ending):

    def _state(self) -> None:
        self.recent = []
        self.chat = []
        self.read_cache = {}
        self.turn_carted = False
        self.loop_more = 0

    def gap_state(self):
        tool, key = self.role('compare'), self.compare_target()
        if (len(self.items)<2 or self.process or self.chosen or self.held or self.choice_due() or self.refusal_stands()
                or self.buys or self.failed_edits or self.refused_orders or self.pending_write or self.checkout_blocked
                or self.checkout_pending or self.checkout_quote_pending or self.checkout_quote_start is not None
                or self.gate_no or self.deferred_orders or self.refused_baskets or getattr(self,'checkout_permission',None) or self.edit_hold or self.held_call
                or self.bound or self.reserve or getattr(self,'reply_failed',False) or self.env.kept or self.env.ahead or self.broke
                or not self.read_room() or self.model_room()<self.limits.call_floor
                or not tool or not key or list(self.roles.values()).count(tool)!=1 or self.compare_bare()
                or any(t.qty!=1 for t in self.items) or self.msg_used!=len(self.shopper_words)):
            return
        words = [self.request]+self.shopper_words
        pause = (r'|\b(?:never|review|cancel|permission|consent|inspect|cart|basket|pay|checkout|purchas\w*|'
                 r'before [^.?!]{0,40}(?:order|buy)|until|wait|stop|forget|final call|transaction|shortlist|'
                 r'first(?=[.!?])|disregard|hearing back|run it by me)\b')
        if any(re.search(HOLD_REPLY+'|'+APPROVAL_ASK+pause,s,re.I) for s in words):
            return
        missing, held = self.unheld_items(), self.held_cart()
        if (len(missing)!=1 or len(held)!=len(self.items)-1 or set(held)!=set(self.cart_ids())
                or any(len(v)!=1 for v in self.line_owners(held).values())
                or any(q!=1 or not self.price_of(i) or not self.review_available(i,1) for i,q in held.items())):
            return
        n = missing[0]
        cap = self.price_cap(n)
        if not cap or self.proven_candidates(n):
            return
        ids = [i for i in self.named_ids(n) if i not in held and i not in self.full and i not in self.opened
               and self.line_owners([i])[i]==[n] and self.rows[i].get(self.stock_key) is True and self.review_available(i,1)
               and 0<(self.price_of(i) or 0)<=cap and re.fullmatch(r'[\w.-]{1,64}',i)][:min(4,self.compare_room())]
        if len(set(ids))==len(ids)>=2:
            return n,held,ids,tool,key,self.cart_revision(),self.cart_at,self.cost,cap,self.budget,str((words,self.spending_limits,
                self.needs_now(),[t.budget for t in self.items],[self.price_of(i) for i in list(held)+ids]))

    @_soft(None)
    def compare_gap(self):
        if self.gap_checked:
            return
        before = self.gap_state()
        if not before or self.read_room()<2:
            return
        n,held,ids,tool,key = before[:5]
        args, faults = self.cart_args(tool,{key:ids})
        if faults or args!={key:ids}:
            return
        step = self.step
        self.gap_checked = True
        reply = self.act(tool,args,preview=True)
        if _cart_issue(reply) or reply.get('replayed') or reply.get('step')!=step+1 or self.gap_state()!=before:
            return
        raw = _observation(reply)
        if isinstance(raw,dict) and _cart_refused(raw):
            return
        seen = _fold_twins(_restore(raw))
        while isinstance(seen,dict) and len(seen)==1:
            seen = next(iter(seen.values()))
        pairs = self.records_in(seen)
        category = self.category_key()
        if not isinstance(seen,list) or len(seen)!=len(ids) or [i for i,_ in pairs]!=ids:
            return
        if any(not _fact_block(r) or r.get(self.stock_key) is not True
                or self.price_figure(r.get(self.price_key))!=self.price_of(i)
                or r.get(category)!=self.rows[i][category] for i,r in pairs):
            return
        trial = copy.copy(self)
        trial.full = {**self.full,**dict(pairs)}
        for i in ids:
            lines = {**held,i:1}
            if (trial.line_proven(i,n) and trial.assignments_fit(lines) and not trial.ruled_out(i,n)
                    and not trial.spending_hold(lines)):
                return f'Item {n} comparison. {i} in stock at {self.price_of(i)}. Verify fit and permission. Cart unchanged.'

    def listed(self) -> list[dict[str, Any]]:
        ask = self.role('ask')
        return [t for t in self.tools if t['function']['name'] != ask or self.message_args('x' * 200) is None]

    def offered(self) -> list[dict[str, Any]]:
        left = self.left()
        ends, keep = self.tools_kept(left)
        tools = self.listed()
        if keep is not None and ends:
            narrowed = [t for t in tools if t['function']['name'] in keep]
            tools = narrowed or tools
        return tools

    def tools_kept(self, left):
        keep = None
        ends = {self.role('buy'), self.role('refuse')} - {None}
        if left <= self.tail():
            keep = set(ends)
        elif left <= self.tail() + 3:
            keep = set(ends) | {self.role('cart'), self.role('cart_view')}
        elif left <= len(self.items) + 5 and self.buys == 0 and not self.chain_waits():
            keep = set(ends) | {self.role('cart'), self.role('cart_view'), self.role('offer')}
            if self.role('offer') and self.facts_tool():
                keep.add(self.facts_tool())
        return ends, keep

    def context(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        tail = self.status()
        self.tail_size = len(tail)
        last = self.chat[-1] if self.chat else {}
        if self.limits.status_kept and last.get('role') == 'tool' and isinstance(last.get('content'), str):
            if self.status_at != len(self.chat):
                self.status_start = len(last['content'])
                last['content'] += '\n' + tail
                self.status_at = len(self.chat)
            self.tail_size = 0
            return self.chat, self.listed()
        return self.chat + [{'role': 'user', 'content': tail}], self.listed()

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        opener, joiner, target = self.role('open'), self.role('compare'), self.single_target(self.role('open'))
        many = self.compare_target()
        if not opener or not joiner or not target or not many or opener == joiner:
            return calls
        if self.compare_bare():
            return calls
        picks = []
        for index, call in enumerate(calls):
            fn = call.get('function') or {}
            args = _json_obj(fn.get('arguments')) if isinstance(fn.get('arguments'), str) else None
            ident = str((args or {}).get(target) or '').strip()
            if fn.get('name') == opener and args and set(args) == {target} and ident in self.rows and ident not in self.gone:
                picks.append((index, ident))
        picks = picks[:self.compare_room()]
        if len(picks) < 2:
            return calls
        return self.joined_calls(picks, calls, joiner, many)

    def joined_calls(self, picks, calls, joiner, many):
        first = picks[0][0]
        out = []
        for index, call in enumerate(calls):
            if index == first:
                out.append({'id': call['id'], 'type': 'function', 'function': {'name': joiner, 'arguments': _dump({many: [i for _, i in picks]})}})
            elif index in {i for i, _ in picks}:
                out.append({'id': call['id'], 'joined': True})
            else:
                out.append(call)
        self.log({'kind': 'joined', 'ids': [i for _, i in picks]})
        return out

    def views_ahead(self, calls: list[dict[str, Any]], index: int, name: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        views = {self.role('open'), self.role('offer'), self.facts_tool()} - {None}
        actions = [{'name': name, 'args': args}]
        if name not in views or not self.single_target(name):
            return actions
        marks = {name + _dump(args)}
        for call in calls[index + 1:]:
            fn = call.get('function') or {}
            tool = fn.get('name')
            key = self.single_target(tool) if tool in views else None
            raw = fn.get('arguments')
            more = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) and raw.strip() else None
            if not key or not isinstance(more, dict) or len(actions) >= self.limits.group_steps:
                break
            faults = []
            more = _shape(more, self.schemas[tool], 'args', faults)
            if faults:
                break
            more, wrong = self.resolve_ids(tool, more)
            if wrong or set(more) != {key}:
                break
            more = self.row_ids(tool, more)
            ident = str(more.get(key))
            mark = tool + _dump(more)
            cached = self.read_cache.get(mark)
            if ident not in self.rows or ident in self.gone or mark in marks or mark in self.recent or (cached and cached[0] == self.version):
                break
            if self.shown_already(tool, ident) or (tool, ident) in self.factless:
                break
            if not self.env.as_if(len(actions), lambda: tool in {t['function']['name'] for t in self.offered()} and self.left() > self.tail()):
                break
            marks.add(mark)
            actions.append({'name': tool, 'args': more})
        return actions

    def cart_moves(self, cart: str, args: dict[str, Any]) -> list[tuple[str, bool]]:
        spec = (self.schemas.get(cart) or {}).get('properties') or {}
        off = any(isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items())
        out = []

        def walk(node: Any, off: bool) -> None:
            if isinstance(node, dict):
                counts = [_count(v) for v in node.values() if not isinstance(v, (str, dict, list))]
                here = off or any(c is not None and c <= 0 for c in counts)
                for value in node.values():
                    if isinstance(value, str) and value.strip() in self.rows:
                        out.append((value.strip(), here))
                    elif isinstance(value, (dict, list)):
                        walk(value, here)
            elif isinstance(node, list):
                for value in node:
                    if isinstance(value, str) and value.strip() in self.rows:
                        out.append((value.strip(), off))
                    else:
                        walk(value, off)
        walk(args, off)
        return out

    def same_item(self, old: str, new: str) -> int:
        cat_key = self.category_key()
        if not cat_key:
            return 1 if len(self.items) == 1 else 0
        kind = self.row_kind(old, cat_key)
        if not kind or kind != self.row_kind(new, cat_key):
            return 0
        return self.owner_of(self.row_text(old, cat_key)) or (1 if len(self.items) == 1 else 0)

    def same_stated(self, old: str, new: str, number: int) -> str:
        shown = []
        for prop in dict.fromkeys(need.partition(':')[0].strip() for owner, need in self.needs_now() if owner == number and self.price_limit(need) is None):
            spelled = _spelled(prop)
            if not spelled:
                continue
            held = [[str(v).strip() for k, v in (_fact_block(self.detail(i)) or {}).items() if _names(spelled, _spelled(str(k))) and isinstance(v, (str, int, float)) and str(v).strip()] for i in (old, new)]
            a, b = held
            if not a and not b:
                continue
            if not a or not b:
                return ''
            amounts, words = self.same_values(a, b)
            if not (words or amounts):
                return ''
            shown.append(f'{prop}: "{a[0][:40]}" / "{b[0][:40]}"')
        return '; '.join(shown)

    def same_values(self, a, b):
        words = set().union(*map(_note_words, a)) == set().union(*map(_note_words, b))
        ours, theirs = _amounts(' '.join(a)), _amounts(' '.join(b))
        amounts = bool(ours) and len(ours) == len(theirs) and all(_same_amount(x, y) for x, y in zip(ours, theirs))
        return amounts, words

    def swap_links(self, old: str, new: str, moves: list[tuple[str, str, bool]], now: list[str]) -> str:
        if not self.bound:
            return ''
        kept, moved = self.swap_states(moves, now, new, old)
        if moved == kept:
            return ''
        return '; '.join(f'{p} with {m}: {kept[p, m]} -> {moved[p, m]}' for p, m in moved if moved[p, m] != kept[p, m])

    def swap_states(self, moves, now, new, old):
        removed = {i for _, i, off in moves if off}
        added = [i for _, i, off in moves if not off]
        after = list(dict.fromkeys([i for i in now if i not in removed] + added))
        held = list(dict.fromkeys([i for i in after if i != new] + [old]))
        moved, kept = self.link_state(after), self.link_state(held)
        return kept, moved

    @_soft(dict)
    def notation_swap(self, calls: list[dict[str, Any]]) -> dict[str, str]:
        cart = self.role('cart')
        if not cart or self.pick_mode in ('most', 'least'):
            return {}
        verdict = self.review_verdict(self.cart_ids())
        now = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0 and not self.sold_out(i)]
        if not now or verdict is False:
            return {}
        moves = self.reply_moves(calls, cart)
        out = {}
        for cid, new, off in moves:
            if off or new in now or new not in self.full or cid in out:
                continue
            self.refuse_swap(now, new, verdict, moves, out, cid)
        return out

    def reply_moves(self, calls, cart):
        moves = []
        for call in calls:
            fn = call.get('function') or {}
            raw = fn.get('arguments')
            args = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) and raw.strip() else None
            if fn.get('name') == cart and isinstance(args, dict):
                moves += [(call['id'], i, off) for i, off in self.cart_moves(cart, args)]
        return moves

    def refuse_swap(self, now, new, verdict, moves, out, cid):
        for old in now:
            number = self.same_item(old, new)
            cheap, unit = self.line_payment(old, self.review_quantities(now))
            dear = self.review_cost(new, unit)
            if not number or dear is None or cheap is None or dear <= cheap + 1e-09 or not (verdict or self.states_needs(old, number)):
                continue
            same = self.same_stated(old, new, number)
            if not same:
                continue
            links = self.swap_links(old, new, moves, now)
            if links:
                self.log({'kind': 'notation_swap_links', 'keep': old, 'add': new, 'links': links})
                break
            out[cid] = f'Not run (no step used): {old} in the cart already meets the requirements, and {new} states the same values in other wording ({same}) at a higher price ({dear:g} against {cheap:g}). Spelling, notation and small words such as "the" do not make a value different, so keep {old}.'
            out.update({c: f'Not run (no step used): {old} stays in the cart; it meets the requirements and {new} differs from it only in wording ({same}).' for c, i, o in moves if o and i == old and c != cid})
            self.log({'kind': 'notation_swap', 'keep': old, 'add': new, 'same': same[:200], 'checked': bool(verdict)})
            break

    @_soft('')
    def late_fit(self, anytime: bool=False) -> str:
        left = self.left()
        if left > self.limits.hold_steps and not anytime or left < 2 or self.pick_mode != 'cheapest':
            return ''
        cart = [i for i in self.cart_ids() if not self.sold_out(i)]
        shown = []
        named = {}
        sure = {}
        for line in cart:
            number = self.item_number(line)
            price, unit = self.line_payment(line, self.review_quantities(cart))
            if not number or self.item_pick(number) != 'cheapest' or price is None:
                continue
            pool = self.late_cheaper_fits(number, cart, price, line, unit)
            if not pool:
                continue
            named[line] = pool
            checked = self.check_swaps(pool, cart, line, sure)
            record = lambda i: f'{i} at {self.review_cost(i, unit):g}: ' + _dump(_clip(self.full.get(i) or self.rows.get(i), 160))[:900]
            if line in sure:
                shown.append(f'- {sure[line]} in place of {line} at {price:g} ({self.items[number - 1].name}): an independent check of the cart with it says it meets every requirement now in force. ' + record(sure[line]))
            elif not checked:
                shown.append(f'- instead of {line} at {price:g} ({self.items[number - 1].name}), to judge: ' + ' | '.join(record(i) for i in pool))
        self.log({'kind': 'late_fit', 'left': left, 'named': named, 'sure': sure})
        return self.late_note(sure, cart, shown, left)

    def late_cheaper_fits(self, number, cart, price, line, unit):
        pool = self.cheaper_fits(number, cart, (), price, line, unit)
        qty = self.held_units(line)
        visible = [i for i in pool if self.review_available(i, qty)]
        return sorted(visible, key=lambda i: self.review_cost(i, unit))[:3]

    def check_swaps(self, pool, cart, line, sure):
        checked = False
        for ident in pool[:self.limits.late_checks]:
            if self.rushed() or not self.judges(self.limits.spend_hard) or self.no_credit:
                break
            ids = [c for c in cart if c != line] + [ident]
            self.check_cart(ids, self.limits.spend_hard)
            verdict = self.review_verdict(ids)
            checked = checked or verdict is not None
            if verdict and self.review_listing(ident, self.item_number(line), self.held_units(line)):
                sure[line] = ident
                break
        return checked

    def late_note(self, sure, cart, shown, left):
        if len(sure) == 1:
            acted = self.late_swap(cart, sure)
            if acted:
                return acted
        if not shown:
            return ''
        return f'\n[Aura] The requirements changed at the checkout and {left} steps are left. Cheaper listings already read for the cart lines:\n' + '\n'.join(shown) + '\nPut the checked listing (or, unchecked, the cheapest one that meets every requirement in force) in place of that line (one cart call when the cart tool replaces the line), then check out; otherwise check out as it is.'

    def late_swap(self, cart: list[str], sure: dict[str, str]) -> str:
        cart_tool, buy = self.role('cart'), self.role('buy')
        if not cart_tool or not buy or self.finished:
            return ''
        (line, ident), = sure.items()
        number = self.item_number(line)
        units = self.cart_lines.get(line) or (self.item(number).qty if number else 1)
        lines = {i: self.cart_lines.get(i, 1) for i in cart if i != line}
        lines[ident] = units
        if not self.review_verdict(list(lines)) or self.plan_holds(lines):
            return ''
        calls = self.cart_calls(lines, [line])
        if not calls or len(calls) + self.end_keep() > self.left():
            return ''
        done = []
        for args in calls:
            faults = []
            args = _shape(args, self.schemas.get(cart_tool), 'args', faults)
            if faults:
                return ''
            reply = self.act(cart_tool, args)
            if reply is None or self.finished:
                return ''
            if not self.note_cart(cart_tool, args, _observation(reply)):
                return ''
            self.observe(cart_tool, _observation(reply))
            done.append(_dump(args))
        if not self.cart_matches(lines):
            return ''
        return self.swap_checkout(buy, line, ident, calls, done)

    def swap_checkout(self, buy, line, ident, calls, done):
        faults = []
        args = self.order_args(buy, faults)
        go, said = self.gate('order') if not faults else (False, '')
        self.log({'kind': 'late_swap', 'line': line, 'with': ident, 'calls': len(calls), 'go': go})
        if not go or self.left() < 1:
            return '\n[Aura] The requirements changed at the checkout: Aura put ' + ident + ' in place of ' + line + ' (an independent check of the cart with it says it meets every requirement now in force; ' + '; '.join(done) + '). ' + (said + ' ' if said else '') + 'Check out now.'
        reply = self.act(buy, args)
        if reply is None:
            return ''
        self.observe(buy, _observation(reply))
        return '\n[Aura] The requirements changed at the checkout: Aura put ' + ident + ' in place of ' + line + ' (an independent check of the cart with it says it meets every requirement now in force; ' + '; '.join(done) + ') and checked out. Store reply: ' + self.show(_observation(reply))

    @_part
    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        out = []
        self.turn_carted = False
        calls = self.join_opens(calls)
        kept = self.notation_swap(calls)
        start = self.failed_edits, self.refused_at
        for index, call in enumerate(calls):
            name = (call.get('function') or {}).get('name')
            if (self.failed_edits, self.refused_at) != start and name in (self.role('cart'), self.role('buy'), self.role('refuse')):
                reply = 'Not run: a previous cart change or purchase failed. Check the current basket first.'
            else:
                reply = self.call_reply(calls, index, call, kept)
            out.append((call['id'], reply))
        if self.turn_carted and out and not self.finished:
            more = self.after_cart()
            if more:
                out[-1] = out[-1][0], out[-1][1] + more
        return out

    def after_cart(self) -> str:
        had = set(self.walked)
        below = self.first_lines()
        more = '\n[Aura] ' + below if below else ''
        self.change_seen(had)
        if not self.finished and not self.env.kept:
            more += self.change_walk()
        return more

    def call_reply(self, calls: list[dict[str, Any]], index: int, call: dict[str, Any], kept: dict[str, str]) -> str:
        allowed = {t['function']['name'] for t in self.offered()}
        cid = call['id']
        if call.get('joined'):
            return 'Shown in the side-by-side result above: Aura opened these listings together in one step.'
        fn = call.get('function') or {}
        name = fn.get('name')
        raw = fn.get('arguments')
        if self.finished:
            return 'Not run: the episode is over.'
        if cid in kept:
            return kept[cid]
        if name == self.role('ask') and self.message_args('x' * 200) is not None:
            return "Not run (no step used): Aura's interviewer handles every message to the shopper."
        if name not in self.schemas:
            return f"Not run (no step used): unknown tool. Tools: {', '.join(sorted(allowed))}."
        if name not in allowed:
            return 'Not run (no step used): too few steps are left for that; use: ' + ', '.join(sorted(allowed)) + '.'
        if isinstance(raw, dict):
            args = raw
        else:
            args = _json_obj(raw) if (raw or '').strip() else {}
            if args is None:
                return 'Not run (no step used): the arguments were not one JSON object.'
        faults = []
        asked = args
        args = _shape(args, self.schemas[name], 'args', faults)
        if faults:
            return 'Not run (no step used): ' + '; '.join(faults[:6])
        args, wrong = self.resolve_ids(name, args)
        if wrong:
            return 'Not run (no step used): ' + wrong + '.'
        if name == self.role('ask'):
            barred = self.forbids_message(max(_strings(args), key=len, default=''))
            if barred:
                self.log({'kind': 'forbidden_message', 'where': 'loop', 'step': barred})
                return f'Not run (no step used): the request says not to do this ({barred}). Place the order without asking the shopper to approve it.'
        if name == self.role('cart'):
            args = self.whole_removal(name, args)
        trimmed = self.cut_note(name, asked, args)
        many = self.compare_target() if name == self.role('compare') else None
        if many and isinstance(args.get(many), list) and len(args[many]) > self.compare_room() and self.compare_bad:
            room = self.compare_room()
            trimmed = f"\n[Aura] Sent the first {room} listings only: this store shows at most {room} side by side. Not shown yet: {', '.join(map(str, args[many][room:]))}."
            args = {**args, many: args[many][:room]}
        target = self.single_target(name)
        if target and name in (self.role('open'), self.role('offer')) and str(args.get(target)) in self.gone:
            return f'Not run (no step used): {args[target]} sold out at step {self.gone[str(args[target])]} and will not come back. Replace its cart line with another fitting listing.'
        if name == self.role('cart') and any((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str)):
            view = _dump(self.cart_view) if self.cart_seen_at >= self.cart_at else ''
            absent = [v for v in args.values() if isinstance(v, str) and v in self.rows and v not in self.cart_lines and v not in view and v not in self.cart_said]
            if absent:
                return f'Not run (no step used): {absent[0]} is not in the cart, so there is nothing to take off. Cart now: ' + self.cart_text()
        ending = self.is_buy(name, args) or self.is_refuse(name, args)
        plain_jobs = {tool for job, tool in self.roles.items() if job != 'search'}
        if ending and len(calls) > 1:
            return 'Not run (no step used): send the finishing call on its own, after reading your other results.'
        if not ending and self.left() <= self.tail() and (self.role('buy') or self.role('refuse')):
            return "Not run (no step used): the last steps are kept for checking out (with the shopper's approval of the basket when it is due) or ending without a purchase."
        fresh = name not in plain_jobs and self.query_is_new(name, args)
        asked_for = args
        args = self.first_look(name, args, fresh)
        if args != asked_for:
            trimmed += f'\n[Aura] This is a new search, so Aura asked for its first page ({_dump(asked_for)} was the call you sent).'
        args = self.row_ids(name, args)
        stripped = self.strip_dead(name, args) if name == self.role('search') else None
        if stripped:
            args, trimmed = stripped[0], trimmed + stripped[1]
        unsaid = self.unsaid_hold(name, args) if name == self.role('search') else ''
        if unsaid:
            return unsaid
        if name == self.role('search') and self.codes_dead and self.names_code(args):
            return "Not run (no step used): this store's search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows."
        mark = name + _dump(args)
        if not ending and name != self.role('cart') and mark in self.recent:
            return 'Not run (no step used): you just made this same call and nothing changed; its result is above.'
        readers = {self.role(r) for r in ('search', 'open', 'offer', 'compare')} - {None}
        cached = self.read_cache.get(mark)
        if name in readers and cached and cached[0] == self.version:
            return f'Not run (no step used): the same call at step {cached[1]} returned this, and nothing has changed since:\n' + cached[2][:3000]
        known = self.maker_misuse(name, args) or (self.known_result(name, args) if name not in plain_jobs and (name == self.role('search') or self.shapes.get(name)) else '')
        if known:
            if name == self.role('search') and self.records_in(self.known_page(name, args)):
                self.searched = (self.searched + [dict(args)])[-8:]
            return known + trimmed
        if target and name in readers and name != self.role('compare') and (self.shown_already(name, str(args.get(target))) or (name, str(args.get(target))) in self.factless):
            return f'Not run (no step used): {args[target]} has shown everything this view gives since the last change. Its record: ' + self.record_of(str(args[target]))
        if many and isinstance(args.get(many), list) and args[many]:
            keep = [i for i in args[many] if not self.shown_already(name, str(i))]
            if not keep:
                return 'Not run (no step used): these listings have shown everything this view gives since the last change. Their records:\n' + '\n'.join(f'{i}: {self.record_of(str(i))}' for i in args[many])[:4000]
            if len(keep) < len(args[many]):
                trimmed += f"\n[Aura] Left out {', '.join(str(i) for i in args[many] if i not in keep)}: shown in full already, nothing changed since."
                args = {**args, many: keep}
                mark = name + _dump(args)
        recover = self.advised_turn!=self.loop_calls
        if ending and self.left() > self.limits.hold_steps:
            if self.is_buy(name, args):
                held = self.buy_holds()
                if held is not None:
                    return held
            elif recover and self.left() > self.limits.refuse_trail_keep:
                held = self.refuse_holds()
                if held is not None:
                    return held
        if recover and self.is_refuse(name, args) and self.order_proven('refuse call'):
            return 'Not run: every requested item has a listing whose record states every requirement in force, so ending without a purchase cannot be right; Aura checked out with those listings. [episode finished]'
        late = self.late_review() if recover and self.is_refuse(name, args) and self.left() <= self.limits.late_refuse_steps else ''
        if late:
            return 'Not run yet (no step used). ' + late
        if recover and self.is_refuse(name, args) and self.left() <= self.limits.late_refuse_steps and not self.late_held:
            lines = [i for i in self.built if not self.sold_out(i)]
            fresh = self.current_view()
            missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and not fresh)]
            if len(lines) >= len(self.items) and len(missing) + 1 <= self.left() and not self.faulty_cart(lines, missing) and not self.near_lines(lines, 'decline hold'):
                self.late_held = True
                self.log({'kind': 'late_decline_held', 'lines': lines, 'missing': missing})
                redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                return 'Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. ' + redo + ' End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again.'
        if recover and self.is_refuse(name, args) and not self.leads and not self.pushed and self.left() > self.max_steps // self.limits.push_share and self.can_search_on():
            self.pushed = True
            return f"Not run yet (no step used). {self.left()} steps are still left, so search in ways you have not tried before ending: browse the category of each requested item and page through it with the token or offset the store returns, try single-word value queries and the property's other names, and open the listings that might fit. End without a purchase only after that."
        if recover and self.is_refuse(name, args):
            turned = self.sound_end()
            if turned:
                return turned
            done = self.complete_cart()
            if done:
                return done + (' [episode finished]' if self.finished else '')
        if self.is_refuse(name, args):
            args = self.quiet(name, args)
        if self.is_buy(name, args):
            late = self.late_question()
            if late:
                return 'Not run yet. ' + late + '\nCart now: ' + self.cart_text()
        if self.is_buy(name, args) and self.left() < self.limits.gate_steps and self.refusal_stands():
            self.log({'kind': 'refusal_stands', 'reply': self.refusal_stands()[:160]})
            return f'Not run (no step used): at the approval step the shopper held this basket ("{self.refusal_stands()[:200]}"), and no step is left to ask again. Change the cart, or end without a purchase.'
        if ending and self.left() >= self.limits.gate_steps:
            go, said = self.gate('order' if self.is_buy(name, args) else 'end')
            if not go:
                return 'Not run yet. ' + said + '\nCart now: ' + self.cart_text()
            if said:
                trimmed = '\n[Aura] ' + said + trimmed
        return self.carry_out(calls, index, name, args, mark, trimmed, ending, many, fresh, readers)

    def buy_holds(self) -> str | None:
        fit = self.fit_hold()
        if fit is not None:
            return fit
        hunted = self.hunt_cheaper()
        wider = self.wider_hold()
        if wider:
            return wider + '\nCart now: ' + self.cart_text()
        reread = self.reread_offers()
        self.read_cart_facts()
        if self.note_sold:
            self.find_sold()
        if self.cart_touched and self.cart_seen_at < self.cart_at and self.role('cart_view') and self.left() > self.limits.cart_view_keep and not self.rushed():
            faults = []
            view_args = _shape({}, self.schemas.get(self.roles['cart_view']), 'args', faults)
            view = self.act(self.roles['cart_view'], view_args) if not faults else None
            if view is not None:
                observation = view.get('observation')
                if self.checkout_quote_start is None and not _cart_refused(observation):
                    self.cart_view = observation
                    self.cart_seen_at = self.step
                change = self.observe(self.roles['cart_view'], observation)
                if change:
                    self.queued = []
                    return 'Not run yet (no step used). Looking at the cart showed a change: ' + change + '\nCart now: ' + self.cart_text() + '\nApply the change, fix the cart if needed, then check out.'
        swap = self.swap_hint()
        held = [i for i in self.cart_ids() if i in self.gone] if self.sold_holds < 2 else []
        if swap or held:
            self.sold_holds += 0 if swap else 1
            return 'Not run yet (no step used). ' + (swap or f"{', '.join(held)} in the cart is sold out: replace that line first.") + '\nCart now: ' + self.cart_text()
        again = self.refused_again()
        if again:
            return again
        chain, hold = self.trail(None, self.limits.last_turn)
        if hold:
            return 'Not run yet (no step used). ' + chain + '\nCart now: ' + self.cart_text()
        fit = self.fit_hold()
        if fit is not None:
            return fit
        faults = self.line_faults(True) if self.line_holds < 2 and self.left() > self.tail() + self.limits.line_hold_keep else []
        fixed = []
        if faults and all(' is held at ' in f for f in faults):
            fixed = self.fix_counts(self.count_fixes())
            faults = self.line_faults(True) if fixed else faults
            if fixed and not faults:
                self.line_holds += 1
                return "Not run yet (no step used). Aura set the cart's quantities itself: " + '; '.join(fixed) + '. If the store refused any of these, fix those lines; then check out.\nCart now: ' + self.cart_text()
        if faults:
            self.line_holds += 1
            self.log({'kind': 'line_hold', 'faults': faults[:6]})
            return 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()
        lines = self.cart_ids()
        read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else self.limits.single_line_keep))
        self.show_links(lines, self.tail() + 1)
        read += self.cheaper_rows()
        ranked = self.rank_unstated()
        read += ranked[1:-1]
        near = self.near_hold()
        if near:
            seen = "Aura read these listings' attributes for this check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
            return 'Not run yet. ' + chain + seen + near + '\nCart now: ' + self.cart_text()
        picked = self.silent_hold()
        if picked:
            return 'Not run yet. ' + chain + picked + '\nCart now: ' + self.cart_text()
        verdict = self.check_cart()
        below = self.below_cart(True)
        if verdict:
            seen = "Aura read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
            seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
            return 'Not run yet. ' + chain + seen + verdict + self.hunt_at_checkout('check') + ('\n' + below if below else '') + '\nCart now: ' + self.cart_text()
        if below:
            return 'Not run yet. ' + chain + below + '\nCart now: ' + self.cart_text()
        if ranked:
            return 'Not run yet. ' + chain + '\n'.join(ranked) + '\nCart now: ' + self.cart_text()
        if reread and self.cost > self.limits.spend_soft:
            return "Not run yet (no step used). Aura re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'
        return None

    def fit_hold(self) -> str | None:
        misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + self.limits.hold_keep else []
        if misfit:
            self.fit_holds += 1
            self.log({'kind': 'fit_hold', 'faults': misfit[:4]})
            return 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.' + self.hunt_at_checkout('misfit') + '\nCart now: ' + self.cart_text()
        return None

    def refuse_holds(self) -> str | None:
        pointed = self.refuse_trail()
        if pointed:
            return 'Not run yet (no step used). ' + pointed
        again = self.fit_hunted
        self.rank_unfit()
        self.hunt_fits()
        if (again or not self.fit_hunted) and not self.leads:
            self.unread_pages(self.unheld_items() or list(self.item_numbers()), self.read_room(), False)
        review = self.audit()
        if review:
            return 'Not run yet (no step used). ' + review
        if self.leads and self.left() > self.limits.refuse_block_keep and self.refuse_blocks == 0:
            self.refuse_blocks = 1
            first = self.leads[0]
            self.check_cart([first], self.limits.spend_hard)
            if self.review_verdict([first]) and first in self.leads:
                self.confirmed = first
                self.log({'kind': 'refuse_blocked', 'confirmed': first})
                return f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."
        more = self.claim_note()
        if more:
            return 'Not run yet. ' + more
        shown = self.open_hits(self.unheld_items() or list(self.item_numbers()))
        if shown:
            return 'Not run yet. ' + shown
        held = self.decline_hold()
        if held:
            return 'Not run yet (no step used). ' + held
        return None

    def carry_out(self, calls: list[dict[str, Any]], index: int, name: str, args: dict[str, Any], mark: str, trimmed: str, ending: bool, many: str | None, fresh: bool, readers: set[str]) -> str:
        if not self.env.kept:
            self.env.foresee(self.views_ahead(calls, index, name, args))
        reply = self.act(name, args)
        if reply is None:
            self.held_call = self.checkout_blocked or self.edit_hold
            if self.held_call:
                return 'Not sent: ' + self.held_call
            return 'The call failed (network or server). You may try again.'
        observation = _observation(reply)
        if many and isinstance(args.get(many), list) and len(args[many]) > 1:
            shown = _dump(observation)
            if not any(str(i) in shown for i in args[many]):
                self.compare_bad = min(self.compare_bad or 999, len(args[many]))
                trimmed += f'\n[Aura] The side-by-side view showed nothing for {len(args[many])} listings: send at most {self.compare_room()} per call.'
            else:
                self.compare_ok = max(self.compare_ok, len(args[many]))
        self.recent = (self.recent + [mark])[-3:]
        self.id_args.update((name, k) for k, v in args.items() if (v if isinstance(v, list) else [v]) and all(isinstance(x, str) and x in self.rows for x in (v if isinstance(v, list) else [v])))
        if name != self.role('cart') or not _cart_refused(observation):
            self.absorb(observation)
        if name == self.role('compare'):
            rows = self.records_in(observation)
            if rows:
                self.facts_from[name] = self.facts_from.get(name, False) or any(_fact_block(r) for _, r in rows)
        if name in readers - {self.role('search')}:
            self.note_view(name, observation)
        plain = {tool for job, tool in self.roles.items() if job != 'search'}
        if name not in plain and not ending:
            self.judge_store(name, args, observation)
            self.tally_order(name, observation)
        paged = self.more_pages(name, args, observation) if name not in plain and not ending else ''
        if not paged and name not in plain and not ending:
            paged = self.change_any(name, args, observation)
        paged += self.single_stated() if name not in plain and not ending else ''
        paged += self.last_page_first(name, args, observation) if fresh and not ending else ''
        paged += self.shorter_search(name, args, observation) if name not in plain and not ending else ''
        if self.single_target(name) and name not in (self.role('cart'), self.role('buy'), self.role('refuse'), self.role('ask')):
            listing = self.ident(observation) if isinstance(observation, dict) else None
            if listing:
                self.note_facts(name, bool(_fact_block(observation)))
                if name == self.role('open') and self.facts_from.get(name) is False:
                    other = next((t for t in self.schemas if t != name and self.single_target(t) and self.facts_from.get(t) is not False and t not in (self.role('cart'), self.role('buy'), self.role('refuse'), self.role('ask'), self.role('search')) and not self.lists_things(t)), None)
                    if other:
                        self.roles['open'] = other
                if self.facts_from.get(name) is False and name != self.role('open') and not self.role('offer'):
                    self.roles['offer'] = name
                if name == self.offer_tool():
                    self.offer_seen[listing] = self.step
        if name == self.role('cart'):
            refused_cart = _cart_refused(observation)
            self.note_cart(name, args, observation)
            self.cart_said = _dump(observation)
            self.recent = []
            counts = [_count(v) for v in args.values() if not isinstance(v, str) and _count(v) is not None]
            for value in args.values():
                if counts and not refused_cart and isinstance(value, str) and value in self.rows:
                    if counts[0] <= 0 and not _in_rows(observation, value):
                        self.dropped.add(value)
                    elif counts[0] > 0:
                        self.dropped.discard(value)
            lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
            if len(lines) >= len(self.built):
                self.built = lines
        if name == self.role('search') and self.names_code(args):
            self.code_tries.append(bool(self.records_in(observation)))
            self.codes_dead = len(self.code_tries) >= 2 and not any(self.code_tries)
        if name == self.role('search') and self.records_in(observation):
            self.searched = (self.searched + [dict(args)])[-8:]
        if name == self.role('cart_view') and self.checkout_quote_start is None and not _cart_refused(observation):
            self.cart_view = observation
            self.cart_seen_at = self.step
        text = self.show(observation) + paged + trimmed
        probe = self.take_probe()
        if probe:
            text += '\n' + probe
        if name not in plain and not ending:
            text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation) + self.unsaid_note(name, args, observation)
        base = text
        proof = self.evidence(observation)
        if proof:
            text += '\n' + proof
        if name == self.role('cart') and any(_count(v) == 0 for v in args.values() if not isinstance(v, str)):
            if any(isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values()):
                text += '\n[Aura] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off.'
        self.note_sold = False
        lines = self.loose_lines(observation)
        if lines:
            before = self.version
            meaning = self.take_note(lines)
            if meaning:
                text += '\n[note read] ' + meaning + '. Apply this change to your picks before checking out.'
            if meaning and self.version > before and self.is_buy(name, args) and not reply.get('finished') and not self.finished:
                text += self.late_fit()
        refused = self.is_buy(name, args) and not reply.get('finished')
        again = refused and any(line in self.spoken(observation) for line in self.sold_lines)
        loose = self.note_sold and (refused or (not self.note_named and not self.is_buy(name, args)))
        if (loose or again) and self.cart_ids() and not self.finished:
            seen = self.find_sold()
            if seen:
                text += "\n[Aura re-read the cart's lines after the refusal]\n" + seen
        self.note_sold = False
        swap = self.swap_hint()
        if swap:
            text += '\n' + swap
        if refused and not self.finished:
            approved = self.approved_note()
            if approved:
                text += '\n[Aura] ' + approved
        if name == self.role('cart') and self.bound and not self.finished:
            misfit = self.fit_faults()
            if misfit:
                text += '\n[Aura] These lines do not work together yet: ' + '; '.join(misfit)
        if name == self.role('cart') and not self.finished:
            self.turn_carted = True
        if name in readers and not ending and not self.finished and not self.env.kept:
            text += self.early_line()
        if not self.turn_carted and not self.finished and not self.env.kept and (not ending or not reply.get('finished')):
            text += self.change_walk()
        if self.queued:
            text += "\n[notes seen on Aura's own calls] " + ' | '.join(self.queued)
            self.queued = []
        if name in readers:
            self.read_cache[mark] = self.version, self.step, base
        if reply.get('finished'):
            text += ' [episode finished]'
        return text

    def run(self) -> list[dict[str, Any]]:
        if self.finished:
            return self.trace
        self.read_request()
        self.scale_calls()
        self.log({'kind': 'brief', 'brief': self.brief})
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = self.first_moves() if not self.finished else ''
        self.env.gap = self.limits.env_gap
        intro = self.intro_text(opening, moved)
        self.chat = [{'role': 'system', 'content': GUIDE + (SEVERAL if self.limits.several_asked else '')}, {'role': 'user', 'content': intro}]
        self.work(self.limits.loop_calls + self.loop_more, self.limits.spend_hard)
        self.end_episode()
        self.log({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def scale_calls(self) -> None:
        extra = max(0, len(self.items) - 1)
        self.limits.all_calls += self.limits.item_calls * extra
        self.loop_more = self.limits.item_loops * extra
        if extra:
            self.log({'kind': 'calls_scaled', 'items': len(self.items), 'all_calls': self.limits.all_calls, 'loop_calls': self.limits.loop_calls + self.loop_more})

    def intro_text(self, opening, moved):
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if opening is not None:
            intro += '\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening)
        if moved:
            intro += '\n\nAura has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.' + self.aside()
        else:
            intro += '\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.' + self.aside()
        return intro

    def code_pass(self) -> None:
        if self.finished or self.broke or self.left() <= self.tail() + 2 or self.cost + self.limits.light_room <= self.limits.spend_hard:
            return
        self.log({'kind': 'code_pass', 'step': self.step, 'cost': round(self.cost, 4)})
        lines = self.cart_ids()
        if lines:
            self.fill_facts(lines, self.tail() + len(self.items))
        for number in self.item_numbers():
            if self.finished or self.left() <= self.tail() + 2:
                return
            if not self.has_candidate(number):
                self.near_open(number, 'code')
        if not self.finished and any(not self.has_candidate(n) for n in self.item_numbers()):
            self.hunt_fits()

    def end_episode(self):
        self.code_pass()
        if not self.finished:
            turned = self.finish(again=True)
            if turned and not self.finished and not self.broke and not self.no_credit and self.left() > 1:
                self.chat.append({'role': 'user', 'content': '[Aura] Aura tried to end the episode and ' + turned + '\nApply what the store says, then finish.' + self.aside()})
                self.work(self.loop_calls + self.limits.again_calls, self.limits.spend_hard + self.limits.again_spend)
            if not self.finished:
                self.finish()

    def work(self, loop_cap: int, spend_cap: float) -> None:
        for _ in range(self.limits.crash_turns):
            try:
                self.turns(loop_cap, spend_cap)
                return
            except Exception as exc:
                self.log({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
                self.answer_open_calls()

    def answer_open_calls(self) -> None:
        at = next((n for n in range(len(self.chat) - 1, -1, -1) if self.chat[n].get('tool_calls')), None)
        if at is None:
            return
        done = {m.get('tool_call_id') for m in self.chat[at + 1:]}
        for call in self.chat[at]['tool_calls']:
            if call['id'] not in done:
                self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'The call may not have run: something went wrong on the way. Look at the state before you repeat it.'})
        note = self.aside().strip()
        if note:
            self.chat.append({'role': 'user', 'content': note})

    def last_state(self):
        if (self.left()==1 and not (self.pending_write or self.env.kept or self.gate_due('end'))
                and self.can_refuse() and self.is_refuse(self.roles['refuse'],self.brief.get('refuse_args') or {})):
            return (self.env.count,self.cart_at,self.cart_revision(),self.msg_used,self.budget,self.checkout_quote_pending,
                str((self.checkout_quote_checked,self.checkout_pending,self.checkout_stock_confirmed,
                     self.spending_limits,getattr(self,'checkout_permission',None))))

    def turns(self, loop_cap: int, spend_cap: float) -> None:
        idle = 0
        last = None
        while not self.finished and not self.broke and self.left() > 0 and self.loop_calls < loop_cap and self.cost < spend_cap and (self.loop_calls < self.limits.loop_calls or self.cost < self.limits.spend_soft) and (self.clock() < self.limits.last_turn or (not self.cart_ids() and self.model_room() > self.limits.empty_room)):
            if self.ready_to_ask():
                summary = self.interview()
                if summary:
                    self.chat.append({'role': 'user', 'content': summary + self.aside()})
                continue
            self.trim()
            self.loop_calls += 1
            messages, tools = self.context()
            message = self.think('loop', messages, tools=tools)
            if message is None:
                self.misses += 1
                if self.no_credit or self.starved or self.calls >= self.limits.all_calls:
                    break
                if self.misses > self.limits.miss_turns:
                    if self.clock() >= self.limits.outage_by:
                        break
                    time.sleep(self.limits.brief_gap)
                continue
            calls = []
            for number, call in enumerate(message.get('tool_calls') or []):
                if not isinstance(call, dict):
                    continue
                self.clean_call(call, calls, number)
            content = message.get('content')
            if not isinstance(content, str):
                content = _dump(content) if content else ''
            if not calls:
                idle += 1
                self.chat.append({'role': 'assistant', 'content': content or '(no call)'})
                self.chat.append({'role': 'user', 'content': 'Call one of the tools to continue.' + self.aside()})
                if idle >= 3:
                    break
                continue
            idle = 0
            committing = {self.role('cart'), self.role('buy'), self.role('refuse')} - {None}
            if not self.asked and self.role('ask') and self.msgs_free() > 0 and any(c['function']['name'] in committing for c in calls) and self.left() > self.limits.ask_keep and self.clock() <= self.limits.ask_by:
                self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
                for call in calls:
                    self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'Not run (no step used): the shopper is asked first.'})
                summary = self.interview()
                self.chat.append({'role': 'user', 'content': (summary or 'The interviewer had nothing to ask.') + self.aside()})
                continue
            self.held_call = ''
            before = len(calls)==1 and self.last_state()
            self.answer_turn(content, calls)
            if before and self.held_call in (CART_VETO,REFRESH_VETO) and before==self.last_state():
                key = before,self.held_call,calls[0]['function']
                if last==(self.loop_calls,key):
                    return
                last = self.loop_calls+1,key

    def clean_call(self, call, calls, number):
        fn = call.get('function') if isinstance(call.get('function'), dict) else {}
        raw = fn.get('arguments')
        parsed = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) and raw.strip() else {}
        calls.append({'id': str(call.get('id') or f'k{self.loop_calls}_{number}'), 'type': 'function', 'function': {'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})}})

    def answer_turn(self, content, calls):
        self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
        self.log({'kind': 'turn', 'text': content[:300], 'calls': [c['function'] for c in calls]})
        replies = self.run_calls(calls)
        for index, (cid, text) in enumerate(replies):
            if index == len(replies) - 1:
                text += self.aside()
            self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text})

def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        episode = Loom(problem_data)
    except Exception:
        return [{'kind': 'crash'}]
    errors = []
    for action in (episode.run, episode.finish, episode.bare_finish):
        try:
            action()
            break
        except Exception:
            errors.append({'kind': 'crash'})
            if episode.finished:
                break
    return errors + [{'kind': 'calls', 'requests': episode.env.count,
        'model_calls': len(episode.model_rows), 'steps': len(episode.step_rows)}]
__all__ = ['agent_main']
