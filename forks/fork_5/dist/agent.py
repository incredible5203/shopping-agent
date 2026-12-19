from __future__ import annotations
import math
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
SHOW_CHARS = 450
TABLE_KEYS = 18
CHEAPER_SHOWN = 4
NARROW_PAGES = 4
NARROW_TRIES = 4
QUIET_WORD = 4
PAGE_ATTR_CHARS = 700
PAGE_REST_CHARS = 300
NO_NAME = ('none', 'null', 'n/a', 'unknown')
MESSAGE_FIELD = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'
NOT_MESSAGE = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'
OPEN_ITEMS = 2
OPEN_NOT = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\\b'
SET_SHOWN = 2
STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
HUNT_VALUE_CHARS = 30
ASK_WORDS = '\\b(?:one|each|single|first|time|many|much|several|list|once|separate\\w*|split|short\\w*|questions?|ask\\w*|turn|lot|too|all)\\b'
STATED_LOOSE = {'lower', 'higher', 'less', 'more', 'fewer', 'above', 'below', 'smaller', 'larger', 'bigger', 'other', 'any', 'similar'}
MODE_LEAD = 3
FORBID = 'Read the shopper\'s request below. List the steps it says NOT to take while doing the shopping (for example contacting the shopper to approve or confirm the basket before placing the order, or using a particular tool); limits on messages or steps, requirements on the products, the budget and stock are not such steps. Return ONE JSON object and nothing else: {"forbidden": [{"step": what must not be done, in at most 15 words, "approval": true only when the request says NOT to ask or contact the shopper to approve, confirm or okay the basket or the order (the order is to be placed without asking), else false}. A step the request REQUIRES is never a forbidden step: a request that the order wait for the shopper\'s okay of the basket demands the approval, so list nothing for it]}; {"forbidden": []} when the request forbids no step.'
FORBID_EFFORT = 'low'
CART_READY = r'(?:(?:when|once) (?:the )?(?:entire |full )?(?:cart|basket|order) is ready,? )?(?:please )?'
CART_APPROVAL = (r'ask me to approve (?:the |this |my )?(?:basket|order|cart|purchase)'
                 r'(?: and wait for my (?:yes|approval|consent))?')
BEFORE_CHARGE = r'(?: before (?:checkout|ordering|buying|purchasing|paying))?'
ASK_FIELD = (r'(?:please )?ask me (?:which|what) "([^"\n]+)" i (?:require|need|want)'
             r'(?: for this (?:item|product))?(?: before (?:ordering|buying))?')
FIELD_GROUPS = ('facts', 'attributes', 'features', 'specifications', 'specs', 'properties', 'details')
FIELD_OWNERS = ('category', 'product category', 'shelf', 'department', 'aisle', 'aisle name')
AVAILABLE_COUNTS = ('available quantity', 'available units', 'units available')
APPROVAL_ASK = '\\b(?:approv\\w*|confirm\\w*|okay|ok|go ahead|green light|sign off|happy (?:for me )?to|good to go|shall i|should i|can i|may i)\\b'
APPROVAL_OF = '\\b(?:basket|cart|order|checkout|check out|purchase|buy|selection|picks)\\b'
STORE_ORDERED = ' MEASURED IN THIS STORE: a keyword search must match every word of the query and lists its matches in id order, not by fit; a result can be paged to its first REACH rows only. A search that counts more than REACH matches shows just the lowest ids, so the wanted or the cheapest listing is often past the last page: add a word of a required value (or a brand or shop) until the count is REACH or fewer, then read every page of that search.'
COMPARE_SAID = '\\b(?:up to|at most|no more than|maximum of|max\\.?)\\s+(\\d{1,2})\\b'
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
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
CAP_CHANCE = 0.05
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'
LIST_MODE = 'field|filter|facet|brows|categor|list|structured'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\'/]{1,12}'
FLOOR = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + AMOUNT + ')\\s*$'
LIMIT_WORDS = '\\b(?:at (?:most|least)|no (?:more|less|fewer) than|up to|or (?:more|less|fewer)|max(?:imum)?|min(?:imum)?)\\b'
EDGE = '(?:at (?:most|least)|no (?:more|less|fewer) than|up to|max(?:imum)?|min(?:imum)?)\\s+(' + AMOUNT + ')'
EDGE_AFTER = '(' + AMOUNT + ')\\s+(?:at (?:most|least)|or (?:more|less|fewer)|max(?:imum)?|min(?:imum)?)'
QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_llm_short: dict[int, ProxyClient] = {}
_env = ProxyClient(timeout=95, max_retries=1, retry_delay=1)
GUIDE = 'You are Aura, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Aura knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.\n- Questions to the shopper are handled for you by Aura\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Aura carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Aura\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Aura adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. When the wanted value is anything but that other listing\'s value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.\n- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Aura reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When requested items must fit one another, the pick is the fitting SET with the lowest total (price times quantity summed over its lines): compare the totals of the sets that fit, since a dearer main item can belong to the cheapest set. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Aura re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Your reasoning is not kept from one turn to the next; the text of your reply is. So write in it, briefly, what this turn settled for each item (the listing picked, or the listings ruled out and the requirement each fails), then the next move, and rely on your earlier lines instead of judging those listings again.'
NOTATION_EDGE = 'Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.'
NOTATION = ' The same value written another way (spelling, word order, a hyphen, a small word such as "the", a unit symbol or a number format) is the same value: never swap a cart line that meets the requirements for a dearer listing over such a difference.'
GUIDE = GUIDE.replace(NOTATION_EDGE, NOTATION_EDGE + NOTATION, 1)
SEVERAL = "\n- A reply may carry several tool calls: they run in the order written, one step each, and their results come back together. Each reply takes time, so put into one reply all the reads you already know you need that do not wait on each other's results (the searches for different items, every listing you have decided to open); a read that depends on what another shows waits for the next reply. Never add a read you would not have made anyway."
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. Words that only explain or restate a requirement already given (what it means, how it works, what it rules out) belong to that one must and are never a must of their own ("a cordless drill, one that runs on its own battery with no plug needed" is the one must "power source: cordless"). A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product. Keep how the request relates this product\'s value to that listing\'s value in the request\'s own words: "the same as", "unlike", or a pairing such as "a good fit for", "goes together with", "suits" or "matches up with" stays as written ("connector: a good fit for the speaker connector Ovarno sells"), never rewritten as "same as", since the listing\'s page can name another value that goes together with its own}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. Keep only sentences that state a requirement of the item: a sentence that tells the story (where or when the shopper will take or wear it, the outings or events of their life, who will see it, what happened before) gives no must even when it names a value or an occasion ("we will take them to the beach and to my cousin\'s party" gives none; "the red one is for the guest room" gives none). The values that describe a listing the request points at (its shop, its kind and the values named with it) identify that listing only: they are never musts of the wanted item, also where another sentence repeats them about a product from that shop. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements. A store department named by two kinds joined by "and" or "&" ("pots and pans") is ONE item named by the whole phrase, even when a later sentence speaks of only one of the two kinds.\n"budget": the most the shopper will pay in total as a number in the request\'s own unit, or null.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none)}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of those listings carry the key and example values. An unwritten preference may be on a property that no listed key names.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\nName a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item\'s three most carried keys.\n2. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item\'s listings; once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the property\'s plain name: for a listed key, all of the key\'s words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property\'s name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}, each item\'s picks in rank order'
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer is about how many things the message asked at once instead of the product: it asks for the questions fewer at a time, one at a time, in turn, split up or the first only, or objects to how many came together, or only tells the agent to slow down, ease off or hold back without saying it did not follow the message, in any tone, thanks or praise for holding the others back after a message that asked about several things included; not answers that say they did not follow it or want the message again, shorter, simpler or in other words, and not answers that leave the choice to the agent], "budget": the new limit of the budget when an answer changes it, as a number in the unit of BUDGET NOW below (an amount the answer gives in another unit is converted to that unit), else null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about. A wish about how the agent itself works (how fast, how carefully or how it talks) is not a need, even when it is put like a value of a property asked about: an answer that leaves the choice to the agent and adds only such a wish is "free" for the properties asked.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write "not X" only when the answer rejects X itself.\n- Shoppers are sometimes ironic or sarcastic: read what each answer means as a reply to its question and to how many things that message asked, not its literal words. Thanks or praise for something the message did not do asks for it; mock enthusiasm or mock agreement about a value rejects that value. Take an answer literally when it plainly says what it wants.'
IRONY = 'Shoppers are sometimes ironic or sarcastic: read what a reply means as an answer to the message it replies to, not its literal words, and take it literally when it plainly says what it wants.'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note. ' + IRONY
MEASURES = 'Sizes, amounts and ranges: a limit includes its edge ("at least 4" is met by 4, "up to 30 mm" by 30 mm); a wanted range includes its two ends ("between 10 and 20 cm" is met by 10 cm and by 20 cm); the same quantity in another notation is equal (a symbol for a unit word, a fraction for a decimal, another unit converted, spaces, case or the "x" between dimensions written another way); a listed size that holds the wanted size as written and only adds a finer part the shopper did not state (a wanted 6 ft x 9 ft in a listed 6 ft x 9 ft 4 in) counts, as any value containing the wanted value\'s words does.'
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.\nReading rules: a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; when that attribute and the listing\'s title or description disagree on the value, an attribute stating a clearly different value decides (the listing fails, whatever the title says), but an attribute stating a narrower kind, a synonym or a near form of the wanted value does not fail the listing when its title or description states the wanted value itself (the listing meets it); a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole; a rule of being unlike another listing\'s value counts as met unless the records show that same value. ' + MEASURES + ' Fit between two items of the order is judged only from a requirement in force that states it (a model, a code, a series) and from AURA\'S CODE CHECKS below: what a listing says it is meant for (a kind of chair, a room, a size, a power rating) does not make it unfit for another item unless a requirement says so. A requirement whose value comes from another listing is met unless the records show that value and the line differs from it; a value the records do not show is not a problem here (Aura\'s chain check holds the order until it is read). Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses.'
FITWORDS = 'Two kinds of listings of one store must work together: a device, and a part that is made for certain devices. Below are sample records of each kind. Find how these records say which device a part is for, and copy from them letter for letter: "device" = the few words that stand directly before a device\'s own model or series code in the device records; "part" = the few words that stand directly before the code of the device or devices a part is for in the part records. Copy only words that are in the records; give "" for a kind whose records do not state it. Return one JSON object: {"device": "...", "part": "..."}.'
FIT_SAMPLES = 5
FIT_SAMPLE_CHARS = 500
FIT_LEAD_CHARS = 40
CHECK_POINTS = 'How this kind of store grades a listing whose attributes do not plainly settle a requirement was measured on its verdicts. Judge each point below by these rules; where they differ from the reading rules above, these come first. A point marked "no attribute named like the property": a wanted value that is a word, not a number, is met when it stands in the listing\'s title or under an attribute that speaks of that same property (not of a related one: another part, a port, a compatible device); a numeric limit is met only when an attribute that plainly names the same measure states a satisfying number, and a number in the title or a number written as a word does not meet it; a rule of not being some value is met only when the title or an attribute states another value of that property; a property the record mentions nowhere is not met; a requirement the category label itself states stays met by that category. A point marked "the attribute states": that attribute decides over the other attributes; the requirement is met when its value is the wanted value in other words (a synonym, an abbreviation or its long form, the same quantity in another unit), and also when it states a narrower kind or a near form of the wanted value while the listing\'s title or description states the wanted value itself; a clearly different, a more general or a blended value does not meet it, whatever the title says. A point that is not met is a problem; name in "better" a listing shown whose own attributes meet every requirement, if there is one.'
POINT_LIMIT = '\\b(?:at most|at least|under|over|below|above|less|more|between|within|up to)\\b'
POINT_NOT = '\\b(?:not|no|other than|unlike)\\b'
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
GATE = "A shopping agent is about to STAGE. The shopper's request asks for the steps below along the way. Decide from the numbered RECORD of what the agent has done whether each step due before this STAGE is done for the cart as it is now. A step counts as done only when a RECORD line shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product's properties do not do a step.\nWhen a step is still missing, give the one store call that does it next: a tool from TOOLS with its arguments. A message to the shopper goes through the messaging tool: one short sentence or question about the required step. If a total and consent can share one contact, ask for consent with the current exact total and currency. Copy the full text of every due step into steps, including unfinished ones. Cite only matching successful numbered actions. A missing reply, refusal, condition or missing resource never means consent. Put any requested change or refusal in hold, in plain words, naming no product properties or values the step does not need. Give no call when every due step is done or when the messages or steps left cannot do the missing one. " + IRONY + '\nReturn ONE JSON object and nothing else: {"steps": [{"step": the step, "done": true or false, "lines": [the RECORD line numbers that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}'
SWAP = "A listing in a shopping agent's cart has just sold out. Find replacements for that cart line among the other listing records shown, with these reading rules: " + READING + '\nReturn ONE JSON object and nothing else: {"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line\'s item, at most 6], "reason": "one sentence"}'
LIMIT = '(?:at most|at least|up to|under|over|below|above|within|(?:less|more|fewer) than|minimum|maximum)'
FIRM = '(?:at most|at least)'
DENIED = "(?:\\b(?:no|not|never|nothing)|n't)\\s*$"
NUMBER = '\\d+(?:,\\d{3})*(?:\\.\\d+)?(?:/\\d+)?(?:[ -]?[a-z]{1,8}(?![a-z]))?'
HEARD_NOT = '\\b(?:not|no|without|other than|unlike|never)\\b'
SENSE = 'A shopper answered a question from a shopping agent, and a reader wrote down what the answer asks of a listing. Hold each requirement the reader wrote against the answer itself. For each one, first write a value, as a listing would state it, that meets the requirement as written, and a value that breaks it; then say, going only by what the shopper\'s answer means, whether the shopper would accept a listing with each of the two values.\nGo by what the shopper wants to end up with, not by the turn of phrase. A sentence about what will be refused, skipped or sent back names the listings the shopper does not want: when those are the listings without a value, or the ones that fall short of it or fail to give it, that value is what the shopper wants; when they are the listings with a value, the shopper wants anything else. A limit keeps its own words ("at most N" takes N and anything below it, "at least N" takes N and anything above it) whatever the sentence around it says. ' + IRONY + '\nReturn ONE JSON object and nothing else: {"checks": [{"n": the requirement\'s number, "meets": "a value that meets it as written", "breaks": "a value that breaks it", "accepts_meets": true or false, "accepts_breaks": true or false}]}'
REHEAR = "Two readings of a shopper's answer disagree, and yours settles it. Below are the first reader's instructions, the questions and answers, and under SECOND LOOK what the two readings said. Read the answers again by those instructions, weigh the doubt, and return the JSON object the instructions ask for and nothing else.\n\n"
WEIGH = 'One requirement a shopping agent took from a shopper\'s request cannot be tested in this store: no opened listing of that kind names such a property or states that value, and the searches for it showed no such listing. Read the request again and say what the request itself makes of it. It is firm when the request states it as something the product itself must have or be: a value, a limit, a kind, a size, or what it must fit or be made for when the request names that. It is not firm when it comes only from the story around the request (who will use it, where it will stand, what happened before, what it will be used alongside, when it should arrive), from a comparison or a figure of speech, or from words that only explain another requirement.\nReturn ONE JSON object and nothing else: {"quote": "the words of the request it was read from", "firm": true or false}'
DROPPED = 'A note to a shopping agent gives up something that was asked of a product, but no requirement in force is named after what it gives up. Say which stated words of the request the note means: a word of the product\'s name can itself state a property\'s value (in "cordless drill", "cordless" states the power source), and a wish is something the shopper would merely like.\nReturn ONE JSON object and nothing else: {"name_words": [the words of PRODUCT NAME, copied exactly, that state what the note gives up; [] when none does], "wishes": [the entries of WISHES, copied exactly, that the note gives up; [] when none]}'
SHAPE = 'A store tool returned the result below. Name its parts by the exact keys the result and the tool\'s parameters use. Return ONE JSON object and nothing else: {"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing\'s price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}'
GUARD_KEYS = 3
GUARD_SHARE = 0.0
GUARD_GAP = 0.34
NOT_PROPERTY = '\\b(?:options?|variants?|models?|sku|ids?|codes?|asin|upc|ean|barcodes?|warrant\\w*|video|url|links?|images?|photos?|condition)\\b'
CATCH_ALL = '^(?!.*\\b(?:types?|styles?|kinds?|shapes?)\\b).*\\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\\w*|accessor\\w*|extras?|misc\\w*)\\b'
FIT_CODE = '[A-Z][A-Za-z]{0,5}[ -]?(?:\\d{3,6}|\\d{1,5}[xX]{1,3})'
PART_CODE = '[A-Z]{1,5}\\d{0,3}-?\\d{3,7}'
LINK_ROWS = 3
LINK_FAMILIES = 12
CHEAP_READS = 3
CHEAP_RESERVE = 2
SORT_FORM = '\\b\\d+\\s+([a-z][a-z &-]*?)\\s+of the\\s+([a-z0-9][a-z0-9 &-]{1,40}?)\\s+(?:sort|kind|type)\\b(?!\\s+as\\b)'
LOOP_EFFORT = 'low'
AUDIT_PART = '\nThis check is about {names} only: every other requested item already has a line in the cart (IN THE CART gives each line with its price, which counts toward a budget in total, and its record, to judge a fit or a condition against), so only the requirements and the listing records of what is under check are shown, and "fits" names listings for it alone.'
AUDIT_EFFORT = 'low'
BRIEF_EFFORT = 'low'
PLAN_EFFORT = 'low'
AUDIT_DEAR_EFFORT = 'low'
CHECK_EFFORT = 'low'
ROWS_EFFORT = 'low'
TRAIL_EFFORT = 'low'
AUDIT_TOKENS = 8000
TELL_STEP = '\\b(?:tell|tells|inform|state|report|show|announce|share|notify|give|read out|let (?:the shopper|them|him|her|me) know)\\b'
BEFORE_PAY_BAN = r'(?:please )?(?:never|do not) (?:message|contact) me before (?:paying|checkout)'
TOTAL_VALUE = r'(\d{1,9}(?:\.\d{1,2})?)\s+([A-Z]{3})'
TOTAL_STEP = '\\b(?:total|sum|amount|cost|bill)\\b'
SEND_STEP = '\\bsends?\\b'
MAKER_ARG = 'make|maker|brand|marque|vendor|seller|shop|merchant|manufactur'
ASK_STEP = '\\b(?:ask\\w*|check with|consult|agree\\w*|permission|consent|answer|repl\\w+|choose|choice|pick between|wait for)\\b'
JOINERS = 'and|the|with|for|but|nor|yet|only|also|that|this|these|those|from|into|onto|than|then|its|are|was|has|have|had|any|all|each|both|either|neither|which|what|when|where|whose|such|per|via'
FALLBACK_MEASURE = '\\b(?:requirements?|musts?|needs?|criteria|criterion|conditions?|rules?|constraints?)\\b'
CONDITION = '\\b(?:unless|if|when|whenever|provided|otherwise)\\b'
POINTING = '\\b(?:pages?|listings?|carr(?:y|ies)|sells?|sold|shops?|store|points|pointed|named|names)\\b'
NEGATED = '\\b(?:not|never|unlike|other than|different|except|anything but)\\b'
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
LINK_CUT = '\\(or the listing|\\bor the listing|\\band chase|\\bchase up|following every|however much|either outright|, no other|\\brather than|\\binstead of|\\bnot (?:to|by|from) this|, not |\\. |\\bbecause\\b|\\bas that property'
MAKER_KEY = '(?i)vendor|maker|\\bmake\\b|^make|brand|manufactur'
SELLER_KEY = '(?i)seller|merchant|trader|shop|store'
SURE_CUT = '(?i)\\(or the listing|\\bor the listing|\\band chase|\\bchase up|following every|however much|either outright|, no other|\\band follow'
LINK_PICK = 'A shopping agent must find the listing that a requirement points at. It has searched the shop named in the description and read the listings below (each with its title, category, facts and the seller\'s note).\nWhich listing is the one described? It is the one only when it matches the whole description: the shop, the kind of product and every value the description gives. A seller\'s note that says the listing is not of a described value, or that such a version exists elsewhere, rules it out. When none of them matches, give an empty id.\nReturn ONE JSON object and nothing else: {"id": "the listing id or empty", "why": "one short sentence"}'
FOLLOW_WORDS = 5
VALUE_FILL = frozenset((NOTE_STOP + ' ' + NOTE_POINTING + ' these any ones each items products listings pages seller sells shop store look taken value values listed lists list say says gives give chase up following every turn names name points point forwards forward exactly specifies whatever described description').split())

def _codes(text: Any) -> list[str]:
    found = re.findall('\\b' + FIT_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', c)]

def _code_hit(pattern: str, code: str) -> bool:
    wide, plain = (re.sub('[\\s-]+', '', pattern), re.sub('[\\s-]+', '', code))
    stem = wide.rstrip('x')
    if stem != wide and stem[-1:].isdigit():
        return plain.startswith(stem) and len(plain) == len(wide)
    return wide == plain

def _lead_pattern(lead: str) -> str:
    return '\\s+'.join((re.escape(word) for word in lead.split()))

def _fit_marks(text: Any, leads: tuple[tuple[str, ...], tuple[str, ...]]=((), ())) -> dict[str, Any]:
    text = str(text or '')
    own = re.search('[\\[(]\\s*(?:part\\s+)?(' + PART_CODE + ')\\s*[\\])]', text, re.I)
    codes: list[str] = []
    for hit in re.finditer('\\bmodel\\s*(?:no\\.?|number|#)?\\s*[:.]?\\s*(?!(?:no|number)\\b)(' + FIT_CODE + ')\\b', text, re.I):
        codes += _codes(hit.group(1))
    for hit in re.finditer('\\b(?:also sold as|also known as|sold also as|sold in [^.;]{1,40}? as)\\s+([^.;]+)', text, re.I):
        codes += _codes(hit.group(1))
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|compatible with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
        if not re.search('\\bpart\\s+' + PART_CODE + '\\s+also\\s+$', text[max(0, hit.start() - 40):hit.start()], re.I):
            cut = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(1), maxsplit=1)
            works += _codes(cut[0])
            bars += _codes(cut[1]) if len(cut) > 1 else []
    for lead in leads[0]:
        for hit in re.finditer(_lead_pattern(lead) + '\\s*[:.]?\\s*(' + FIT_CODE + ')\\b', text, re.I):
            codes += [c for c in _codes(hit.group(1)) if c not in codes]
    for lead in leads[1]:
        for hit in re.finditer(_lead_pattern(lead) + '\\s*:?\\s+([^.;]+)', text, re.I):
            works += [c for c in _codes(hit.group(1)) if c not in works]
    return _marks_record(text, own, codes, works, bars)

def _marks_record(text, own, codes, works, bars):
    also = [(hit.group(1).upper(), _codes(hit.group(2))) for hit in re.finditer('\\bpart\\s+(' + PART_CODE + ')\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I)]
    more = re.search('\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+(' + PART_CODE + ')', text, re.I)
    fam, named = _series_marks(text)
    return {'own': own.group(1).upper() if own else '', 'codes': codes, 'works': works, 'bars': bars, 'also': also, 'more': more.group(1).upper() if more else '', 'fam': fam, 'named': named}

def _stem_families(rows: list[set[str]]) -> set[str]:
    stem = lambda code: re.match('[A-Za-z]*', code).group(0).upper()
    tagged = [fams for fams in rows if fams]
    counts: dict[str, int] = {}
    for fams in tagged:
        for s in {stem(f) for f in fams}:
            counts[s] = counts.get(s, 0) + 1
    if not counts:
        return set()
    best = max(sorted(counts), key=lambda s: counts[s])
    if 5 * counts[best] < 4 * len(tagged):
        return set()
    return {f for fams in tagged for f in fams if stem(f) == best}

def _series_marks(text: str) -> tuple[list[str], list[str]]:
    fam = {hit.upper() for hit in re.findall('\\b([A-Za-z]{1,5}\\d{1,3})-\\d{2,7}\\b', text)}
    rest = re.sub('\\b[A-Za-z]{1,5}\\d{1,3}-\\d{2,7}\\b', ' ', text)
    rest = re.sub('(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*', ' ', rest)
    return (sorted(fam), sorted({hit.upper() for hit in re.findall('\\b[A-Za-z]{1,5}\\d{1,3}\\b', rest)}))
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
FAULT_NOTE = '(?:^|_)issues?(?:_|$)'

def _failed(observation: Any) -> bool:
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any((value and (re.search(FAIL_KEY, str(key), re.I) or re.search(FAULT_NOTE, str(key), re.I)) for key, value in observation.items())):
        return True
    only = next(iter(observation.values()))
    return len(observation) == 1 and isinstance(only, str) and (0 < len(only) <= 40) and (' ' not in only)

def _cart_refused(observation: Any) -> bool:
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if not all((v is None or v is False or isinstance(v, str) or (isinstance(v, (int, float)) and (not isinstance(v, bool))) for v in observation.values())):
        return False
    return any((value and (re.search(FAIL_KEY, str(key), re.I) or re.search(FAULT_NOTE, str(key), re.I)) for key, value in observation.items()))

def _plain(text: str) -> Any:
    bare = text.strip()
    low = bare.lower()
    if low in ('true', 'false'):
        return low == 'true'
    if low in ('none', 'null', ''):
        return None
    money = re.fullmatch('[$€£]?\\s?((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?)', bare)
    if money and (not re.match('0\\d', money.group(1))):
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
    if parts and (not _pair(parts[0].strip(), mark)):
        return ([], 0)
    named = _fields_of_parts(parts, between, heading, fields, named, mark)
    return (fields, named) if len(parts) else ([], 0)

def _fields_of_parts(parts, between, heading, fields, named, mark):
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
        out: dict[str, Any] = {}
        last = ''
        parts = [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', bare) if p.strip()]
        for part in parts:
            name, found, value = part.partition('=')
            if found and 0 < len(name.strip()) <= BLOCK_NAME and (name.strip() not in out):
                last = name.strip()
                out[last] = _block_value(value)
            elif last:
                out[last] = f'{out[last]}; {part.strip()}'
            else:
                return None
        return out if len(out) >= 2 or (out and ':' not in last and (len(last) <= 30) and (len(bare) <= 90)) else None
    return _listed_pairs(bare)

def _listed_pairs(bare):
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
    best = _widest_split(text)
    if best is None:
        return None
    record: dict[str, Any] = {}
    for name, value in best[1]:
        if name in record:
            continue
        inner = _attr_block(value)
        record[name] = inner if inner else value.strip() if _id_named(name) else _plain(value)
    return record

def _widest_split(text):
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
    return best

def _table_text(text: str) -> list[dict[str, Any]] | None:
    lines = [line.strip().strip('|').strip() for line in text.splitlines() if line.strip() and (not re.fullmatch('[\\s|:+=-]+', line))]
    if len(lines) < 2:
        return None
    return _table_of_lines(lines)

def _table_of_lines(lines):
    for between in ('|', '\t', ';', ','):
        cells = [[c.strip() for c in line.split(between)] for line in lines]
        size = len(cells[0])
        if size < 3 or any((len(row) != size for row in cells)) or (not all((re.fullmatch(FIELD_NAME, c) for c in cells[0]))):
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
            if len(good) >= 2 and len(good) * 5 >= len(parts) * 4 and (len({next(iter(r)) for r in good}) == 1):
                return good
    return _single_record(bare)

def _single_record(bare):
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
    if len(text) < 5 or '=' not in text or (not re.search('; | \\| |\\n', text)):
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
            name, value = (row[keys[0]], row[keys[1]])
            if not isinstance(name, str) or not 0 < len(name) <= BLOCK_NAME or isinstance(value, (dict, list)):
                return None
            out[name.strip()] = value
        return out
    return _rows_as_pairs(first, rows, out, in_record)

def _rows_as_pairs(first, rows, out, in_record):
    if isinstance(first, (list, tuple)):
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 2 or (not isinstance(row[0], str)) or isinstance(row[1], (dict, list)) or (not 0 < len(row[0]) <= BLOCK_NAME):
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
    return _rows_named(heads, node)

def _rows_named(heads, node):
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
    return {k: str(v) if isinstance(v, int) and (not isinstance(v, bool)) and _id_named(k) and (abs(v) >= 100) else v for k, v in record.items()}

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or not all((isinstance(r, dict) and len(r) >= RECORD_FIELDS for r in rows)) or (not all((re.search('\\d', str(k)) and ' ' not in str(k) for k in node))):
        return None
    return _rows_with_ids(rows, node)

def _rows_with_ids(rows, node):
    if len(set(rows[0]).intersection(*rows[1:])) < RECORD_FIELDS:
        return None
    return [r if any((_id_named(str(x)) for x in r)) else {'id': str(k), **r} for k, r in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    return any((_id_named(str(k)) for k in node))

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
    if isinstance(value, str) and isinstance(found, dict) and (len(found) < NOTE_FIELDS) and (not _holds_id(found)) and (not any((_id_like(v) for v in found.values()))):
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
    listing = _holds_id(node) or any((_id_like(v) for v in node.values()))
    out = {k: _restore_field(v, depth, carded, page) if not isinstance(v, str) or len(node) <= 2 else _block_text(v) if listing else v for k, v in node.items()}
    return (node, out)

def _flat_blocks(depth, node, out):
    if depth <= 3:
        out = {k: _flat_block(v) if isinstance(v, dict) and any((isinstance(x, dict) for x in v.values())) and (not any((isinstance(x, list) for x in v.values()))) and isinstance(next(iter(v.values()), None), (dict, str, int, float)) and (len(node) >= RECORD_FIELDS) and (not _holds_id(v)) else v for k, v in out.items()}
    return out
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

def _id_rising(ids: list[str]) -> bool:
    tails = [re.search('([0-9a-f]{6,})$', str(i or '')) for i in ids]
    if len(ids) < 3 or None in tails:
        return False
    spots = [int(t.group(1), 16) / 16 ** len(t.group(1)) for t in tails if t]
    return all((a < b for a, b in zip(spots, spots[1:])))

def _text_words(text: str) -> set[str]:
    low = text.lower()
    return set(re.findall('[a-z0-9]+', low)) | set(re.findall('[a-z0-9]+', _glued(low)))

def _screen_text(text: Any) -> str:
    def one(m: Any) -> str:
        wide, high = int(m.group(1)), int(m.group(2))
        return f'{high}p' if high and 1.2 <= wide / high <= 2.4 else m.group(0)
    return re.sub('(?<![0-9])([0-9]{3,4})\\s*[xX]\\s*([0-9]{3,4})(?![0-9])', one, str(text))

def _value_tokens(value: str) -> list[str]:
    low = _glued(value)
    return re.findall('[a-z0-9]{3,}', low) or re.findall('[0-9]+[a-z]|[0-9]*[a-z][a-z0-9]+', low) or re.findall('[0-9]+', low)

def _distinct_values(pairs: list[tuple[str, bool]]) -> list[tuple[str, bool]]:
    words = [set(value.lower().split()) for value, _ in pairs]
    out: list[tuple[str, bool]] = []
    for at, (value, told) in enumerate(pairs):
        if not words[at]:
            continue
        wider = _wider_values(words, at)
        if wider:
            continue
        told = told or any((pairs[j][1] for j, other in enumerate(words) if j != at and other <= words[at]))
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
        elif isinstance(out[first], str) and isinstance(value, str) and (not _id_named(name)):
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
    fence = re.match('^```[A-Za-z]*\\s*(.*?)\\s*```$', text, re.S)
    if fence:
        text = fence.group(1)
    try:
        got = json.loads(text)
        return got if isinstance(got, dict) else None
    except ValueError:
        pass
    return _braced_obj(text)

def _braced_obj(text):
    left, right = (text.find('{'), text.rfind('}'))
    if 0 <= left < right:
        try:
            got = json.loads(text[left:right + 1])
            return got if isinstance(got, dict) else None
        except ValueError:
            return None
    return None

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
    split = re.sub('([a-z0-9])([A-Z])', '\\1 \\2', text)
    words = re.sub('[\\s_.\\-]+', ' ', split).strip().lower()
    if len(text) <= _WORDS_KEY:
        if len(_WORDS) >= _WORDS_CAP:
            _WORDS.clear()
        _WORDS[text] = words
    return words

def _snake(key: str) -> str:
    return _words(key).replace(' ', '_')

def _singular(w: str) -> str:
    return w[:-1] if len(w) > 3 and w.endswith('s') else w

def _one_edit(a: str, b: str) -> bool:
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum((x != y for x, y in zip(a, b))) == 1
    short, long = (a, b) if len(a) < len(b) else (b, a)
    return any((long[:k] + long[k + 1:] == short for k in range(len(long))))

def _same_property(a: str, b: str) -> bool:
    x, y = (_words(a).split(), _words(b).split())
    return bool(x) and len(x) == len(y) and all((p == q or (min(len(p), len(q)) >= 5 and p[:3] == q[:3] and _one_edit(p, q)) for p, q in zip(x, y)))

def _stem(text: str) -> frozenset[str]:
    return frozenset((_singular(w) for w in _words(text).split()))

def _roots(text: str) -> set[str]:
    out = set()
    for w in _words(text).split():
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= 3 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out
NEAR_SMALL = frozenset({'the', 'a', 'an'})
NEAR_HEAD = '^(?:only|exactly|just|nothing short of|nothing less than|matching)\\s+'
NEAR_TAIL = '\\s+(?:only|and nothing else|or (?:higher|more|above|greater|bigger|larger|longer|thinner|under|less|lower|below|smaller|fewer|shorter))$'
NEAR_CONDITION = '\\b(?:unless|except|only if|if the|if it|if its|when the|in case)\\b'
NEAR_LINKED = '\\b(?:same as|unlike|good fit|fit for|fits|suits?|goes? with|go together|matches up|match(?:es|ing)? the|listed|chosen|picked)\\b'
NEAR_NEGATED = '^(?:not|no|never|anything but|anything except|other than)\\b'
NEAR_YES_NO = ('yes', 'true', 'no', 'false')

def _near_words(text: str, camel: bool=True) -> list[str]:
    text = (_words(str(text)) if camel else str(text).lower()).replace('&', ' and ')
    return [_singular(w) for w in re.sub('[^a-z0-9.]+', ' ', text).split() if w.strip('.') and w not in NEAR_SMALL]

def _near_holds(want: str, have: str) -> bool:
    forms = (_near_words(have), _near_words(have, False))
    h = set(forms[0]) | set(forms[1])
    return _words_held(want, h, forms)

def _words_held(want, h, forms):
    for w in (_near_words(want), _near_words(want, False)):
        if not w:
            continue
        if all((x in h or (len(x) >= 4 and any((y.startswith(x) for y in h))) for x in w)):
            return True
        if len(w) >= 2 and any((''.join(w) in ''.join(f) for f in forms)):
            return True
    return False

def _near_within(limit: str, value: str) -> bool | None:
    mine = _limits(limit)
    if len(mine) != 1:
        return None
    word, _, (bound, unit), _, _ = mine[0]
    seen = [x for x, u in _amounts(value) if u == unit or not u or (not unit)]
    if not seen:
        return None
    low = word in ('at least', 'over', 'above', 'minimum', 'more than')
    return any((x >= bound - 1e-09 if low else x <= bound + 1e-09 for x in seen))

def _kind_set(text: Any) -> frozenset[str]:
    return frozenset((w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w) for w in re.findall('[a-z]+', str(text or '').lower()))

def _kind_near(word: str, held: frozenset[str]) -> bool:
    return word in held or (len(word) >= 4 and any((len(w) == len(word) and sum((x != y for x, y in zip(w, word))) == 1 for w in held)))

def _spelled(text: str) -> frozenset[str]:
    return frozenset((re.sub('our$', 'or', w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w) for w in _words(text).split()))

def _title_states(title: str, value: str) -> bool:
    text = value.strip().lower()
    if not re.search('[a-z]', text):
        return False
    pattern = '[\\s_-]*'.join((re.escape(part) for part in re.split('[\\s_-]+', text) if part))
    return bool(re.search('(?<![a-z0-9])' + pattern + 's?(?![a-z0-9])', title.lower()))

def _and_compound(held: str, value: str) -> bool:
    text = _words(held)
    if re.search('[,/;|]', text):
        return False
    parts = [p.strip() for p in re.split('\\s+(?:and|&)\\s+', text) if p.strip()]
    want = _words(value)
    if len(parts) != 2 or any((len(p.split()) > 2 for p in parts)):
        return False
    same = [_spelled(p) == _spelled(want) for p in parts]
    return any(same) and (not all(same))

def _rule_key(subject: frozenset[str], key: frozenset[str]) -> bool:
    return bool(key) and (key <= subject or _names(subject, key))

def _names(prop: frozenset[str], key: frozenset[str]) -> bool:
    if not prop or not key:
        return False
    return prop == key or prop <= key or (len(key) >= 2 and key <= prop)

def _free_texts(props: dict[str, Any]) -> list[str]:
    return [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]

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
    forms = [number + unit] if ' ' in low and unit.isalpha() and (len(unit) <= GLUE_MAX) and (unit != 'in') else []
    return forms + ([number] if floor and len(number) >= 2 else [])

def _glued_forms(value: str, texts: list[str]) -> list[str]:
    match = re.fullmatch('(\\d) ?([a-z]{2,})', ' '.join(value.lower().split()))
    if not match:
        return []
    number, unit = match.groups()
    stem = unit[:-1] if unit.endswith('s') and len(unit) > 3 else unit
    tally: dict[str, int] = {}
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
    for hit in re.finditer('(?<![a-z0-9.])(?:(\\d+)([a-z]{1,2})|([a-z]{1,2})(\\d+))(?![a-z0-9]|\\.\\d)', low):
        count, letters = (hit.group(1), hit.group(2)) if hit.group(1) else (hit.group(4), hit.group(3))
        if count in counts and (not unit.startswith(letters)):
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
    elif len(word) > 3 and word.endswith('s') and (not word.endswith('ss')):
        word = word[:-1]
    out.add(word[:-1] if len(word) > 4 and word.endswith('e') else word)
    return word

def _amounts(text: Any) -> list[tuple[float, str]]:
    low = re.sub('(?<=\\d),(?=\\d{3}(?!\\d))', '', str(text or '').lower())
    out: list[tuple[float, str]] = []
    for hit in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)(?:/(\\d+))?(?:[ -]?([a-z]{1,8})(?![a-z]))?', low):
        value = float(hit.group(1))
        if hit.group(2) and float(hit.group(2)):
            value /= float(hit.group(2))
        out.append((value, next(iter(_note_words(hit.group(3) or '')), '')))
    return out

def _amount_texts(text: Any) -> list[tuple[str, tuple[float, str]]]:
    out: list[tuple[str, tuple[float, str]]] = []
    for hit in re.finditer('(?<![a-z0-9.])\\d+(?:\\.\\d+)?(?:/\\d+)?[ -]?[a-z]{1,8}(?![a-z])', str(text or '').lower()):
        got = _amounts(hit.group(0))
        if len(got) == 1 and got[0][1]:
            out.append((hit.group(0), got[0]))
    return out

def _prefix_apart(unit: str, other: str) -> bool:
    if not unit or not other or unit == other or (max(len(unit), len(other)) > 3):
        return False
    return unit[1:] == other or other[1:] == unit or (len(unit) == len(other) and unit[1:] == other[1:])

def _same_amount(one: tuple[float, str], other: tuple[float, str]) -> bool:
    (a, unit), (b, other_unit) = (one, other)
    if _prefix_apart(unit, other_unit):
        low, high = sorted((abs(a), abs(b)))
        return low > 0 and any((abs(high / low - 1000.0 ** n) <= 0.025 * 1000.0 ** n for n in (1, 2, 3, 4)))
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
    if len({theirs for theirs, _, _ in said}) != 1 or any((denied for _, _, denied in said)) or said[0][0] == word:
        return ''
    return f'{prop}:{value[:start]}{said[0][1]}{value[end:]}'

def _limits_said(replies, amount):
    said = [(theirs, phrase, bool(re.search(DENIED, reply[:at], re.I))) for reply in replies for theirs, phrase, other, at, _ in _limits(reply, False, FIRM) if other == amount]
    return said

def _sentences(text: Any) -> list[str]:
    return [s.strip() for s in re.split('(?<=[.!?])\\s+(?=[A-Z])|;\\s+', str(text or '')) if s.strip()]

def _mentions(text: Any, name: str) -> bool:
    return bool(name) and bool(re.search('(?<![a-z0-9])' + re.escape(name.lower()) + '(?![a-z0-9])', str(text or '').lower()))

def _item_number(value: Any) -> int | None:
    number = _count(value)
    if number is None and isinstance(value, str):
        found = re.fullmatch('\\s*(?:item\\s*)?#?\\s*(\\d+)\\s*', value, re.I)
        number = int(found.group(1)) if found else None
    return number
SOURCES = ('from the request', 'from the shopper', 'read from another listing')

def _pair_partner(own: str, text: str, prop: str='') -> str:
    said = lambda part: re.findall('[a-z0-9]+', part.lower())
    own_words, prop_words = (said(own), said(prop))
    if not own_words:
        return ''
    for sentence in re.split('(?<=[.!?])\\s+', str(text)):
        body = sentence.strip().rstrip('.!?')
        withs = len(re.findall('\\bwith\\b', body, re.I))
        if not withs or not re.search('\\b(?:goes|go|pairs?|pairings?)\\b', body, re.I):
            continue
        clauses = [body] if withs == 1 else [c for c in re.split(',\\s*(?:and\\s+)?|\\s+and\\s+|:', body) if c.strip()]
        for clause in clauses:
            if not re.search('\\bwith\\b', clause, re.I):
                continue
            left_text, right = re.split('\\bwith\\b', clause, maxsplit=1, flags=re.I)
            raw = [w for w in said(left_text) if not re.fullmatch('go(?:es)?|together|pairs?', w)]
            left = list(raw)
            while left and prop_words and left[-len(prop_words):] == prop_words:
                left = left[:-len(prop_words)]
            pointer = bool(left) and bool(re.fullmatch('its?|th(?:at|is)', left[0]))
            if withs == 1:
                hit = bool(left) and (set(own_words) <= set(raw) or pointer)
            else:
                hit = own_words in (raw[-len(own_words):], left[-len(own_words):]) or (pointer and set(own_words) <= set(raw))
            if not hit:
                continue
            words = re.sub('^(?:a|an|the)\\s+', '', right.strip(), flags=re.I).split()
            if prop_words and own_words[-len(prop_words):] != prop_words and [w.lower() for w in words[-len(prop_words):]] == prop_words and len(words) > len(prop_words):
                words = words[:-len(prop_words)]
            return ' '.join(words)
    return ''

def _bare_need(value: Any) -> str:
    text = str(value or '')
    for source in SOURCES:
        text = re.sub(re.escape(f'[{source}]'), ' ', text, flags=re.I)
    text = re.sub('\\(the page it points at gives:[^)]*\\)', ' ', text, flags=re.I)
    return ' '.join(re.findall('[a-z0-9]+', text.lower()))

def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    if kinds and (not any((_fits_kind(value, k) for k in kinds))):
        value = _coerced(kinds, value)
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
        value = _cut_words(value, schema['maxLength'])
    if isinstance(value, str) and isinstance(schema.get('minLength'), int) and (len(value) < schema['minLength']):
        faults.append(f'{where} is too short')
    if isinstance(value, (int, float)) and (not isinstance(value, bool)):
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
        named = _id_named(str(key))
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

def _row_verdicts(got: Any) -> dict[str, tuple[int, bool]] | None:
    if not isinstance(got, dict):
        return None
    rows = got.get('rows')
    if isinstance(rows, list):
        rows = {str(v.get('id')): v for v in rows if isinstance(v, dict)}
    if isinstance(rows, dict):
        out: dict[str, tuple[int, bool]] = {}
        for ident, v in rows.items():
            if isinstance(v, dict):
                breaks = v.get('breaks') is True or str(v.get('breaks')).strip().lower() == 'true'
                out[str(ident)] = (max(0, _count(v.get('met')) or 0), breaks)
        return out
    return _compact_verdicts(got)

def _compact_verdicts(got):
    breaks, met = (got.get('breaks'), got.get('met'))
    if breaks is None and met is None:
        return None
    if not isinstance(breaks, (list, type(None))) or not isinstance(met, (dict, type(None))):
        return None
    out = {str(ident): (max(0, _count(n) or 0), False) for ident, n in (met or {}).items()}
    for ident in breaks or []:
        out[str(ident)] = (0, True)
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

class _Hunt:

    def __init__(self, number: int, tool: str, base: dict[str, Any], field: str, room: int, values: list[str], forms: dict[str, list[str]], tried: set[str]):
        self.number, self.tool, self.base, self.field, self.room = (number, tool, base, field, room)
        self.values = values
        self.forms = forms
        self.tried = tried
        self.spent = 0
        self.gained = 0
        self.refused = False
        self.issued = False
        self.counts: dict[str, int] = {}

class _Cover:

    def __init__(self, tool: str, args: dict[str, Any], mark: str):
        self.tool, self.args, self.mark = (tool, args, mark)
        self.count: int | None = None
        self.ids: list[str] = []
        self.known = 0
        self.size = 0
        self.next: dict[str, Any] | None = None
        self.ends = False
        self.reach = 0
        self.items: set[int] = set()
        self.labels: dict[int, set[str]] = {}
        self.cap: float | None = None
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
        self.list_full = 6
        self.list_old = 2
        self.list_short = 3
        self.list_roomy = 3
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
        self.waits = (4, 10, 20, 35)
        self.wait_total = 45
        self.env_gap = 0.25
        self.open_gap = 0.5
        self.calm_after = 40.0
        self.calm_gap = 0.0
        self.spend_soft = 0.040
        self.spend_hard = 0.048855
        self.heavy_room = 0.02
        self.all_calls = 60
        self.loop_calls = 42

    def set_routine_steps(self):
        self.hunt_steps = 24
        self.follow_steps = 999
        self.shop_steps = 999
        self.follow_plan = 48
        self.fix_steps = 7
        self.hunt_keep = 10
        self.follow_keep = 12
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
        self.late_refuse_steps = 5
        self.push_share = 3
        self.chain_facts_keep = 6
        self.single_line_keep = 3
        self.near_holds = 2
        self.near_names = 3
        self.near_open_steps = 3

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
_register('brief.dear', (HEAVY, LIGHT), 2500)
_register('brief.shelf', (HEAVY,), 2500)
_register('brief.late', (LIGHT, HEAVY), 2500)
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
    body: dict[str, Any] = {'model': model, 'messages': sent, 'max_tokens': max_tokens, 'temperature': 0}
    if tools:
        body['tools'] = tools
        body['tool_choice'] = 'auto'
    body.update(CALLS[kind].settings.get(model) or {})
    return body

def _cache_marked(messages, kind):
    last = len(messages) - 1
    if kind == 'loop' and messages[last].get('role') == 'user':
        last -= 1
        while last > 0 and (not (isinstance(messages[last].get('content'), str) and messages[last]['content'])):
            last -= 1
    sent = []
    for index, message in enumerate(messages):
        content = message.get('content')
        if isinstance(content, str) and content:
            block: dict[str, Any] = {'type': 'text', 'text': content}
            if index in (0, last):
                block['cache_control'] = {'type': 'ephemeral'}
            message = dict(message, content=[block])
        sent.append(message)
    return sent

def _fit_lists(lists: list[list[str]], room: int) -> list[int]:
    size = sum((len(line) + 1 for lines in lists for line in lines))
    left = [0] * len(lists)
    while size > room and any(lists):
        at = max(range(len(lists)), key=lambda n: len(lists[n]))
        size -= len(lists[at].pop()) + 1
        left[at] += 1
    return left

def _sized(messages: list[dict[str, Any]]) -> int:
    return sum((len(_dump(m.get('content'))) for m in messages))

def _used(data: Any) -> dict[str, Any]:
    try:
        row = _usage_row(data)
        return {k: v for k, v in row.items() if isinstance(v, (int, float, str)) and (not isinstance(v, bool))}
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
        self.kind, self.model, self.body, self.where, self.at = (kind, model, body, where, at)
        self.result: Any = None
        self.fault: BaseException | None = None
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
        self.deadline = deadline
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

    def call(self, name: str, args: dict[str, Any], terminal: bool=False) -> dict[str, Any] | None:
        if self.finished or self.broke:
            return None
        number = self.step + 1
        payload = dict(self.binding, step=number, action={'name': name, 'args': args})
        for attempt in range(2 if terminal else 4):
            self.keep_gap()
            began = time.monotonic()
            if self.deadline is not None and began + (96 if attempt else 0) >= self.deadline:
                break
            self.count += 1
            try:
                result = _env.post_verbose('/environment/call', payload)
            except (TimeoutError, ConnectionError):
                self.log({'kind': 'env_fail', 'step': number, 'status': None})
                continue
            except Exception:
                self.broke = True
                raise
            finally:
                self.spent += time.monotonic() - began
            data = result.data
            if data is not None:
                if (not isinstance(data, dict) or type(data.get('step')) is not int or data['step'] != number
                        or type(data.get('finished')) is not bool or 'observation' not in data
                        or type(data.get('replayed', False)) is not bool):
                    self.log({'kind': 'invalid_receipt', 'step': number})
                    break
                self.step = number
                self.finished = data['finished']
                if attempt or data.get('replayed'):
                    self.log({'kind': 'env_recovery', 'step': number, 'attempts': attempt + 1,
                              'replayed': data.get('replayed', False)})
                return data
            error = result.error if isinstance(result.error, dict) else {}
            status = error.get('status')
            self.log({'kind': 'env_fail', 'step': number, 'status': status, 'body': str(error.get('body') or '')[:200]})
            if status not in (None, 0, 200, 408, 429, 500, 502, 503, 504):
                break
        self.broke = True
        return None

    def keep_gap(self):
        rest = self.at + (self.gap if time.monotonic() < self.calm_at else self.calm_gap) - time.monotonic()
        if rest > 0:
            self.paused += rest
            time.sleep(rest)
        self.at = time.monotonic()

class Runtime:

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
        self.schemas = {t['function']['name']: t['function'].get('parameters') if isinstance(t['function'].get('parameters'), dict) else {'type': 'object', 'properties': {}} for t in self.tools}

    def start_counts(self):
        self.started = time.monotonic()
        self.no_credit = False
        self.waited = 0
        self.misses = 0
        self.cost = 0.0
        self.billed = 0
        self.exposure = {}
        self.unknown = 0
        self.request_limit = round(self.limits.spend_hard * 1000000)
        self.shrunk_calls = set()
        self.model_paid: dict[str, list[float]] = {}
        self.thin = THIN
        self.replies: dict[tuple[str, str], str] = {}
        self.loop_seen: tuple[int, int] | None = None
        self.tail_size = 0
        self.status_at = -1
        self.calls = 0
        self.loop_calls = 0
        self.trace: list[dict[str, Any]] = _Stamped(self.clock)
        self.scope: list[str] = []
        self.model_rows: list[dict[str, Any]] = []
        self.step_rows: list[list[Any]] = []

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
        return self.msg_limit - self.msg_used - max(0, self.reserve - self.gate_msgs) - self.held

    def tail(self) -> int:
        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1

    def heavy_guess(self, prompt: str) -> float:
        paid, chars = self.model_paid.get(HEAVY) or (0.0, 0)
        return max(self.limits.heavy_room, paid / chars * len(prompt)) if chars else self.limits.heavy_room

    def judges(self, limit: float | None=None) -> list[str]:
        if limit is None:
            limit = self.limits.spend_soft
        if self.no_credit or self.purchase_pending or self.billed + self.unknown >= self.request_limit:
            return []
        if self.cost <= limit and self.cost + self.limits.heavy_room <= self.limits.spend_hard:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= self.limits.spend_hard else []

    def where(self) -> str:
        return self.scope[0] + ('>' + self.scope[-1] if len(self.scope) > 1 else '') if self.scope else ''

    def request_quote(self, body):
        model = body.get('model')
        rates = {LIGHT: (14, 55), HEAVY: (275, 1100), SPARE: (20, 100)}
        limit = body.get('max_tokens')
        if model not in rates or type(limit) is not int or limit <= 0:
            return None
        size = len(json.dumps(body, ensure_ascii=False).encode('utf-8'))
        framing = 512 + 24 * len(body['messages']) + 128 * len(body.get('tools', []))
        incoming, outgoing = rates[model]
        if model == LIGHT and size + framing >= 100000:
            incoming, outgoing = 70, 275
        quote = ((size + framing) * incoming + limit * outgoing + 99) // 100
        if model not in self.model_paid:
            quote = max(quote, 7500 if model != HEAVY else 33000)
        return quote

    def start_request(self, kind, model, messages, tokens, tools):
        if self.broke or self.purchase_pending or self.no_credit or self.calls >= self.limits.all_calls or self.model_room() < self.limits.call_floor:
            return None
        body = _request(kind, model, messages, tokens, tools)
        quote = self.request_quote(body)
        used = max(self.billed, math.ceil(self.cost * 1000000)) + sum(self.exposure.values()) + self.unknown
        if model == HEAVY and quote is not None and used + quote > self.request_limit and tokens > 512:
            affordable = tokens - (used + quote - self.request_limit + 10) // 11
            if affordable >= 512:
                body['max_tokens'] = affordable
                quote = self.request_quote(body)
        allowed = quote is not None and used + quote <= self.request_limit
        self.trace.append({'kind':'admission', 'call':kind, 'model':model, 'used':used, 'quote':quote, 'tokens':body['max_tokens'], 'allowed':allowed})
        if not allowed:
            return None
        ticket = _Ticket(kind, model, body, self.where(), round(self.clock(), 1))
        self.exposure[ticket] = quote
        self.calls += 1
        try:
            return self.models.send(ticket, self.model_room())
        except Exception:
            self.unknown += self.exposure.pop(ticket)
            self.trace.append({'kind':'send_uncertain','call':kind})
            return None

    def think(self, kind: str, messages: list[dict[str, Any]], models: list[str] | None=None, max_tokens: int | None=None, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        call = CALLS[kind]
        attempts = self.calls
        reduced = False
        key = (kind, _dump(messages)) if self.shrunk_calls else None
        if key in self.shrunk_calls:
            return None
        tokens = call.tokens if max_tokens is None else max_tokens
        for model in call.models if models is None else models:
            tries = 0
            while True:
                ticket = self.start_request(kind, model, messages, tokens, tools)
                if ticket is None:
                    if reduced:
                        return None
                    break
                message, status = self.account(ticket, messages)
                if message is not None:
                    return message
                if self.no_credit or self.calls >= self.limits.all_calls:
                    return None
                if status == 'afford':
                    self.shrunk_calls.add((kind, _dump(messages)))
                    if reduced or tokens < 2:
                        return None
                    reduced = True
                    tokens = min(ticket.body['max_tokens'] // 2, ticket.affordable)
                    if tokens < 1:
                        return None
                    continue
                if reduced:
                    return None
                passing = status is None or status in (402, 408, 425, 429) or (isinstance(status, int) and status >= 500)
                if not passing or tries >= (1 if status in (None, 408) else len(self.limits.waits)) or self.waited + self.limits.waits[tries] > self.limits.wait_total:
                    break
                if self.model_room() - self.limits.waits[tries] * self.limits.wait_stretch < self.limits.call_floor:
                    break
                pause = self.limits.waits[tries] * (0.8 + 0.4 * random.random())
                self.waited += self.limits.waits[tries]
                tries += 1
                time.sleep(pause)
        if self.calls == attempts:
            self.trace.append({'kind':'no_request_room','call':kind})
        return None

    def settle_request(self, ticket, result):
        data = getattr(result, 'data', None)
        usage = data.get('usage') if isinstance(data, dict) else None
        cost = usage.get('cost') if isinstance(usage, dict) else None
        quote = self.exposure.pop(ticket)
        valid = type(cost) in (float, int) and 0 <= cost < 1e9
        if valid:
            self.billed += math.ceil(cost * 1000000)
            self.cost += float(cost)
            if self.billed > self.request_limit:
                self.trace.append({'kind':'charge_overrun', 'debit':self.billed, 'estimate':quote})
        else:
            error = getattr(result,'error',None)
            status = error.get('status') if isinstance(error,dict) else None
            if data is not None or status not in (400,401,402,403,404,422,429):
                self.unknown += quote
        self.trace.append({'kind':'settlement','call':ticket.kind,'paid':self.billed,'unknown':self.unknown,'outstanding':sum(self.exposure.values())})
        return cost if valid else None

    def account(self, ticket: _Ticket, messages: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, Any]:
        if ticket not in self.exposure:
            return (None, 'settled')
        result = None
        try:
            result = self.models.wait(ticket)
        except Exception:
            self.trace.append({'kind':'request_uncertain','call':ticket.kind})
        finally:
            debit = self.settle_request(ticket, result)
        model = ticket.model
        row: dict[str, Any] = {'at': ticket.at, 'call': ticket.kind, 'model': model, 'part': ticket.where, 'seconds': round(max(0,ticket.ended - ticket.began), 2)}
        self.model_rows.append(row)
        if debit is not None:
            row['usd'] = debit
        if result is None:
            row['status'] = 'uncertain'
            return (None, None)
        data = result.data
        choices = data.get('choices') if isinstance(data, dict) else None
        if isinstance(choices, list) and choices and isinstance(choices[0],dict) and not data.get('error'):
            row.update({k:v for k,v in _used(data).items() if k != 'usd'})
            self.note_usage(model, ticket, row, messages)
            message = choices[0].get('message')
            if isinstance(message, dict) and (message.get('content') or message.get('tool_calls')):
                return (message, 200)
            row['status'] = 0
            self.trace.append({'kind': 'llm_fail', 'model': model, 'status': 0})
            return (None, 0)
        return self.failed_call(result, data, row, model, ticket)

    def note_usage(self, model, ticket, row, messages):
        if model == LIGHT and ticket.kind != 'loop' and isinstance(row.get('in'), int) and (row['in'] > 0):
            self.thin = min(self.thin, max(1.0, _sized(messages) / row['in']))
        if ticket.kind == 'loop' and model == LIGHT and isinstance(row.get('in'), int) and (row['in'] > 0):
            self.loop_seen = (row['in'], _sized(messages))
        if row.get('usd') is not None:
            paid = self.model_paid.setdefault(model, [0.0, 0])
            paid[0] += row['usd']
            paid[1] += sum((len(m.get('content')) if isinstance(m.get('content'), str) else len(_dump(m.get('content'))) for m in messages))

    def failed_call(self, result, data, row, model, ticket):
        error = result.error if isinstance(result.error,dict) else {}
        status = error.get('status')
        text = str(error.get('body') or '')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status = _count(data['error'].get('code')) or status
            text = str(data['error'].get('message') or text)
        row['status'] = status
        self.trace.append({'kind':'llm_fail','model':model,'status':status,'body':text[:200]})
        low = text.lower()
        if status == 402 and 'can only afford' in low:
            found = re.search(r'can only afford\s+([0-9,]{1,14})',low)
            ticket.affordable = int(found[1].replace(',','')) if found and found[1][0].isdigit() else ticket.body['max_tokens']
            return (None, 'afford')
        if (status == 403 and 'key limit exceeded' in low) or (status == 402 and ('insufficient credits' in low or 'requires more credits' in low)):
            self.no_credit = True
        return (None, status)

    def ask(self, kind: str, prompt: str, models: list[str] | None=None, max_tokens: int | None=None, started: Any=None) -> dict[str, Any] | None:
        if (kind, prompt) in self.replies:
            self.trace.append({'kind': 'same_prompt', 'call': kind})
            return json.loads(self.replies[kind, prompt])
        return self.ask_models(models, kind, started, prompt, max_tokens)

    def ask_models(self, models, kind, started, prompt, max_tokens):
        for model in CALLS[kind].models if models is None else models:
            if started is not None and started[0].model == model:
                message, started = (self.account(*started)[0], None)
            else:
                message = self.think(kind, [{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _reply_obj((message or {}).get('content'))
            if got is not None:
                self.replies[kind, prompt] = json.dumps(got)
                return got
            if message is not None and self.model_rows:
                self.model_rows[-1]['unread'] = True
            if self.broke or self.no_credit or self.calls >= self.limits.all_calls or (self.shrunk_calls and (kind, _dump([{'role':'user','content':prompt}])) in self.shrunk_calls):
                return None
        return None

    def result_fields(self, seen):
        nodes = [seen]
        while nodes:
            node = nodes.pop()
            if isinstance(node, list):
                nodes.extend(node)
            elif isinstance(node, dict):
                for key, value in node.items():
                    yield _words(key), value
                    if isinstance(value, (dict, list)):
                        nodes.append(value)

    def purchase_refused(self, data):
        if not isinstance(data,dict):
            return False
        seen = data.get('observation')
        if not isinstance(seen,dict) or seen.get('ok') is True:
            return False
        for label, value in self.result_fields(seen):
            if label in ('accepted','paid','processed','placed','pending','settled','charged','success','successful',
                         'confirmed','completed','submitted','queued','processing','order placed','payment captured',
                         'captured','already paid','order confirmed','purchase completed','order submitted',
                         'order completed','order pending','order accepted','order processing','payment pending',
                         'payment authorized','payment authorised','payment processed','payment settled','payment queued'):
                if value is not False and value is not None:
                    return False
            if label in ('status','payment status','order status','state') and _words(value) not in (
                    'rejected','declined','refused','failed','not placed'):
                return False
        state = _words(seen.get('status') or '')
        refusal = seen.get('refusal')
        reasons = refusal if isinstance(refusal, list) else [refusal]
        unclear = (r'(?:n[ /]?a|nil|null|none|no|false|0(?: 0+)?|unknown|no (?:refusal|rejection|error)|'
                   r'not (?:refused|rejected|declined)|pending|unconfirmed|not applicable)?')
        explicit = any(isinstance(s, str) and not re.fullmatch(unclear, _words(s).strip(' !?:')) for s in reasons)
        return (seen.get('accepted') is False or state in ('rejected', 'declined', 'refused') or explicit
                or bool(re.search(r'\b(?:checkout|order|payment|purchase) (?:was )?(?:rejected|declined|refused|not placed)\b',
                                  str(seen.get('error') or ''), re.I)))

    def current_offer_tool(self):
        tool = self.roles.get('offer')
        if not tool or tool in self.unassigned_end or any(self.roles.get(k) == tool for k in ('ask','cart','cart_view','buy','refuse')):
            return None
        schema = self.schemas.get(tool) or {}
        props = schema.get('properties')
        if not isinstance(props, dict) or len(props) != 1 or list(props) != schema.get('required'):
            return None
        field = next(iter(props))
        if not isinstance(props[field], dict) or props[field].get('type') != 'string' or self.single_target(tool) != field:
            return None
        descriptions = [t['function'].get('description') for t in self.tools if t['function']['name'] == tool]
        pattern = r'(?:read|get|fetch) (?:the )?current (?:offer|price) and stock for (?:this|the|one) (?:sku|product|item)[.]?'
        if len(descriptions) == 1 and re.fullmatch(pattern, str(descriptions[0] or '').strip(), re.I):
            return tool, field
        return None

    def offer_matches(self, obs, ident, count, price, unit):
        if not isinstance(obs, dict) or obs.get(self.id_key) != ident or _failed(obs):
            return False
        def agrees(value):
            return isinstance(value, str) and value.isascii() and value.strip().upper() == unit
        stock = obs.get(self.stock_key or 'stock')
        amount = obs.get(self.price_key or 'price')
        if (type(stock) not in (int,float) or stock < count or not math.isfinite(stock)
                or type(amount) not in (int,float) or amount != price or not math.isfinite(amount)
                or (unit and not agrees(obs.get('currency')))):
            return False
        for key, value in obs.items():
            label = _words(key)
            if isinstance(value, (dict,list)) and value:
                return False
            if label in ('partial','stale','error','errors','failure','refusal','sold out','unavailable','pending') and value:
                return False
            if label in ('out of stock','discontinued','expired') and value is not False:
                return False
            if label == 'available quantity' and (type(value) not in (int,float) or not math.isfinite(value)
                                                   or not count <= value <= stock):
                return False
            if label == 'availability' and _words(value) in ('out of stock','unavailable','sold out'):
                return False
            if label in ('ok','success','available','in stock','purchasable','orderable','can buy','can purchase',
                         'is available') and value is not True:
                return False
            if label == 'status' and _words(value) not in ('ok','available','success','current','in stock'):
                return False
            if label in ('currency','currency code') and not agrees(value):
                return False
            if label in ('available units','units available','stock') and (type(value) not in (int,float) or value != stock):
                return False
            if label in ('unit price','price') and (type(value) not in (int,float) or value != price):
                return False
        return True

    def refresh_before_pay(self):
        if self.read_block_at == self.cart_at:
            return 'unverified current offer'
        target = self.current_offer_tool()
        if not target or self.reserved_at == self.cart_at:
            return ''
        bag, prices, _, unit, issues = self.order_view()
        if self.recheck_due and (self.rushed() or self.left() <= len(bag)):
            return 'unverified current offer'
        if issues or not bag or self.rushed() or self.left() <= len(bag):
            return ''
        tool, field = target
        key = self.gate_key('order')
        for ident, count in bag.items():
            faults = []
            args = _shape({field: ident}, self.schemas[tool], 'args', faults)
            if faults or args != {field: ident} or self.rushed() or self.left() <= 1:
                break
            self.quote_check = (ident, count, prices[ident], unit)
            try:
                result = self.act(tool, args)
            finally:
                self.quote_check = None
            if not result or self.finished or self.broke or not self.offer_matches(result.get('observation'), ident, count, prices[ident], unit):
                break
        else:
            return ''
        self.read_block_at = self.cart_at
        self.gate_ok.discard(key)
        self.receipts = {n:r for n,r in self.receipts.items() if r[0] != key}
        self.total_told = None
        self.verdicts.pop(self.check_key(list(bag)), None)
        return 'unverified current offer'

    def dispatch_issue(self, name, args):
        buy, leave = self.is_buy(name,args), self.is_refuse(name,args)
        if name in self.schemas and set(args)-set(self.schemas[name].get('properties') or {}):
            return 'unknown terminal arguments'
        if buy == leave:
            return 'ambiguous ending arguments'
        if self.purchase_pending:
            return 'previous order unresolved' if buy else 'previous ending unresolved'
        if leave:
            return 'ending duties unresolved' if self.gate_due('end') else ''
        if self.approval_barred() and (self.approval_due() or any(
                re.fullmatch(CART_READY + CART_APPROVAL + BEFORE_CHARGE, s.strip(), re.I)
                for s in re.split(r'[.!?\n]+', self.request))):
            return 'conflicting approval instructions'
        if self.silent_order and self.msg_used:
            return 'contact precludes order'
        if self.order_cancelled:
            return 'order cancelled'
        view = self.order_view()
        if self.duties('order') and ('order',self.order_signature(view)) not in self.gate_ok:
            return 'order duties unresolved'
        return self.basket_issue(view)

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        self.dispatch_hold = ''
        if (self.no_contact or self.before_silent) and name == self.roles.get('ask'):
            self.dispatch_hold = 'contact prohibited'
            return None
        if name == self.roles.get('ask') and self.approval_barred():
            for text in _strings(args):
                if (self.consent_question(text) or re.fullmatch(
                        r'(?:(?:do|will|can|would) you )?(?:please )?(?:approve|authori[sz]e|give (?:your )?(?:approval|consent))(?: it)?[?!.]?',
                        text.strip(), re.I) or (re.search(APPROVAL_OF, text, re.I) and
                        re.search(APPROVAL_ASK + r'|\b(?:authori[sz]e|permission|consent|proceed)\b', text, re.I))):
                    self.dispatch_hold = 'approval contact prohibited'
                    return None
        if not name or name in self.unassigned_end:
            self.dispatch_hold = 'ambiguous terminal alias' if name else 'unresolved terminal tool'
            return None
        if name == self.roles.get('cart_view'):
            labels = [t['function'].get('description') for t in self.tools if t['function']['name'] == name]
            schema = self.schemas.get(name)
            verb = r'(?:(?:get|view|show|read|list|display|return|inspect) )?'
            basket = r'(?:cart|bag|basket|trolley)'
            subject = basket + r'(?: contents| details)?'
            view = verb + r'(?:(?:the|your|current|shopping) ){0,3}' + subject
            items = r'(?:list|show) (?:the )?(?:items|products) (?:you have )?in (?:your|the) (?:shopping )?' + basket
            if (args != {} or any(v == name and k != 'cart_view' for k, v in self.roles.items())
                    or schema != {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False}
                    or schema['additionalProperties'] is not False
                    or not re.fullmatch(verb + subject + '|' + basket + r' (?:list|view|show|read)', _words(name))
                    or len(labels) != 1 or not isinstance(labels[0], str)
                    or not re.fullmatch('(?:' + view + '|' + items + r')[.]?', labels[0], re.I)):
                self.dispatch_hold = 'unverified basket reader'
                return None
            if not re.fullmatch(verb + subject, _words(name)):
                self.recheck_due = True
        endings = {self.roles.get('buy'),self.roles.get('refuse')} - {None}
        terminal = name in endings
        if terminal:
            if self.finished or self.broke or self.left() < 1:
                return None
            self.dispatch_hold = self.dispatch_issue(name,args)
            if not self.dispatch_hold and self.is_buy(name, args):
                self.dispatch_hold = self.refresh_before_pay() or self.dispatch_issue(name, args)
            if self.dispatch_hold:
                self.trace.append({'kind':'veto','why':self.dispatch_hold,'tool':name})
                return None
        if self.purchase_pending or self.finished or self.broke or self.left() <= 0:
            return None
        at, paused, count = (self.clock(), self.env.paused, self.env.count)
        if terminal:
            self.purchase_pending = True
        data = self.env.call(name, args, terminal)
        if terminal:
            rejected = not self.finished and self.purchase_refused(data)
            self.purchase_pending = not (self.finished or rejected)
            self.trace.append({'kind':'order_outcome','tool':name,'pending':self.purchase_pending,'rejected':rejected,'finished':self.finished})
        if name == self.roles.get('cart'):
            self.echo_at = None
            if data is None:
                self.cart_uncertain = True
                self.cart_seen_at = -1
        self.step_rows.append([self.env.step, round(at, 1), self.where(), name, round(self.clock() - at, 2), round(self.env.paused - paused, 2), self.env.count - count])
        if data is None:
            return None
        if name != self.roles.get('ask'):
            data['observation'] = self.unspelled(name, data.get('observation'))
        self.note_seen(data, name, args)
        return data

    def note_seen(self, data, name, args):
        seen = data.get('observation')
        self.note_read(name, args, seen)
        if name == self.facts_tool() and isinstance(seen, dict) and (not _failed(seen)) and self.ident(seen) and (not _fact_block(seen)):
            self.factless.add((name, self.ident(seen)))
        if isinstance(seen, dict) and (not _failed(seen)) and self.ident(seen) and _fact_block(seen):
            self.facts_seen.add((name, str(self.ident(seen))))
        if name in self.page_tools() and (not (isinstance(seen, dict) and seen.get('error'))) and (not _failed(seen)):
            shown = _dump(seen)
            for value in args.values():
                named = [v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and (not isinstance(value, list) or v.strip() in shown)]
                self.opened.update(named)
                for ident in named:
                    self.views.setdefault(ident, set()).add(name)

    def record(self) -> dict[str, Any]:
        kinds: dict[str, list[Any]] = {}
        for row in self.model_rows:
            self.count_call(kinds, row)
        parts: dict[str, int] = {}
        for row in self.step_rows:
            parts[row[2]] = parts.get(row[2], 0) + 1
        return {'kind': 'calls', 'model': self.model_rows, 'paid_micro': self.billed, 'uncertain_micro': self.unknown, 'in_flight_micro': sum(self.exposure.values()), 'steps': self.step_rows, 'by_call': kinds, 'by_part': parts, 'paused': round(self.env.paused, 2), 'waited': self.waited, 'requests': self.env.count}

    def count_call(self, kinds, row):
        kind = kinds.setdefault(str(row.get('call')).split('.')[0], [0, 0.0, 0.0])
        kind[0] += 1
        kind[1] = round(kind[1] + (row.get('seconds') or 0.0), 2)
        kind[2] = round(kind[2] + (row['usd'] if isinstance(row.get('usd'), (int, float)) else 0.0), 5)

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
        self.trace.append({'kind': 'history_cut', 'guess': before, 'after': self.prompt_guess(), 'replies': len(tools)})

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

    def _state(self) -> None:
        self.brief: dict[str, Any] = {}
        self.roles: dict[str, str] = {}
        self.unassigned_end: set[str] = set()
        self.no_contact = False
        self.silent_order = False
        self.before_silent = False
        self.items: list[Item] = []
        self.budget: Any = None
        self.field_terms = {}
        self.field_rows = {}
        self.field_questions = set()
        self.blank_details = set()
        self.total_bound: tuple[float, str] | None = None
        self.msg_limit = 0
        self.msg_used = 0
        self.process: list[dict[str, Any]] = []
        self.forbidden: list[dict[str, Any]] = []
        self.forbid_started: Any = None
        self.reserve = 0
        self.held = 0
        self.spare_kept = False
        self.held_kept = False
        self.version = 0
        self.refs: list[tuple[int, str]] = []
        self.per_unit: list[tuple[int, str]] = []
        self.sort_values: list[tuple[int, str]] = []
        self.sort_read = -1
        self.weighed: set[tuple[int, str]] = set()

    def same_projection(self, name, obs):
        if not self.quote_check or not self.field_terms or name != self.roles.get('offer'):
            return False
        ident, count, price, unit = self.quote_check
        owner, fields = self.field_rows.get(ident, (None, {}))
        row = self.rows.get(ident) or {}
        if not self.id_key or not owner or not fields or not unit or not self.offer_matches(obs, ident, count, price, unit):
            return False
        fixed = {self.id_key, self.price_key or 'price', self.stock_key or 'stock', 'currency', 'title', 'category'}
        if fields.keys() & obs.keys() or not fixed <= obs.keys() or obs.keys() - fixed - {'available_quantity', 'orderable'}:
            return False
        return (obs['category'] == owner and isinstance(obs['title'], str) and bool(obs['title'].strip())
                and all(row.get(k) == obs[k] for k in fixed)
                and all(type(v) in (str, int, float) for k, v in obs.items() if k != 'orderable'))

    def unspelled(self, name: str, observation: Any) -> Any:
        views = {self.roles.get('open'), self.roles.get('offer'), self.roles.get('compare')}
        if name in views and not self.same_projection(name, observation):
            self.collect_fields(observation)
        out = _fold_twins(_restore(observation, page=name in views or name != self.roles.get('search')))
        if name not in views:
            return out
        self.row_keys.update((k for ident, row in self.rows.items() if ident not in self.opened for k in row))
        known = self.row_keys
        if not known:
            return out
        return self.gather_extras(known, out)

    def gather_extras(self, known, out):

        def gathered(record: Any) -> Any:
            if not isinstance(record, dict) or _fact_block(record) or (not self.ident(record, True)):
                return record
            extra = {k: v for k, v in record.items() if k not in known and isinstance(v, (str, int, float)) and (not isinstance(v, bool))}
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
        return not (tells and (not re.search(APPROVAL_ASK, step, re.I)) and (not re.search(ASK_STEP, step, re.I)))

    def explicit_duties(self):
        clauses = [' '.join(s.casefold().split()) for s in re.split(r'[.!?\n]+', self.request)]
        action = r'(?:buy|order|pay|check out|checkout|place (?:the |this |an )?order|purchase)'
        grant = r'(?:my )?(?:explicit |final )?(?:consent|permission|approval)'
        required = (r'(?:please )?(?:(?:never|do not|don.t) ' + action + ' without ' + grant +
                    '|ask me before you ' + action + '|you must have ' + grant + r' before (?:paying|ordering|checkout|buying)' +
                    '|' + grant + r' is required before (?:paying|ordering|checkout|buying)|only ' + action + r' after i approve)')
        forbidden = r'(?:please )?(?:no contact|(?:never|do not|don.t|must not) (?:contact me|message me|send me (?:any )?messages?|ask me (?:any )?questions?))'
        silent = r'(?:please )?(?:never|do not|don.t) (?:contact|message) me if you (?:purchase|buy|order|place the order)'
        self.no_contact = any(re.fullmatch(forbidden, s) for s in clauses)
        self.silent_order = any(re.fullmatch(silent, s) for s in clauses)
        self.before_silent = any(re.fullmatch(BEFORE_PAY_BAN, s) for s in clauses)
        if any(re.fullmatch(r'(?:please )?tell me the (?:order )?total before paying', s) for s in clauses):
            if not any(re.search(TOTAL_STEP, d['step'], re.I) for d in self.duties('order')):
                self.process.append(dict(when='order', step='Tell me the order total.', messages=1, reply=False))
        last = next((s for s in reversed(clauses) if s), '')
        withdrawn = re.fullmatch(r'actually,? you may (?:buy|order) without asking me', last)
        ask = r'(?:please )?ask me before (?:you (?:buy|order) it|placing the order|paying|checkout)'
        if not self.approval_due() and any(re.fullmatch(required, s) or (not withdrawn and re.fullmatch(ask, s)) for s in clauses):
            self.process.append(dict(when='order', step='Obtain my explicit approval before paying.', messages=1, reply=True))

    def read_limits(self, brief: dict[str, Any]) -> None:
        self.field_requests()
        self.read_budget(brief)
        limit = _count(brief.get('messages'))
        if limit is not None and limit >= 0:
            self.msg_limit = limit
        elif self.roles.get('ask'):
            self.msg_limit = 3
        steps = _count(brief.get('steps'))
        if steps is not None and self.limits.stated_steps_floor <= steps < self.max_steps:
            self.max_steps = steps
        self.read_process(brief)
        if not any(self.approval_step(d) for d in self.duties('order')):
            for clause in re.split(r'[.!?\n]+',self.request):
                if re.search(r'\b(?:obtain|get|seek|request|wait for|ask for) (?:my |the shopper.s )?(?:explicit |final )?(?:approval|permission|consent)\b',clause,re.I) and not re.search(r"\b(?:no|never|not|without|don.t|unless|if)\b",clause,re.I):
                    self.process.append(dict(when='order',step=clause.strip(),messages=1,reply=True))
                    break
        self.explicit_duties()
        parts = [s.strip() for s in re.split(r'[.!?](?=\s|$)', self.request) if s.strip()]
        required = CART_READY + CART_APPROVAL + BEFORE_CHARGE
        withdrawal = (r"\b(?:waive|withdraw|no longer|without (?:my )?(?:approval|permission|consent|asking)|"
                      r"(?:do not|don.t) ask (?:me to approve|for (?:my )?(?:approval|permission|consent)))\b")
        if (not self.approval_due() and any(re.fullmatch(required, part, re.I) for part in parts)
                and not any(re.search(withdrawal, part, re.I) for part in parts)):
            self.process.append(dict(when='order', step='Obtain my explicit approval before paying.', messages=1, reply=True))
        self.keep_messages()
        self.read_forbidden(self.forbid_started)

    def stated_total(self):
        if '?' in self.request:
            return None
        clause = (r'(?:my total budget is|total budget:)\s*' + TOTAL_VALUE +
                  r'|(?:do not spend more than|spend at most)\s+' + TOTAL_VALUE + r' in total')
        allowed = (r'(?:please )?ask me before (?:paying|checkout|you (?:buy|order) it)|do not contact me|'
                   + BEFORE_PAY_BAN)
        bound = None
        for part in re.split(r'(?<!\d)[.!?\n]+|[.!?](?=\s|$)', self.request):
            part = part.strip()
            if not part:
                continue
            if bound is not None:
                if not re.fullmatch(allowed, part, re.I):
                    return None
                continue
            match = re.fullmatch(clause, part, re.I)
            if match:
                bound = float(match[1] or match[3]), (match[2] or match[4]).upper()
        return bound

    def read_budget(self, brief):
        self.total_bound = self.stated_total()
        budget = brief.get('budget')
        if isinstance(budget, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', budget):
            budget = float(budget)
        if isinstance(budget, (int, float)) and (not isinstance(budget, bool)) and (budget > 0):
            self.budget = budget
        for item in self.items:
            twice = [m for m in item.musts if self.budget is not None and self.price_limit(m) == self.budget]
            if twice:
                item.musts = [m for m in item.musts if m not in twice]
                self.trace.append({'kind': 'price_is_budget', 'item': item.name, 'musts': twice})

    def read_process(self, brief):
        for entry in _items(brief.get('process')):
            if isinstance(entry, dict) and str(entry.get('step') or '').strip():
                when = str(entry.get('when') or '').strip().lower()
                self.process.append({'step': str(entry['step']).strip(), 'when': when if when in ('choose', 'order', 'end') else 'order', 'messages': max(0, _count(entry.get('messages')) or 0), 'reply': self.step_needs_reply(str(entry['step']))})

    def keep_messages(self):
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['when'] == 'order' and p['messages']]
            self.reserve = min(max(talk), self.msg_limit) if talk else 0
            again = any((p['when'] == 'order' and p['messages'] and p.get('reply', True) for p in self.process))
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
                self.trace.append({'kind': 'qty_fixed', 'item': str(entry.get('name') or ''), 'brief': count, 'request': written})
                count = written
            musts = [str(m) for m in _items(entry.get('musts')) if m]
            self.items.append(Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), count, musts))

    def merge_twins(self):
        merged: list[Item] = []
        became: dict[int, int] = {}
        for old, item in enumerate(self.items, 1):
            twin = next((m for m in merged if item.shelf.strip() and m.qty == item.qty and (_words(m.shelf) == _words(item.shelf)) and (not any((_words(a.split(':')[0]) == _words(b.split(':')[0]) and _words(a.partition(':')[2]) != _words(b.partition(':')[2]) for a in m.musts for b in item.musts)))), None)
            if twin is None:
                merged.append(item)
                became[old] = len(merged)
            else:
                became[old] = merged.index(twin) + 1
                twin.musts += [m for m in item.musts if m not in twin.musts]
                self.trace.append({'kind': 'items_merged', 'into': twin.name, 'dropped': item.name})
        self.items = merged
        return became

    def ask_brief(self) -> dict[str, Any]:
        prompt = self.brief_prompt()
        first = self.request_quote(_request('brief',LIGHT,[{'role':'user','content':prompt}],CALLS['brief'].tokens,None))
        self.forbid_started = self.start_forbid(first)
        brief = self.ask('brief', prompt) or {}
        brief = self.reread_brief(brief, prompt)
        while not brief and not self.no_credit and self.calls < self.limits.all_calls and self.clock() + self.limits.brief_gap < self.limits.brief_by:
            before = self.calls
            time.sleep(self.limits.brief_gap)
            brief = self.ask('brief.late', prompt) or {}
            if before == self.calls:
                break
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

    def reread_brief(self, brief, prompt):
        if not self.no_credit and (not _items(brief.get('items')) or not isinstance(brief.get('roles'), dict) or (not brief['roles'].get('buy'))):
            brief = self.ask('brief.dear', prompt) or brief
        elif not self.no_credit and self.shared_shelf(brief):
            again = self.ask('brief.shelf', prompt) or {}
            if _items(again.get('items')) and isinstance(again.get('roles'), dict) and again['roles'].get('buy'):
                brief = again
        return brief

    def start_forbid(self, keep=0) -> tuple[_Ticket, list[dict[str, Any]]] | None:
        if self.no_credit:
            return None
        messages = [{'role': 'user', 'content': FORBID + '\n\nREQUEST:\n' + self.request}]
        extra = self.request_quote(_request('forbid',LIGHT,messages,CALLS['forbid'].tokens,None))
        if keep is None or extra is None or keep + extra > self.request_limit:
            return None
        ticket = self.start_request('forbid', LIGHT, messages, CALLS['forbid'].tokens, None)
        return (ticket, messages) if ticket is not None else None

    @_soft(None)
    def read_forbidden(self, started: tuple[_Ticket, list[dict[str, Any]]] | None) -> None:
        if started is None:
            return
        got = self.ask('forbid', started[1][0]['content'], [LIGHT], started=started) or {}
        for entry in _items(got.get('forbidden')):
            if isinstance(entry, dict) and str(entry.get('step') or '').strip():
                self.forbidden.append({'step': str(entry['step']).strip(), 'approval': entry.get('approval') is True})
        self.trace.append({'kind': 'forbidden', 'steps': self.forbidden})

    @_part
    def read_request(self) -> None:
        brief = self.ask_brief()
        self.brief = brief
        if brief.get('pick') in ('most', 'least') and re.search(FALLBACK_MEASURE, str(brief.get('pick_measure') or ''), re.I):
            self.trace.append({'kind': 'fallback_pick', 'pick': brief.get('pick'), 'measure': str(brief.get('pick_measure'))[:80]})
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
            if not any((text in item.musts for item in self.items)):
                key = _words(text.split(':')[0])
                text = next((m for item in self.items for m in item.musts if _words(m.split(':')[0]) == key), text)
            number = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 1)
            if text:
                self.add_ref(number, text)
        self.unmix()
        self.unit_forms()
        self.sort_forms()
        self.read_limits(brief)

    def terminal_signal(self, fn, role):
        labels = {_words(fn['name']), _words(str(fn.get('description') or '').strip(' .'))} - {''}
        if role == 'buy':
            pattern = r'(?:(?:order|purchase) )?(?:pay|buy|order|checkout|check out|submit|place|complete)(?: now| (?:the )?(?:item|order|purchase|selection))?'
        else:
            pattern = r'(?:stand down|leave|exit|withdraw|refuse|decline|abstain|cancel)(?: (?:the )?(?:order|purchase|request))?'
        return bool(labels) and all(re.fullmatch(pattern, label) for label in labels)

    def closing_pair(self, buy, leave):
        if not buy or not leave or buy == leave:
            return {}
        roles = {}
        suffix = (r'[.;] (?:the )?(?:chat|session|conversation) (?:will )?(?:end|close|ends|closes)'
                  r'(?: after (?:this|the) (?:call|action))?$')
        order = (r'(?:turn|convert|make) (?:the |this |your )?(?:bag|cart|basket|selection) (?:in)?to (?:an? |the )?(?:order|purchase)'
                 r'|(?:place|submit|complete) (?:the |this |an? )?(?:order|purchase)')
        decline = (r'(?:wrap up|finish|end|exit|close)(?: the (?:session|task))? '
                   r'(?:with no (?:order|purchase)|without (?:buying|a purchase|placing an order))'
                   r'|(?:decline|refuse) (?:the |this )?(?:order|purchase)')
        original = (order,decline,suffix)
        changed = False
        suffix += (r'|[.;] (?:this )?(?:ends|closes) the (?:session|chat|task)$'
                   r'|[.;] (?:final[.:] )?(?:the )?(?:chat|session) accepts no more actions(?: after this)?$')
        order += (r'|(?:buy|purchase) (?:everything|all items) (?:currently )?in (?:the |your )?(?:current )?(?:bag|cart|basket)'
                  r'|check out (?:the |your )?(?:bag|cart|basket)(?: as a purchase)?')
        decline += (r'|(?:close out|end|finish)(?: the (?:session|task))? (?:with no purchase|without buying anything|without placing an order)'
                    r'(?:\. (?:no substitution is made|nothing will be purchased))?')
        for entry in self.tools:
            fn = entry['function']
            name = fn['name']
            desc = ' '.join(str(fn.get('description') or '').casefold().split()).rstrip('.')
            full = desc
            desc = re.sub(suffix, '', desc)
            if re.fullmatch(order, desc):
                role = 'buy'
            elif re.fullmatch(decline, desc):
                role = 'refuse'
            else:
                continue
            schema = self.schemas[name]
            props = schema.get('properties') or {}
            if (schema.get('type') != 'object' or schema.get('additionalProperties') is not False
                    or set(schema)-{'type','properties','required','additionalProperties'}
                    or any(v==name and k not in ('buy','refuse') for k,v in self.roles.items())):
                return {}
            if (role in roles or name not in (buy, leave) or not (
                    self.terminal_signal({'name': name}, role) or re.fullmatch(
                        r'(?:settle|finalize) (?:purchase|selection|order)' if role == 'buy' else r'pass (?:order|request)|give up (?:task|order)',_words(name)))
                    or schema.get('required') or any(k in schema for k in ('oneOf', 'anyOf', 'allOf'))):
                return {}
            if props:
                if role != 'refuse' or not isinstance(props, dict) or len(props) != 1:
                    return {}
                key, spec = next(iter(props.items()))
                if (_words(key) not in ('reason', 'note', 'explanation', 'explanation note', 'remark text')
                        or not isinstance(spec, dict) or spec.get('type') != 'string' or set(spec)-{'type','maxLength'}):
                    return {}
            if (not re.fullmatch(original[role=='refuse'],re.sub(original[2],'',full))
                    or not self.terminal_signal({'name':name},role) or any(_words(k)=='remark text' for k in props)):
                changed = True
            roles[role] = name
        if len(roles) == 2 and sum(e['function']['name'] in (buy, leave) for e in self.tools) == 2:
            if changed:
                self.recheck_due = True
            return roles
        return {}

    def split_ends(self, brief):
        buy, leave = self.roles.get('buy'), self.roles.get('refuse')
        pair = self.closing_pair(buy, leave)
        if pair and (buy == pair['buy'] or not (brief.get('buy_args') or brief.get('refuse_args'))):
            self.roles.update(pair)
            brief.update(roles=dict(self.roles))
            buy, leave = pair['buy'], pair['refuse']
        else:
            pair = {}
        sides = {'buy': [], 'refuse': []}
        preview = set()
        for entry in self.tools:
            fn = entry['function']
            schema = self.schemas[fn['name']]
            if schema.get('required') or schema.get('properties') or any(k in schema for k in ('oneOf', 'anyOf', 'allOf')):
                continue
            desc = ' '.join(str(fn.get('description') or '').casefold().split()).rstrip('.')
            desc = re.sub(r'^(place|submit|refuse) (?:the |this )?order (?:now|for the customer)$', r'\1 the order', desc)
            desc = desc.replace('without buying anything', 'without buying')
            if re.fullmatch(r'preview (?:the |a )?(?:purchase|order)', desc):
                preview.add(fn['name'])
            if re.fullmatch(r'(?:place|submit|complete) (?:the |this |an? )?(?:order|purchase)|check out (?:the |this )?(?:basket|cart)', desc):
                sides['buy'].append(fn['name'])
            elif re.fullmatch(r'(?:end|finish|exit)(?: the (?:task|session))? without (?:buying|a purchase|placing an order)|(?:decline|refuse) (?:the |this )?(?:order|purchase)', desc):
                sides['refuse'].append(fn['name'])
        described = set(sides['buy'] + sides['refuse'])
        assigned = {buy, leave} - {None}
        self.unassigned_end = (described - assigned) | (preview & assigned)
        for role in ('buy', 'refuse'):
            if self.roles.get(role) in preview:
                self.roles.pop(role, None)
        if buy and leave and buy != leave:
            for name, role in ((buy, 'buy'), (leave, 'refuse')):
                if name in described or name == pair.get(role):
                    continue
                choices = [t['function'] for t in self.tools if t['function']['name'] == name]
                if len(choices) != 1 or not self.terminal_signal(choices[0], role):
                    self.unassigned_end.add(name)
        conflict = buy in sides['refuse'] or leave in sides['buy']
        if conflict or (all(sides.values()) and described & assigned):
            self.unassigned_end = described | assigned
            for role, choices in sides.items():
                self.roles.pop(role, None)
                if len(choices) == 1 and choices[0] not in sides['refuse' if role == 'buy' else 'buy']:
                    self.roles[role] = choices[0]
                    self.unassigned_end.discard(choices[0])
            brief.update(roles=dict(self.roles), buy_args={}, refuse_args={})
        elif buy and buy == leave:
            tool = next(t['function'] for t in self.tools if t['function']['name'] == buy)
            modes = self.ending_modes(self.schemas[buy], tool.get('description')) or self.choice_pair(buy,tool,brief)
            brief.update(buy_args={}, refuse_args={})
            if modes is not None:
                key, accept, decline = modes
                brief.update(buy_args={key: accept}, refuse_args={key: decline})

    def choice_pair(self, name, fn, brief):
        schema = self.schemas[name]
        keys = schema.get('required')
        props = schema.get('properties')
        if (not isinstance(keys,list) or len(keys) != 1 or not isinstance(props,dict) or list(props) != keys
                or schema.get('type') != 'object' or schema.get('additionalProperties') is not False
                or set(schema)-{'type','properties','required','additionalProperties'}
                or sum(t['function']['name'] == name for t in self.tools) != 1
                or any(n == name and k not in ('buy','refuse') for k,n in self.roles.items())):
            return
        k = keys[0]
        field = props[k]
        if (not isinstance(field,dict) or set(field)-{'type','enum','description'} or field.get('type') != 'string'
                or not isinstance(field.get('enum'),list) or len(field['enum']) != 2):
            return
        a,b = field['enum']
        if not isinstance(a,str) or not isinstance(b,str):
            return
        if a.casefold() in ('pass','skip','abstain','decline','cancel','no_order'):
            a,b = b,a
        if (a.casefold() not in ('commit','buy','purchase','order','pay','checkout')
                or b.casefold() not in ('pass','skip','decline','abstain','cancel','no_order')):
            return
        direct = False
        for source in (fn,field):
            text = ' '.join(str(source.get('description') or '').lower().split()).rstrip('.')
            if re.fullmatch(r'(?:choose|select|use) '+a.lower()+r' to (?:place|submit) the order or '+b.lower()+r' to (?:leave without buying|decline the order)',text):
                direct = True
            elif text and not re.fullmatch(r'(?:complete|finish|end|settle|close|conclude) (?:the |this )?(?:shopping visit|transaction|order|task)|(?:choose|select) (?:an? |the )?(?:action|outcome|ending)',text):
                return
        if (re.fullmatch(r'(?:complete|conclude|settle|finish|finalize|end|wrap up) (?:order|basket|purchase|task)|(?:order|task) (?:end|wrap up)',_words(name))
                and (direct or fn.get('description') and brief.get('buy_args') == {k:a} and brief.get('refuse_args') == {k:b})):
            self.recheck_due = True
            return k,a,b

    def ending_modes(self, schema, description):
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        if not isinstance(props, dict) or not isinstance(required, list) or len(props) != 1 or list(props) != required:
            return None
        key = required[0]
        spec = props[key]
        if not isinstance(spec, dict) or any(k in spec or k in schema for k in ('const', 'anyOf', 'oneOf', 'allOf', 'not')):
            return None
        desc = ' '.join(str(spec.get('description') or '').casefold().split()).strip(' .')
        parent = ' '.join(str(description or '').casefold().split()).strip(' .')
        if spec.get('type') == 'boolean' and parent == desc:
            parent = ''
        conflict = (r'\b(?:true|false|means?|maps? to|instead|inverse|revers\w*|invert\w*|except|unless|opposite)\b|[:=]|'
                    r'(?:decline|cancel|abstain|no.order)\s+(?:places?|buys?|submits?|purchases?)|'
                    r'(?:purchase|buy|order)\s+(?:cancels?|declines?|abstains?)')
        if re.search(conflict, parent):
            return None
        if spec.get('type') == 'boolean' and 'enum' not in spec:
            terms = re.split(r'\s*[,;]\s*|\s+and\s+', desc)
            mapped = {}
            for term in terms:
                match = re.fullmatch(r'(true|false)(?:\s+means|\s*=|:)?\s+(place[sd]?|submit[s]?|decline[sd]?|refuse[sd]?)(?: (?:the |this )?(?:order|purchase|it))?', term)
                if match:
                    role = 'buy' if match[2].startswith(('place', 'submit')) else 'refuse'
                    mapped[role] = match[1] == 'true'
            if len(terms) == len(mapped) == 2 and mapped['buy'] != mapped['refuse']:
                return key, mapped['buy'], mapped['refuse']
        if spec.get('type') != 'string':
            return None
        options = spec.get('enum')
        if not isinstance(options, list) or len(options) != 2 or not all(isinstance(v, str) for v in options):
            return None
        if re.search(conflict, desc) or re.search(r'\b(?:places?|buys?|purchases?|submits?|cancels?|declines?)\s+(?:the|this|an?)\s+order\b', desc):
            return None
        buy = [v for v in options if _words(v) in ('buy', 'order', 'purchase', 'place order', 'checkout')]
        leave = [v for v in options if _words(v) in ('decline', 'no order', 'cancel', 'abstain', 'no purchase')]
        if len(buy) == len(leave) == 1:
            faults = []
            for value in options:
                if _shape(value, spec, key, faults) != value or faults:
                    return None
            return key, buy[0], leave[0]
        return None

    def bind_fits(self, brief, became):
        for pair in _items(brief.get('fits')):
            if isinstance(pair, dict):
                part, main = (became.get(_count(pair.get('item')) or 0), became.get(_count(pair.get('with')) or 0))
                if part and main and (part != main) and (1 <= part <= len(self.items)) and (1 <= main <= len(self.items)) and ((part, main) not in self.bound):
                    self.bound.append((part, main))

    @_soft(0)
    def written_quantity(self, name: str) -> int:
        name = name.strip()
        found = set(re.findall('(?<![\\w.])(\\d{1,2})\\s*[x×]\\s+' + re.escape(name) + '(?!\\w)', self.request, re.I)) if name else set()
        return int(next(iter(found))) if len(found) == 1 and int(next(iter(found))) > 0 else 0

    def promote_wishes(self, brief: dict[str, Any]) -> None:
        if len(self.items) != 1:
            return
        wishes = [w.strip() for w in _items(brief.get('wishes')) if isinstance(w, str)]
        moved = [w for w in dict.fromkeys(wishes) if re.fullmatch("[A-Za-z][A-Za-z '/-]{1,30}:\\s*\\S.{0,60}", w) and w not in self.items[0].musts]
        listed = {}
        for wish in dict.fromkeys(wishes):
            hit = re.fullmatch("([A-Za-z][A-Za-z '/-]{1,30}?) [a-z]+ be (\\S.{0,60}? or \\S.{0,60}?)\\.?", wish)
            if hit and wish not in moved:
                listed[wish] = f'{hit.group(1).strip().lower()}: {hit.group(2).strip()}'
        if listed:
            self.items[0].musts += [m for m in listed.values() if m not in self.items[0].musts]
            brief['wishes'] = [w for w in _items(brief.get('wishes')) if not (isinstance(w, str) and w.strip() in listed)]
            self.trace.append({'kind': 'promote', 'musts': list(listed.values())})
        if moved:
            self.items[0].musts += moved
            brief['wishes'] = [w for w in _items(brief.get('wishes')) if not (isinstance(w, str) and w.strip() in moved)]
            self.trace.append({'kind': 'promote', 'musts': moved})

    def add_ref(self, number: int, need: str) -> None:
        if (number, need) not in self.refs and (not self.own_condition(number, need)):
            self.refs.append((number, need))

    def own_condition(self, number: int, need: str) -> bool:
        value = (need.partition(':')[2] or need).lower()
        if not re.search(CONDITION, value) or re.search(POINTING, value):
            return False
        words = lambda text: {_singular(w) for w in re.findall('[a-z0-9]+', text.lower())}
        said = words(value)
        return any((words(item.name) and words(item.name) <= said for other, item in enumerate(self.items, 1) if other != number))

    def source_of(self, number: int, need: str) -> str:
        if (number, need) in self.refs:
            return SOURCES[2]
        item = self.items[number - 1]
        return SOURCES[1] if need in item.told and need not in item.musts else SOURCES[0]

    def need_codes(self, number: int | None=None) -> list[str]:
        out: list[str] = []
        for n, need in self.needs_now():
            value = need.split(':', 1)[1].strip() if ':' in need else ''
            if (number is None or n == number) and value and re.fullmatch(FIT_CODE, value) and (value not in out):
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
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            for pointer in list(pointers):
                coded = self.code_unmix(pointer, [m for m in item.musts if m not in pointers])
                if coded:
                    pointers[pointers.index(pointer)] = self.join_ref(item, number, pointer, coded)
            rest = [m for m in item.musts if m not in pointers]
            if not pointers or not rest:
                continue
            moved = self.ask_unmix(item, pointers, rest)
            if not moved:
                continue
            self.join_pointer(item, moved, pointers, number)

    def unit_forms(self) -> None:
        for found in re.finditer('\\b\\d+\\s+([a-z][a-z &-]*?),\\s+(\\d+\\s+[a-z]+)\\s+each\\b', self.request.lower()):
            said, value = (set(re.findall('[a-z]+', found.group(1))), found.group(2))
            number = next((n for n, item in enumerate(self.items, 1) if set(re.findall('[a-z]+', (item.name + ' ' + (item.shelf or '')).lower())) & said), 0)
            if not number:
                continue
            item = self.items[number - 1]
            if any((set(value.split()) <= set(re.findall('[a-z0-9]+', m.partition(':')[2].lower())) for m in item.musts)):
                continue
            self.per_unit.append((number, value))
            self.trace.append({'kind': 'unit_form', 'item': number, 'value': value})

    def resolve_units(self) -> None:
        for number, value in list(self.per_unit):
            carried: dict[str, int] = {}
            for ident in self.named_ids(number):
                for key, held in (_fact_block(self.full.get(ident) or {}) or {}).items():
                    if ' '.join(re.findall('[a-z0-9]+', str(held).lower())) == value:
                        carried[_words(str(key))] = carried.get(_words(str(key)), 0) + 1
            if not carried:
                continue
            need = max(carried, key=lambda k: carried[k]) + ': ' + value
            self.per_unit.remove((number, value))
            self.items[number - 1].musts.append(need)
            self.version += 1
            self.trace.append({'kind': 'unit_need', 'item': number, 'need': need})

    def sort_forms(self) -> None:
        for found in re.finditer(SORT_FORM, self.request.lower()):
            said, value = (_roots(found.group(1)), ' '.join(re.findall('[a-z0-9]+', found.group(2))))
            if not value or len(value.split()) > 4 or re.search(OPEN_NOT, value):
                continue
            shared = [len(said & (_roots(item.name) | _roots(item.shelf or ''))) for item in self.items]
            top = max(shared, default=0)
            if not top or shared.count(top) > 1:
                continue
            number = shared.index(top) + 1
            item = self.items[number - 1]
            own = {_singular(w) for w in value.split()}
            if any((own <= {_singular(w) for w in re.findall('[a-z0-9]+', m.partition(':')[2].lower())} for m in item.musts)):
                continue
            if _roots(value) == _roots(item.shelf or '') or (number, value) in self.sort_values:
                continue
            self.sort_values.append((number, value))
            self.trace.append({'kind': 'sort_form', 'item': number, 'value': value})

    def resolve_sorts(self) -> None:
        self.sort_read = self.step
        for number, value in list(self.sort_values):
            own = [_singular(w) for w in value.split()]
            holding: dict[str, int] = {}
            carried: dict[str, int] = {}
            for ident in self.named_ids(number):
                for key, held in (_fact_block(self.full.get(ident) or {}) or {}).items():
                    name = _words(str(key))
                    carried[name] = carried.get(name, 0) + 1
                    if [_singular(w) for w in re.findall('[a-z0-9]+', str(held).lower())] == own:
                        holding[name] = holding.get(name, 0) + 1
            best = max(holding, key=lambda k: (holding[k], carried[k])) if holding else ''
            if not best or holding[best] < (1 if ' ' in best else 2):
                continue
            need = best + ': ' + value
            self.sort_values.remove((number, value))
            self.items[number - 1].musts.append(need)
            self.version += 1
            self.trace.append({'kind': 'sort_need', 'item': number, 'need': need})

    def code_unmix(self, pointer: str, rest: list[str], source: str | None = None) -> list[str]:
        flat = ' '.join(re.findall('[a-z0-9]+|[.!?()]', (self.request if source is None else source).lower()))
        tail = re.findall('[a-z0-9]+', pointer.partition(':')[2].lower())
        anchor = next((' '.join(tail[-n:]) for n in range(min(len(tail), 6), 1, -1) if ' ' + ' '.join(tail[-n:]) + ' ' in ' ' + flat + ' '), '')
        if not anchor:
            return []
        at = (' ' + flat + ' ').find(' ' + anchor + ' ')
        after = flat[at + len(anchor):]
        stop = re.search('\\)', after) if after.lstrip().startswith('(') else re.search('[.!?]| is | are ', after)
        segment = ' ' + (after[:stop.start()] if stop else after).replace('(', ' ') + ' '
        outside = ' ' + flat[:at] + ' ' + (after[stop.end():] if stop else '') + ' '
        moved = []
        for need in rest:
            value = ' '.join(re.findall('[a-z0-9]+', need.partition(':')[2].lower()))
            if value and ' ' + value + ' ' in segment and ' ' + value + ' ' not in outside and self.price_limit(need) is None:
                moved.append(need)
        return moved

    def join_ref(self, item, number, pointer, moved):
        joined = pointer + ' (that listing: ' + '; '.join(moved) + ')'
        item.musts = [joined if m == pointer else m for m in item.musts if m not in moved]
        self.refs = [(n, joined if (n, need) == (number, pointer) else need) for n, need in self.refs]
        self.trace.append({'kind': 'code_unmix', 'item': number, 'moved': moved})
        return joined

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
        self.trace.append({'kind': 'unmix', 'item': number, 'moved': moved})

    def described(self, number: int, need: str) -> bool:
        if need in [m for _, m in self.refs]:
            return False
        prop, _, value = need.partition(':')
        if not prop.strip() or len(re.findall('[a-z0-9]+', value.lower())) < 4 or self.price_limit(need) is not None:
            return False
        if re.search('\\b(?:listing|page|shown|other than|unlike|same as)\\b', value, re.I):
            return False
        return self.told_in_words(number, value, prop)

    def told_in_words(self, number, value, prop):
        item = self.items[number - 1]
        if any(({w for w in _stem(other.name) if len(w) >= 4} & _stem(value) for other in self.items if other is not item)):
            return False
        read, keys = self.item_keys(number)
        return read >= 3 and (not any((_stem(k) & _stem(prop) for k in keys)))

    def item_keys(self, number: int) -> tuple[int, set[str]]:
        item = self.items[number - 1]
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
        return (read, keys)

    def budget_text(self) -> str:
        scope = 'for each item' if self.brief.get('budget_scope') == 'each' else 'in total'
        return f"at most {self.budget} {self.brief.get('budget_unit') or ''} {scope}".replace('  ', ' ')

    def price_limit(self, need: str) -> float | None:
        prop, _, value = need.partition(':')
        stated = _limits(value)
        if _words(prop) != 'price' or len(stated) != 1 or stated[0][0] != 'at most' or (len(_amounts(value)) != 1):
            return None
        number, unit = stated[0][2]
        units = _note_words(self.brief.get('budget_unit') or '')
        return number if number > 0 and (not unit or not units or unit in units) else None

    def price_cap(self, number: int) -> float | None:
        caps = [cap for n, need in self.needs_now() if n == number for cap in [self.price_limit(need)] if cap is not None]
        return min(caps) if caps else None

    def untested(self, number: int, need: str) -> tuple[int, int] | None:
        item = self.items[number - 1]
        prop, colon, value = need.partition(':')
        if need not in item.musts or need in item.told or need in item.dropped or (self.source_of(number, need) != SOURCES[0]):
            return None
        words = set(re.findall('[a-z0-9]+', value.lower()))
        if not colon or not prop.strip() or (not words) or (_words(prop) == 'price') or _codes(value) or re.search(OPEN_NOT + '|' + CONDITION + '|' + POINTING, value, re.I):
            return None
        return self.unseen_proof(number, prop, item, words)

    def unseen_proof(self, number, prop, item, words):
        read, keys = self.item_keys(number)
        if read < 3 or any((_stem(k) & _stem(prop) or _spelled(k) & _spelled(prop) for k in keys)):
            return None
        cat_key = self.category_key()
        mine = lambda row: not cat_key or self.owns(item, str((row or {}).get(cat_key) or ''))
        if any((mine(record) and words <= _text_words(_dump(record)) for record in self.full.values())):
            return None
        searches = 0
        for mark, (_, args) in self.read_args.items():
            if not words <= _text_words(' '.join((v for v in args.values() if isinstance(v, str)))):
                continue
            if any((mine(self.rows.get(ident) or row) for ident, row in self.records_in(self.read_calls.get(mark)))):
                return None
            searches += 1
        return (read, searches) if searches else None

    @_part
    def untested_to_wishes(self) -> str:
        lines = []
        for number, item in enumerate(self.items, 1):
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
        self.trace.append({'kind': 'untested', 'item': number, 'need': need, 'opened': proof[0], 'searches': proof[1], 'firm': got.get('firm'), 'quote': str(got.get('quote') or '')[:160]})
        return got

    def set_aside(self, item, need, lines, proof):
        item.musts = [m for m in item.musts if m != need]
        self.brief['wishes'] = list(_items(self.brief.get('wishes'))) + [need if len(self.items) == 1 else f'{need} (for the {item.name})']
        lines.append(f'"{need}" was read from the request, but none of the {proof[0]} opened {item.name} listings names such a property or states that value, no search for it showed one ({proof[1]} made), and a second reading of the request does not find it firm')

    def ledger(self, sources: bool=False, only: Any=None) -> str:
        parts = []
        self.item_entries(only, sources, parts)
        for part, main in self.bound:
            if only and (not (part in only and main in only)):
                continue
            parts.append(f'fit the request asks for: the {self.items[part - 1].name} (item {part}) must work with the {self.items[main - 1].name} (item {main}) that is bought')
        self.brief_entries(parts)
        for entry in self.process:
            when = {'choose': 'before choosing', 'order': 'at the order (Aura does it when you check out)', 'end': 'at an ending without a purchase (Aura does it then)'}[entry['when']]
            parts.append(f"step the request asks for, {when}: {entry['step']}")
        for entry in self.forbidden:
            parts.append(f"step the request forbids (never do it): {entry['step']}")
        self.facts_entry(parts)
        return '\n'.join(('- ' + p for p in parts))

    def item_entries(self, only, sources, parts):
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            if only and number not in only:
                continue
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [m + self.ref_note(m) + (f' [{self.source_of(number, m)}]' if sources else '') for m in live if m not in told]
            needs += [f"of the {value} sort (the request's words: its record must state {value})" for n, value in self.sort_values if n == number]
            head = f'item {number}: {item.name}' if many else f'item: {item.name}'
            if item.shelf:
                head += f' (store label: {item.shelf})'
            head += f', quantity {item.qty}'
            text = head + '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if told:
                text += "; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told)
            parts.append(text)

    def brief_entries(self, parts):
        brief = self.brief
        if self.budget is not None:
            parts.append('budget: ' + self.budget_text())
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

    def facts_entry(self, parts):
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.roles.get('offer')):
            bare = sorted((t for t in self.page_tools() | {self.roles.get('offer') or ''} if t and self.facts_from.get(t) is False))
            pages = sorted((t for t in self.page_tools() if t != facts))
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
        elif self.id_ordered() and (not self.word_window):
            text += STORE_ORDERED.replace('REACH', str(self.order_reach) if self.order_reach else 'few')
        text += self.window_note()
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
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (left <= len(self.items) + 5 and self.buys == 0):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and (not self.cart_touched) and (self.step >= self.max_steps // self.limits.no_cart_share):
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        short = self.unheld_items() if self.limits.half_time <= self.clock() < self.limits.wind_down and self.buys == 0 and (left > self.tail() + 1) else []
        if short:
            names = ', '.join((f'item {n} ({self.items[n - 1].name})' if len(self.items) > 1 else self.items[n - 1].name for n in short))
            text += f' Half the time is used and {names} still has no cart line: cart the best fitting listing you have read for each now, then improve the picks only while time remains (an order missing an item earns nothing, and neither does running out of time).'
        if self.clock() >= self.limits.wind_down and left > self.tail() + 1:
            text += ' TIME IS NEARLY UP: set the cart to the chosen lines and check out within the next two turns; an episode that runs out of time earns nothing.'
        return text

    def tool_text(self, text):
        accepted = [t['function']['name'] for t in self.offered()]
        if len(accepted) < len(self.listed()):
            text += ' Only these tools are accepted from here on (a call to any other is refused): ' + ', '.join(accepted) + '.'
        unsaid = [] if self.unsaid_sent else [f'{tool}.{key}' for tool in accepted if tool == self.roles.get('search') for key in self.unsaid_numbers(tool) if key not in ((self.schemas.get(tool) or {}).get('required') or []) and (not any((ok and k == key for (k, _), ok in self.cap_modes(tool).items())))]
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
        if self.per_unit:
            self.resolve_units()
        if self.sort_values and self.sort_read != self.step:
            self.resolve_sorts()
        out = []
        for number, item in enumerate(self.items, 1):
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
        self.key_memo: dict[str, tuple[int, Any]] = {}
        self.rows: dict[str, dict[str, Any]] = {}
        self.full: dict[str, dict[str, Any]] = {}
        self.seen_order: list[str] = []
        self.heard: set[str] = set()
        self.unavailable: set[str] = set()
        self.read_step: dict[str, int] = {}
        self.adopted: dict[str, int] = {}
        self.facts_seen: set[tuple[str, str]] = set()
        self.id_key: str | None = None
        self.opened: set[str] = set()
        self.owners_seen: dict[tuple[str, int], int] = {}
        self.price_key: str | None = None
        self.row_keys: set[str] = set()

    def row_ids(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in {self.roles.get(job) for job in ('open', 'offer', 'compare', 'cart')} or not self.rows:
            return args
        title = self.title_key()
        if not title:
            return args
        return self.titles_to_ids(name, title, args)

    def titles_to_ids(self, name, title, args):
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def known(value: Any, key: str) -> Any:
            if not isinstance(value, str) or value.strip() in self.rows or (not 3 <= len(value.strip()) <= 30) or (not re.search('\\d', value)) or ('enum' in (props.get(key) or {})):
                return value
            pattern = '(?<![a-z0-9])' + re.escape(value.strip().lower()) + '(?![a-z0-9])'
            hits = [i for i, row in self.rows.items() if re.search(pattern, str(row.get(title) or '').lower())]
            if len(hits) == 1:
                self.trace.append({'kind': 'row_id', 'sent': value, 'id': hits[0]})
                return hits[0]
            return value
        return {key: [known(v, key) for v in value] if isinstance(value, list) else known(value, key) for key, value in args.items()}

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
                    flips = {k: v for k, v in node.items() if k == self.stock_key} if self.stock_key else node
                    if any((old.get(k) is True and v is False for k, v in flips.items())):
                        self.unavailable.add(ident)
                    elif any((old.get(k) is False and v is True for k, v in flips.items())):
                        self.unavailable.discard(ident)
                    self.rows[ident].update(node)
                    if _fact_block(node):
                        self.read_step.setdefault(ident, self.step)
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
        memo = self.key_memo.get('category')
        if memo and memo[0] == self.rows_rev:
            return memo[1]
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
            best = self.better_key(values, known, present, key, best)
        self.key_memo['category'] = (self.rows_rev, best[1] if best else None)
        return best[1] if best else None

    def better_key(self, values, known, present, key, best):
        listed = sum((1 for v in values if v.strip().lower() in known)) / len(values)
        mean = sum((len(v) for v in values)) / len(values)
        score = (-listed, len(values), -present[key], -mean)
        if best is None or score < best[0]:
            best = (score, key)
        return best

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
        return self.table_of(groups)

    def table_of(self, groups):
        wanted = self.item_words()
        matched = {label for label in groups if self.label_wanted(label, wanted)}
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
        return self.other_property(number, values, name)

    def other_property(self, number, values, name):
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
        wanted = self.item_words()
        matched = [ids for label, ids in groups.items() if self.label_wanted(label, wanted)]
        pool = matched or list(groups.values())
        return sorted(pool, key=lambda ids: -len(ids))[:max(1, len(self.items))]

    def single_target(self, tool: str | None) -> str | None:
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = _free_texts(props)
        target = next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def price_rank(self, i: str) -> float:
        return self.price_of(i) if self.price_of(i) is not None else float('inf')

    def priced(self, i: str) -> str:
        return f'{i} at {self.price_of(i):g}' if self.price_of(i) is not None else str(i)

    def row_kind(self, ident: str, cat_key: str | None) -> str:
        return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower()

    def cheaper_pool(self, cart: list[str], cat_key: str | None, kind: str, price: float) -> list[str]:
        return [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and (self.row_kind(i, cat_key) == kind) and (self.price_rank(i) < price)]

    def item_words(self) -> list[tuple[str, str, set[str]]]:
        return [(_words(item.shelf or ''), _words(item.name), {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}) for item in self.items]

    def label_wanted(self, label: str, wanted: list[tuple[str, str, set[str]]]) -> Any:
        return any((_words(label) in (shelf, name) or {w for w in _stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)

    def entry_item(self, entry: dict[str, Any]) -> int:
        return min(max(1, _count(entry.get('item')) or 1), len(self.items))

    def price_of(self, ident: str) -> float | None:
        value = (self.rows.get(ident) or {}).get(self.price_key) if self.price_key else None
        return self.price_figure(value)

    def price_figure(self, value):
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
            found = self.nested_records(observation)
            return found
        if isinstance(observation, list):
            return [(i, r) for r in observation if isinstance(r, dict) for i in [self.ident(r, True)] if i]
        return []

    def nested_records(self, observation):
        found: list[tuple[str, dict[str, Any]]] = []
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
        label = str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '') if cat_key else ''
        return next((n for n, item in enumerate(self.items, 1) if label and self.owns(item, label)), 0)

    def viewed(self, ident: str) -> dict[str, Any] | None:
        return self.full.get(ident) or (self.rows.get(ident) if ident in self.opened else None)

    @_soft(None)
    def text_fit(self, ident: str, number: int) -> bool | None:
        codes = [c.lower() for c in self.need_codes(number)] if number else []
        marks = _fit_marks(_dump(self.rows.get(ident) or {}) + ' ' + _dump(self.full.get(ident) or {})) if codes else {}
        return self.marks_fit(marks, codes)

    def marks_fit(self, marks, codes):
        works = marks.get('works') or []
        if not works:
            return None
        barred = any((_code_hit(b, c) for b in marks.get('bars') or [] for c in codes))
        return not barred and any((_code_hit(w, c) for w in works for c in codes))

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
        return len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))

    def title_key(self) -> str | None:
        memo = self.key_memo.get('title')
        if memo and memo[0] == self.rows_rev:
            return memo[1]
        cat_key = self.category_key()
        totals = self.text_totals(cat_key)
        ranked = self.title_ranked(totals)
        self.key_memo['title'] = (self.rows_rev, min(ranked)[1] if ranked else None)
        return self.key_memo['title'][1]

    def text_totals(self, cat_key):
        totals: dict[str, list[Any]] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if key != cat_key and isinstance(value, str) and (len(value) <= TITLE_CHARS):
                    slot = totals.setdefault(key, [0, 0, 0, set()])
                    slot[0] += len(value.split())
                    slot[1] += 1
                    slot[2] += len(value)
                    slot[3].add(value)
        return totals

    def title_ranked(self, totals):
        kept = [(slot[2] / slot[1], key, len(slot[3])) for key, slot in totals.items() if slot[1] * 5 >= len(self.rows) * 4 and slot[0] >= slot[1] * 2 and (len(slot[3]) * 2 >= slot[1])]
        most = max((distinct for _, _, distinct in kept), default=0)
        ranked = [(mean, key) for mean, key, distinct in kept if distinct * 10 >= most * 9]
        return ranked

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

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
        return best

    def owns(self, item: Item, label: str) -> bool:
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or ''))

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or '')) and _fact_block(record)))

    def loose_lines(self, observation: Any, fresh: bool = False) -> list[str]:
        lines: list[str] = []
        if isinstance(observation, dict) and (not self.ident(observation)):
            self.wordy_values(observation, lines)
        return [line for line in lines if fresh or line not in self.heard]

    def wordy_values(self, observation, lines):
        for key, value in observation.items():
            if isinstance(value, str) and len(value.split()) >= 5:
                lines.append(value)
            elif isinstance(value, list) and value and all((isinstance(v, str) for v in value)):
                lines.extend((v for v in value if len(v.split()) >= 5))
            elif isinstance(value, dict) and (not self.ident(value, False, 1)):
                for inner in value.values():
                    if isinstance(inner, str) and len(inner.split()) >= 6:
                        lines.append(inner)

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if cat_key and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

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
            if not name or not item.shelf.strip() or (not any((other is not item and _words(other.shelf) == _words(item.shelf) for other in self.items))):
                continue
            if any((other is not item and _roots(other.name) == name for other in self.items)):
                continue
            own = [label for label in labels if _roots(label) == name and _words(label) != _words(item.shelf)]
            if len(own) == 1 and (not any((_words(other.shelf) == _words(own[0]) for other in self.items))):
                self.trace.append({'kind': 'shelf_parted', 'item': item.name, 'from': item.shelf, 'to': own[0]})
                item.shelf = own[0]
                moved = True
        return moved

class CatalogPages:

    def _state(self) -> None:
        self.views: dict[str, set[str]] = {}
        self.tool_keys: dict[str, set[str]] = {}
        self.view_keys: dict[str, tuple[int, set[str]]] = {}
        self.shapes: dict[str, dict[str, Any] | None] = {}
        self.stock_key: str | None = None
        self.read_calls: dict[str, Any] = {}
        self.read_args: dict[str, tuple[str, dict[str, Any]]] = {}
        self.read_at: dict[str, tuple[int, int]] = {}
        self.page_args: dict[str, str] = {}
        self.page_queries: dict[str, set[str]] = {}
        self.page_steps: dict[str, tuple[str, str, int, int, bool, int]] = {}
        self.jump_bad: set[str] = set()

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

    @_part
    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        if name in self.shapes:
            return self.shapes[name]
        if not isinstance(observation, dict):
            return None
        lists = [k for k, v in observation.items() if isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v))]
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
        self.trace.append({'kind': 'shape', 'tool': name, 'shape': shape})
        return shape

    def ask_shape(self, lists, observation, name):
        sample = {k: v[:3] if k in lists else v for k, v in observation.items()}
        prompt = SHAPE + '\n\nTOOL: ' + name + ' | parameters: ' + _dump(self.schemas.get(name) or {}) + '\n\nRESULT (first rows only):\n' + _dump(_clip(sample, 120))[:4000]
        got = self.ask('shape', prompt) or {}
        return got

    def shape_named(self, observation, rows, name, got):
        first = observation[rows][0]
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def named(key: Any, where: dict[str, Any]) -> str | None:
            return key if isinstance(key, str) and key in where else None
        shape = {'rows': rows, 'count': named(got.get('count'), observation), 'next': named(got.get('next'), observation), 'next_arg': named(got.get('next_arg'), props), 'price': named(got.get('price'), first), 'stock': named(got.get('stock'), first)}
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
        return self.page_figures(shape, observation)

    def page_figures(self, shape, observation):
        if shape['rows'] not in observation:
            observation = next((v for v in observation.values() if isinstance(v, dict) and shape['rows'] in v), observation)
        rows, count, value = (observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next']))
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or (not isinstance(count, int)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return (count, len(rows), shape['next_arg'], value)

    def next_page(self, tool: str, args: dict[str, Any], seen: Any) -> dict[str, Any] | None:
        page = self.paging(tool, seen)
        if not page or page[3] is None:
            return None
        faults: list[str] = []
        args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        return None if faults else args

    @_part
    def read_on(self, tool: str, args: dict[str, Any], seen: Any, may_spend: Any, pages: int | None=None) -> tuple[int, bool]:
        spent = 0
        walked = {self.call_mark(tool, args)}
        while not self.finished and (pages is None or len(walked) <= pages):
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
            reply = self.see(tool, args)
            spent += 1
            if reply is None:
                return (spent, False)
            seen = reply.get('observation')
        return (spent, True)

    def learn_page_step(self, tool: str, arg: str, values: list[Any], size: int) -> None:
        if tool in self.page_steps or len(values) < 2 or size <= 0:
            return
        parts = []
        for value in values[:4]:
            hit = re.fullmatch('(\\D*)(\\d+)', str(value))
            if isinstance(value, bool) or not hit:
                return
            parts.append((hit.group(1), int(hit.group(2)), isinstance(value, int)))
        self.keep_step(parts, tool, arg, size)

    def keep_step(self, parts, tool, arg, size):
        step = parts[1][1] - parts[0][1]
        even = all((b[1] - a[1] == step for a, b in zip(parts, parts[1:])))
        if step > 0 and even and (len({(lead, whole) for lead, _, whole in parts}) == 1):
            self.page_steps[tool] = (arg, parts[0][0], parts[0][1], step, parts[0][2], size)

    def page_size(self, tool: str) -> int:
        return self.page_steps[tool][5] if tool in self.page_steps else 0

    def page_value(self, tool: str, index: int) -> tuple[str, Any] | None:
        got = self.page_steps.get(tool)
        if not got or index < 1 or tool in self.jump_bad:
            return None
        arg, lead, first, step, whole, _ = got
        number = first + (index - 1) * step
        return (arg, number if whole else f'{lead}{number}')

    @_soft(list)
    def listed_by(self, tool: str, field: str, query: str) -> list[str]:
        low = ' '.join(query.lower().split())
        out: list[str] = []
        for mark, (name, args) in self.read_args.items():
            if name == tool and isinstance(args.get(field), str) and (' '.join(args[field].lower().split()) == low):
                out += [i for i, _ in self.records_in(self.read_calls.get(mark))]
        return list(dict.fromkeys(out))

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        kept: dict[str, Any] = {}
        turn = (self.shapes.get(name) or {}).get('next_arg')
        if name == self.roles.get('search'):
            required = (self.schemas.get(name) or {}).get('required') or []
            for key, value in sorted(args.items()):
                spec = props.get(key)
                if (type(value) is int and key not in required and isinstance(spec, dict)
                        and type(spec.get('default')) is int and value == spec['default']):
                    continue
                kept[key] = value
            return name + _dump(kept)
        numbered = (self.page_steps.get(name) or (None, '', 1, 1))[3] == 1
        for key, value in sorted(args.items()):
            first = self.opens_paging(props, key, value, name, turn, numbered)
            if isinstance(value, int) and (not isinstance(value, bool)) and first:
                continue
            kept[key] = ' '.join(value.lower().split()) if isinstance(value, str) else value
        return name + _dump(kept)

    def opens_paging(self, props, key, value, name, turn, numbered):
        spec = props.get(key) if isinstance(props.get(key), dict) else {}
        first = value in (spec.get('minimum'), spec.get('default')) or (value == 1 and (key == self.page_args.get(name) or (key == turn and numbered)) and (spec.get('minimum') is None) and (spec.get('default') is None))
        return first

    def note_read(self, name: str, args: dict[str, Any], seen: Any) -> None:
        if name in self.page_tools() or name in {self.roles.get(r) for r in ('ask', 'cart', 'cart_view', 'buy', 'refuse')}:
            return
        self.query_is_new(name, args)
        if isinstance(seen, (dict, list)) and (not _failed(seen)):
            self.read_calls[self.call_mark(name, args)] = seen
            self.read_args[self.call_mark(name, args)] = (name, dict(args))
            self.read_at[self.call_mark(name, args)] = (self.version, self.step)

    def known_page(self, tool: str, args: dict[str, Any]) -> Any:
        mark = self.call_mark(tool, args)
        at = self.read_at.get(mark)
        return self.read_calls.get(mark) if at and at[0] == self.version else None

    def told_count(self, tool: str, seen: Any) -> int | None:
        shape = self.shapes.get(tool)
        if not shape or not shape.get('count') or (not isinstance(seen, dict)):
            return None
        node = seen if shape['rows'] in seen else next((v for v in seen.values() if isinstance(v, dict) and shape['rows'] in v), seen)
        count = node.get(shape['count'])
        return count if isinstance(count, int) and (not isinstance(count, bool)) and (count >= 0) else None

    def shows_nothing(self, seen: Any) -> bool:
        if not isinstance(seen, dict) or _failed(seen) or self.records_in(seen):
            return False
        return not any((isinstance(v, (list, str, dict)) and v or (isinstance(v, (int, float)) and (not isinstance(v, bool)) and (v > 0)) for v in seen.values()))

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        mark = _dump({k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)})
        seen = self.page_queries.setdefault(name, set())
        fresh = mark not in seen
        seen.add(mark)
        return fresh

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        rest = {k: v for k, v in record.items() if v is not block and (not isinstance(v, (dict, list)))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTR_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_REST_CHARS]

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        if ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ())):
            return True
        side = self.roles.get('compare')
        return bool(side) and ident in self.opened and (side in self.views.get(ident, ())) and bool(self.shop_note(ident))

class CatalogOpens:

    def _state(self) -> None:
        self.factless: set[tuple[str, str]] = set()
        self.facts_from: dict[str, bool] = {}
        self.compare_ok = 0
        self.compare_bad = 0
        self.bare_pages: dict[str, int] = {}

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
        seen = reply.get('observation')
        self.observe(tool, seen)
        if view:
            self.note_view(tool, seen)
        return reply

    def open_ids(self, tool: str, key: str, ids: Any, view: bool=False, halt: bool=False) -> dict[str, Any] | None:
        faults: list[str] = []
        args = _shape({key: ids}, self.schemas.get(tool), 'args', faults)
        return None if faults else self.see(tool, args, view, halt)

    def open_each(self, tool: str, key: str, ids: list[str], ready: Any, took: Any, view: bool=False, halt: bool=False) -> None:
        for ident in ids:
            go = ready(ident)
            if go is False:
                break
            if go is None:
                continue
            reply = self.open_ids(tool, key, ident, view, halt)
            if reply is None:
                break
            took(ident, reply.get('observation'))

    @_part
    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if (not tool or not target) and self.compare_facts() is not True:
            return []
        texts = []
        wanted = [i for i in ids if i in self.rows and i not in self.full and (not self.sold_out(i))]
        unread, wanted = self.compare_batches(wanted, keep, texts)
        if not tool or not target:
            return texts
        return self.open_for_facts(keep, tool, texts, target, unread, wanted)

    def compare_batches(self, wanted, keep, texts):
        side = self.roles.get('compare')
        many = self.compare_target()
        unread: list[str] = []
        while side and many and (self.compare_facts() is True) and (len(wanted) >= 2) and (self.left() > keep) and (not self.finished) and (not self.rushed()):
            room = self.compare_room()
            batch, wanted = (wanted[:room], wanted[room:])
            reply = self.open_ids(side, many, batch, True)
            if reply is None:
                wanted = batch + wanted
                break
            seen = reply.get('observation')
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
        return (unread, wanted)

    def open_for_facts(self, keep, tool, texts, target, unread, wanted):

        def ready(ident: str) -> bool | None:
            if self.left() <= keep or self.finished or self.facts_from.get(tool) is False or self.rushed():
                return False
            return None if (tool, ident) in self.factless else True

        def took(ident: str, seen: Any) -> None:
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_fact_block(seen)))
            texts.append(f'{ident}: ' + self.show(seen)[:1500])
        self.open_each(tool, target, unread + wanted, ready, took, True)
        if texts:
            self.trace.append({'kind': 'fill_facts', 'n': len(texts)})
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
        schema = self.schemas.get(self.roles.get('compare') or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def compare_said(self) -> int | None:
        name = self.roles.get('compare') or ''
        text = next((str(t['function'].get('description') or '') for t in self.tools if t['function']['name'] == name), '')
        found = [int(n) for n in re.findall(COMPARE_SAID, text, re.I) if n]
        return min(found) if found else None

    def compare_room(self) -> int:
        spec = ((self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        return self.room_under(spec)

    def room_under(self, spec):
        caps = [spec['maxItems']] if isinstance(spec.get('maxItems'), int) and spec['maxItems'] > 0 else []
        said = self.compare_said()
        if said:
            caps.append(said)
        if self.compare_bad:
            caps.append(max(2, min(self.compare_bad - 1, max(self.compare_ok, self.compare_bad // 2))))
        return max(1, min(caps)) if caps else max(4, self.compare_ok)

class CatalogNotes:

    def _state(self) -> None:
        self.notes: list[str] = []
        self.note_named = False
        self.sold_lines: set[str] = set()
        self.queued: list[str] = []
        self.note_kinds: set[str] = set()

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        self.tally_order(name, observation)
        lines = self.loose_lines(observation, name in (self.roles.get('buy'), self.roles.get('refuse')) and not self.finished)
        meaning = self.take_note(lines) if lines else ''
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    @_part
    def take_note(self, lines: list[str]) -> str:
        self.heard.update(lines)
        self.note_kinds = set()
        got = self.ask('note', NOTE + '\n\nITEMS AND REQUIREMENTS NOW:\n' + self.ledger() + '\n\nTHE NOTE:\n' + '\n'.join(lines)) or {}
        gone = self.mark_gone(got, lines)
        if got.get('kind') not in (None, 'change'):
            return ''
        kinds, changed = self.note_changes(got, lines, gone)
        if self.brief.get('pick') == 'cheapest' and kinds & {'budget', 'drop', 'stock', 'price'}:
            self.wider_held = False
            self.cheaper_marks = set()
        summary = str(got.get('summary') or '').strip()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        self.note_kinds = kinds
        tail = ' (' + '; '.join(changed) + ')' if changed else ''
        return (summary + tail).strip()

    def note_changes(self, got: dict[str, Any], lines: list[str], gone: list[str]) -> tuple[set[str], list[str]]:
        kinds: set[str] = set()
        changed: list[str] = []
        budget = got.get('budget')
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 and budget != self.budget:
            self.budget = budget
            changed.append(f'budget now {budget}')
            kinds.add('budget')
        wanted = {key: [e for e in _items(got.get(key)) if isinstance(e, dict) and str(e.get('need') or '').strip()] for key in ('drop', 'add')}
        changed += [self.drop_need(entry, lines) for entry in wanted['drop']]
        changed += [self.add_need(entry) for entry in wanted['add']]
        kinds.update(key for key, entries in wanted.items() if entries)
        if gone:
            changed.append('unavailable: ' + ', '.join(gone))
        if self.note_sold:
            kinds.add('stock')
        if got.get('price_moved') is True:
            changed.append('a price changed')
            kinds.add('price')
        return (kinds, changed)

    def drop_need(self, entry: dict[str, Any], lines: list[str]) -> str:
        number = self.entry_item(entry)
        item = self.items[number - 1]
        target = str(entry['need']).strip()
        live = [m for m in item.musts + item.told if m not in item.dropped]
        head = _words(target.split(':')[0])
        hit = [m for m in live if m == target] or [m for m in live if _words(m.split(':')[0]) == head][:1]
        named = '' if hit else self.dropped_words(number, target, lines)
        if named:
            return named
        item.dropped.extend(hit or [target])
        return f'dropped {target}'

    def add_need(self, entry: dict[str, Any]) -> str:
        item = self.items[self.entry_item(entry) - 1]
        need = str(entry['need']).strip()
        if need in item.dropped:
            item.dropped.remove(need)
        if need not in item.musts + item.told:
            item.told.append(need)
        return f'added {need}'

    def mark_gone(self, got: dict[str, Any], lines: list[str]) -> list[str]:
        gone = [str(g) for g in _items(got.get('gone')) if isinstance(g, (str, int))]
        known = [g for g in gone if g in self.rows]
        self.unavailable.update(known)
        self.note_sold = bool(gone) or got.get('sold_out') is True
        self.note_named = bool(known)
        if self.note_sold and len(lines) == 1:
            self.sold_lines.update(lines)
        return gone

    @_soft('')
    @_part
    def dropped_words(self, number: int, target: str, lines: list[str]) -> str:
        item = self.items[number - 1]
        words = item.name.split()
        wishes = [w for w in _items(self.brief.get('wishes')) if isinstance(w, str) and w.strip()]
        if len(words) < 2 and not wishes:
            return ''
        label = f' (item {number})' if len(self.items) > 1 else ''
        listed = '\n'.join(f'- {w}' for w in wishes) or '(none)'
        got = self.ask('dropped', DROPPED + '\n\nTHE NOTE:\n' + '\n'.join(lines) + f'\n\nWHAT THE NOTE READER TOOK AS GIVEN UP: {target}\nPRODUCT NAME{label}: {item.name}\nWISHES:\n' + listed) or {}
        said: list[str] = []
        named = {str(w).strip().lower() for w in _items(got.get('name_words')) if isinstance(w, str)}
        cut = [w for w in words if w.lower() in named]
        rest = [w for w in words if w.lower() not in named]
        if cut and re.search('[a-z0-9]', ' '.join(rest), re.I):
            self.trace.append({'kind': 'name_word_dropped', 'item': number, 'was': item.name, 'words': cut, 'note': target[:120]})
            item.name = ' '.join(rest)
            whose = f'item {number}' if len(self.items) > 1 else 'the item'
            said.append('"' + ' '.join(cut) + f'" no longer holds for {whose}: any {item.name} will do on that point')
        kept = {str(x).strip() for x in _items(got.get('wishes'))}
        given = [w for w in wishes if w.strip() in kept]
        if given:
            self.brief['wishes'] = [w for w in _items(self.brief.get('wishes')) if w not in given]
            self.trace.append({'kind': 'wish_dropped', 'wishes': given, 'note': target[:120]})
            said.append('dropped the wish ' + '; '.join(given))
        return '; '.join(said)

    def evidence(self, observation: Any) -> str:
        ids = self.fact_ids(observation, 0, [])
        needs = self.needs_now()
        lines = self.evidence_lines(ids, needs) if ids and needs else []
        if not lines:
            return ''
        return "[evidence: keys whose names contain a requirement's property; one naming a different property (another part or aspect) decides nothing, and a key with another name may still hold the same property] " + ' | '.join(lines)

    def fact_ids(self, node: Any, depth: int, ids: list[str]) -> list[str]:
        if depth > 6:
            return ids
        if isinstance(node, dict):
            ident = self.ident(node, False, depth)
            if ident and _fact_block(node) and ident not in ids:
                ids.append(ident)
                return ids
            node = list(node.values())
        if isinstance(node, list):
            for value in node:
                self.fact_ids(value, depth + 1, ids)
        return ids

    def evidence_lines(self, ids: list[str], needs: list[tuple[int, str]]) -> list[str]:
        many = len(self.items) > 1
        out = []
        for ident in ids[:12]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            parts = [self.need_evidence(ident, block, number, need, f'(item {number}) ' if many else '') for number, need in needs[:8]]
            parts = [p for p in parts if p]
            if parts:
                out.append(f'{ident}: ' + '; '.join(parts))
        return out

    def need_evidence(self, ident: str, block: dict[str, Any], number: int, need: str, tag: str) -> str:
        prop = need.split(':', 1)[0].strip()
        hits = [f'{k}={str(v)[:80]}' for k, v in block.items() if _names(_stem(prop), _stem(k))]
        if hits:
            return f'{tag}{prop} -> ' + ', '.join(hits[:3])
        if self.title_value(ident, block, number, need):
            return f'{tag}{prop} -> title states ' + "'" + need.split(':', 1)[1].strip() + "'"
        return ''

    def title_value(self, ident: str, block: dict[str, Any], number: int, need: str) -> bool:
        prop, _, value = need.partition(':')
        own = self.item_number(ident)
        if not block or not prop.strip() or (own and own != number) or need in {n for _, n in self.refs} or need in self.ref_values:
            return False
        low = value.lower()
        if re.search(OPEN_NOT, value, re.I) or re.search('(?<![a-z])\\d', low) or not 0 < len(re.findall('[a-z0-9]+', low)) <= 3:
            return False
        if any(_names(_stem(prop), _stem(k)) or _names(_spelled(prop), _spelled(k)) for k in block):
            return False
        key = self.title_key()
        title = ((self.full.get(ident) or {}).get(key) or (self.rows.get(ident) or {}).get(key)) if key else None
        return isinstance(title, str) and _title_states(title, value)

class Catalog(CatalogRows, CatalogPages, CatalogOpens, CatalogNotes):

    def _state(self) -> None:
        CatalogRows._state(self)
        CatalogPages._state(self)
        CatalogOpens._state(self)
        CatalogNotes._state(self)

class SearchStore:

    def _state(self) -> None:
        self.code_tries: list[bool] = []
        self.codes_dead = False
        self.early_lined = False
        self.store_mode: str | None = None
        self.order_up = 0
        self.order_down = 0
        self.mode_probes = 0
        self.stated_read: set[int] = set()
        self.told: set[str] = set()
        self.handed = 0
        self.probe: tuple[str, str] | None = None
        self.word_window = 0

    def store_reach(self, name: str, seen: Any) -> int:
        page = self.paging(name, seen)
        top = self.page_top(name, page[2]) if page else None
        if top is None or page[1] <= 0 or type(page[3]) is not int:
            return 0
        shown, value = (page[1], page[3])
        if value == shown:
            return top + shown
        return top * shown if value == 2 else 0

    def lists_by_id(self) -> bool:
        return self.order_up >= 1 and self.order_down == 0

    def step_reach(self, name: str, seen: Any) -> int:
        if self.store_reach(name, seen) or not self.lists_by_id():
            return 0
        page = self.paging(name, seen)
        return page[1] * max(2, self.max_steps // 12) if page and page[1] > 0 else 0

    def id_layout(self, ids: list[str], count: int | None) -> str | None:
        if count is None or len(ids) < 3 or count < 4 * len(ids):
            return None
        tails = [re.search('([0-9a-f]{6,})$', str(ident or '')) for ident in ids]
        if not all(tails):
            return 'unknown'
        if ids != sorted(ids):
            return 'mixed'
        spread = max((int(tail.group(1), 16) / 16 ** len(tail.group(1)) for tail in tails))
        return 'low' if spread < 3 * len(ids) / count else 'spread'

    def tally_order(self, name: str, seen: Any) -> None:
        if name != (self.roles.get('search') or '') or self.store_mode == 'single':
            return
        ids = [i for i, _ in self.records_in(seen)]
        layout = self.id_layout(ids, self.told_count(name, seen))
        if layout == 'low':
            self.order_up += 1
            self.order_reach = self.store_reach(name, seen) or self.order_reach
        elif layout is not None and ids != sorted(ids):
            self.order_down += 1

    def id_ordered(self) -> bool:
        return self.order_up >= 1 and self.order_down == 0 and self.store_mode == 'ladder'

    def single_words(self, number: int, extra: list[str] | tuple[str, ...]=()) -> list[str]:
        item = self.items[number - 1]
        own = {w.lower() for w in re.findall('[A-Za-z0-9]+', (item.shelf or '') + ' ' + item.name)}
        values = list(extra) + [value for value, _ in self.value_words(number)]
        out: list[str] = []
        for word in (w for value in values for w in _value_tokens(value)):
            low = word.lower()
            short = len(word) < 2 or (len(word) == 2 and word.isdigit())
            if short or word in out or low in own or low in self.dead_codes or re.fullmatch(JOINERS, word, re.I):
                continue
            out.append(word)
        return out

    def store_words(self) -> set[str]:
        return {w.lower() for number in range(1, len(self.items) + 1) for w in self.single_words(number)}

    @_soft(None)
    @_part
    def judge_store(self, name: str, args: dict[str, Any], seen: Any) -> None:
        if self.store_mode is not None or self.mode_probes >= self.limits.mode_probes or self.finished:
            return
        plan = self.value_template()
        text = args.get(plan[2]) if plan and plan[0] == name and isinstance(args, dict) else None
        if not isinstance(text, str) or len(text.split()) < 2:
            return
        tool, base, field = plan
        ids = [i for i, _ in self.records_in(seen)]
        if len(ids) < 3:
            return
        self.read_shape(name, seen)
        turn = (self.shapes.get(name) or {}).get('next_arg')
        extra = {k: v for k, v in args.items() if k != field and k not in base}
        if turn in extra or any((isinstance(v, (dict, list)) for v in extra.values())):
            return
        count = self.told_count(name, seen)
        if ids != sorted(ids) or self.id_layout(ids, count) == 'spread':
            return
        fixed = {**base, **extra}
        word = self.probe_word(text, seen)
        if not word or self.left() <= self.tail() + self.limits.mode_keep or not self.store_probe(tool, fixed, field, word, count, ids, text):
            return
        said = [w.lower() for w in text.split()]
        spot = said.index(word.lower()) if word.lower() in said else 0
        inside = [w for w in text.split()[:2] if len(w) >= 3 and (not re.fullmatch(JOINERS, w, re.I))]
        room = self.mode_probes < self.limits.mode_probes and self.left() > self.tail() + self.limits.mode_keep
        if self.store_mode == 'single' and spot >= 2 and not (inside and room):
            self.store_mode = None
            self.trace.append({'kind': 'store_mode_open', 'query': text, 'word': word, 'inside': inside})
            return
        if self.store_mode != 'single' or spot < 2 or not inside or not room:
            return
        noted, self.store_mode, self.probe = (self.probe, None, None)
        self.store_probe(tool, fixed, field, inside[-1], count, ids, text)
        if self.store_mode is None and self.id_order_says_and(tool, fixed, field, word, ids):
            self.store_mode = 'ladder'
        if self.store_mode is None:
            self.store_mode, self.probe = ('single', noted)
        elif self.store_mode == 'ladder':
            self.word_window = spot
            self.trace.append({'kind': 'word_window', 'window': spot, 'query': text, 'past': [word, inside[-1]]})

    def id_order_says_and(self, tool: str, fixed: dict[str, Any], field: str, word: str, ids: list[str]) -> bool:
        faults: list[str] = []
        call = _shape({**fixed, field: word}, self.schemas.get(tool), 'args', faults)
        alone = None if faults else self.known_page(tool, call)
        own = sorted((i for i, _ in self.records_in(alone))) if alone is not None else []
        return bool(own) and len(ids) >= 3 and own[0] < max(ids) and own[0] not in ids

    def probe_word(self, text: str, seen: Any) -> str | None:
        known = self.store_words()
        if not self.mode_probes:
            words = [w for w in dict.fromkeys(text.split()) if w.lower() in known]
            texts = [_text_words(_dump(record)) for _, record in self.records_in(seen)]
            held = {w: sum((1 for have in texts if set(_value_tokens(w)) <= have)) for w in words if _value_tokens(w)}
            rare = min((w for w in held if held[w] >= 1), key=lambda w: (held[w], words.index(w)), default=None)
            if rare is not None:
                self.trace.append({'kind': 'store_probe', 'query': text, 'word': rare, 'rows': held[rare], 'of': len(texts), 'words': held})
                return rare
        return next((w for w in text.split()[:MODE_LEAD] if w.lower() in known), None)

    def store_probe(self, tool: str, base: dict[str, Any], field: str, word: str, count: int | None, ids: list[str], text: str) -> bool:
        faults: list[str] = []
        call = _shape({**base, field: word}, self.schemas.get(tool), 'args', faults)
        if faults:
            return False
        self.mode_probes += 1
        alone = self.known_page(tool, call)
        fresh = alone is None
        if fresh:
            reply = self.act(tool, call)
            if reply is None:
                return False
            alone = reply.get('observation')
        own = [i for i, _ in self.records_in(alone)]
        self.read_shape(tool, alone)
        own_count = self.told_count(tool, alone)
        why = ''
        if None not in (count, own_count) and count != own_count:
            self.store_mode, why = ('ladder', 'a word added: fewer rows') if count < own_count else ('single', 'more words count more rows: any word matches')
        elif own:
            at = min(len(own), len(ids))
            if ids[at - 1] < sorted(own)[at - 1]:
                self.store_mode, why = ('single', 'more words list more rows, in id order, unranked')
            else:
                why = "the longer query's rows are the word's own rows or sit higher: nothing shown either way"
        if fresh and self.store_mode == 'single':
            self.observe(tool, alone)
            self.probe = (self.call_mark(tool, call), f"[Aura searched {_dump(word)} alone to measure this store's search (one step); it showed]\n" + self.show(alone))
        self.trace.append({'kind': 'store_mode', 'mode': self.store_mode, 'why': why or 'the word alone showed nothing', 'query': text, 'word': word, 'count': count, 'word_count': own_count})
        return True

    def window_note(self) -> str:
        size = self.word_window
        if not size:
            return ''
        note = f' MEASURED IN THIS STORE: a search reads only the first {size} word(s) of the query; words after them change nothing, so an added word never narrows a search here. Put the {size} rarest required words first, and narrow a search by REPLACING one of those {size} words with another required value (or a brand or shop).'
        if self.order_reach:
            note += f' A search that counts {self.order_reach} or fewer shows every match once all its pages are read: for a cheapest, most or least pick read it to its end.'
        return note

    def take_probe(self) -> str:
        probe, self.probe = (self.probe, None)
        if probe is not None and probe[0] not in self.told:
            self.told.add(probe[0])
            return probe[1]
        return ''

    @_part
    def single_moves(self, number: int, tool: str, base: dict[str, Any], field: str, stop_at: int, extra: list[str]) -> list[str]:
        calls: list[tuple[str, dict[str, Any]]] = []
        for word in self.single_words(number, extra)[:self.limits.single_words]:
            faults: list[str] = []
            args = _shape({**base, field: word}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            calls.append((word, args))
        shown: list[str] = []
        read: list[tuple[int, dict[str, Any], Any]] = []
        for word, args in calls:
            if self.finished or self.step >= stop_at:
                break
            seen = self.known_page(tool, args)
            if seen is None:
                reply = self.see(tool, args)
                if reply is None:
                    return shown
                seen = reply.get('observation')
            self.told.add(self.call_mark(tool, args))
            if not self.records_in(seen):
                shown.append(f'{word}: no rows')
                continue
            self.read_shape(tool, seen)
            count = self.told_count(tool, seen)
            read.append((10 ** 9 if count is None else count, args, seen))
            shown.append(f'{word}: ' + self.show(seen))
        read.sort(key=lambda entry: entry[0])
        deep: list[tuple[dict[str, Any], Any, int]] = []
        for count, args, seen in read:
            size = len(self.records_in(seen))
            if size and count == 10 ** 9:
                deep.append((args, seen, self.limits.single_pages))
            elif size and count <= max(self.limits.single_fill * size, self.limits.single_rows):
                deep.append((args, seen, -(-count // size)))
        deep = deep[:self.limits.single_deep]
        for args, seen, pages in deep:
            start, had = (self.step, len(self.seen_order))
            cap = max(self.limits.single_pages, -(-self.limits.single_rows // max(1, len(self.records_in(seen)))))
            self.read_on(tool, args, seen, lambda n: self.step < stop_at, min(cap, pages) - 1)
            if self.step > start:
                shown.append(self.pages_said(self.step - start, args.get(field), 'the fewest matches', had))
        if self.brief.get('pick') in ('cheapest', 'most', 'least'):
            return shown
        done = {self.call_mark(tool, args) for args, _, _ in deep}
        for _, args, seen in read:
            if self.call_mark(tool, args) in done or self.finished or self.step >= stop_at:
                continue
            wanting = self.fit_wanting()
            if not wanting:
                break
            had = len(self.seen_order)
            got = self.deep_on(tool, args, seen, 'single', wanting, stop_at=stop_at)
            if got:
                shown.append(self.pages_said(len(got), args.get(field), 'no listing shown yet meets the stated rules of item(s) ' + ', '.join((str(n) for n in wanting)), had))
        return shown

    def pages_said(self, pages: int, query: Any, why: str, had: int) -> str:
        return f'Aura read {pages} more page(s) of {_dump(query)} ({why}): ' + (self.hand_over(self.seen_order[had:]) or 'no row new to Aura') + '.'

    def hand_over(self, ids: list[str], pages: int=0) -> str:
        if not ids and not pages:
            return ''
        cat_key = self.category_key()
        mine = [i for i in dict.fromkeys(ids) if i in self.rows and (not cat_key or self.item_number(i))]
        lines: list[str] = []
        for ident in mine:
            line = _dump(_clip(self.rows[ident], HAND_TEXT))
            if self.handed + len(line) + 1 > self.limits.hand_chars:
                break
            lines.append(line)
            self.handed += len(line) + 1
        many = len(set(ids))
        other = many - len(mine)
        left = many - other - len(lines)
        entry = {'kind': 'handed', 'rows': many, 'shown': len(lines), 'other': other, 'left': left}
        if pages:
            entry['pages'] = pages
            said = f'\n[Aura] Aura has also read the next {pages} page(s) of this search: {many} rows, {many - other} of them in a category asked for'
        else:
            said = f'{many} rows new to Aura, {many - other} of them in a category asked for'
        self.trace.append(entry)
        if lines:
            return said + (f' (the first {len(lines)} shown)' if left else '') + ':\n' + '\n'.join(lines)
        return said + ('.' if pages else '')

    def held_pages(self, tool: str, args: dict[str, Any], seen: Any) -> str:
        if tool not in self.shapes:
            return ''
        walked = {self.call_mark(tool, args)}
        ids: list[str] = []
        pages = 0
        args = self.next_page(tool, args, seen) or {}
        while args:
            mark = self.call_mark(tool, args)
            if mark in walked or mark not in self.read_calls or self.read_at.get(mark, (None, 0))[0] != self.version:
                break
            walked.add(mark)
            seen = self.read_calls[mark]
            pages += 1
            ids += [i for i, _ in self.records_in(seen)]
            args = self.next_page(tool, args, seen) or {}
        return self.hand_over(ids, pages) if pages else ''

    @_part
    def single_stated(self) -> str:
        plan = self.value_template()
        if self.store_mode != 'single' or not plan or self.finished or self.rushed():
            return ''
        todo = [n for n in range(1, len(self.items) + 1) if n not in self.stated_read]
        if not todo:
            return ''
        tool, base, field = plan
        keep = self.tail() + self.msgs_free() + self.limits.hunt_keep // 2
        stop_at = min(self.step + self.limits.stated_steps, self.step + self.left() - keep)
        shown: list[str] = []
        start = self.step
        for number in todo:
            if self.step >= stop_at or self.finished:
                break
            self.stated_read.add(number)
            needs = [m.split(':', 1)[1].strip() for m in self.items[number - 1].musts if ':' in m and m not in [need for _, need in self.refs]]
            wanted = [w for w in needs if w and len(w.split()) <= 3 and (not re.search(OPEN_NOT, w, re.I)) and (w.lower() not in self.dead_codes)]
            if not self.single_words(number, wanted):
                continue
            keep_open = min(self.limits.single_opens, max(0, max(0, stop_at - self.step) - 2))
            shown += self.single_moves(number, tool, base, field, stop_at - keep_open, wanted)
            self.open_ranked(self.single_ranked(number), min(self.limits.single_opens, stop_at - self.step), shown)
        if not shown:
            return ''
        self.trace.append({'kind': 'single_stated', 'items': todo, 'steps': self.step - start})
        return "\n[Aura searched each item's stated values one word at a time (this store lists every word's rows), read the result with the fewest matches to its end and opened the rows more of the words found]\n" + '\n'.join(shown)

    def open_ranked(self, rows: list[str], room: int, said: list[str]) -> int:
        if not rows or room <= 0:
            return 0
        opened = self.fill_facts([i for i in rows if i not in self.full][:room], self.tail() + self.limits.value_keep)
        if opened:
            said.append('opened: ' + ' | '.join(opened)[:2400])
        return len(opened)

    def single_ranked(self, number: int) -> list[str]:
        item = self.items[number - 1]
        cat_key = self.category_key()
        hits = self.value_hits()
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        prices = [self.price_of(i) for i in hits]
        if cap is not None and prices and all((p is not None and p > 10 * cap for p in prices)):
            cap = None
        rows = []
        for ident in hits:
            label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else ''
            if self.buyable(ident) and (not cat_key or self.owns(item, label)) and (cap is None or (self.price_of(ident) or 0) <= cap):
                rows.append(ident)
        cheapest = self.brief.get('pick') == 'cheapest'
        rows.sort(key=lambda i: (-hits[i], self.price_rank(i) if cheapest else 0))
        return self.open_order(rows, number)

    def single_values(self, number: int, tool: str, base: dict[str, Any], field: str, fresh: list[str], budget: int, seen: list[str]) -> int:
        start = self.step
        self.single_moves(number, tool, base, field, self.step + budget - min(self.limits.single_opens, max(0, budget - 2)), fresh)
        spent = self.step - start
        rows = self.single_ranked(number)
        words = self.single_words(number, fresh)[:self.limits.single_words]
        seen.append(f"item {number} ({self.items[number - 1].name}), each value word alone ({', '.join(words)}): " + (', '.join(rows[:6]) or 'no row of that kind'))
        spent += self.open_ranked(rows, min(self.limits.single_opens, budget - spent), seen)
        self.trace.append({'kind': 'single_values', 'item': number, 'words': words, 'rows': rows[:6], 'steps': spent})
        return spent

class SearchDepth:

    def _state(self) -> None:
        self.deep_read = 0
        self.deep_more = 0
        self.pages_read = 0
        self.paged_obs: list[Any] = []
        self.order_reach = 0
        self.decline_holds = 0
        self.decline_filled = False
        self.hits_opened = False

    def write_steps(self, add: dict[str, int], drop: list[str], fallback: Any) -> int:
        return len(self.cart_calls(add, drop) or fallback)

    def finish_keep(self) -> int:
        short = self.unheld_items()
        writes = self.write_steps({f'#{n}': 1 for n in short}, [], short) if short else 0
        return writes + self.write_steps({'#in': 1}, ['#out'], ('#out', '#in')) + 2 * self.tail()

    def deep_room(self, capped: bool=True, keep: int=0) -> int:
        if self.finished or self.rushed():
            return 0
        room = self.left() - self.finish_keep() - self.limits.item_reserve * len(self.unheld_items()) - keep
        if capped:
            room = min(room, self.limits.deep_pages - self.deep_read)
        return max(0, room)

    def change_read_room(self) -> int:
        if self.finished or self.rushed():
            return 0
        keep = self.finish_keep() - (0 if self.cart_ids() else self.write_steps({'#in': 1}, ['#out'], ('#out', '#in')))
        return max(0, self.left() - keep - self.limits.open_keep)

    def read_room(self) -> int:
        if self.finished or self.rushed() or self.clock() > self.hunt_by():
            return 0
        return max(0, (self.left() - self.finish_keep()) // 2)

    def can_open(self) -> bool:
        readers = {self.facts_tool(), self.roles.get('open'), self.roles.get('offer'), self.roles.get('compare')} - {None}
        return any((t['function']['name'] in readers for t in self.offered()))

    def can_search_on(self) -> bool:
        plan = self.value_template()
        lists = {plan[0] if plan else None, self.roles.get('search')} - {None}
        if self.clock() >= self.limits.wind_down:
            return False
        return any((t['function']['name'] in lists for t in self.offered()))

    def row_name(self, ident: str, title: str | None) -> str:
        if not title:
            return ''
        name = str((self.rows.get(ident) or {}).get(title) or '').strip()
        return f' ({name[:60]})' if name else ''

    def category_read(self, number: int) -> tuple[int, int | None, bool]:
        item = self.items[number - 1]
        own = _roots(item.name) | _roots(item.shelf or '')
        have = self.rows_of_item(number)
        plan = self.value_template()
        lists = {plan[0] if plan else None, self.roles.get('search')} - {None}
        for mark, (tool, _) in list(self.read_args.items()):
            if tool in lists and tool not in self.shapes:
                self.read_shape(tool, self.read_calls.get(mark))
        size: int | None = None
        closed = False
        for cover in self.coverage():
            if number not in cover.items or (cover.count or 0) <= 0 or cover.cap is not None:
                continue
            props = (self.schemas.get(cover.tool) or {}).get('properties') or {}
            words = ' '.join((v for k, v in cover.args.items() if isinstance(v, str) and 'enum' not in (props.get(k) or {})))
            if _roots(words) <= own:
                size = cover.count if size is None else max(size, cover.count)
                closed = closed or cover.whole()
        return (have, size, closed or (size is not None and have >= size))

    @_soft('')
    def decline_hold(self) -> str:
        if self.finished:
            return ''
        low = self.left() <= self.finish_keep() + self.limits.decline_keep
        numbers = self.unheld_items() or list(range(1, len(self.items) + 1))
        state = {number: self.category_read(number) for number in numbers}
        shut = any((closed for _, _, closed in state.values()))
        parts = []
        for n, (have, size, _) in state.items():
            head = f'item {n} ({self.items[n - 1].name})' if len(self.items) > 1 else self.items[n - 1].name
            tail = f' of {size} that a search of its name counts' if size is not None else ', and no search of its name alone has shown how many there are'
            parts.append(f'{head}: {have} rows of its category read{tail}')
        said = '; '.join(parts)
        if not low and not shut and self.decline_holds < self.limits.decline_holds and self.can_search_on():
            self.decline_holds += 1
            self.trace.append({'kind': 'decline_held', 'hold': self.decline_holds, 'read': {n: [have, size] for n, (have, size, _) in state.items()}})
            how = 'one rare word at a time (a required value, a brand or shop seen on the rows), each result read to its end' if self.store_mode == 'single' else "the item's name alone, page after page, and its name with one more word seen on its rows (a brand, a shop, a value)"
            return f'Ending without a purchase says the store has no listing that fits, and that is shown only when the whole category of an item was read. {said}. The unread part may hold the fit: read on with {how}, open what may fit and buy it. An ending that is not shown earns nothing.'
        if (low or shut) and self.cart_ids() and not self.cart_stated():
            return ''
        if self.decline_filled:
            return ''
        self.decline_filled = True
        filled = self.fill_short_cart() if self.cart_ids() else self.fill_empty_cart()
        self.trace.append({'kind': 'decline_filled', 'filled': bool(filled), 'lines': self.cart_ids()})
        if not filled:
            return ''
        if low or shut:
            self.trace.append({'kind': 'decline_fill_late', 'low': low, 'shut': shut})
            why = 'A listing that Aura opened states every requirement'
        else:
            why = f'No category was read to its end ({said})'
        return f'{why}, so "nothing fits" is not shown. Aura put in the cart, for each item, the cheapest opened listing whose record states every requirement. Cart now: {self.cart_text()}. Check out with a call on its own.'

    def cart_stated(self) -> bool:
        lines = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not lines or not self.know_prices():
            return False
        each = self.brief.get('budget_scope') == 'each'
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        spend = 0.0
        for ident in lines:
            price = self.price_of(ident)
            if price is None or ident not in self.full or not self.buyable(ident):
                return False
            if not any((ident in self.named_ids(n) and self.states_needs(ident, n) for n in range(1, len(self.items) + 1))):
                return False
            cost = price * (1 if each else self.held_units(ident) or 0)
            if each and cap is not None and cost > cap + 1e-09:
                return False
            spend += cost
        return each or cap is None or spend <= cap + 1e-09

    def value_hits(self) -> dict[str, int]:
        plan = self.value_template() if self.store_mode == 'single' else None
        if not plan:
            return {}
        tool, field = (plan[0], plan[2])
        known = self.store_words()
        found: dict[str, set[str]] = {}
        for mark, (name, args) in list(self.read_args.items()):
            word = args.get(field) if name == tool else None
            if isinstance(word, str) and len(word.split()) == 1 and word.strip().lower() in known:
                for ident, _ in self.records_in(self.read_calls.get(mark)):
                    found.setdefault(ident, set()).add(word.strip().lower())
        return {ident: len(words) for ident, words in found.items()}

    @_soft('')
    def open_hits(self, numbers: list[int]) -> str:
        if self.hits_opened or self.finished or self.store_mode != 'single':
            return ''
        hits = self.value_hits()
        keep = self.write_steps({f'#{n}': 1 for n in numbers}, [], numbers) + self.tail()
        ranked = sorted(hits.items(), key=lambda e: (-e[1], self.price_rank(e[0])))
        rows = [i for i, n in ranked if n >= 2 and i in self.rows and i not in self.full and self.buyable(i) and self.item_number(i) in numbers]
        if not rows or self.left() <= keep:
            return ''
        self.hits_opened = True
        texts = self.fill_facts(rows[:self.limits.hit_opens], keep)
        self.trace.append({'kind': 'hits_opened', 'rows': rows[:6], 'read': len(texts)})
        if texts:
            return 'Aura first opened listings that the store lists under several of the required values; buy the one that meets every requirement, and end only if none does:\n' + '\n'.join(texts)
        return ''

    def narrow_item(self, number: int) -> bool:
        try:
            return any((cover.ends and cover.unread() > 0 for cover in self.claim_sets(number)))
        except Exception:
            return False

    def query_words(self, name: str, args: Any) -> int:
        plan = self.value_template()
        text = args.get(plan[2]) if plan and name == plan[0] and isinstance(args, dict) else None
        return len(text.split()) if isinstance(text, str) else 0

    def page_top(self, name: str, param: str) -> int | None:
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(param) or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
        return None if isinstance(top, bool) or not isinstance(top, int) else top

    def row_meets(self, ident: str, number: int) -> bool:
        item = self.items[number - 1]
        cat_key = self.category_key()
        row = self.rows.get(ident) or self.full.get(ident) or {}
        if cat_key and (not self.owns(item, str(row.get(cat_key) or ''))) or not self.buyable(ident):
            return False
        cap, price = (self.price_cap(number), self.price_of(ident))
        if None not in (cap, price) and price > cap:
            return False
        if ident in self.full:
            return self.states_needs(ident, number)
        text = _text_words(_dump(row))
        return all((w in text for value, _ in self.value_words(number) for w in _value_tokens(value)))

    def items_unmet(self, numbers: list[int], meets: Any) -> list[int]:
        by_shelf = bool(self.category_key())
        return [n for n in numbers if not any((meets(i, n) for i in (self.item_ids(n) if by_shelf else list(self.seen_order))))]

    def fit_wanting(self) -> list[int]:
        return self.items_unmet(self.unheld_items(), self.row_meets)

    def cheaper_new(self, new: list[str]) -> bool:
        cat_key = self.category_key()
        if not self.price_key or not new:
            return False
        fresh = set(new)
        for number, item in enumerate(self.items, 1):

            def mine(i: str, item: Any=item) -> bool:
                return self.buyable(i) and self.price_of(i) is not None and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))
            found = [self.price_of(i) or 0.0 for i in new if mine(i)]
            if not found:
                continue
            old = [i for i in self.seen_order if i not in fresh and mine(i)]
            fits = [i for i in old if self.row_meets(i, number)]
            best = min((self.price_of(i) or 0.0 for i in fits or old), default=None)
            if best is None or min(found) < best:
                return True
        return False

    def keep_page(self, name: str, call: dict[str, Any], seen: Any) -> str:
        self.paged_obs.append(seen)
        shown_text = self.show(seen)
        self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
        return shown_text

    def told_pages(self, got: list[tuple[dict[str, Any], Any]], name: str, why: str) -> str:
        lines = []
        for call, seen in got:
            shown_text = self.keep_page(name, call, seen)
            page = self.paging(name, seen)
            lines.append(f"{(page[2] if page else 'page')}={_dump(call.get(page[2]) if page else None)}: {shown_text}")
        if not lines:
            return ''
        return f'\n[Aura read the next pages of this search itself, one step a page: {why}]\n' + '\n'.join(lines)

    @_part
    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        if self.store_mode == 'single' and self.several_words(name, args):
            return "\n[Aura] In this store every word of a search lists its own rows: these rows are the words' rows added together in id order, not this item's, so Aura does not page them. Search one rare word (a required value, a brand or shop) and read that result to its end."
        pick = self.brief.get('pick')
        if pick in ('cheapest', 'most', 'least'):
            return self.pick_pages(name, args, observation, pick)
        return self.deep_any(name, args, observation)

    def pick_pages(self, name: str, args: dict[str, Any], observation: Any, pick: str) -> str:
        plan = self.paging(name, observation)
        if not plan:
            return ''
        count, shown, param, value = plan
        if self.id_ordered() and self.order_reach and count > self.order_reach:
            self.trace.append({'kind': 'pages_over_reach', 'tool': name, 'count': count, 'reach': self.order_reach})
            return f'\n[Aura] This search counts {count} matches; this store lists them in id order and pages only to its first {self.order_reach} rows, so its pages would show just the lowest ids. Narrow it with a word of a required value (or a brand or shop) until it counts {self.order_reach} or fewer, then read every page.'
        given = args.get(param)
        if isinstance(given, int) and not isinstance(given, bool):
            later = given not in (None, 0, 1)
        else:
            later = bool(str(given or '').strip())
        if value is None or later or count <= shown or (pick == 'cheapest' and self.price_sorted(observation)):
            return ''
        budget = self.step_reach(name, observation)
        if budget and count > budget:
            self.trace.append({'kind': 'pages_over_budget', 'tool': name, 'count': count, 'budget': budget})
            return f'\n[Aura] This search counts {count} matches at {shown} a page: reading it to its end takes {-(-count // shown)} steps. Narrow it with a word of a required value (or a brand or shop) until it counts {budget} or fewer, then read every page.'
        pages = -(-(count - shown) // shown)
        batch, spare = (self.limits.auto_batch, self.left() - self.tail())
        reach = self.store_reach(name, observation) or budget
        whole = pages > batch and 0 < count <= reach and (not self.rushed())
        whole = whole and spare - pages >= max(self.limits.auto_keep, self.finish_keep())
        whole = whole and self.pages_read + pages <= self.limits.auto_pages + -(-reach // shown)
        if whole:
            self.trace.append({'kind': 'pages_whole', 'count': count, 'reach': reach, 'pages': pages})
        elif pages > batch and self.pages_read + batch <= self.limits.auto_pages and spare - batch >= self.limits.auto_keep:
            pages = batch
        if not whole and (pages > batch or self.pages_read + pages > self.limits.auto_pages or spare - pages < self.limits.auto_keep):
            return f"\n[Aura] This search matched {count} listings and showed {shown}, in no price order. The pick counts every fitting listing: search with narrower words (the requirement's value) or page on with {param}={_dump(value)}."
        texts: list[str] = []
        last: tuple[dict[str, Any], Any, set[str]] | None = None
        while len(texts) < pages:
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            reply = None if faults else self.act(name, call)
            if reply is None or self.finished:
                break
            self.pages_read += 1
            seen = reply.get('observation')
            had = set(self.rows)
            self.observe(name, seen)
            last = (call, seen, had)
            texts.append(f'{param}={_dump(value)}: ' + self.keep_page(name, call, seen))
            after = self.paging(name, seen)
            value = after[3] if after else None
            if value is None:
                break
        if last and value is not None and pick == 'cheapest' and self.query_words(name, args) > 1:
            for call, seen in self.deep_on(name, last[0], last[1], 'several', [], had=last[2]):
                texts.append(f'{param}={_dump(call.get(param))}: ' + self.keep_page(name, call, seen))
                after = self.paging(name, seen)
                value = after[3] if after else None
        self.trace.append({'kind': 'pages', 'tool': name, 'read': len(texts)})
        if not texts:
            return ''
        rest = f"\n[Aura] {count} listings matched and Aura has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None else ''
        return '\n[Aura read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest

    def deep_any(self, name: str, args: dict[str, Any], observation: Any) -> str:
        words = self.query_words(name, args)
        if words == 1:
            wanting = self.fit_wanting()
            got = self.deep_on(name, args, observation, 'any', wanting) if wanting else []
            return self.told_pages(got, name, 'no listing shown yet meets the stated rules of item(s) ' + ', '.join((str(n) for n in wanting)))
        if words < 2 or self.store_mode == 'single' or name not in self.shapes or self.left() > self.step:
            return ''
        page = self.paging(name, observation)
        if not page or page[3] is None or page[1] <= 0 or page[0] > NARROW_PAGES * page[1]:
            return ''
        cat_key = self.category_key()
        labels = {str(row.get(cat_key) or '') for _, row in self.records_in(observation)} if cat_key else set()
        wanting = [n for n in self.unheld_items() if any((self.owns(self.items[n - 1], label) for label in labels)) and self.searched_for(n) >= NARROW_TRIES]
        if not wanting:
            return ''
        got = self.deep_on(name, args, observation, 'any', wanting)
        return self.told_pages(got, name, f"item(s) {', '.join((str(n) for n in wanting))} searched {NARROW_TRIES} times or more with no cart line yet")

    def searched_for(self, number: int) -> int:
        plan = self.value_template()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return 0
        tool, field, item = (plan[0], plan[2], self.items[number - 1])
        texts = set()
        for mark, (name, args) in list(self.read_args.items()):
            text = args.get(field) if name == tool and isinstance(args, dict) else None
            if not isinstance(text, str) or not text.strip():
                continue
            if any((self.owns(item, str(row.get(cat_key) or '')) for _, row in self.records_in(self.read_calls.get(mark)))):
                texts.add(text.strip().lower())
        return len(texts)

    def change_any(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if self.brief.get('pick') in ('cheapest', 'most', 'least') or (self.store_mode == 'single' and self.several_words(name, args)):
            return ''
        first, now = (self.brief.get('budget'), self.budget)
        cut = all((isinstance(v, (int, float)) and (not isinstance(v, bool)) for v in (first, now))) and now < first
        plan = self.value_template()
        if not cut or not plan or name != plan[0] or not isinstance(args, dict) or not isinstance(args.get(plan[2]), str):
            return ''
        said = _text_words(args[plan[2]])
        named = []
        for number in self.unheld_items():
            words = {w.lower() for w in self.wanted_words(number)}
            if words and words <= said:
                named.append(number)
        wanting = self.items_unmet(named, self.change_meets)
        if not wanting:
            return ''
        got = self.deep_on(name, args, observation, 'changed', wanting)
        return self.told_pages(got, name, f"the budget was cut, and no listing shown yet meets the stated rules of item(s) {', '.join((str(n) for n in wanting))} inside it")

    def change_meets(self, ident: str, number: int) -> bool:
        if not self.row_meets(ident, number):
            return False
        price, budget = (self.price_of(ident), self.budget)
        if price is None or isinstance(budget, bool) or not isinstance(budget, (int, float)):
            return True
        units = 1 if self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty or 1
        return price * units <= budget + 1e-09

    @_part
    def deep_on(self, name: str, args: dict[str, Any], seen: Any, where: str, wanting: list[int], stop_at: int | None=None, had: set[str] | None=None) -> list[tuple[dict[str, Any], Any]]:
        page = self.paging(name, seen)
        if not page or page[3] is None:
            return []
        count, shown, param, value = page
        top = self.page_top(name, param)
        if where not in ('several', 'changed'):
            gap = value - args[param] if isinstance(value, int) and isinstance(args.get(param), int) and (not isinstance(args[param], bool)) else 0
            reach = self.store_reach(name, seen)
            if not reach and top is not None:
                reach = top + shown if gap == shown else top * shown if gap == 1 else 0
            if not reach or count > self.limits.deep_spread * reach:
                return []
        if where == 'several' and not self.cheaper_new([i for i, _ in self.records_in(seen) if had is not None and i not in had]):
            return []
        got: list[tuple[dict[str, Any], Any]] = []
        walked = {self.call_mark(name, args)}
        found = False
        while len(got) < self.limits.deep_search and self.deep_more < self.limits.deep_episode and (not self.finished):
            room = self.change_read_room() if where == 'changed' else self.deep_room(capped=False, keep=self.limits.open_keep)
            if room <= 0 or (stop_at is not None and self.step >= stop_at):
                break
            page = self.paging(name, seen)
            value = page[3] if page else None
            if value is None or (top is not None and type(value) is int and value > top):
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
            seen = reply.get('observation')
            self.deep_more += 1
            got.append((call, seen))
            new = [i for i, _ in self.records_in(seen) if i not in before]
            if where == 'several':
                if not self.cheaper_new(new):
                    break
                continue
            meets = self.change_meets if where == 'changed' else self.row_meets
            if any((meets(i, n) for i in new for n in wanting)):
                found = True
                break
        if got:
            self.trace.append({'kind': 'deep_read', 'where': where, 'tool': name, 'args': {k: v for k, v in args.items() if k != page[2]} if page else {}, 'pages': len(got), 'found': found, 'items': wanting, 'count': page[0] if page else None, 'top': top, 'episode': self.deep_more})
        return got

    @_part
    def read_set(self, cover: _Cover, room: int) -> int:
        spent = 0
        walked: set[str] = set()
        args = cover.next
        while args and spent < room and (not self.finished):
            mark = self.call_mark(cover.tool, args)
            if mark in walked:
                break
            walked.add(mark)
            seen = self.read_calls.get(mark)
            if seen is None:
                reply = self.see(cover.tool, args)
                spent += 1
                if reply is None:
                    break
                seen = reply.get('observation')
            args = self.next_page(cover.tool, args, seen)
        return spent

    @_soft(0)
    def unread_pages(self, numbers: list[int], room: int, buying: bool | None=None) -> int:
        spent = 0
        had = set(self.rows)
        tried: set[str] = set()
        learn = {w for number in numbers for w in self.wanted_words(number)}

        def named(cover: _Cover) -> int:
            if buying is False and self.store_mode != 'single':
                return len(learn & _text_words(' '.join((v for v in cover.args.values() if isinstance(v, str)))))
            return 0
        while spent < room and (not self.finished):
            sets = [c for number in numbers for c in self.claim_sets(number, learn, buying) if c.next is not None and c.mark not in tried and (not (self.store_mode == 'single' and self.several_words(c.tool, c.args)))]
            if not sets:
                break
            cover = min(sets, key=lambda c: (-named(c), c.unread(), c.step))
            tried.add(cover.mark)
            spent += self.read_set(cover, room - spent)
        self.claim_rows.update((i for i in self.rows if i not in had))
        if spent:
            self.trace.append({'kind': 'read_on', 'steps': spent, 'sets': len(tried), 'new_rows': len(set(self.rows) - had)})
        return spent

    @_part
    def walk_below(self, tool: str, listing: dict[str, Any], cap: str, room: int, line: str, price: float) -> int:
        cat_key = self.category_key()
        shelf = self.row_kind(line, cat_key)
        need = int(price) - 1 if float(price).is_integer() else int(price)
        top = need + 1
        mine = self.call_mark(tool, listing)
        spent = 0
        tried: set[int] = set()
        while spent < room and (not self.finished) and (not self.rushed()):
            limit = self.next_limit(tool, mine, need, top, room - spent, line, cat_key, shelf)
            if limit is None:
                break
            if isinstance(limit, tuple):
                took = self.read_set(*limit)
                spent += took
                if not took:
                    break
                continue
            if limit < 1 or limit in tried:
                break
            tried.add(limit)
            faults: list[str] = []
            args = _shape({**listing, cap: limit}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.see(tool, args)
            spent += 1
            if reply is None:
                break
            seen = reply.get('observation')
            rows = self.records_in(seen)
            self.trace.append({'kind': 'list_below', 'line': line, 'price': price, 'limit': limit, 'rows': len(rows), 'of': self.told_count(tool, seen)})
            if any(((self.price_of(i) or 0) > limit for i, _ in rows)):
                break
            if rows and (not self.paging(tool, seen)) or (not rows and limit == top):
                break
        return spent + self.walk_deeper(tool, mine, top, self.item_number(line))

    def next_limit(self, tool: str, mine: str, need: int, top: int, room: int, line: str, cat_key: str | None, shelf: str) -> Any:
        sets = {c.cap: c for c in self.coverage() if c.tool == tool and c.cap is not None and (c.plain == mine)}
        done = max((limit for limit, c in sets.items() if c.whole()), default=None)
        if done is not None and done >= need:
            return None
        if not any((need <= limit <= top for limit in sets)):
            return top
        above = min((limit for limit, c in sets.items() if not c.whole() and limit <= top and (done is None or limit > done)))
        cover = sets[above]
        prices = [self.price_of(i) for i in cover.ids]
        ordered = len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))
        if cover.next is not None and (ordered or (cover.pages_left() <= room and (not cover.reach or (cover.count or 0) <= cover.reach))):
            return (cover, 1 if ordered else room)
        low = self.below_shown(cover, sets, done)
        if low is not None:
            return low or None
        if done is not None:
            floor = done
        else:
            floor = min((p for i, row in self.rows.items() if str(row.get(cat_key) or '').strip().lower() == shelf for p in [self.price_of(i)] if p is not None), default=None)
        if floor is None:
            return None
        limit = self.change_cap(line, cover, floor, above, room, int((floor + above) // 2))
        if limit >= above or (done is not None and limit <= done) or limit in sets:
            return None
        return limit

    def below_shown(self, cover: _Cover, sets: dict[Any, _Cover], done: Any) -> int | None:
        reach = cover.reach or self.order_reach
        if not reach or cover.cap is None or (cover.count or 0) <= reach or not _id_rising(cover.ids):
            return None
        prices = [p for p in (self.price_of(i) for i in cover.ids) if p is not None]
        if not prices:
            return None
        low = min(prices)
        under = int(low) - 1 if float(low).is_integer() else int(low)
        level = int(low) if float(low).is_integer() else int(low) + 1
        for limit in (under, level):
            if limit < 1 or limit >= cover.cap or (done is not None and limit <= done):
                continue
            if limit in sets:
                return 0
            self.trace.append({'kind': 'walk_low', 'cap': cover.cap, 'low': low, 'limit': limit})
            return limit
        return 0

    def walk_deeper(self, tool: str, mine: str, top: int, number: int=0) -> int:
        room = self.deep_room(keep=self.limits.open_keep)
        if room <= 0:
            return 0
        sets = [c for c in self.coverage() if c.tool == tool and c.cap is not None and (c.plain == mine) and (c.cap < top) and (not c.whole()) and (c.next is not None)]
        known: dict[str, int] = {}
        own: int | None = None
        for c in sets:
            if not c.reach and own is None:
                own = max((self.store_reach(name, self.read_calls.get(mark)) for mark, (name, _) in list(self.read_args.items()) if name == tool), default=0) or self.order_reach
            known[c.mark] = c.reach or own
        whole = [c for c in sets if known[c.mark] and (c.count or 0) <= known[c.mark] and (c.pages_left() <= room)]
        deep = [c for c in sets if not whole and known[c.mark] and ((c.count or 0) > known[c.mark]) and (len(c.ids) < known[c.mark]) and _id_rising(c.ids)]
        cover = min(whole or deep or sets, key=lambda c: c.cap, default=None)
        if cover is None:
            return 0
        if whole or not deep:
            took = self.read_set(cover, cover.pages_left() if whole else 1)
        else:
            took = self.read_to_reach(cover, known[cover.mark], room, number)
        self.deep_read += took
        if took:
            self.trace.append({'kind': 'deep_read', 'where': 'walk', 'cap': cover.cap, 'pages': took, 'whole': bool(whole), 'count': cover.count, 'reach': cover.reach or known[cover.mark], 'to_reach': bool(deep and (not whole))})
        return took

    def read_to_reach(self, cover: _Cover, reach: int, room: int, number: int) -> int:
        pages = min(room, -(-(reach - len(cover.ids)) // (cover.size or 1)))
        spent = 0
        while cover is not None and spent < pages and cover.next is not None and (not self.finished):
            had = set(self.rows)
            took = self.read_set(cover, 1)
            if not took:
                break
            spent += took
            if number and any((self.row_meets(i, number) for i in self.rows if i not in had)):
                break
            cover = next((c for c in self.coverage() if c.mark == cover.mark), None)
        return spent

class SearchCaps:

    def _state(self) -> None:
        self.unsaid_sent: set[str] = set()
        self.shelf_probes = 0
        self.wider_held = False

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def priced(key: str) -> bool:
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            return bool(re.search('price|cost|amount|budget|spend|money', key + ' ' + str(spec.get('description') or ''), re.I))
        limits = self.cap_keys(name)
        caps = [k for k, v in args.items() if k in props and isinstance(v, (int, float)) and (not isinstance(v, bool)) and (re.search('max|most|under|below|limit|cap|upto|up_to', k, re.I) and priced(k) or (k in limits[:1] and len(limits) == 1))]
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
        hint = '; list the category with ' + ', '.join((f'{k}={_dump(o[0])}' for k, o in others.items() if o)) + f' and the same {caps[0]} to see only cheaper listings' if any(others.values()) else ''
        return f'\n[Aura] This search did not apply {caps[0]}={cap:g}: {len(over)} of its rows cost more{hint}.'

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        rows = self.priced_buyable(observations)
        if len(rows) < 2:
            return ''
        return '\n[Aura] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' + self.row_mark(i) for p, i in sorted(rows)[:6]))

    def priced_buyable(self, observations):
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        return rows

    def wider_hold(self) -> str:
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < self.limits.wider_keep + self.limits.wider_each * len(self.items):
            return ''
        self.wider_held = True
        lines = [f'{i} at {self.price_of(i):g}' for i in self.cart_ids() if self.price_of(i) is not None]
        return f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. Searches may read only part of a listing, so a requirement's value finds only some of the fitting listings, and rows come in no price order. Before checking out, run a few more searches for each item under other names for the product (its plain one-word name, synonyms, words from fitting titles you have seen) and look only at buyable rows priced below the cart's line" + (f" ({'; '.join(lines)})" if lines else '') + '; read the attributes of the cheapest such rows, swap in any that fits, then check out.'

    def shelf_by_use(self, tool: str) -> tuple[list[str], list[str]]:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        plan = self.value_template()
        turns = {self.page_args.get(tool), (self.shapes.get(tool) or {}).get('next_arg')}
        open_ = [k for k in _free_texts(props) if k not in turns and (not re.search(QUERY_WORDS, _snake(k), re.I)) and (not (plan and plan[0] == tool and (plan[2] == k)))]
        cat_key = self.category_key()
        if not cat_key:
            return ([], [])
        shown: list[str] = []
        other: set[str] = set()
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
        return (shown, sorted(rest, key=lambda k: bool(re.search(MAKER_ARG, _snake(k), re.I))))

    @_soft(False)
    def probe_shelf(self, lines: list[str]) -> bool:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key or self.cap_template():
            return bool(self.cap_template())
        line = next((i for i in lines if (self.price_of(i) or 0) >= 2 and (self.rows.get(i) or {}).get(cat_key)), None)
        if line is None:
            return False
        label = str((self.rows.get(line) or {}).get(cat_key))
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
                faults: list[str] = []
                args = _shape({**plan[1], key: label, plan[3]: top}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                self.shelf_probes += 1
                reply = self.see(tool, args)
                held = key in self.shelf_by_use(tool)[0]
                self.trace.append({'kind': 'shelf_probe', 'tool': tool, 'arg': key, 'held': held})
                if reply is None:
                    return False
                if held:
                    return self.cap_template() is not None
        return False

    def cap_template(self, trial: dict[str, str] | None=None) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool)
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and re.search(SHELF_ARG, _snake(k), re.I)]
            shelves = [k for k in shelves if not re.search(MAKER_ARG, _snake(k), re.I)]
            if len(caps) == 1 and (not shelves):
                shelves = [trial[tool]] if trial and tool in trial else self.shelf_by_use(tool)[0]
            if len(caps) != 1 or len(shelves) != 1:
                continue
            learned = [(dict(mode), held) for (key, mode), held in self.cap_modes(tool).items() if key == caps[0]]
            options_args = [k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and (len(v['enum']) >= 2)]
            single = len(options_args) == 1 and options_args[0] in ((schema or {}).get('required') or [])
            base: dict[str, Any] = {}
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
            return (tool, base, shelves[0], caps[0])
        return None

    def mode_by_use(self, key, shelves, props, options, single, tool):
        pick = next((a[key] for a in reversed(self.searched) if shelves[0] in a and key in a and (not any((k != shelves[0] and (not (isinstance(props.get(k), dict) and 'enum' in props[k])) and isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())))), None)
        named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
        worded = {a[key] for a in self.searched if key in a and any((isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items()))}
        unworded = [o for o in options if o not in worded]
        pick = pick if pick is not None else named[0] if len(named) == 1 else unworded[0] if single and worded and (len(unworded) == 1) else None
        if pick is None and single and (len(options) == 2):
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
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and (not re.search(CAP_NOT, k, re.I)) and (not re.search(CAP_LOW, _snake(k), re.I))]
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
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        unsaid = self.unsaid_args(tool, props)
        shown = self.cap_modes(tool)
        failed = {key for (key, _), ok in shown.items() if not ok} - {key for (key, _), ok in shown.items() if ok}
        return [k for k in unsaid if k not in failed] if len(unsaid) == 1 else []

    def unsaid_args(self, tool, props):
        turns = {self.page_args.get(tool), (self.shapes.get(tool) or {}).get('next_arg')}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and (k not in turns)]
        told = CAP_ARG + '|' + CAP_LOW
        unsaid = [k for k in numbers if not str(props[k].get('description') or '').strip() and (not re.search(CAP_NOT + '|' + CAP_PRICED, k, re.I)) and (not re.search(told, _snake(k), re.I))]
        return unsaid

    def cap_modes(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        cat_key = self.category_key()
        out: dict[tuple[str, tuple[tuple[str, Any], ...]], bool] = {}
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
                if key not in props or isinstance(value, bool) or (not isinstance(value, (int, float))):
                    continue
                pool = [p for label in labels for p in prices.get(label, [])]
                if max(shown) > value:
                    out[key, mode] = False
                elif out.get((key, mode)) is not False and pool and ((sum((p <= value for p in pool)) / len(pool)) ** len(rows) < CAP_CHANCE):
                    out[key, mode] = True
        return out

    def prices_by_kind(self, cat_key):
        prices: dict[str, list[float]] = {}
        for ident, row in self.rows.items():
            price = self.price_of(ident)
            if price is not None:
                prices.setdefault(str(row.get(cat_key) or '').strip().lower() if cat_key else '', []).append(price)
        return prices

    def mode_of_call(self, args, props):
        mode = tuple(sorted(((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get('enum'), list) and isinstance(v, (str, int, float)))))
        return mode

    def coverage(self, learn: set[str] | None=None) -> list[_Cover]:
        cat_key = self.category_key()
        caps: dict[str, list[str]] = {}
        sets: dict[str, _Cover] = {}
        first: dict[str, tuple[dict[str, Any], Any]] = {}
        reach: dict[str, int] = {}
        for mark, (tool, args) in list(self.read_args.items()):
            seen = self.read_calls.get(mark)
            if learn and tool not in self.shapes and learn & _text_words(' '.join((v for v in args.values() if isinstance(v, str)))):
                self.paging(tool, seen)
            shape = self.shapes.get(tool)
            if not shape:
                continue
            cover, key = self.cover_of_call(shape, tool, args, sets, first, mark, seen)
        for key, cover in sets.items():
            tool = cover.tool
            args, seen = first[key]
            walked = {self.call_mark(tool, args)}
            nexts: list[Any] = []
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
                args, seen = (after, self.read_calls[mark])
            reach[tool] = max(reach.get(tool, 0), len(cover.ids) if cover.ends and cover.count is not None and (len(cover.ids) < cover.count) else 0, self.reach_rows(tool, nexts, cover.size))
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
            first[key] = (args, seen)
        rows = [i for i, _ in self.records_in(seen)]
        cover.ids += [i for i in dict.fromkeys(rows) if i not in cover.ids]
        cover.size = max(cover.size, len(rows))
        cover.step = max(cover.step, (self.read_at.get(mark) or (0, 0))[1])
        count = self.told_count(tool, seen)
        cover.count = count if count is not None else cover.count
        return (cover, key)

    def describe_cover(self, cat_key, cover, tool, caps):
        for label in {str((self.rows.get(i) or {}).get(cat_key) or '') for i in cover.ids} if cat_key else ():
            if self.owner_of(label):
                cover.labels.setdefault(self.owner_of(label), set()).add(label.strip().lower())
        cover.items = set(cover.labels)
        if tool not in caps:
            caps[tool] = self.cap_keys(tool)
        limit = cover.args.get(caps[tool][0]) if len(caps[tool]) == 1 else None
        if isinstance(limit, (int, float)) and (not isinstance(limit, bool)):
            cover.cap = float(limit)
            cover.plain = self.call_mark(tool, {k: v for k, v in cover.args.items() if k != caps[tool][0]})
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        words = [f'"{v.strip()}"' if isinstance(v, str) else f'{k} {v:g}' for k, v in cover.args.items() if isinstance(v, str) and v.strip() and ('enum' not in (props.get(k) or {})) or (isinstance(v, (int, float)) and (not isinstance(v, bool)))]
        cover.said = ', '.join(words) or tool
        cover.known = len(cover.ids)

    def known_under_cap(self, sets, cover):
        shown = {i for c in sets.values() if c.cap is not None and c.tool == cover.tool and (c.plain == cover.plain) for i in c.ids}
        cover.known = max(cover.known, sum((1 for i in shown if (self.price_of(i) if self.price_of(i) is not None else cover.cap + 1) <= cover.cap)))

    def reach_rows(self, tool: str, nexts: list[Any], size: int) -> int:
        shape = self.shapes.get(tool) or {}
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(shape.get('next_arg') or '') or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
        return self.rows_to_top(nexts, top, size)

    def rows_to_top(self, nexts, top, size):
        whole = [v for v in nexts[:2] if isinstance(v, int) and (not isinstance(v, bool))]
        if len(whole) < 2 or whole[1] <= whole[0] or (not isinstance(top, int)) or isinstance(top, bool) or (size <= 0):
            return 0
        return ((top - whole[0]) // (whole[1] - whole[0]) + 2) * size

    def below_read(self, line: str) -> bool:
        plan = self.cap_template()
        cat_key = self.category_key()
        price = self.price_of(line)
        label = str((self.rows.get(line) or {}).get(cat_key) or '') if cat_key else ''
        if not plan or price is None or (not label):
            return False
        tool, base, shelf, _ = plan
        return self.cap_read_whole(price, tool, shelf, base, label)

    def cap_read_whole(self, price, tool, shelf, base, label):
        top = int(price) - 1 if float(price).is_integer() else int(price)
        mine = self.call_mark(tool, {**base, shelf: label})
        same = [c for c in self.coverage() if c.tool == tool and c.plain == mine]
        works = any((c.ids for c in same))
        return any((c.cap is not None and c.cap >= top and c.whole() and (c.count or works) for c in same))

    def claim_sets(self, number: int, learn: set[str] | None=None, buying: bool | None=None) -> list[_Cover]:
        cat_key = self.category_key()
        lines = self.held_lines(buying, number)
        if lines and self.brief.get('pick') != 'cheapest':
            return []
        read = {self.row_kind(i, cat_key) for i in lines} if lines and all((self.below_read(i) for i in lines)) else set()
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
        self.claim_rows.update((i for i in self.rows if i not in had))
        return spent

    def priced_lines(self, cat_key, cart):
        lines = [(line, price, str((self.rows.get(line) or {}).get(cat_key) or '')) for line in cart for price in [self.price_of(line)] if price is not None and price >= 2]
        lines = [entry for entry in lines if entry[2]]
        return lines

    @_soft('')
    def unsaid_hold(self, name: str, args: dict[str, Any]) -> str:
        keys = [k for k in self.unsaid_numbers(name) if isinstance(args.get(k), (int, float)) and (not isinstance(args.get(k), bool))]
        schema = self.schemas.get(name) or {}
        if not keys or keys[0] in (schema.get('required') or []):
            return ''
        key = keys[0]
        props = schema.get('properties') or {}
        if not any((isinstance(v, str) and v.strip() and ('enum' not in (props.get(k) or {})) for k, v in args.items() if k != key)):
            return ''
        mark = self.call_mark(name, args)
        if mark in self.unsaid_sent:
            return ''
        again = f'Send this same call again and it runs exactly as written; the same call without {key} shows all its rows.'
        if not any((ok and k == key for (k, _), ok in self.cap_modes(name).items())):
            self.unsaid_sent.add(mark)
            self.trace.append({'kind': 'unsaid_held', 'arg': key, 'value': args[key], 'shown': False})
            return f'Not run (no step used): the tool does not say what {key} does, and no search here has shown it yet. If it is a price ceiling, this call shows only listings priced at {args[key]:g} or less and hides every other one; whether it is something else (a number of rows, say) is not known. ' + again
        return self.hold_low_cap(args, key, mark, again)

    def hold_low_cap(self, args, key, mark, again):
        prices = [p for p in (self.price_of(i) for i in self.rows) if p is not None]
        if not prices or args[key] >= min(prices):
            return ''
        self.unsaid_sent.add(mark)
        self.trace.append({'kind': 'unsaid_held', 'arg': key, 'value': args[key], 'shown': True})
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and (self.budget > args[key]) else None
        return f'Not run (no step used): searches here have shown that {key} is a price ceiling, and no listing seen costs {args[key]:g} or less (the lowest price seen is {min(prices):g}), so this call would likely show nothing. ' + (f'The budget is {cap:g}: {key}={cap:g} keeps every listing within it. ' if cap is not None else '') + again

    @_soft('')
    def unsaid_note(self, name: str, args: dict[str, Any], observation: Any) -> str:
        keys = [k for k in self.unsaid_numbers(name) if isinstance(args.get(k), (int, float)) and (not isinstance(args.get(k), bool))]
        if not keys or self.call_mark(name, args) not in self.unsaid_sent or (not self.shows_nothing(observation)):
            return ''
        return f'\n[Aura] This call ran as written and showed no row. If {keys[0]} is a price ceiling, nothing this search matches costs {args[keys[0]]:g} or less; the same call without {keys[0]} shows all its rows.'

class SearchRank:

    def _state(self) -> None:
        self.walked: set[str] = set()
        self.claim_rows: set[str] = set()
        self.claim_told: set[str] = set()
        self.cheaper_marks: set[str] = set()
        self.value_rows: set[str] = set()
        self.rank_marks: set[str] = set()
        self.change_walked: set[str] = set()
        self.row_verdicts: dict[str, tuple[tuple[str, ...], int, bool]] = {}
        self.near_held: set[str] = set()
        self.near_seen: set[str] = set()

    def rank_claims(self, new: list[str], number: int) -> None:
        wanted = self.wanted_words(number)
        new.sort(key=lambda i: -len(wanted & _text_words(_dump(self.rows.get(i) or {}))))
        hits = self.value_hits()
        if hits:
            new.sort(key=lambda i: -hits.get(i, 0))
        self.claim_told.update(new)

    def wanted_words(self, number: int) -> set[str]:
        return {w for value, _ in self.value_words(number) for w in _value_tokens(value)} if number else set()

    @_soft('')
    def first_lines(self) -> str:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key:
            return ''
        if not self.cap_template() and (not self.probe_shelf(self.cart_ids())):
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
            if label and label not in self.walked and (self.price_of(line) is not None):
                self.walked.add(label)
                new.append(line)
        return new

    def open_under_lines(self, new, cat_key):
        cart = self.cart_ids()
        pools = [(self.item_number(line), self.open_order(sorted(self.without_misfits(self.cheaper_pool(cart, cat_key, self.row_kind(line, cat_key), price), self.item_number(line)), key=lambda i: self.price_of(i) or 0.0), self.item_number(line))) for line in new for price in [self.price_of(line)] if price is not None]
        self.read_to_fit(pools, 'below')

    @_part
    def change_walk(self) -> str:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key or (not self.cap_template()) or self.finished or self.rushed():
            return ''
        lines = self.changed_lines(cat_key)
        if not lines:
            return ''
        self.change_walked.update((self.change_key(self.item_number(line)) for line in lines))
        room = self.read_room()
        if room < 2:
            return ''
        spent = self.list_below(lines, room)
        self.open_under_changed(lines, cat_key)
        self.trace.append({'kind': 'change_walk', 'lines': lines, 'room': room, 'steps': spent, 'left': self.left()})
        below = self.below_cart(True)
        return '\n[Aura] A requirement of a carted item was dropped, so Aura listed the shelf below its cart line. ' + below if below else ''

    def changed_lines(self, cat_key):
        lines = []
        for line in self.cart_ids():
            number = self.item_number(line)
            if number and self.changed_item(number) and (self.change_key(number) not in self.change_walked) and (self.price_of(line) is not None) and self.row_kind(line, cat_key):
                lines.append(line)
        return lines

    def open_under_changed(self, lines, cat_key):
        cart = self.cart_ids()
        pools = [(self.item_number(line), sorted(self.without_misfits(self.cheaper_pool(cart, cat_key, self.row_kind(line, cat_key), price), self.item_number(line)), key=lambda i: self.price_of(i) or 0.0)) for line in lines for price in [self.price_of(line)] if price is not None]
        self.read_to_fit(pools, 'change')

    def change_seen(self, had: set[str]) -> None:
        kinds = set(self.walked) - had
        cat_key = self.category_key()
        self.change_walked.update((self.change_key(n) for i in self.cart_ids() for n in [self.item_number(i)] if n and self.changed_item(n) and cat_key and (self.row_kind(i, cat_key) in kinds)))

    def cheaper_rows(self) -> list[str]:
        if self.brief.get('pick') != 'cheapest':
            return []
        mark = self.cart_mark() + f'#{self.version}'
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
        if room and (not self.rushed()):
            room = max(room, self.left() - self.finish_keep() - self.limits.hunt_keep)
        room -= self.list_below(cart, room)
        self.unread_pages(sorted({self.item_number(line) for line in cart} - {0}), room)

    def cheaper_picks(self, cart, cat_key):
        picks: list[str] = []
        cheap: list[str] = []
        room = self.compare_room() if self.compare_facts() is True else 0
        for line in cart:
            price = self.price_of(line)
            kind = self.row_kind(line, cat_key)
            if price is None or not kind:
                continue
            pool = self.cheaper_pool(cart, cat_key, kind, price)
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            wanted = self.wanted_words(self.item_number(line))
            pool.sort(key=lambda i: -len(wanted & _text_words(_dump(self.rows.get(i) or {}))))
            pool = self.without_misfits(pool, self.item_number(line))
            lowest = [i for i in pool if i in self.value_rows][:1]
            self.judge_rows(sorted(pool, key=lambda i: self.price_of(i) or 0.0), self.item_number(line))
            pool = self.open_order(lowest + [i for i in pool if i not in lowest], self.item_number(line), False)
            picks += [i for i in pool[:room or 2] if i not in picks]
            cheap += [i for i in self.open_order(sorted(pool, key=lambda i: self.price_of(i) or 0.0), self.item_number(line), False) if i not in cheap][:self.limits.rank_opens]
        picks = picks[:room * len(cart) if room else min(6, self.limits.cheaper_opens * max(1, len(cart)))]
        return (cheap, picks)

    def read_to_fit(self, pools: list[tuple[int, list[str]]], where: str) -> list[str]:
        read: list[str] = []
        each = max(self.limits.rank_opens, self.max_steps // 4)
        step = max(1, self.compare_room()) if self.compare_facts() is True else 1
        for number, ids in pools:
            todo = [i for i in dict.fromkeys(ids) if i not in self.full][:each]
            while todo and not self.finished:
                room = self.deep_room(False, self.max_steps // 8)
                if room <= 0:
                    break
                chunk, todo = todo[:min(step, room)], todo[min(step, room):]
                got = self.fill_facts(chunk, self.finish_keep())
                read += chunk if got else []
                if not got or (number and any(i in self.full and self.states_needs(i, number) for i in chunk)):
                    break
        self.trace.append({'kind': 'rank_open', 'where': where, 'ids': read[:8], 'read': len(read), 'until_fit': True})
        return read

    def rank_open(self, ids: list[str], keep: int, where: str) -> list[str]:
        ids = [i for i in ids if i not in self.full]
        room = self.deep_room(False)
        if not ids or room <= 0:
            return []
        read = self.fill_facts(ids[:room], keep)
        self.trace.append({'kind': 'rank_open', 'where': where, 'ids': ids[:room], 'read': len(read), 'room': room})
        return read

    def rank_pool(self, number: int) -> list[str]:
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) else None
        cart = set(self.cart_ids())
        pool = [i for i in self.named_ids(number) if i not in self.full and i not in cart and self.buyable(i) and (cap is None or (self.price_of(i) or 0) <= cap)]
        return self.open_order(self.without_misfits(sorted(pool, key=self.price_rank), number), number)

    def row_needs(self, number: int) -> tuple[str, ...]:
        return tuple(sorted((need for n, need in self.needs_now() if n == number)))

    def row_verdict(self, ident: str, number: int) -> tuple[int, bool] | None:
        kept = self.row_verdicts.get(ident)
        return (kept[1], kept[2]) if kept and kept[0] == self.row_needs(number) else None

    @_soft(None)
    def judge_rows(self, ids: list[str], number: int) -> None:
        if not number or self.finished or self.clock() > self.hunt_by() or (not self.judges()):
            return
        needs = self.row_needs(number)
        if not needs:
            return
        todo = [i for i in dict.fromkeys(ids) if i in self.rows and i not in self.full and (self.row_verdict(i, number) is None)][:self.limits.rows_judged]
        if not todo:
            return
        prompt = self.rows_prompt(number, todo)
        got = self.ask('rows', prompt)
        verdicts = _row_verdicts(got)
        if verdicts is None:
            self.trace.append({'kind': 'rows_judged', 'item': number, 'rows': len(todo), 'got': 0})
            return
        self.keep_verdicts(todo, verdicts, needs, number)

    def rows_prompt(self, number, todo):
        item = [line for line in self.ledger(sources=True, only={number}).split('\n') if line.startswith('- item') or line.startswith('- fit the request')]
        records = '\n'.join((f'{i}: ROW ' + _dump(_clip(self.rows.get(i), self.limits.rows_chars // 2))[:self.limits.rows_chars] for i in todo))
        prompt = ROWS + '\n\nTHE ITEM AND ITS REQUIREMENTS:\n' + '\n'.join(item) + '\n\nROWS:\n' + records
        return prompt

    def keep_verdicts(self, todo, verdicts, needs, number):
        met_ids, broken = ([], [])
        for ident in todo:
            met, breaks = verdicts.get(ident, (0, False))
            self.row_verdicts[ident] = (needs, met, breaks)
            if breaks:
                broken.append(ident)
            elif met:
                met_ids.append(ident)
        self.trace.append({'kind': 'rows_judged', 'item': number, 'rows': len(todo), 'got': len(todo), 'met': met_ids, 'breaks': broken})

    def open_order(self, ids: list[str], number: int, judge: bool=True) -> list[str]:
        ids = list(dict.fromkeys(ids))
        if not ids or not number:
            return ids
        if judge:
            self.judge_rows(ids, number)

        def tier(ident: str) -> tuple[int, int]:
            got = self.row_verdict(ident, number)
            return (0, -(got[0] if got and (not got[1]) else 0))
        return sorted(ids, key=tier)

    def row_mark(self, ident: str) -> str:
        number = self.item_number(ident)
        got = self.row_verdict(ident, number) if number else None
        if not got or got[1]:
            return ''
        return f' (its row shows {got[0]} of the requirements)' if got[0] else ''

    def rank_ids(self, numbers: list[int]) -> list[str]:
        pools = [self.rank_pool(n)[:self.limits.rank_opens] for n in numbers]
        return list(dict.fromkeys((pool[k] for k in range(self.limits.rank_opens) for pool in pools if k < len(pool))))

    def rank_unfit(self) -> list[str]:
        numbers = [n for n in range(1, len(self.items) + 1) if self.stated_fit(n) is None]
        mark = f'unfit#{self.version}#' + ','.join(map(str, numbers))
        if not numbers or mark in self.rank_marks or self.finished or (self.clock() > self.hunt_by()) or (not self.can_open()):
            return []
        self.rank_marks.add(mark)
        return self.open_unfit_rows(numbers)

    def open_unfit_rows(self, numbers):
        room = self.deep_room(False, -self.limits.item_reserve * len(set(numbers) & set(self.unheld_items())))
        ids = self.rank_ids(numbers)
        if not ids or room <= 0:
            self.trace.append({'kind': 'rank_open', 'where': 'any', 'items': numbers, 'ids': [], 'read': 0, 'room': room})
            return []
        read = self.fill_facts(ids[:room], self.finish_keep())
        self.trace.append({'kind': 'rank_open', 'where': 'any', 'items': numbers, 'ids': ids[:room], 'read': len(read), 'room': room})
        return read

    def unstated_need(self, ident: str, number: int) -> str | None:
        block = _fact_block(self.full.get(ident) or {}) or {}
        pointed = {need for _, need in self.refs}
        for owner, need in self.needs_now():
            if owner != number or need in pointed or need in self.ref_values or (self.price_limit(need) is not None):
                continue
            prop, _, value = need.partition(':')
            held = [str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))]
            if not held or not prop.strip() or (not value.strip()):
                continue
            if re.search(LIMIT_WORDS, value, re.I):
                if re.search('\\b\\d', value) and (not any((re.search('\\b\\d', v) for v in held))):
                    return need
                continue
            ways = [w for w in re.split('\\s+or\\s+', value.strip(), flags=re.I) if w.strip()]
            if not ways or any((re.search(OPEN_NOT, w, re.I) for w in ways)):
                continue
            if all((self.states_value(ident, prop, w) is False for w in ways)):
                return need
        return None

    def near_need(self, ident: str, number: int) -> tuple[str, str] | None:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        if not block:
            return None
        pointed = {need for _, need in self.refs}
        for owner, need in self.needs_now():
            if owner != number or need in pointed or need in self.ref_values or (self.price_limit(need) is not None):
                continue
            prop, _, value = need.partition(':')
            prop, value = (prop.strip(), value.strip())
            if not prop or not value or re.search(NEAR_CONDITION, value, re.I) or re.search(POINTING, value, re.I) or re.search(NEAR_LINKED, value, re.I) or re.search(NEAR_NEGATED, value, re.I) or re.search(FIT_CODE, value):
                continue
            named = {k: str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))}
            if value.lower() in NEAR_YES_NO:
                if not named and (not _near_holds(prop, _dump(record))):
                    near = [f'{k}={v}' for k, v in block.items() if set(_near_words(prop)) & set(_near_words(k))]
                    return (need, '; '.join(near[:2]) or 'no attribute or text names it')
                continue
            if not named:
                continue
            limit = bool(re.search('\\d', value)) and bool(re.search(LIMIT_WORDS, value, re.I) or re.search(NEAR_TAIL, value, re.I) or (re.match(NEAR_HEAD, value, re.I) and value.lower().startswith('nothing')))
            plain = re.sub(NEAR_TAIL, '', re.sub(NEAR_HEAD, '', value, flags=re.I), flags=re.I).strip()
            if limit:
                if not any((re.search('\\b\\d', v) for v in named.values())):
                    return (need, '; '.join((f'{k}={v}' for k, v in list(named.items())[:2])))
                continue
            ways = [w for w in re.split('\\s+or\\s+', plain, flags=re.I) if w.strip()]
            if not ways or any((re.search(OPEN_NOT, w, re.I) and (not re.fullmatch('[\\w\\s.&/-]+', w)) for w in ways)):
                continue
            if not any((_near_holds(w, str(v)) for w in ways for v in block.values())):
                return (need, '; '.join((f'{k}={v}' for k, v in list(named.items())[:2])))
        return None

    def near_states(self, ident: str, need: str) -> bool:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        if not block:
            return False
        prop, _, value = need.partition(':')
        prop, value = (prop.strip(), value.strip())
        named = {k: str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k))}
        if value.lower() in NEAR_YES_NO:
            return any((_near_holds(value, v) for v in named.values())) if named else _near_holds(prop, _dump(record))
        return self.value_stated(value, named, block)

    def value_stated(self, value, named, block):
        if bool(re.search('\\d', value)) and bool(re.search(LIMIT_WORDS, value, re.I) or re.search(NEAR_TAIL, value, re.I) or value.lower().startswith('nothing')):
            return any((re.search('\\b\\d', v) and _near_within(value, v) is not False for v in named.values()))
        plain = re.sub(NEAR_TAIL, '', re.sub(NEAR_HEAD, '', value, flags=re.I), flags=re.I).strip()
        ways = [w for w in re.split('\\s+or\\s+', plain, flags=re.I) if w.strip()]
        return any((_near_holds(w, str(v)) for w in ways for v in block.values()))

    def near_stating(self, number: int, need: str, cart: list[str], room: float | None) -> list[str]:
        names: list[str] = []
        for i in sorted(self.named_ids(number), key=lambda i: self.price_of(i) or 0.0):
            price = self.price_of(i)
            if i in cart or i not in self.full or (not self.buyable(i)) or (price is None):
                continue
            if room is not None and price > room + 1e-09:
                continue
            if self.near_states(i, need) and self.near_need(i, number) is None:
                names.append(f'{i} at {price:g}')
            if len(names) >= self.limits.near_names:
                break
        return names

    def near_open(self, number: int, need: str) -> list[str]:
        if self.finished or self.rushed() or (not self.can_open()):
            return []
        opened, pool = self.open_near_pool(number)
        self.trace.append({'kind': 'near_open', 'item': number, 'need': need, 'rows': len(pool), 'opened': opened, 'left': self.left()})
        return opened

    def open_near_pool(self, number):
        side = self.compare_room() if self.roles.get('compare') and self.compare_facts() is True else 1
        pool = self.rank_pool(number)[:self.limits.near_open_steps * max(1, side)]
        before = set(self.full)
        if pool:
            self.fill_facts(pool, self.finish_keep())
        opened = [i for i in pool if i in self.full and i not in before]
        return (opened, pool)

    def near_gap(self, ident: str) -> tuple[str, str] | None:
        number = self.item_number(ident) if ident in self.full else 0
        return self.near_need(ident, number) if number else None

    def near_lines(self, lines: list[str], where: str) -> dict[str, str]:
        held = {i: gap[0] for i in lines for gap in [self.near_gap(i)] if gap}
        mark = where + '#' + ','.join(sorted(held))
        if held and mark not in self.near_seen:
            self.near_seen.add(mark)
            self.trace.append({'kind': 'near_filter', 'where': where, 'held': held})
        return held

    def near_hold(self) -> str:
        if len(self.near_held) >= self.limits.near_holds or self.finished or self.left() <= self.tail() + self.limits.hold_keep:
            return ''
        cart = self.cart_ids()
        capped = isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool))
        each = self.brief.get('budget_scope') == 'each'
        for line in cart:
            number = self.item_number(line)
            if not number or line not in self.full:
                continue
            gap = self.near_need(line, number)
            if gap is None:
                continue
            need, says = gap
            mark = f'{self.version}#{line}#{need}'
            if mark in self.near_held:
                continue
            self.near_held.add(mark)
            names, opened = self.swap_names(line, number, cart, capped, each, need)
            self.trace.append({'kind': 'near_hold', 'line': line, 'item': number, 'need': need, 'says': says[:200], 'names': names})
            text = f'''Not checked out: the cart line {line}'s record does not state "{need}" in its own words; it says {says[:200]}. A different word, a neighbouring property or a bare "yes" under another key is another value, not this one.'''
            if opened:
                text += f' Aura opened {len(opened)} more listings of this shelf, cheapest first, to look for one that states it.'
            if names:
                return text + ' Listings already read whose own records state it: ' + ', '.join(names) + '. Swap the line for one of them that meets every other requirement, then check out.'
            return text + ' No listing read so far states it: search or open listings of this item whose records state it and swap the line for one that does; check out as it stands only if none can be found.'
        return ''

    def swap_names(self, line, number, cart, capped, each, need):
        qty = self.held_units(line) or self.items[number - 1].qty
        rest = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line))
        room = None if not capped else self.budget if each else (self.budget - rest) / max(1, qty)
        names = self.near_stating(number, need, cart, room)
        opened = [] if names else self.near_open(number, need)
        if opened:
            names = self.near_stating(number, need, cart, room)
        return (names, opened)

    def rank_unstated(self) -> list[str]:
        if self.brief.get('pick') == 'cheapest' or self.finished or self.clock() > self.hunt_by() or (not self.can_open()):
            return []
        needs, numbers = self.unstated_lines()
        if not numbers:
            return []
        return self.open_unstated(numbers, needs)

    def unstated_lines(self):
        numbers: list[int] = []
        needs: dict[str, str] = {}
        for line in self.cart_ids():
            number = self.item_number(line)
            mark = f'unstated#{self.version}#{number}'
            if not number or number in numbers or line not in self.full or (mark in self.rank_marks):
                continue
            need = self.unstated_need(line, number)
            if need is None or self.stated_fit(number) is not None:
                continue
            self.rank_marks.add(mark)
            numbers.append(number)
            needs[line] = need
        return (needs, numbers)

    def open_unstated(self, numbers, needs):
        room = self.deep_room(False)
        ids = self.rank_ids(numbers)
        read = self.fill_facts(ids[:room], self.finish_keep()) if ids and room > 0 else []
        self.trace.append({'kind': 'rank_open', 'where': 'unstated', 'items': numbers, 'lines': needs, 'ids': ids[:max(0, room)], 'read': len(read), 'room': room})
        if not read:
            return []
        return [f"Aura opened {len(read)} more listings of the same shelf (one step each) because a cart line's record does not state a requirement (" + '; '.join((f'{line}: "{need}"' for line, need in needs.items())) + '):'] + read + ['If one of them states every requirement of its item where the cart line does not, swap the line for it; otherwise check out again.']

    @_soft('')
    def below_cart(self, fresh: bool=False) -> str:
        cat_key = self.category_key()
        cart = self.cart_ids()
        room = self.left() - self.finish_keep() if fresh else CHEAPER_SHOWN
        if fresh and (room < 1 or self.clock() > self.hunt_by() or (not self.can_open())):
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
                shown = '; '.join((f'{i} at {self.price_of(i):g}' + self.row_name(i, title) + self.row_mark(i) for i in new[:room]))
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
        if room < 1 or self.clock() > self.hunt_by() or (not self.can_open()):
            return ''
        title = self.title_key()
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) else None
        parts = []
        for number in self.unheld_items() or list(range(1, len(self.items) + 1)):
            new = self.unopened_claims(number, cap)
            if new:
                shown = '; '.join((self.priced(i) + self.row_name(i, title) + self.row_mark(i) for i in new[:room]))
                parts.append(f'{len(new)} more listings for {self.items[number - 1].name}, not opened' + (f', the first {room} of them' if len(new) > room else '') + ': ' + shown)
        return 'Aura read on the searches that still had unread rows, one step a page. ' + ' | '.join(parts) + '. Open those whose own text may meet the requirements and buy one that fits; end without a purchase only when none does, by sending the ending call again.' if parts else ''

    def unopened_claims(self, number, cap):
        new = [i for i in self.seen_order if i in self.claim_rows and i not in self.claim_told and (i not in self.full) and self.buyable(i) and (self.item_number(i) == number) and (self.text_fit(i, number) is not False) and (cap is None or (self.price_of(i) or 0) <= cap)]
        if self.brief.get('pick') == 'cheapest':
            new.sort(key=self.price_rank)
        self.rank_claims(new, number)
        new = self.open_order(new, number)
        return new

class SearchHunt:

    def _state(self) -> None:
        self.hunts = 0
        self.hunt_stem: dict[tuple[int, tuple[str, ...]], str] = {}
        self.hunt_no_noun: set[int] = set()
        self.fit_hunted = False
        self.buy_hunted = False
        self.hunt_mark = ''
        self.hunt_tried: dict[int, set[str]] = {}
        self.changed_hunted: set[str] = set()
        self.dead_codes: set[str] = set()
        self.code_probed: set[str] = set()

    def change_cap(self, line: str, cover: _Cover, floor: float, above: float, room: int, half: int) -> int:
        number = self.item_number(line)
        size = cover.size or self.page_size(cover.tool)
        count = cover.count or 0
        if not number or not self.changed_item(number) or size <= 0 or (count <= 0):
            return half
        return self.cap_by_count(room, size, count, half, floor, above, line)

    def cap_by_count(self, room, size, count, half, floor, above, line):
        rows = max(1, room - 1) * size
        if rows >= count:
            return half
        lowered = max(int(floor) + 1, min(half, int(floor + (above - floor) * rows / count)))
        self.trace.append({'kind': 'change_cap', 'line': line, 'cap': above, 'count': count, 'rows': rows, 'limit': lowered, 'half': half})
        return lowered

    def hunt_words(self, number: int) -> tuple[str, list[str]]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        title = self.title_key()
        labels = [str(row.get(cat_key) or '') for row in self.rows.values() if self.owns(item, str(row.get(cat_key) or ''))] if cat_key else []
        names = self.names_of_item(title, cat_key, item)
        noun = self.noun_of_item(number, labels, item)
        if not names:
            return (noun, [])
        return self.rare_words(names, item, noun)

    def names_of_item(self, title, cat_key, item):
        names = [str(row.get(title) or '') for row in self.rows.values() if title and cat_key and self.owns(item, str(row.get(cat_key) or ''))]
        for record in self.full.values():
            if cat_key and self.owns(item, str(record.get(cat_key) or '')):
                names.append(' '.join((str(v) for v in (_fact_block(record) or {}).values() if isinstance(v, str) and len(v) <= HUNT_VALUE_CHARS)))
        return names

    def noun_of_item(self, number, labels, item):
        others = {w for n, other in enumerate(self.items, 1) if n != number for w in re.findall('[a-z]{4,}', ((other.shelf or '') + ' ' + other.name).lower())}
        label = max(labels, key=labels.count).lower() if labels else (item.shelf or item.name).lower()
        nouns = [w for w in re.findall('[a-z]{4,}', label) if w not in others]
        noun = '' if number in self.hunt_no_noun else max(nouns, key=len) if nouns else ''
        return noun

    def rare_words(self, names, item, noun):
        counts: dict[str, int] = {}
        for name in names:
            for word in {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", name)}:
                counts[word] = counts.get(word, 0) + 1
        own = _roots(item.shelf or '') | _roots(item.name)
        ceiling = max(2, int(len(names) * HUNT_COMMON))
        words = [w for w, n in counts.items() if 2 <= n <= ceiling and w != noun and _roots(w) and (not _roots(w) & own)]
        words.sort(key=lambda w: (-counts[w], w))
        return (noun, words)

    def query_limit(self, tool: str, field: str) -> int | None:
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field) or {}
        limit = spec.get('maxLength') if isinstance(spec, dict) else None
        return limit if isinstance(limit, int) and (not isinstance(limit, bool)) and (limit > 0) else None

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
        props = (self.schemas.get(name) or {}).get('properties') or {}
        notes = []
        for key, value in asked.items():
            now = sent.get(key)
            if isinstance(value, str) and isinstance(now, str) and (now != value) and value.startswith(now) and isinstance((props.get(key) or {}).get('maxLength'), int):
                notes.append(f"{key} takes at most {props[key]['maxLength']} characters, so this call ran with {now!r} (whole words kept); put the deciding words first and leave out the rest")
        return notes

    @_soft(None)
    @_part
    def probe_code(self, word: str) -> None:
        low = word.strip().lower()
        codes = [c.lower() for c in self.need_codes()]
        if low in self.code_probed or not any((low == c or _code_hit(low, c) or _code_hit(c, low) for c in codes)):
            return
        plan = self.value_template()
        if not plan or self.finished or len(self.code_probed) >= self.limits.code_probes or (self.left() <= self.tail() + self.limits.code_probe_keep):
            return
        return self.search_code_alone(plan, word, low)

    def search_code_alone(self, plan, word, low):
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: word.strip()}, self.schemas.get(tool), 'args', faults)
        if faults:
            return
        self.code_probed.add(low)
        reply = self.see(tool, args)
        if reply is None:
            return
        seen = reply.get('observation')
        rows = len(self.records_in(seen))
        if not rows and (not _failed(seen)):
            self.dead_codes.add(low)
        self.trace.append({'kind': 'code_probe', 'word': word.strip(), 'rows': rows, 'dead': low in self.dead_codes})

    def probe_needs(self) -> None:
        for code in self.need_codes():
            self.probe_code(code)

    def wants_all(self, same: list[tuple[list[str], str]]) -> tuple[bool, int, str]:
        counts: dict[str, int] = {}
        for _, mark in same:
            seen = self.read_calls.get(mark)
            told = self.told_count(self.read_args[mark][0], seen)
            if told is not None or self.shows_nothing(seen):
                counts[mark] = told or 0
        fewer, more, read = self.every_word_proof(same, counts)
        if more or not (fewer or read):
            return (False, 0, '')
        return (True, read, fewer or 'every row of its searches of several words holds each of the words')

    def every_word_proof(self, same, counts):
        fewer = more = ''
        for words, mark in same:
            for other, broad in same:
                if mark in counts and broad in counts and (set(other) < set(words)):
                    if counts[mark] < counts[broad]:
                        fewer = fewer or f'''"{' '.join(other)}" matched {counts[broad]} and "{' '.join(words)}" {counts[mark]}'''
                    elif counts[mark] > counts[broad]:
                        more = 'more'
        fold = lambda word: word[:-1] if len(word) > 3 and word.endswith('s') else word
        read = 0
        for words, mark in same:
            rows = [i for i, _ in self.records_in(self.read_calls.get(mark))]
            if len(words) >= 2 and rows and all(({fold(w) for w in _text_words(' '.join(words))} <= {fold(w) for w in _text_words(_dump(self.rows.get(i) or {}))} for i in rows)):
                read = max(read, len(words))
        return (fewer, more, read)

    @_soft('')
    def maker_misuse(self, name: str, args: dict[str, Any]) -> str:
        if name == self.roles.get('search'):
            return ''
        makers: set[str] = set()
        sellers: set[str] = set()
        for row in self.rows.values():
            for key, value in row.items():
                if not isinstance(value, str) or not value.strip():
                    continue
                if re.search(MAKER_KEY, str(key)):
                    makers.add(value.strip().lower())
                elif re.search(SELLER_KEY, str(key)):
                    sellers.add(value.strip().lower())
        return self.refuse_seller_as_maker(args, sellers, makers, name)

    def refuse_seller_as_maker(self, args, sellers, makers, name):
        for key, value in args.items():
            if isinstance(value, str) and re.search(MAKER_KEY, str(key)) and (value.strip().lower() in sellers - makers):
                self.trace.append({'kind': 'maker_refused', 'tool': name, 'arg': key, 'value': value[:40]})
                return f'''Not run (no step used): "{value}" is a shop that sells listings (a seller on the rows), and the argument {key} filters by maker or brand, which no row shows as "{value}"; such a filter lists none of that shop's listings. Search the shop's name with the search tool instead.'''
        return ''

    @_soft('')
    def same_view_page(self, name: str, args: dict[str, Any]) -> str:
        if not self.lists_by_id():
            return ''
        for turn in dict.fromkeys(k for k in ((self.shapes.get(name) or {}).get('next_arg'), self.page_args.get(name)) if k):
            if args.get(turn) in (None, '', 0, 1):
                continue
            rest = {k: v for k, v in args.items() if k != turn}
            first = self.known_page(name, rest)
            ids = [i for i, _ in self.records_in(first)] if first is not None else []
            if len(ids) < 3 or not self.next_page(name, rest, first):
                continue
            own = self.call_mark(name, rest)
            for mark, (tool, other) in list(self.read_args.items()):
                if tool != name or mark == own or other.get(turn) not in (None, '', 0, 1):
                    continue
                twin = self.known_page(name, other)
                if twin is None or [i for i, _ in self.records_in(twin)] != ids or self.told_count(name, twin) != self.told_count(name, first):
                    continue
                later = {**other, turn: args[turn]}
                page = self.known_page(name, later)
                if page is None:
                    continue
                if self.left() <= self.tail() + self.limits.last_page_keep or self.rushed():
                    return 'No step used. Similar initial results, later page unverified. Keep time for the ending.'
        return ''

    @_soft('')
    def known_result(self, name: str, args: dict[str, Any]) -> str:
        deep = self.deep_page_hold(name, args) or self.drop_word_hold(name, args)
        if deep:
            return deep
        seen = self.known_page(name, args)
        mark = self.call_mark(name, args)
        if seen is not None:
            at, note = self.read_before_note(mark, name, args)
            self.trace.append({'kind': 'known_result', 'step': at})
            return f'Not run (no step used): this same search was read at step {at} and nothing has changed since. It showed:\n' + self.show(seen) + self.held_pages(name, args, seen) + note
        twin = self.same_view_page(name, args)
        if twin:
            return twin
        plan = self.value_template()
        field = plan[2] if plan and plan[0] == name else None
        text = args.get(field) if field else None
        if not isinstance(text, str) or not text.split():
            return ''
        empty, same, words = self.same_searches(text, name, args, field)
        if not empty:
            return ''
        return self.empty_narrower(same, empty, words)

    @_soft('')
    def drop_word_hold(self, name: str, args: dict[str, Any]) -> str:
        plan = self.value_template()
        text = args.get(plan[2]) if plan and name == plan[0] else None
        if not isinstance(text, str) or not any(item.dropped for item in self.items):
            return ''
        kept: set[str] = set()
        gone: list[str] = []
        for item in self.items:
            kept.update(_value_tokens(item.name + ' ' + (item.shelf or '')))
            gone += list(item.dropped)
        for _, need in self.needs_now():
            kept.update(_value_tokens(need.partition(':')[2]))
        stale = [w for w in dict.fromkeys(_value_tokens(text)) if w not in kept and any(w in _value_tokens(n.partition(':')[2]) for n in gone)]
        held = self.__dict__.setdefault('drop_held', set())
        key = ' '.join(_value_tokens(text))
        if not stale or key in held:
            return ''
        held.add(key)
        why = '; '.join(n for n in dict.fromkeys(gone) if any(w in _value_tokens(n.partition(':')[2]) for w in stale))
        self.trace.append({'kind': 'drop_word_held', 'query': text[:60], 'words': stale[:3]})
        return (f'Not run (no step used): "{" ".join(stale)}" in this search belongs to a requirement the shopper dropped ({why}). '
                'Search again without it: the dropped value no longer narrows the pick, and the right listing (the cheapest one that '
                'meets the requirements still in force) may carry another value.')

    def deep_page_hold(self, name: str, args: dict[str, Any]) -> str:
        turn = (self.shapes.get(name) or {}).get('next_arg') or self.page_args.get(name)
        if not turn or args.get(turn) in (None, '', 0, 1):
            return ''
        key = self.call_mark(name, {k: v for k, v in args.items() if k != turn})
        first = self.read_calls.get(key)
        page = self.paging(name, first) if first is not None else None
        held = self.__dict__.setdefault('deep_held', set())
        if not page or page[1] <= 0 or key in held or self.store_reach(name, first) or not self.lists_by_id():
            return ''
        pages = -(-page[0] // page[1])
        if pages <= max(NARROW_PAGES, self.max_steps // 3):
            return ''
        held.add(key)
        self.trace.append({'kind': 'deep_page_held', 'tool': name, 'count': page[0], 'pages': pages})
        return f'Not run (no step used): this search counts {page[0]} matches at {page[1]} a page, so reading it takes {pages} steps of the {self.max_steps} this task allows, and its later pages are not its best fits. Narrow it instead: put a word of a required value (or a brand or shop) next to the product word so the search counts far fewer, then read that search to its end. Send this page call again only when no narrower search is possible.'

    def read_before_note(self, mark, name, args):
        at = self.read_at[mark][1]
        turn = (self.shapes.get(name) or {}).get('next_arg') or self.page_args.get(name)
        key = self.call_mark(name, {k: v for k, v in args.items() if k != turn})
        cover = next((c for c in self.coverage() if c.mark == key), None)
        note = ''
        if cover is not None and cover.count is not None:
            note = f'\n[Aura] rows read of this search: {cover.known} of {cover.count}' + (f'; its first unread page: {_dump(cover.next)}' if cover.next is not None else '') + '.'
        return (at, note)

    def same_searches(self, text, name, args, field):
        words = text.lower().split()
        rest = self.call_mark(name, {k: v for k, v in args.items() if k != field})
        same = [(a[field].lower().split(), m) for m, (tool, a) in self.read_args.items() if tool == name and isinstance(a.get(field), str) and a[field].split() and (self.read_at.get(m, (None, 0))[0] == self.version) and (self.call_mark(name, {k: v for k, v in a.items() if k != field}) == rest)]
        empty = [(other, m) for other, m in same if other != words and self.shows_nothing(self.read_calls.get(m))]
        return (empty, same, words)

    def empty_narrower(self, same, empty, words):
        every, read, proof = self.wants_all(same)
        shown = [max(map(len, other)) for other, m in same if self.records_in(self.read_calls.get(m))]
        for other, m in empty if every and shown else []:
            if max(map(len, other)) < min(shown):
                continue
            if words[:len(other)] == other or (len(other) <= read and len(words) <= read and (set(other) <= set(words))):
                self.trace.append({'kind': 'known_result', 'step': self.read_at[m][1], 'empty': ' '.join(other)})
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
        return ({**args, plan[2]: ' '.join(rest)}, note)

    def dead_words(self, text):
        bare = lambda word: word.strip('.,;:()[]')
        words = text.split()
        named = [w for w in words if re.fullmatch(FIT_CODE, bare(w), re.I)]
        for word in named:
            self.probe_code(bare(word))
        gone = [w for w in named if bare(w).lower() in self.dead_codes]
        rest = [w for w in words if w not in gone and (not re.match(CODE_FRAME, w.lower().strip('.,;:')))]
        return (gone, rest)

    @_soft(0)
    def seen_prefix(self, tool: str, field: str, stem: str, word: str) -> int:
        title = self.title_key()
        low = word.lower()
        return sum((1 for i in self.listed_by(tool, field, stem) if title and low in {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", str((self.rows.get(i) or {}).get(title) or ''))}))

    def hunt_by(self) -> float:
        return self.limits.hunt_after_refusal if self.refused_at >= 0 else self.limits.hunt_by

    @_soft('')
    def hunt_cheaper(self) -> str:
        cart = self.cart_ids()
        mark = self.state_mark() + _dump(sorted(((i, self.price_of(i)) for i in cart), key=str))
        changed = [n for n in range(1, len(self.items) + 1) if self.changed_item(n) and self.change_key(n) not in self.changed_hunted]
        if self.brief.get('pick') != 'cheapest' or (self.hunts >= self.limits.hunt_rounds + (1 if self.refused_at >= 0 else 0) and (not changed)) or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > self.hunt_by():
            return ''
        tool, base, field = plan
        room = min(self.limits.hunt_steps, self.left() - self.tail() - self.limits.hunt_keep - 2 * len(self.items))
        numbers = list(range(1, len(self.items) + 1))
        if (room < 3 or self.hunts >= self.limits.hunt_rounds + (1 if self.refused_at >= 0 else 0)) and changed:
            room, numbers = (self.change_room(), changed)
            self.trace.append({'kind': 'change_room', 'items': changed, 'room': room, 'left': self.left()})
            if room < 1:
                return ''
        elif room < 3:
            return ''
        self.changed_hunted.update((self.change_key(n) for n in changed))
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
        self.trace.append({'kind': 'hunt', 'steps': spent, 'new_rows': fresh_total, 'cart': cart})
        if spent:
            self.wider_held = True
        return f'Aura ran {spent} more searches for the lowest price, one step each, and they showed {fresh_total} more rows.' if spent else ''

    def changed_item(self, number: int) -> bool:
        return bool(self.items[number - 1].dropped)

    def change_key(self, number: int) -> str:
        return f'{number}#' + '|'.join(sorted(self.items[number - 1].dropped))

    def change_room(self) -> int:
        return max(0, min(self.limits.hunt_steps, self.left() - self.finish_keep() - self.limits.open_keep))

    def hunt_open(self, hunt: _Hunt) -> bool:
        return hunt.spent < hunt.room and (not hunt.refused) and (not self.finished) and (self.clock() <= self.hunt_by() + self.limits.hunt_grace)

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
        walked: set[str] = set()
        nexts: list[Any] = []
        dry = fresh = 0
        while args and (not self.finished) and (self.clock() <= self.hunt_by() + self.limits.hunt_grace):
            mark = self.call_mark(hunt.tool, args)
            if mark in walked or (pages and len(walked) >= pages):
                break
            walked.add(mark)
            if mark in self.read_calls:
                seen, new = (self.read_calls[mark], self.limits.hunt_page_new)
            elif hunt.spent >= hunt.room:
                break
            else:
                before = self.rows_of_item(hunt.number)
                reply = self.act(hunt.tool, args)
                hunt.spent += 1
                fresh += 1
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(hunt.tool, seen)
                new = self.rows_of_item(hunt.number) - before
                hunt.gained += new
                if jump and len(walked) == 1 and _failed(seen):
                    self.jump_bad.add(hunt.tool)
                    self.trace.append({'kind': 'jump_refused', 'tool': hunt.tool})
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
        faults: list[str] = []
        args = _shape({**hunt.base, hunt.field: query}, self.schemas.get(hunt.tool), 'args', faults)
        hunt.refused = hunt.refused or bool(faults)
        return (args, faults, low, whole)

    def holds_values(self, holds, hunt, low):
        valued = holds and bool(hunt.values) and all((any((form.lower() in low for form in [value] + hunt.forms.get(value, []))) for value in hunt.values))
        return valued

    def note_page_rows(self, seen, found, valued, hunt):
        rows = self.records_in(seen)
        found = found or bool(rows)
        if valued:
            self.value_rows.update((i for i, _ in rows))
        page = self.paging(hunt.tool, seen)
        return (found, page)

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        hunt = _Hunt(number, tool, base, field, room, [value for value, _ in self.value_words(number)], self.value_forms(number), self.hunt_tried.setdefault(number, set()))
        if self.store_mode == 'single':
            self.hunt_single_words(number, hunt)
            return (hunt.spent, hunt.gained)
        if hunt.values and self.changed_item(number):
            self.change_reads(hunt)
        noun, _ = self.hunt_words(number)
        if not hunt.values and noun and self.changed_item(number):
            if self.hunt_open(hunt):
                self.read_through(hunt, noun, holds=False, deep=True)
            self.trace.append({'kind': 'changed_hunt', 'item': number, 'steps': hunt.spent, 'new_rows': hunt.gained, 'store': self.store_mode})
            return (hunt.spent, hunt.gained)
        main = self.hunt_main(hunt, noun)
        if main is not None:
            self.hunt_from_stem(main, tool, field, hunt)
        return (hunt.spent, hunt.gained)

    def hunt_single_words(self, number, hunt):
        words = self.single_words(number)
        bare = not words and self.changed_item(number)
        for word in words or ([self.hunt_words(number)[0]] if bare else []):
            if not self.hunt_open(hunt):
                break
            if word and word.lower() not in hunt.tried:
                self.read_through(hunt, word, holds=False, deep=bare)
        if bare:
            self.trace.append({'kind': 'changed_hunt', 'item': number, 'steps': hunt.spent, 'new_rows': hunt.gained})

    def hunt_from_stem(self, main, tool, field, hunt):
        stem, noun = main
        alone = [q for q in dict.fromkeys((self.fit_query(tool, field, [value, noun], [noun]) for value in (hunt.values if len(hunt.values) >= 2 else []))) if q and q.lower() not in hunt.tried]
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
            if cover.tool != hunt.tool or cover.next is None or cover.unread() <= 0 or (not isinstance(query, str)):
                continue
            if set(cover.args) != set(hunt.base) | {hunt.field} or any((cover.args.get(k) != v for k, v in hunt.base.items())):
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
            self.trace.append({'kind': 'change_reads', 'item': hunt.number, 'queries': [c.args[hunt.field] for c in covers[:self.limits.change_reads]], 'steps': hunt.spent - before})

    def hunt_main(self, hunt: _Hunt, noun: str) -> tuple[str, str] | None:
        key = (hunt.number, tuple(hunt.values))
        stem = self.hunt_stem.get(key)
        if stem is not None:
            if stem:
                self.read_through(hunt, stem, deep=True)
            return (stem, noun)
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
        return (stem, noun)

    def hunt_spellings(self, hunt: _Hunt, stem: str, noun: str, alone: list[str]) -> None:
        values, forms = (hunt.values, hunt.forms)
        tail = [noun] if noun and (not stem or noun.lower() in stem.lower().split()) else []
        fit = lambda parts: self.fit_query(hunt.tool, hunt.field, parts + tail, tail)
        loose, spelled = self.spelled_queries(fit, values, forms, hunt)
        skip = {q.lower() for q in alone}
        for query, holds in [(q, True) for q in list(dict.fromkeys((q for q in spelled if q)))[:self.limits.hunt_forms]] + [(q, False) for q in dict.fromkeys((q for q in loose if q))]:
            if not self.hunt_open(hunt):
                break
            if query.lower() not in hunt.tried and query.lower() not in skip:
                self.read_through(hunt, query, holds=holds)

    def spelled_queries(self, fit, values, forms, hunt):
        spelled = [fit(values[:at] + [form] + values[at + 1:]) for at, value in enumerate(values) for form in forms.get(value, [])]
        floors = self.floor_values(hunt.number)
        rest = [v for v in values if v not in floors]
        loose = [fit([(forms.get(v) or [v])[0] for v in rest]), fit(rest)] if rest and len(rest) < len(values) else []
        return (loose, spelled)

    def hunt_values(self, hunt: _Hunt, alone: list[str]) -> None:
        for first_page in (True, False):
            for query in alone if first_page else sorted(alone, key=lambda q: hunt.counts.get(q.lower(), 0)):
                if not self.hunt_open(hunt):
                    break
                if first_page or hunt.counts.get(query.lower()) is not None or query.lower() not in hunt.tried:
                    self.read_through(hunt, query, self.limits.enum_rows, pages=1 if first_page else 0)

    def hunt_by_words(self, hunt: _Hunt, stem: str, noun: str) -> None:
        tool, field = (hunt.tool, hunt.field)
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
        again = 0 if any((v.lower() not in stem.lower() and v.lower() in query.lower() for v in hunt.values)) else again
        lead = min((again - 1) // size, max(0, -(-len(self.listed_by(tool, field, stem)) // size) - 1)) if again > 0 else 0
        return (lead, size)

    @_soft(None)
    def count_probe(self, hunt: _Hunt, stem: str, noun: str, parts: list[str]) -> None:
        reach = self.order_reach
        count = hunt.counts.get(stem.lower()) if stem else None
        if not self.id_ordered() or not reach or count is None or (count <= reach):
            return
        title = self.title_key()
        if not title:
            return
        item = self.items[hunt.number - 1]
        fit = self.rows_known_to_fit(hunt)
        words_of = lambda i: {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", str((self.rows.get(i) or self.full.get(i) or {}).get(title) or ''))}
        have = set(stem.lower().split()) | {w for p in parts for w in p.lower().split()}
        own = _roots(item.shelf or '') | _roots(item.name)
        tally: dict[str, int] = {}
        for ident in fit:
            for word in words_of(ident):
                if word not in have and _roots(word) and (not _roots(word) & own):
                    tally[word] = tally.get(word, 0) + 1
        listed = self.listed_by(hunt.tool, hunt.field, stem)
        common = {w: sum((1 for i in listed if w in words_of(i))) for w in tally}
        ranked = [w for w in sorted(tally, key=lambda w: (-tally[w], common[w], w)) if not listed or common[w] < len(listed)]
        self.probe_counts(ranked, hunt, parts, reach, stem, count, fit)

    def rows_known_to_fit(self, hunt):
        cart = set(self.cart_ids())
        tokens = [set(_value_tokens(v)) for v in hunt.values]
        text = lambda i: _text_words(_dump(self.full.get(i) or self.rows.get(i) or {}))
        fit = [i for i in self.item_ids(hunt.number) if (i in cart or (i in self.full and all((t <= text(i) for t in tokens if t)))) and self.text_fit(i, hunt.number) is not False]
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
            self.trace.append({'kind': 'count_probe', 'item': hunt.number, 'stem': stem, 'count': count, 'reach': reach, 'query': query, 'got': got, 'fits': fits, 'rows': len(fit)})
            if fits:
                self.read_through(hunt, query, pages=self.limits.count_pages, deep=True)
                break

    @_soft('')
    def hunt_at_checkout(self, why: str) -> str:
        if self.buy_hunted or self.finished or self.rushed() or (self.left() <= self.finish_keep() + self.limits.hunt_keep):
            return ''
        read = self.hunt_anew(why)
        if not read:
            return ''
        return '\nAura searched further for listings that fit and opened these (their attributes):\n' + '\n'.join(read)

    def hunt_anew(self, why):
        self.buy_hunted = True
        was, self.fit_hunted = (self.fit_hunted, False)
        had, rows = (set(self.full), set(self.rows))
        read = self.hunt_fits()
        self.fit_hunted = was
        opened = [i for i in self.full if i not in had]
        self.trace.append({'kind': 'checkout_hunt', 'why': why, 'opened': opened, 'rows': len(set(self.rows) - rows), 'left': self.left()})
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
                if spent >= room or used >= share or self.finished or (self.clock() > self.limits.hunt_by + self.limits.hunt_grace):
                    break
                faults: list[str] = []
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
                    seen = reply.get('observation')
                if query in alone:
                    more, alive = self.read_on(tool, args, seen, lambda n: spent + n < room and used + n < share + self.limits.fit_deep, self.limits.fit_deep - 1)
                    spent += more
                    used += more
                    if not alive:
                        return []
        return self.open_best_rows(numbers, cat_key, wanted, keep, paged, spent)

    def items_to_hunt(self):
        cat_key = self.category_key()
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.cart_ids() if (self.held_units(i) or 0) > 0] if cat_key else []
        numbers = [n for n, item in enumerate(self.items, 1) if not any((self.owns(item, label) for label in held))] or list(range(1, len(self.items) + 1))
        wanted = {number: {w for value, _ in self.value_words(number) for w in _value_tokens(value)} for number in numbers}
        return (cat_key, numbers, wanted)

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
        if noun and (not [q for q in alone if q]):
            alone = [noun]
        return (alone, tries)

    def open_best_rows(self, numbers, cat_key, wanted, keep, paged, spent):
        picks: list[str] = []
        for number in numbers:
            item = self.items[number - 1]
            pool = [i for i in self.seen_order if i not in self.full and self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))]
            cap = self.budget if isinstance(self.budget, (int, float)) else None
            pool = [i for i in pool if cap is None or (self.price_of(i) or 0) <= cap]
            words = wanted.get(number) or set()
            pool.sort(key=lambda i: (-len(words & _text_words(_dump(self.rows.get(i) or {}))), self.price_rank(i)))
            hits = self.value_hits()
            if hits:
                pool.sort(key=lambda i: -hits.get(i, 0))
            picks += self.without_misfits(pool, number)[:self.limits.hunt_fit_opens]
        read: list[str] = []
        for start in range(0, len(picks), self.limits.hunt_fit_opens):
            if self.clock() > self.limits.hunt_by + self.limits.hunt_grace:
                break
            read += self.fill_facts(picks[start:start + self.limits.hunt_fit_opens], keep)
        self.trace.append({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return read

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
        if not shape or not shape.get('count') or shape.get('next') is None or (observation.get(shape['next']) is not None):
            return ''
        rows = observation.get(shape['rows'])
        count = observation.get(shape['count'])
        if not isinstance(rows, list) or not isinstance(count, int) or count <= len(rows):
            return ''
        return self.reread_first_page(numeric, props, args, name, shape, rows, observation)

    def page_number_args(self, name, args):
        props = (self.schemas.get(name) or {}).get('properties') or {}
        numeric = [k for k, v in args.items() if isinstance(v, int) and (not isinstance(v, bool)) and (k in props) and (v > (props[k].get('minimum') if isinstance(props[k].get('minimum'), int) else 1))]
        return (numeric, props)

    def reread_first_page(self, numeric, props, args, name, shape, rows, observation):
        key = numeric[0]
        low = props[key].get('minimum') if isinstance(props[key].get('minimum'), int) else 1
        faults: list[str] = []
        call = _shape({**args, key: low}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        reply = self.see(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        new = seen.get(shape['rows']) if isinstance(seen, dict) else None
        if not isinstance(new, list) or len(new) < len(rows) or {i for i, _ in self.records_in(seen)} & {i for i, _ in self.records_in(observation)}:
            return ''
        self.page_args[name] = key
        self.trace.append({'kind': 'page_arg', 'tool': name, 'arg': key})
        return f'\n[Aura] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen)

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        key = self.page_args.get(name)
        if not key or not fresh or (not isinstance(args.get(key), int)):
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        low = props.get(key, {}).get('minimum') if isinstance(props.get(key, {}).get('minimum'), int) else 1
        return {**args, key: low}

    @_soft('')
    @_part
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not plan or plan[0] != name or self.left() <= self.tail() + self.limits.short_keep or self.finished or (not isinstance(observation, dict)):
            return ''
        field = plan[2]
        text = args.get(field)
        if not isinstance(text, str) or self.records_in(observation) or len(text.split()) < 3:
            return ''
        for value in observation.values():
            if isinstance(value, (list, str)) and value or (isinstance(value, (int, float)) and (not isinstance(value, bool)) and (value > 0)):
                return ''
        short = ' '.join([w for w in text.split() if not _codes(w)][:2])
        if not short:
            return ''
        return self.search_shortened(field, args, short, name, text)

    def search_shortened(self, field, args, short, name, text):
        faults: list[str] = []
        call = _shape({k: v for k, v in {**args, field: short}.items() if isinstance(v, bool) or not isinstance(v, int)}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        seen = self.known_page(name, call)
        if seen is not None:
            self.trace.append({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen)), 'known': True})
            return f'\n[Aura] Nothing has all those words; the same search with {short!r} was read before (no step used) and showed:\n' + self.show(seen)
        reply = self.see(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.trace.append({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen))})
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
        shown: list[str] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - self.limits.open_later * len(self.items) - self.limits.hunt_keep // 2
        for number in self.parts_order():
            item = self.items[number - 1]
            shown += self.parts_note(number)
            edge_seen: tuple[dict[str, Any], Any] | None = None
            edges, noun, tries, wanted = self.opening_queries(item, tool, field)
            if self.store_mode == 'single':
                moved = self.single_moves(number, tool, base, field, stop_at, wanted)
                self.stated_read.add(number)
                shown += moved
                tries = [] if self.rows_of_item(number) else [noun]
            for query in tries:
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished or self.step >= stop_at:
                    break
                reply = self.see(tool, args)
                if reply is None:
                    return '\n'.join(shown)
                seen = reply.get('observation')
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
                        edge_seen = (args, seen)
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
                    shown += self.edge_pages(tool, edge_seen, seen, edges[0], number, stop_at)[0] if edges and edge_seen and (query == noun) else []
        self.widen_opening(stop_at)
        return self.opening_report(shown)

    def opening_queries(self, item, tool, field):
        wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
        stated = wanted
        wanted = [w for w in wanted if w and len(w.split()) <= 3 and (not re.search(OPEN_NOT, w, re.I)) and (w.lower() not in self.dead_codes)]
        edges = [] if wanted else self.edge_values(stated)
        noun = item.name
        sorts = [v for n, v in self.sort_values if 0 < n <= len(self.items) and self.items[n - 1] is item and not _roots(v) <= _roots(item.name)]
        lead = (wanted or edges)[:2] if edges else (sorts + wanted)[:2]
        lead = [v for at, v in enumerate(lead) if _words(v) not in [_words(x) for x in lead[:at]]]
        tries = list(dict.fromkeys(([self.lead_query(tool, field, lead, noun)] if lead else []) + [noun]))
        return (edges, noun, tries, wanted)

    def lead_query(self, tool: str, field: str, lead: list[str], noun: str) -> str:
        limit = self.query_limit(tool, field)
        whole = ' '.join(lead + [noun])
        if limit is None or len(whole) <= limit:
            return whole
        part = re.split('\\s*(?:,|&|\\band\\b|\\bor\\b)\\s*', noun, flags=re.I)[0].strip() or noun
        words = part.split()
        for form in dict.fromkeys([part, ' '.join(words[-2:]), words[-1] if words else '', '']):
            query = ' '.join(lead + ([form] if form else []))
            if form != noun and len(query) <= limit:
                self.trace.append({'kind': 'name_cut', 'name': noun, 'query': query, 'limit': limit})
                return query
        return self.fit_query(tool, field, lead + [noun], lead) or noun

    def widen_opening(self, stop_at):
        if self.rows and self.roles.get('ask') and (self.msgs_free() > 0):
            start = self.step
            found = [n for n in range(1, len(self.items) + 1) if self.rows_of_item(n)]
            while self.step - start < self.max_steps // self.limits.open_share and self.step < stop_at and (not self.finished):
                if min((self.records_of_item(n) for n in found), default=self.limits.open_each) >= self.limits.open_each:
                    break
                had = len(self.full)
                self.widen()
                if len(self.full) == had:
                    break

    def opening_report(self, shown):
        self.env.gap = self.limits.env_gap
        shown += self.code_rows()
        self.trace.append({'kind': 'first_moves', 'rows': len(self.rows), 'opened': len(self.full)})
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join(shown + ([proof] if proof else []))

    def edge_values(self, values: list[str]) -> list[str]:
        out: list[str] = []
        for value in values:
            edge = re.fullmatch(EDGE, value.strip(), re.I) or re.fullmatch(EDGE_AFTER, value.strip(), re.I)
            if edge and edge.group(1).strip().lower() not in self.dead_codes and (edge.group(1).strip() not in out):
                out.append(edge.group(1).strip())
        lone = bool(out) and len(re.match('[\\d.,]*', out[0]).group(0)) < 2
        wide = [m.group(0) for value in values if re.search(LIMIT_WORDS, value, re.I) for m in [re.search('\\d[\\d.,]*', value)] if m and len(m.group(0)) >= 2 and m.group(0) not in self.dead_codes] if lone else []
        return wide[:1] if wide else out[:1]

    @_soft(lambda: ([], True))
    def edge_pages(self, tool: str, edge: tuple[dict[str, Any], Any] | None, plain: Any, value: str, number: int, stop_at: int) -> tuple[list[str], bool]:
        tokens = set(_value_tokens(value))
        if not edge or not tokens:
            return ([], True)
        args, seen = edge
        states = lambda page: sum((1 for _, record in self.records_in(page) if tokens <= _text_words(_dump(record))))
        floor, first = (states(plain), states(seen))
        if first <= floor:
            self.trace.append({'kind': 'edge_pages', 'item': number, 'value': value, 'edge': first, 'noun': floor, 'pages': 0})
            return ([], True)
        budget = self.edge_budget(number)
        had = set(self.rows)
        took = 0
        held: list[int] = []
        walked = {_dump(args)}
        while took < budget and (not self.finished) and (self.step < stop_at):
            call = self.next_page(tool, args, seen)
            if call is None:
                break
            mark = _dump(call)
            if mark in walked:
                self.trace.append({'kind': 'edge_loop', 'item': number, 'pages': len(walked)})
                break
            walked.add(mark)
            page = self.known_page(tool, call)
            if page is None:
                reply = self.see(tool, call)
                if reply is None:
                    break
                page = reply.get('observation')
                took += 1
            args, seen = (call, page)
            held.append(states(seen))
            if held[-1] <= floor:
                break
        fresh = [i for i in self.seen_order if i not in had and self.item_number(i) == number]
        self.trace.append({'kind': 'edge_pages', 'item': number, 'value': value, 'edge': first, 'noun': floor, 'pages': took, 'stating': held, 'rows': len(fresh), 'budget': budget})
        if not took:
            return ([], True)
        return self.edge_line(fresh, took, value, budget)

    def edge_budget(self, number):
        cheapest = self.brief.get('pick') == 'cheapest' or bool(self.need_codes(number))
        budget = 1 + (min(self.limits.early_pages, self.max_steps // self.limits.early_share // max(1, len(self.items))) if cheapest else 0)
        return budget

    def edge_line(self, fresh, took, value, budget):
        title = self.title_key()
        priced = sorted((i for i in fresh if self.buyable(i) and self.price_of(i) is not None), key=lambda i: self.price_of(i) or 0.0)
        low = '; '.join((f"{i} at {self.price_of(i):g} ({str((self.rows.get(i) or {}).get(title) or '')[:60]})" for i in priced[:EARLY_SHOWN]))
        line = f'[Aura] read {took} more pages of the search with the value {value!r} (one step each; its rows state the value more often than the plain search): {len(fresh)} more rows of this item' + (f'; the lowest-priced of them: {low}' if low else '') + '. Their attributes are not read yet.'
        return ([line], took < budget)

    def parts_order(self) -> list[int]:
        numbers = list(range(1, len(self.items) + 1))
        mains = {main for _, main in self.bound}
        parts = {part for part, _ in self.bound}
        order = sorted(numbers, key=lambda n: 0 if n in parts and n not in mains else 1)
        if order != numbers:
            self.trace.append({'kind': 'parts_first', 'order': order})
        return order

    def part_series(self, main: int) -> list[tuple[str, int]]:
        index = self.fit_index()
        tallies: list[dict[str, int]] = []
        for part in [p for p, m in self.bound if m == main]:
            tally = self.series_tally(part, index)
            if tally:
                tallies.append(tally)
        if not tallies or len(set().union(*tallies)) > LINK_FAMILIES:
            return []
        common = set(tallies[0]).intersection(*tallies[1:])
        return sorted(((c, min((t[c] for t in tallies))) for c in common), key=lambda kv: (-kv[1], kv[0]))

    def series_tally(self, part, index):
        rows = [i for i in self.item_ids(part) if self.buyable(i) and self.text_fit(i, part) is not False]
        fam = {i: set((index['marks'].get(i) or {}).get('fam') or []) for i in rows}
        own = any(fam.values())
        tally: dict[str, int] = {}
        for ident in rows:
            for code in fam[ident] if own else {c.upper() for c in self.fit_set(ident, index)}:
                tally[code] = tally.get(code, 0) + 1
        if own and len(tally) > LINK_FAMILIES:
            keep = _stem_families(list(fam.values()))
            tally = {code: n for code, n in tally.items() if code in keep}
        return tally

    @_soft(list)
    def parts_note(self, number: int) -> list[str]:
        if number not in {main for _, main in self.bound} or not self.bound:
            return []
        series = self.part_series(number)[:self.limits.parts_series]
        parts = [p for p, m in self.bound if m == number]
        self.trace.append({'kind': 'parts_series', 'main': number, 'parts': parts, 'series': series})
        if not series:
            return []
        names = ' and '.join((self.items[p - 1].name for p in parts))
        said = ', '.join((f"{code} ({n} row{('s' if n != 1 else '')})" for code, n in series))
        return [f'[Aura] The {names} rows read so far that are in stock and not ruled out by their own text belong to these series: {said}. Choose the {self.items[number - 1].name} among those that take one of these series (its page names the series or models it takes), so its parts exist.']

    @_part
    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        call = self.next_page(tool, args, seen)
        if call is None or self.rows_of_item(number) >= self.limits.open_each or self.finished or (self.step >= stop_at):
            return []
        reply = self.see(tool, call)
        if reply is None:
            return []
        return ['next page: ' + self.show(reply.get('observation'))]

    @_soft(list)
    def early_pages(self, tool: str, args: dict[str, Any], query: str, number: int, stop_at: int) -> list[str]:
        if self.brief.get('pick') != 'cheapest' and (not self.need_codes(number)):
            return []
        if self.refs and self.max_steps - self.max_steps // self.limits.early_share < self.limits.follow_plan + self.limits.follow_min:
            return []
        seen = self.read_calls.get(self.call_mark(tool, args))
        if seen is None:
            return []
        room = min(self.limits.early_pages, self.max_steps // self.limits.early_share // max(1, len(self.items)))
        budget, page = (self.step_reach(tool, seen), self.paging(tool, seen))
        if budget and page and page[0] > budget:
            self.trace.append({'kind': 'early_pages_skipped', 'item': number, 'count': page[0], 'budget': budget})
            return []
        had = set(self.rows)
        read, _ = self.read_on(tool, args, seen, lambda n: n < room and self.step < stop_at)
        fresh = [i for i in self.seen_order if i not in had and self.item_number(i) == number and self.buyable(i) and (self.price_of(i) is not None)]
        self.trace.append({'kind': 'early_pages', 'item': number, 'pages': read, 'rows': len(fresh)})
        if not read or not fresh:
            return []
        return self.early_rows_line(fresh, read, query)

    def early_rows_line(self, fresh, read, query):
        title = self.title_key()
        fresh.sort(key=lambda i: self.price_of(i))
        low = '; '.join((f"{i} at {self.price_of(i):g} ({str((self.rows.get(i) or {}).get(title) or '')[:60]})" for i in fresh[:EARLY_SHOWN]))
        return [f'[Aura] read {read} more pages of "{query}" (one step each): {len(fresh)} more rows of this item; the lowest-priced of them: {low}. Their attributes are not read yet.']

    def code_rows(self) -> list[str]:
        out = []
        for number, item in enumerate(self.items, 1):
            codes = self.need_codes(number)
            if not codes:
                continue
            mine = [i for i in self.seen_order if self.item_number(i) == number]
            rows = sorted((i for i in mine if self.text_fit(i, number)), key=self.price_rank)
            others = sum((1 for i in mine if self.text_fit(i, number) is False))
            named = ', '.join((self.priced(i) for i in rows[:8])) or 'none yet'
            out.append(f"[Aura] {item.name}: rows whose own text says they fit {', '.join(codes)}: {named}; {others} rows state another fit.")
        return out

    @_part
    def widen(self) -> None:
        tool = self.roles.get('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])) or self.compare_bare():
            self.widen_singly()
            return
        if self.left() <= self.limits.widen_keep:
            return
        picks = self.compare_picks(props, target)
        if len(picks) < 2:
            self.fill_facts(picks, self.limits.widen_keep)
            return
        faults: list[str] = []
        args = _shape({target: picks}, schema, 'args', faults)
        if faults:
            return
        before = len(self.full)
        reply = self.see(tool, args, True)
        if reply is not None:
            rows = self.note_compared(reply, tool, picks)
            self.trace.append({'kind': 'widen', 'ids': picks, 'opened': len(self.full) - before})
            if rows and self.facts_from.get(tool) is False:
                self.widen_singly()
                return
            if len(self.full) == before and len(picks) > 2 and (self.left() > self.limits.widen_keep):
                faults = []
                args = _shape({target: picks[:2]}, schema, 'args', faults)
                if not faults:
                    reply = self.see(tool, args)
                    if reply is not None:
                        self.compare_ok = max(self.compare_ok, len(self.records_in(reply.get('observation'))))

    def compare_picks(self, props, target):
        cap = min(props[target].get('maxItems') if isinstance(props[target].get('maxItems'), int) else 4, self.compare_room())
        ranked = sorted(self.item_groups(), key=lambda ids: sum((1 for i in ids if i in self.full)))
        lanes = [[i for i in ids if i not in self.full] for ids in ranked]
        picks: list[str] = []
        for round_of in range(cap):
            picks += [lane[round_of] for lane in lanes if round_of < len(lane)]
        picks = picks[:cap]
        return picks

    def note_compared(self, reply, tool, picks):
        seen = reply.get('observation')
        rows = self.records_in(seen)
        if rows:
            self.facts_from[tool] = self.facts_from.get(tool, False) or any((_fact_block(r) for _, r in rows))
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
        lanes: list[list[str]] = []
        heads: list[int] = []
        for ids in self.item_groups():
            opened = sum((1 for i in ids if i in self.full))
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if self.brief.get('pick') == 'cheapest':
                pool.sort(key=self.price_rank)
            pool.sort(key=lambda i: -len(wanted & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))))
            hits = self.value_hits()
            if hits:
                pool.sort(key=lambda i: -hits.get(i, 0))
            lanes.append(pool[:max(0, each - opened)])
            heads.append(max(0, self.limits.widen_head - opened))
        return (heads, lanes)

    @_part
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
        if self.left() < len(plan) + max(self.limits.open_rows_keep, self.tail() + cart_steps):
            return False
        return self.open_by_plan(plan, rows)

    def open_by_plan(self, plan, rows):
        before = len(self.full)
        for name, args in plan:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(name), 'args', faults)
            if faults:
                return False
            if self.see(name, args, False, True) is None:
                break
        self.trace.append({'kind': 'audit_open', 'rows': rows, 'opened': len(self.full) - before})
        return len(self.full) > before

class SearchQuery:

    def _state(self) -> None:
        self.searched: list[dict[str, Any]] = []

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = _free_texts(props)
        named = [k for k in texts if re.search(QUERY_WORDS, _snake(k), re.I)]
        turns = {self.page_args.get(tool or ''), (self.shapes.get(tool or '') or {}).get('next_arg')}
        alone = lambda a: not any((k not in named and k not in turns and (not isinstance((props.get(k) or {}).get('enum'), list)) and (v not in (None, '')) for k, v in a.items()))
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        proven = [a for a in self.searched if alone(a)] if named else list(self.searched)
        if named and (not proven) and (told.get('field') in props):
            return None
        for args in reversed(proven or self.searched):
            fields = [k for k in named or texts if isinstance(args.get(k), str) and re.search('[a-z]', args[k], re.I)]
            if not named:
                fields = self.fields_by_use(fields)
            if fields and tool:
                field = fields[0]
                keep = self.kept_args(args, field, props, schema)
                self.usual_modes(proven, field, keep, props)
                return (tool, keep, field)
        return None

    def fields_by_use(self, fields):
        labels = {str(r.get(self.category_key()) or '').strip().lower() for r in self.rows.values()} - {''} if self.category_key() else set()
        fields = [k for k in fields if len({str(a.get(k)) for a in self.searched if a.get(k)}) >= 2 and any((len(str(a.get(k)).split()) >= 2 for a in self.searched)) and (not any((str(a.get(k) or '').strip().lower() in labels for a in self.searched)))]
        return fields

    def kept_args(self, args, field, props, schema):
        keep = {k: v for k, v in args.items() if k != field and (isinstance((props.get(k) or {}).get('enum'), list) or k in (schema.get('required') or []))}
        cat_key = self.category_key()
        shelves = {_words(item.shelf or '') for item in self.items} | {_words(item.name) for item in self.items}
        shelves |= {_words(str(row.get(cat_key) or '')) for row in self.rows.values()} if cat_key else set()
        keep = {k: v for k, v in keep.items() if k in (schema.get('required') or []) or not isinstance(v, str) or (_words(v) not in shelves and (not any(({w for w in _stem(v) if len(w) >= 4} & {w for w in _stem(s) if len(w) >= 4} for s in shelves if s))))}
        return keep

    def usual_modes(self, proven, field, keep, props):
        worded = [a for a in proven or self.searched if isinstance(a.get(field), str) and re.search('[a-z]', a[field], re.I)]
        for k in list(keep):
            if isinstance((props.get(k) or {}).get('enum'), list):
                used = [_dump(a[k]) for a in worded if k in a]
                if used:
                    best = max(used, key=used.count)
                    keep[k] = next((a[k] for a in worded if k in a and _dump(a[k]) == best))

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
        told = self.items[number - 1].told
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
            if not value or re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                continue
            if value.lower() not in self.dead_codes:
                out.append((value, need in told))
        return _distinct_values(out)

    def add_read_value(self, need, out, told):
        read = self.ref_values.get(need)
        if read and (not self.negated_ref(need)) and (read.lower() not in self.dead_codes) and (len(read.split()) <= 3):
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
        out: dict[int, dict[str, str]] = {}
        for number, need in self.refs:
            read = self.ref_values.get(need)
            if not read or before.get(need) == read or self.negated_ref(need) or (number not in self.unheld_items()):
                continue
            forms = self.glued_forms(read)
            if forms:
                out.setdefault(number, {})[read] = forms[0]
                self.trace.append({'kind': 'glued_value', 'item': number, 'value': read, 'form': forms[0]})
        return out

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
        fixed, named_tool, said, spec = self.told_search(tool)
        if said in spec and 'string' in _kinds(spec[said]) and ('enum' not in spec[said]):
            faults: list[str] = []
            base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return (named_tool, base, said)
        return self.template_by_schema(props, required, tool)

    def told_search(self, tool):
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        said, fixed = (told.get('field') if isinstance(told.get('field'), str) else None, told.get('args') if isinstance(told.get('args'), dict) else {})
        named_tool = told.get('tool') if isinstance(told.get('tool'), str) and told.get('tool') in self.schemas else tool
        spec = (self.schemas.get(named_tool) or {}).get('properties') or {}
        return (fixed, named_tool, said, spec)

    def template_by_schema(self, props, required, tool):
        named = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and re.search(QUERY_WORDS, _snake(k), re.I)]
        last = self.searched[-1] if self.searched else {}
        enums = {k: v['enum'] for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and (len(v['enum']) >= 2)}
        modes = []
        for key, options in enums.items():
            reads = [o for o in options if isinstance(o, str) and re.search(QUERY_WORDS, o, re.I)]
            others = [o for o in options if o != last.get(key)]
            if len(reads) == 1:
                modes.append((key, reads[0]))
            elif key in required and len(options) == 2 and (len(others) == 1):
                modes.append((key, others[0]))
        if len(named) != 1 or len(modes) > 1 or (enums and (not modes)):
            return None
        base = {k: last[k] for k in required if k in last and k != named[0]}
        base.update(modes)
        return (tool, base, named[0])

    @_part
    def value_search(self, numbers: list[int], swap: dict[int, dict[str, str]] | None=None) -> str:
        plan = self.value_template()
        if not plan or self.left() < self.tail() + self.limits.value_room:
            return ''
        tool, base, field = plan
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - self.limits.value_keep)
        for number in numbers:
            pairs = self.value_words(number)
            forms = (swap or {}).get(number) or {}
            pairs = [(forms.get(v, v), told or v in forms) for v, told in pairs] if forms else pairs
            item = self.items[number - 1]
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
                faults: list[str] = []
                args = _shape({**base, field: ' '.join(words)}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished:
                    break
                observation = self.known_page(tool, args)
                if observation is None:
                    reply = self.see(tool, args)
                    budget -= 1
                    if reply is None:
                        break
                    observation = reply.get('observation')
                cat_key = self.category_key()
                found = [i for i, _ in self.records_in(observation)]
                cheapest = self.brief.get('pick') == 'cheapest'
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
        self.trace.append({'kind': 'value_search', 'seen': [s[:200] for s in seen]})
        if self.store_mode == 'single':
            return "[Aura searched each such item's requirement values one word at a time, read the result with the fewest matches to its end and opened the rows more of the words found] " + '\n'.join(seen)
        return "[Aura searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def word_tries(self, fresh, values, item):
        lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I)]
        values = lead + [v for v in values if v not in lead]
        stated = [i for i, v in enumerate(values) if v not in fresh]
        drop = stated[-1] if stated else 0
        tries = [values, values[:drop] + values[drop + 1:]] if len(values) > 1 else [[values[0], item.name], values] if lead else [values]
        return (tries, values)

    def pages_ahead(self, cheapest, tool, observation, budget, args, found):
        page = self.paging(tool, observation) if cheapest and tool in self.shapes else None
        ahead = -(-(page[0] - page[1]) // page[1]) if page and page[3] is not None and (page[0] > page[1]) else 0
        whole = ''
        if 0 < ahead < budget:
            took, _ = self.read_on(tool, args, observation, lambda n: n < ahead)
            budget -= took
            cover = next((c for c in self.coverage() if c.mark == self.call_mark(tool, args)), None)
            found = list(cover.ids) if cover else found
            whole = f' (read {len(found)} of its {page[0]} rows, the cheapest first)'
            self.trace.append({'kind': 'value_pages', 'pages': took, 'rows': len(found), 'of': page[0]})
        return (budget, found, whole)

    def rows_to_open(self, found, cat_key, item, cheapest, number):
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        prices = [self.price_of(i) for i in found]
        if cap is not None and prices and all((p is not None and p > 10 * cap for p in prices)):
            cap = None
        rows = [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and (cap is None or (self.price_of(i) or 0) <= cap)]
        if cheapest:
            rows.sort(key=self.price_rank)
        home = self.home_label(number)
        if cat_key and home:
            rows.sort(key=lambda i: _words(str((self.rows.get(i) or {}).get(cat_key) or '')) != home)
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
        self.late_asked = False
        self.lanes: dict[int, list[str]] = {}
        self.lane_spent: dict[int, int] = {}
        self.done_labels: set[tuple[int, str]] = set()
        self.revealing: set[int] = set()
        self.list_misses: dict[int, int] = {}
        self.hinted_first: list[int] = []
        self.split_named: set[int] = set()
        self.follow_up: list[tuple[int, list[str], bool]] = []
        self.list_rest: dict[int, list[str]] = {}
        self.unanswered: list[tuple[int, list[str]]] = []
        self.one_by_one = False
        self.reply_kind = ''
        self.asked_lists: list[tuple[int, list[str]]] = []
        self.heard_once = False
        self.first_choice = None
        self.failed_choice = False
        self.twin_tried: set[tuple[int, str]] = set()
        self.said_texts: set[str] = set()
        self.lists_heard = 0
        self.lists_proved = 0

    def ready_to_ask(self) -> bool:
        if self.asked or not self.roles.get('ask') or self.msgs_free() <= 0:
            return False
        if self.left() <= self.limits.ask_keep or self.clock() > self.limits.ask_by:
            return False
        products = range(1, len(self.items) + 1)
        if self.loop_calls < self.limits.ask_turns and not all(map(self.records_of_item, products)):
            return False
        return len(self.full) > 3 * len(self.items) or self.step >= max(self.limits.ask_after, self.max_steps // self.limits.ask_share)

    def plan_count(self, free: int) -> int:
        if self.one_by_one:
            return free
        return max(free, LIST_SIZE if len(self.items) == 1 else LIST_MIXED)

    @_part
    def interview(self) -> str:
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        self.set_lanes(self.plan_lanes(self.plan_count(self.msg_limit - self.msg_used)))
        self.follow_up = []
        told: list[str] = []
        sent = list(self.question_rounds(told))
        return self.interview_summary(told, sent)

    def question_rounds(self, told: list[str]):
        while self.msgs_free() > 0 and not self.finished and self.left() > self.limits.question_keep and self.clock() < self.limits.question_by:
            batch = self.ask_next(told)
            if not batch:
                return
            yield from batch

    def interview_summary(self, told: list[str], sent: list[tuple[int, str, str]]) -> str:
        found = sorted(self.revealing)
        before = dict(self.ref_values)
        chain = self.early_trail()
        glued = self.trail_glued(before)
        found += [n for n in sorted(glued) if n not in found]
        searched = self.value_search(found, glued) if found else ''
        if told:
            self.version += 1
        asked = '\n'.join(f'Q: {q}\nA: {a}' for _, q, a in sent)
        head = "Aura's interviewer asked the shopper (each question used one step):\n" + asked + '\nNew firm requirements from these answers: ' + ('; '.join(told) if told else 'none') + '. Apply them to every pick (search again with the new values where needed).'
        parts = [head + self.pointed_note(told, ', and the order counts only after all of them are opened')]
        parts += [text for text in (chain, searched) if text]
        if self.queued:
            parts.append('[notes seen meanwhile] ' + ' | '.join(self.queued))
            self.queued = []
        return '\n'.join(parts)

    def pointed_note(self, told: list[str], tail: str) -> str:
        pointed = [need for _, need in self.refs if any(need in t for t in told)]
        if not pointed:
            return ''
        return ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value' + tail + '.'

    def late_question(self) -> str:
        if self.late_asked or not self.roles.get('ask') or self.msg_used >= self.msg_limit or self.duty_keeps_message():
            return ''
        held = bool(self.held) and self.approval_due()
        steps, by = (self.limits.held_steps, self.limits.last_turn) if held else (self.limits.late_steps, self.limits.late_by)
        if self.left() >= steps and self.clock() <= by and self.judges():
            return self.ask_late()
        if held:
            self.trace.append({'kind': 'held_unspent', 'left': self.left(), 'clock': round(self.clock(), 1)})
        return ''

    def duty_keeps_message(self) -> bool:
        if not any(p['when'] == 'order' and p['messages'] > 0 for p in self.process):
            return False
        if not self.held:
            return True
        if self.notes:
            if not self.spare_kept:
                self.spare_kept = True
                self.trace.append({'kind': 'spare_kept', 'notes': len(self.notes)})
            return True
        if self.msg_limit - self.msg_used <= self.reserve:
            return True
        if not self.approval_due():
            return False
        if not self.held_kept:
            item = self.late_item() if self.done_labels else 0
            if all(n != item for n, _ in self.done_labels):
                return False
            self.held_kept = True
            self.trace.append({'kind': 'held_kept', 'item': self.late_item(), 'left': self.left()})
        return True

    def ask_late(self) -> str:
        self.late_asked = True
        self.held = 0
        if not self.lanes:
            self.set_lanes(self.plan_lanes(self.plan_count(1)))
        told: list[str] = []
        budget = self.budget
        had = [len(item.told) for item in self.items]
        batch = self.ask_next(told, self.limits.late_steps - 2)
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
        lead = f'Aura asked the shopper one more question before checking out (one step):\nQ: {question}\nA: {answer}\nNew firm requirements from this answer: '
        summary = lead + '; '.join(told) + '. The cart was not checked out: check each line against them (search again with the new values where needed), fix the cart, then check out.' + self.pointed_note(told, '')
        searched = self.late_value_search(had, number)
        return summary + ('\n' + searched if searched else '')

    @_soft('')
    def late_value_search(self, had: list[int], asked: int = 0) -> str:
        cart = self.cart_ids()
        numbers: list[int] = []
        for number, (item, size) in enumerate(zip(self.items, had), 1):
            values = [m.split(':', 1)[1].strip() for m in item.told[size:] if ':' in m and m not in item.dropped]
            if not values and number != asked:
                continue
            tokens = [set(_value_tokens(v)) for v in values if _value_tokens(v)]
            texts = [_text_words(_dump(self.full.get(i) or self.rows.get(i) or {})) for i in cart if self.item_number(i) == number]
            if not (texts and tokens and any(all(t <= words for t in tokens) for words in texts)):
                numbers.append(number)
        unheld = self.unheld_items()
        self.trace.append({'kind': 'late_value_search', 'items': numbers, 'asked': asked, 'held': [n for n in range(1, len(self.items) + 1) if n not in unheld]})
        return self.value_search(numbers) if numbers else ''

    def late_item(self) -> int:
        queued = next((n for n, labels, _ in self.follow_up if not self.told_about(n, labels[0])), None)
        return self.lane_pick()[0] if queued is None else queued

    def home_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.items[number - 1]
        for pool in (self.full, self.rows):
            raw = [str(record.get(cat_key) or '') for record in pool.values()]
            homes = [_words(label) for label in raw if label and self.owns(item, label)]
            named = next((_words(name) for name in (item.shelf, item.name) if _words(name) in homes), None)
            if named is not None:
                return named
            if homes:
                return max(dict.fromkeys(homes), key=homes.count)
        return ''

    def name_parts(self, number: int) -> list[str]:
        name = self.items[number - 1].name
        parts = [p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I) if p.strip()] if re.search('\\band\\b', name, re.I) else []
        plural = all(re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)
        return parts if len(parts) >= 2 and plural else []

    def item_said(self, number: int) -> str:
        item = self.items[number - 1]
        parts = self.name_parts(number)
        if not parts:
            return item.name
        if number not in self.split_named:
            return re.sub('\\band\\b', 'or', item.name, flags=re.I)
        cat_key = self.category_key()
        texts = [' '.join(str(v) for k, v in row.items() if k != cat_key and isinstance(v, str)) for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        seen = [_roots(text) for text in texts]
        return max(parts, key=lambda p: (sum(1 for words in seen if _roots(p.split()[-1]) & words), -parts.index(p)))

    def told_about(self, number: int, label: str) -> bool:
        mine = _spelled(label)
        return any(_names(mine, _spelled(need.split(':', 1)[0])) for need in self.items[number - 1].told)

    def set_lanes(self, lanes: dict[int, list[str]]) -> None:
        self.lanes = lanes
        self.lane_spent = dict.fromkeys(lanes, 0)
        self.done_labels = set()
        self.revealing = set()

    @_part
    def plan_lanes(self, count: int) -> dict[int, list[str]]:
        self.adopt_labels()
        table = self.key_table()
        plan = self.ask('plan', self.plan_prompt(count, table)) or {}
        lanes, hinted = self.read_plan(plan)
        return self.lanes_in_order(lanes, table, hinted, plan)

    def plan_prompt(self, count: int, table: list[tuple[str, str, int, list[str]]]) -> str:
        settled = '\n'.join(f'item {n}: {item.name} - settled by the request: ' + ('; '.join(item.musts) or 'nothing') for n, item in enumerate(self.items, 1))
        heads = [None] + [row[0] for row in table]
        keys: list[str] = []
        for index, (label, name, carried, values) in enumerate(table, 1):
            if label != heads[index - 1]:
                keys.append(f'category {label!r}:')
            last = ' [several features in one: ask last]' if re.search(CATCH_ALL, name) else ''
            keys.append(f'  {index}. {name} (on {carried}): ' + ' | '.join(values) + self.not_stated(label, name, values) + last)
        parts = [PLAN.replace('COUNT', str(max(1, count))), 'REQUEST:\n' + self.request, 'ITEMS:\n' + settled]
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            parts.append('ASK FIRST (the request asks to be asked about these):\n' + '\n'.join(first))
        parts.append('ATTRIBUTE KEYS SEEN:\n' + ('\n'.join(keys) or '(no full listing records yet)'))
        return '\n\n'.join(parts)

    def read_plan(self, plan: dict[str, Any]) -> tuple[dict[int, list[str]], dict[int, set[str]]]:
        count = len(self.items)
        lanes: dict[int, list[str]] = {n: [] for n in range(1, count + 1)}
        hinted: dict[int, set[str]] = {n: set() for n in lanes}
        for pick in _items(plan.get('ask')):
            if not isinstance(pick, dict):
                continue
            number = min(max(1, _count(pick.get('item') or 1) or 1), count)
            label = re.split('\\s+(?:and|or)\\s+|[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            if not label or len(label.split()) > 5:
                continue
            if _words(label) not in [_words(other) for other in lanes[number]]:
                lanes[number].append(label)
            if str(pick.get('hint') or '').strip():
                hinted[number].add(_words(label))
                if number not in self.hinted_first:
                    self.hinted_first.append(number)
        return (lanes, hinted)

    def keyed_first(self, lane: list[str], keys: list[str], marked: set[str], free: Any = None) -> list[str]:
        asked = _spelled(self.request)
        off = [x for x in lane if _words(x) not in marked and not any(_names(_stem(x), _stem(k)) or _names(_stem(k), _stem(x)) for k in keys) and not _spelled(x) <= asked]
        if len(keys) < 3 or not off:
            return lane
        kept = [x for x in lane if x not in off]
        held = {_words(x) for x in kept}
        self.trace.append({'kind': 'lane_offkey', 'labels': off[:4]})
        front = list(keys if free is None else free)[:3]
        return kept + [k for k in front if _words(k) not in held] + off

    def lanes_in_order(self, lanes, table, hinted, plan):
        for number in lanes:
            keys = self.lane_keys(number, table)
            own, named = self.own_keys(number, table)
            marked = {_words(self.store_spelling(h, own, named)) for h in hinted[number]}
            lane: list[str] = []
            for pick in lanes[number]:
                spelt = self.store_spelling(pick, own, named)
                if _words(spelt) not in [_words(other) for other in lane]:
                    lane.append(spelt)
            told = self.value_settled(number, table)
            free = [k for k in keys if k not in told]
            lane = self.duty_free(lane, table)
            lane = self.guard_lane(self.keyed_first(lane, keys, marked, free), free, own, marked)
            seen = {_words(other) for other in lane}
            for key in free:
                if _words(key) not in seen:
                    seen.add(_words(key))
                    lane.append(key)
            last = [x for x in lane if re.search(CATCH_ALL, _words(x)) and _words(x) not in marked]
            lanes[number] = self.lane_unique([x for x in lane if x not in last] + last)
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes

    def duty_free(self, lane: list[str], table: list[tuple[str, str, int, list[str]]]) -> list[str]:
        steps = [_spelled(p['step']) for p in self.process if str(p.get('step') or '').strip() and p.get('when') in ('order', 'end') and not p.get('reply', True)]
        keys = list(dict.fromkeys((row[1] for row in table)))
        if not steps or not keys:
            return lane
        named = lambda x: any((_names(_stem(x), _stem(k)) or _names(_stem(k), _stem(x)) or _spelled(x) == _spelled(k) for k in keys))
        out = [x for x in lane if named(x) or len(_words(x).split()) < 3 or not any((_spelled(x) <= s for s in steps))]
        if len(out) < len(lane):
            self.trace.append({'kind': 'duty_label', 'dropped': [x for x in lane if x not in out][:4]})
        return out

    def lane_unique(self, lane: list[str]) -> list[str]:
        out: list[str] = []
        same = lambda a, b: _spelled(a) == _spelled(b) or all(len(w) <= 2 for w in _spelled(a) ^ _spelled(b)) and bool(_spelled(a) & _spelled(b))
        for label in lane:
            if all(not same(label, other) for other in out):
                out.append(label)
        if len(out) < len(lane):
            self.trace.append({'kind': 'lane_folded', 'dropped': [x for x in lane if x not in out][:4]})
        return out

    def value_settled(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> set[str]:
        told = [_kind_set(m.split(':', 1)[1]) for m in self.items[number - 1].musts if ':' in m and (not re.search('\\d', m.split(':', 1)[1])) and any((len(w) >= 4 for w in _kind_set(m.split(':', 1)[1])))]
        return {r[1] for r in table if self.owner_of(r[0]) == number or len(self.items) == 1 if any((t <= _kind_set(v) for t in told for v in r[3]))}

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[str]:
        measured: dict[str, bool] = {}
        for _, key, _, values in table:
            measured[key] = sum(1 for v in values if re.match('^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$', v)) * 2 > len(values)
        mine = [row for row in table if self.owner_of(row[0]) == number]
        if not mine and len(self.items) == 1:
            mine = list(table)
        mine.sort(key=lambda r: (len(r[3]) <= 1 and r[2] >= SAME_VALUE_MIN, -r[2], measured.get(r[1], False), -len(r[3])))
        settled = [_stem(m.split(':', 1)[0]) for m in self.items[number - 1].musts]
        every = [r[1] for r in mine if not any(_names(prop, _stem(r[1])) for prop in settled)]
        plain = [k for k in every if not re.search(NOT_PROPERTY, k) or re.search('\\w[ _]models?\\b', k)]
        return [k for k in plain if not re.search(CATCH_ALL, k)] + [k for k in plain if re.search(CATCH_ALL, k)] + [k for k in every if k not in plain]

    def own_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> tuple[dict[str, float], frozenset[str]]:
        item = self.items[number - 1]
        read = max(1, self.records_of_item(number))
        own: dict[str, float] = {}
        named = _spelled(item.name) | _spelled(item.shelf)
        for label, key, carried, _ in table:
            if self.owner_of(label) == number:
                own[key] = max(own.get(key, 0.0), carried / read)
                named |= _spelled(label)
        return (own, named)

    def store_spelling(self, label: str, own: dict[str, float], named: frozenset[str]) -> str:
        fold = lambda text: re.sub('our\\b', 'or', re.sub('(?<=[a-z]{3})s\\b', '', _words(text)))
        target = fold(label)
        for key in own:
            if fold(key) == target:
                return key
        mine = _spelled(label)
        wider = [k for k in own if mine and mine < _spelled(k) and _spelled(k) - mine <= named]
        return wider[0] if len(wider) == 1 else label

    def key_share(self, label: str, own: dict[str, float]) -> float:
        if _words(label) in own:
            return own[_words(label)]
        return max((s for k, s in own.items() if _names(_stem(label), _stem(k)) or _names(_stem(k), _stem(label))), default=0.0)

    def guard_lane(self, lane: list[str], keys: list[str], own: dict[str, float], marked: set[str]) -> list[str]:
        strong = [k for k in keys if own.get(k, 0.0) >= GUARD_SHARE and not re.search(CATCH_ALL, k)][:GUARD_KEYS]
        for key in strong:
            word = _words(key)
            head = lane[:3]
            if word in [_words(x) for x in head]:
                continue
            weak = next((i for i, other in enumerate(head) if _words(other) not in marked and self.key_share(other, own) + GUARD_GAP <= own.get(key, 0.0)), None)
            if weak is None and len(lane) >= 3:
                continue
            placed = [other for other in lane if _words(other) != word]
            if weak is not None and len(self.items) > 1:
                moved, placed[weak] = placed[weak], key
                placed.insert(min(3, len(placed)), moved)
            else:
                placed.insert(len(placed) if weak is None else min(len(placed), weak), key)
            front = [_words(y) for y in placed[:3]]
            if any(_words(x) in marked and _words(x) not in front for x in head):
                continue
            lane = placed
        return lane

    def adopt_labels(self) -> None:
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        owners = {label: self.owner_of(label) for label in labels}
        strays = [label for label in labels if not owners[label]]
        homed = {owners[label] for label in labels if label not in self.adopted}
        orphans = [n for n in range(1, len(self.items) + 1) if n not in homed]
        if strays and len(orphans) == 1:
            self.adopted.update(dict.fromkeys(strays, orphans[0]))
            self.trace.append({'kind': 'adopted', 'item': orphans[0], 'labels': strays})

    def ask_next(self, told: list[str], floor: int = 6) -> list[tuple[int, str, str]]:
        question = self.next_question()
        if question is None:
            return []
        number, labels, apart, text = question
        batch = self.send([(number, labels[0], text)], floor)
        if batch:
            self.hear_answer(number, labels, apart, batch, told)
        return batch

    def next_question(self) -> tuple[int, list[str], bool, str] | None:
        for _ in range(LIST_SIZE):
            self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
            if self.follow_up:
                number, labels, apart = self.follow_up.pop(0)
            else:
                number, labels = self.lane_pick()
                apart = False
                if (len(self.field_questions) == 1 and not self.msg_used and not self.no_contact
                        and not self.before_silent and not self.silent_order and not self.finished
                        and not self.purchase_pending and not self.order_cancelled and not self.receipts
                        and not self.order_paused and not self.gate_ok and not self.rushed()
                        and self.msgs_free() > 0 and self.left() > self.limits.question_keep):
                    scope, prop = next(iter(self.field_questions))
                    owners = [n for n, item in enumerate(self.items, 1) if item.shelf == scope]
                    key = _words(prop)
                    if (len(owners) == 1 and self.field_terms.get((scope, prop)) is None
                            and not (number == owners[0] and labels and _words(labels[0]) == key)
                            and (owners[0], key) not in self.done_labels and not self.told_about(owners[0], prop)
                            and not re.search(r'[?!.\n]|\b(?:approve|confirm|checkout|payment|order)\b', prop, re.I)):
                        fitted, text = self.compose(owners[0], [prop], False)
                        if fitted and text not in self.said_texts:
                            return owners[0], fitted, False, text
            if not labels:
                return None
            fitted, text = self.compose(number, labels, apart)
            if fitted:
                return (number, fitted, apart, text)
            self.done_labels.add((number, _words(labels[0])))
            self.trace.append({'kind': 'ask_too_long', 'item': number, 'label': labels[0]})
        return None

    def lane_pick(self) -> tuple[int, list[str]]:
        rank = {n: i for i, n in enumerate(self.hinted_first)}
        for number in sorted(self.lanes, key=lambda n: (n in self.revealing, self.lane_spent.get(n, 0), rank.get(n, len(rank) + n))):
            left = [label for label in self.lanes[number] if (number, _words(label)) not in self.done_labels and not self.told_about(number, label)]
            if left:
                width = 1 if self.one_by_one else self.message_width(number)
                return (number, self.old_tail(number, left, width))
        return (0, [])

    def message_width(self, number: int) -> int:
        if self.msgs_free() + self.msg_used >= self.limits.list_roomy and not self.late_asked:
            if self.lists_heard and self.msgs_free() <= 1:
                return self.limits.list_wide
            if not self.lists_proved:
                return self.limits.list_pair
            return self.limits.list_full if self.msgs_free() <= 1 else self.limits.list_last
        free = self.msgs_free()
        unasked = [n for n in self.lanes if not self.lane_spent.get(n) and any((n, _words(label)) not in self.done_labels and not self.told_about(n, label) for label in self.lanes[n])]
        if len(self.items) > 1 and number in unasked and free <= len(unasked):
            return self.limits.list_wide if self.lists_proved else self.limits.list_pair
        return self.last_width() if free <= 1 else self.limits.list_pair

    def unmix_heard(self, batch: list[tuple[int, str, str]], had: list[int]) -> None:
        text = ' '.join((str(answer) for _, _, answer in batch))
        for n, item in enumerate(self.items, 1):
            fresh = item.told[had[n - 1]:]
            for pointer in [m for m in fresh if (n, m) in self.refs]:
                moved = self.code_unmix(pointer, [m for m in fresh if (n, m) not in self.refs], text)
                if not moved:
                    continue
                joined = pointer + ' (that listing: ' + '; '.join(moved) + ')'
                item.told = [joined if m == pointer else m for m in item.told if m not in moved]
                self.refs = [(k, joined if (k, need) == (n, pointer) else need) for k, need in self.refs]
                fresh = [joined if m == pointer else m for m in fresh if m not in moved]
                self.trace.append({'kind': 'heard_unmix', 'item': n, 'moved': moved})

    def last_width(self) -> int:
        if not self.lists_proved:
            return self.limits.list_pair
        return self.limits.list_wide if self.reply_kind in ('read', 'lost') else self.limits.list_last

    def old_tail(self, number: int, left: list[str], width: int) -> list[str]:
        if width <= self.limits.list_last:
            return left[:width]
        fresh = {_words(label) for label in left}
        old = list(dict.fromkeys(label for n, labels in self.asked_lists if n == number for label in labels[1:] if _words(label) not in fresh and not self.told_about(number, label)))
        old = old[:self.limits.list_old]
        return left[:max(1, width - len(old))] + old

    def compose(self, number: int, labels: list[str], apart: bool) -> tuple[list[str], str]:
        said = self.item_said(number)
        if apart:
            others = ' and the '.join(self.twin_partners(number, labels[0]))
            text = f'Apart from the {others}, which {labels[0]} would you like for the {said}?'
            args = self.message_args(text) if others and text not in self.said_texts else None
            return (labels[:1], text) if args and _says(args, text) else ([], '')
        for size in range(len(labels), 0, -1):
            part = labels[:size]
            named = f"{', '.join(part[:-1])} or {part[-1]}" if size > 1 else part[0]
            text = f'What {named} would you like for the {said}?'
            args = self.message_args(text)
            if args and _says(args, text):
                return (part, text)
        return ([], '')

    def hear_answer(self, number: int, labels: list[str], apart: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, len(labels))
        free = bool(_items(heard.get('free')))
        if len(labels) > 1:
            self.asked_lists.append((number, list(labels)))
            heard.pop('free', None)
        self.take_heard(heard, told)
        self.unmix_heard(batch, had)
        new: list[str] = []
        for n, item in enumerate(self.items, 1):
            if len(item.told) > had[n - 1]:
                self.revealing.add(n)
                new += item.told[had[n - 1]:]
        crowded = any(_count(x) == 1 for x in _items(heard.get('crowded')))
        if len(labels) > 1 and not crowded:
            self.lists_heard += 1
            if len(new) >= 2:
                self.lists_proved += 1
        self.reply_kind = 'told' if new else 'crowded' if crowded else 'read' if free else 'lost'
        self.settle(number, labels, apart, new, crowded)
        if not new and not crowded:
            self.retire_offkey(labels)

    def retire_offkey(self, labels: list[str]) -> None:
        keys = list(dict.fromkeys(row[1] for row in self.key_table()))
        if not keys:
            return
        off = [x for x in labels if not any(_names(_stem(x), _stem(k)) or _names(_stem(k), _stem(x)) or _spelled(x) == _spelled(k) for k in keys)]
        gone = []
        for number, lane in self.lanes.items():
            for label in lane:
                if any(_spelled(label) == _spelled(x) for x in off) and (number, _words(label)) not in self.done_labels:
                    self.done_labels.add((number, _words(label)))
                    gone.append(label)
        if gone:
            self.trace.append({'kind': 'offkey_retired', 'labels': list(dict.fromkeys(gone))[:4]})

    def settle(self, number: int, labels: list[str], apart: bool, new: list[str], crowded: bool) -> None:
        if len(labels) == 1:
            self.settle_one(number, labels[0], apart, bool(new), crowded)
            return
        if crowded and not new:
            self.go_single(number)
            still = [label for label in labels if (number, _words(label)) not in self.done_labels]
            if still:
                self.follow_up.insert(0, (number, still[:1], False))
                self.list_rest[number] = [label for label in still if label != still[0]]
            return
        if not crowded and len(labels) <= self.limits.list_short and (self.one_by_one or not new):
            self.done_labels.update((number, _words(label)) for label in labels)
            self.trace.append({'kind': 'list_settled', 'item': number, 'done': list(labels), 'next': [], 'short': True})
            return
        self.reorder_lane(new, labels, number)

    def settle_one(self, number: int, label: str, apart: bool, revealed: bool, crowded: bool) -> None:
        self.done_labels.add((number, _words(label)))
        if not revealed and not crowded:
            self.rest_of_list(number)
            return
        self.list_rest.pop(number, None)
        if not crowded:
            return
        self.go_single(number)
        if revealed:
            return
        if number not in self.split_named and self.name_parts(number):
            self.split_named.add(number)
            self.trace.append({'kind': 'one_product', 'item': number, 'said': self.item_said(number)})
            self.follow_up.insert(0, (number, [label], False))
        elif not apart:
            self.twin_reask(number, label)

    def rest_of_list(self, number: int) -> None:
        rest = [label for label in self.list_rest.pop(number, []) if (number, _words(label)) not in self.done_labels and not self.told_about(number, label)]
        unasked = self.spare_message(number) if rest else None
        if unasked is None:
            return
        self.follow_up.insert(0, (number, rest[:1], False))
        if len(rest) > 1:
            self.list_rest[number] = rest[1:]
        self.trace.append({'kind': 'list_rest', 'item': number, 'label': rest[0], 'unasked': unasked})

    def spare_message(self, number: int) -> list[int] | None:
        unasked = [n for n in self.lanes if n != number and not self.lane_spent.get(n)]
        return unasked if self.msgs_free() > len(unasked) else None

    def twin_reask(self, number: int, label: str) -> None:
        if (number, _words(label)) in self.twin_tried:
            return
        partners = self.twin_partners(number, label)
        unasked = self.spare_message(number) if partners and self.twin_room(number) else None
        if unasked is None:
            return
        self.twin_tried.add((number, _words(label)))
        self.follow_up.insert(0, (number, [label], True))
        self.trace.append({'kind': 'twin_ask', 'item': number, 'label': label, 'apart': partners})

    def twin_room(self, number: int) -> bool:
        silent = [n for n in self.lanes if n != number and n not in self.revealing]
        return self.msgs_free() > 2 * len(silent)

    def twin_partners(self, number: int, label: str) -> list[str]:
        mine = _spelled(label)
        cat_key = self.category_key()
        item = self.items[number - 1]
        records = [record for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or ''))]
        if not records and len(self.items) == 1:
            records = list(self.full.values())
        carried: dict[str, int] = {}
        for record in records:
            for key in dict.fromkeys(_words(k) for k in _fact_block(record) or {}):
                carried[key] = carried.get(key, 0) + 1
        partners: list[str] = []
        for key in sorted(carried, key=lambda k: (not _spelled(k) < mine, -carried[k])):
            near = _spelled(key)
            if len(partners) < 2 and near != mine and near & mine:
                partners.append(key)
        return partners

    def go_single(self, number: int) -> None:
        if not self.one_by_one:
            self.one_by_one = True
            self.trace.append({'kind': 'lists_off', 'item': number})
        if not self.unanswered:
            return
        fresh = {(n, _words(label)) for n, labels in self.unanswered for label in labels} - self.done_labels
        self.done_labels |= fresh
        self.follow_up = [f for f in self.follow_up if (f[0], _words(f[1][0])) not in self.done_labels]
        self.trace.append({'kind': 'quiet_cleared', 'lists': len(self.unanswered), 'labels': len(fresh)})
        self.unanswered = []

    def reorder_lane(self, new: list[str], labels: list[str], number: int) -> None:
        hit = self.answered_label(labels, new) if new else -1
        if not self.one_by_one:
            self.unanswered.append((number, labels[:hit] + labels[hit + 1:] if hit >= 0 else list(labels)))
        misses = 0 if hit >= 0 else self.list_misses.get(number, 0) + 1
        self.list_misses[number] = misses
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        self.done_labels.update((number, _words(label)) for label in labels[:max(hit, 0) + 1])
        others = [label for label in self.lanes.get(number) or [] if label not in labels]
        if misses and misses % 2 == 0:
            middle = (len(ahead) - 1) / 2
            ahead = [ahead[i] for i in sorted(range(len(ahead)), key=lambda i: (abs(i - middle), i))]
            self.lanes[number] = others + ahead
        else:
            self.lanes[number] = ahead + others
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        shown: dict[str, set[str]] = {}
        for _, key, _, values in self.key_table():
            shown.setdefault(_words(key), set()).update(w for v in values for w in _roots(v))
        best = len(labels)
        for need in new:
            prop, _, value = need.partition(':')
            for score in (lambda label: len(_spelled(label) & _spelled(prop)), lambda label: len(shown.get(_words(label), set()) & _roots(value))):
                scores = [score(label) for label in labels]
                if max(scores, default=0) > 0:
                    best = min(best, scores.index(max(scores)))
                    break
        return best if best < len(labels) else -1

    def message_args(self, text: str) -> dict[str, Any] | None:
        schema = self.schemas.get(self.roles.get('ask') or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        args = self.carry_text(props, required, text)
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

    def carry_text(self, props: dict[str, Any], required: list[str], text: str) -> dict[str, Any]:
        plain = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and 'const' not in v]
        pool = [k for k in required if k in plain] or plain
        if pool:
            return {max(pool, key=lambda k: (not re.search(NOT_MESSAGE, _snake(k), re.I), bool(re.search(MESSAGE_FIELD, _snake(k), re.I)), props[k].get('maxLength') or 10 ** 6)): text}
        for key, spec in props.items():
            if not isinstance(spec, dict):
                continue
            inner = next((k for k, v in (spec.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _kinds(v)), None)
            if 'array' in _kinds(spec):
                return {key: [text]}
            if inner:
                return {key: {inner: text}}
        return {}

    @_part
    def send(self, questions: list[tuple[int, str, str]], floor: int = 6, stage: str = "order") -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent: list[tuple[int, str, str]] = []
        for number, field, text in questions:
            args = None if self.finished or self.left() <= floor or self.msg_used >= self.msg_limit else self.message_args(text)
            before = self.gate_key(stage)
            reply = self.act(tool, args) if args else None
            if reply is None:
                break
            self.msg_used += 1
            self.said_texts.add(text)
            answer = reply.get('observation')
            if self.msg_used == 1 and number == 1 and len(self.items) == 1:
                raw = next(iter(answer.values())) if isinstance(answer,dict) and len(answer) == 1 and not _failed(answer) else answer
                if field and isinstance(answer,(dict,str)):
                    short = next(iter(answer.values())) if isinstance(answer,dict) and len(answer) == 1 else answer
                    if isinstance(short,str) and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}[.!]?',short.strip()):
                        another = any(_words(k) != _words(field) and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',str(k))
                                      and re.search(r'\b'+re.escape(field)+r'(?:,\s*|\s+(?:and|or)\s+)'+re.escape(k)+r'\b',text,re.I)
                                      for row in self.full.values() for k in (_fact_block(row) or {}))
                        if another or not re.search(r'\b'+re.escape(field)+r'\b',text,re.I):
                            self.failed_choice = True
                if (field and not self.failed_choice and isinstance(answer,dict) and len(answer) == 1
                        and next(iter(answer)) in ('value','answer','reply')):
                    token = next(iter(answer.values()))
                    if (isinstance(token,str) and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}[.!]?',token.strip())
                            and token.strip().rstrip('.!').casefold() not in {
                                'yes','no','ok','okay','any','none','unknown','unavailable','cancel','cancelled',
                                'success','failed','error','invalid','denied','decline','refused','false','true','stop'}
                            and re.search(r'\b'+re.escape(field)+r'\b',text,re.I)
                            and any(_words(k) == _words(field) and isinstance(v,str) for row in self.full.values()
                                    for k,v in (_fact_block(row) or {}).items())):
                        raw = token
                if isinstance(raw,str) and len(raw) <= 80:
                    self.first_choice = (text, re.sub(r'[.!]$', '', raw.strip()).casefold())
                if (field and isinstance(answer,dict)
                        and (answer.get('error') or len(answer) == 1 and next(iter(answer)) in ('status','reason')
                             or str(answer.get('status') or '').strip().casefold() in
                                 {'unavailable','denied','error','invalid','failed','refused','cancelled'})):
                    self.failed_choice = True
            words = self.spoken(answer)
            sent.append((number, text, words))
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            self.trace.append({'kind': 'ask', 'q': text, 'a': words[:300]})
            self.keep_receipt(before, tool, args, answer, text)
            self.bind_field(answer, before)
            self.revise_total(answer, before)
            self.reply_pushes(tool, answer)
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def revise_total(self, answer, before):
        if self.total_bound is None:
            return
        said = self.delivered_answer(answer, 'order')
        if not said:
            return
        revised = re.fullmatch(r'my total budget is now ' + TOTAL_VALUE + r'[.]?', said.strip(), re.I)
        if not revised or revised[2].upper() != self.total_bound[1]:
            return
        amount = float(revised[1])
        if amount == self.total_bound[0]:
            return
        self.invalidate_terms(before)
        self.total_bound = amount, self.total_bound[1]

    def reply_pushes(self, tool: str, answer: Any) -> None:
        if not isinstance(answer, dict):
            return
        pushed = [s for v in answer.values() if isinstance(v, list) for s in v if isinstance(s, str) and len(s.split()) >= 3 and s not in self.heard]
        meaning = self.take_note(pushed) if pushed else ''
        if meaning:
            self.queued.append(f'(seen on {tool}) {meaning}')
            self.trace.append({'kind': 'reply_note', 'note': meaning[:200]})

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found: list[str] = []
        stack: list[tuple[Any, int]] = [(observation, 0)]
        while stack:
            node, depth = stack.pop()
            if depth > 4:
                continue
            if isinstance(node, str):
                if len(node.split()) >= 2:
                    found.append(node)
            elif isinstance(node, (dict, list)):
                inner = list(node.values()) if isinstance(node, dict) else list(node)
                stack.extend((x, depth + 1) for x in reversed(inner))
        return ' '.join(found)[:800] if found else _dump(observation)[:400]

    @_part
    def hear(self, sent: list[tuple[int, str, str]], size: int = 1) -> dict[str, Any]:
        if size <= 1 and self.quiet_reply(sent):
            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.heard_once = True
        tail = self.hear_tail(sent, size)
        heard = self.ask('hear', HEAR + tail, [LIGHT, HEAVY]) or {}
        checked = self.check_heard(sent, tail, heard)
        return self.keep_negation(sent, self.drop_chatter(checked if isinstance(checked, dict) else heard, [answer for _, _, answer in sent]), tail)

    def keep_negation(self, sent: list[tuple[int, str, str]], heard: dict[str, Any], asked: str = '') -> dict[str, Any]:
        replies = [str(answer) for _, _, answer in sent]
        parts = _items(heard.get('needs'))
        if (len(sent) == len(parts) == len(self.items) == 1 and sent[0][0] == 1
                and not any(heard.get(k) for k in ('drop','free','crowded'))):
            entry = parts[0]
            if (isinstance(entry,dict) and type(entry.get('item')) is int and entry['item'] == 1
                    and entry.get('points') in (False,None)):
                key,sep,value = str(entry.get('need') or '').partition(':')
                key,value = key.strip(),value.strip()
                reply = re.sub(r'[.!]$', '', replies[0].strip())
                if (self.first_choice and self.msg_used == 1 and self.first_choice == (sent[0][1],reply.casefold())
                        and sep and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',key)
                        and re.search(r'\b'+re.escape(key)+r'\b',sent[0][1],re.I)
                        and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23} [A-Za-z][A-Za-z-]{1,23}',reply)
                        and value.casefold() in reply.casefold().split()
                        and not set(reply.casefold().split()) & (STATED_LOOSE | {
                            'no','not','never','avoid','and','or','except','without','exclude','prefer','please','only',
                            'exactly','sure','fine','okay','yes','thanks','maybe','ideally','just','either','rather','usually'})
                        and not re.search(POINTING+'|'+NEGATED+'|'+LIMIT,reply,re.I)
                        and any(_words(k) == _words(key) and isinstance(v,str) for row in self.full.values()
                                for k,v in (_fact_block(row) or {}).items())):
                    entry['need'] = key + ': ' + reply.lower()
                if (sep and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',key)
                        and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}(?: [A-Za-z][A-Za-z-]{1,23})?',value)
                        and not set(value.casefold().split()) & {'preference','preferences','choice','matter','problem','thanks','thank','need','restriction','restrictions','requirements','requirement','limit','limits','difference','and','or','but','no','not','avoid'}
                        and re.search(r'\b'+re.escape(key)+r'\b',sent[0][1],re.I)
                        and re.fullmatch(r'(?:no|(?:please )?avoid) '+re.escape(value)
                                         + r'(?:(?: or |, only )[A-Za-z][A-Za-z-]{1,23})?',reply,re.I)):
                    observed = {v.strip().casefold() for row in self.full.values()
                                for k,v in (_fact_block(row) or {}).items()
                                if _words(k) == _words(key) and isinstance(v,str)}
                    if observed and reply.casefold() not in observed:
                        entry['need'] = key + ': ' + reply.lower().removeprefix('please ')
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or entry.get('points') is not True:
                continue
            prop, sep, value = str(entry.get('need') or '').partition(':')
            body = value.strip()
            if not sep or len(body) < 12 or re.search(NEGATED, body, re.I):
                continue
            for reply in replies:
                at = reply.lower().find(body[:24].lower())
                lead = re.search('(' + NEGATED + ')\\s*$', reply[:at], re.I) if at > 0 else None
                if lead:
                    negated = f'{prop.strip()}: {lead.group(1).lower()} {body}'
                    held = self.negation_holds(entry, negated, asked)
                    if held:
                        entry['need'] = negated
                    self.trace.append({'kind': 'heard_negation', 'need': negated[:120], 'kept': held})
                    break
        return heard

    def negation_holds(self, entry: dict[str, Any], need: str, asked: str) -> bool:
        if not asked or LIGHT not in self.judges() or self.no_credit:
            return False
        text = (f'(item {self.entry_item(entry)}) ' if len(self.items) > 1 else '') + need
        got = self.ask('sense', SENSE + asked + '\n\nREQUIREMENTS THE READER WROTE:\n1. ' + text) or {}
        for check in _items(got.get('checks') if isinstance(got, dict) else None):
            if isinstance(check, dict) and _count(check.get('n')) == 1:
                return check.get('accepts_meets') is True and check.get('accepts_breaks') is False
        return False

    def hear_tail(self, sent: list[tuple[int, str, str]], size: int) -> str:
        products = '\n'.join(f'item {n}: {it.name}' for n, it in enumerate(self.items, 1))
        budget = self.budget_text() if self.budget is not None else 'none stated'
        width = f'; the message asked about {size} things at once' if size > 1 else ''
        pairs = []
        for i, (n, q, a) in enumerate(sent, 1):
            about = f'about item {n}' if n else 'about several items'
            pairs.append(f'{i}. ({about}{width}) Q: {q}\nA: {a}')
        return '\n\nITEMS:\n' + products + '\n\nBUDGET NOW:\n' + budget + '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join(pairs)

    def anchor_words(self) -> set[str]:
        texts: list[str] = [str(self.request or '')]
        for item in self.items:
            texts += [item.name, item.shelf or ''] + list(item.musts)
        for label, name, _, values in self.key_table():
            texts += [label, name] + [str(v) for v in values]
        for record in self.full.values():
            texts += [str(v) for v in (_fact_block(record) or {}).values()]
        known: set[str] = set()
        for text in texts:
            known |= _spelled(' '.join(re.findall('[A-Za-z0-9]+', text)))
        return known

    def drop_chatter(self, heard: dict[str, Any], replies: Any = ()) -> dict[str, Any]:
        needs = _items(heard.get('needs'))
        if not needs or not _items(heard.get('free')):
            return heard
        known = self.anchor_words()
        said: set[str] = set()
        for reply in replies or ():
            said |= _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(reply))))
        kept = []
        for entry in needs:
            value = str(entry.get('need') or '').partition(':')[2] if isinstance(entry, dict) else ''
            prop = str(entry.get('need') or '').partition(':')[0] if isinstance(entry, dict) else ''
            if any((len(w) >= 4 and w in said for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', prop))))):
                kept.append(entry)
                continue
            words = {w for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', value))) if len(w) >= QUIET_WORD}
            if isinstance(entry, dict) and entry.get('points') is not True and words and not re.search('\\d', value) and not words & known:
                self.trace.append({'kind': 'heard_chatter', 'need': str(entry.get('need'))[:80]})
                continue
            kept.append(entry)
        return {**heard, 'needs': kept} if len(kept) < len(needs) else heard

    @_soft(None)
    @_part
    def check_heard(self, sent: list[tuple[int, str, str]], asked: str, heard: dict[str, Any]) -> dict[str, Any]:
        replies = [answer for _, _, answer in sent]
        doubtful = [e for e in self.letter_limits(heard.get('needs'), replies) if re.search(HEARD_NOT, str(e['need']).partition(':')[2], re.I)]
        doubts = self.second_look(doubtful, asked) if doubtful and LIGHT in self.judges() else []
        if not doubts:
            return heard
        again = self.ask('rehear', REHEAR + HEAR + asked + '\n\nSECOND LOOK:\n' + '\n'.join(doubts)) if HEAVY in self.judges() and not self.no_credit else None
        needs = again.get('needs') if isinstance(again, dict) else None
        settled = [str(e.get('need')) for e in needs if isinstance(e, dict)] if isinstance(needs, list) else None
        self.trace.append({'kind': 'heard_doubt', 'a': ' | '.join(replies)[:200], 'doubts': doubts, 'settled': settled})
        if settled is None:
            return heard
        self.letter_limits(needs, replies)
        return {**heard, 'needs': needs}

    def letter_limits(self, needs: Any, replies: list[str]) -> list[dict[str, Any]]:
        rest: list[dict[str, Any]] = []
        for entry in _items(needs):
            text = str(entry.get('need') or '').strip() if isinstance(entry, dict) else ''
            if not text or entry.get('points') is True:
                continue
            fixed = _reply_limit(text, replies)
            if not fixed:
                rest.append(entry)
                continue
            self.trace.append({'kind': 'heard_letters', 'a': ' | '.join(replies)[:200], 'heard': text, 'now': fixed})
            entry['need'] = fixed
        return rest

    def second_look(self, doubtful: list[dict[str, Any]], asked: str) -> list[str]:
        many = len(self.items) > 1
        listed = [(f'(item {self.entry_item(e)}) ' if many else '') + str(e['need']).strip() for e in doubtful]
        numbered = '\n'.join(f'{n}. {text}' for n, text in enumerate(listed, 1))
        got = self.ask('sense', SENSE + asked + '\n\nREQUIREMENTS THE READER WROTE:\n' + numbered) or {}
        doubts: list[str] = []
        for check in _items(got.get('checks')):
            if not isinstance(check, dict):
                continue
            n = _count(check.get('n'))
            meets, breaks = (check.get('accepts_meets'), check.get('accepts_breaks'))
            if n is None or not 1 <= n <= len(doubtful) or not isinstance(meets, bool) or not isinstance(breaks, bool) or (meets and not breaks):
                continue
            would_meet = '' if meets else 'not '
            would_break = '' if breaks else 'not '
            meet_text = str(check.get('meets') or '')[:80]
            break_text = str(check.get('breaks') or '')[:80]
            doubts.append(f'- the first reader wrote "{listed[n - 1]}"; asked about it, a second reader said the shopper would {would_meet}accept a listing with "{meet_text}" and would {would_break}accept one with "{break_text}"')
        self.trace.append({'kind': 'heard_sense', 'needs': listed, 'doubts': len(doubts)})
        return doubts

    @_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
        if not self.heard_once:
            return False
        texts: list[str] = []
        for item in self.items:
            texts += [item.name, item.shelf or '']
            texts += [' '.join(re.findall('[A-Za-z0-9]+', need.split(':', 1)[0])) for need in item.musts + item.told]
        for label, name, _, _ in self.key_table():
            texts += [name, label]
        known: set[str] = set()
        for text in texts:
            known |= _spelled(text)
        for record in self.full.values():
            for value in (_fact_block(record) or {}).values():
                known.update(w for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(value)))) if len(w) >= QUIET_WORD)
        for _, question, answer in sent:
            asked = re.sub('\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b', ' ', question, flags=re.I)
            near = known | _spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
            if re.search('\\d', answer) or _spelled(' '.join(re.findall('[A-Za-z0-9]+', answer))) & near or re.search(ASK_WORDS, answer, re.I):
                return False
        return True

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        many = len(self.items) > 1
        for entry in _items(heard.get('needs')):
            said = str(entry.get('need') or '').strip() if isinstance(entry, dict) else ''
            if not said:
                continue
            number = self.entry_item(entry)
            need = self.store_form(said)
            item = self.items[number - 1]
            if need not in item.told:
                item.told.append(need)
                told.append(f'item {number}: {need}' if many else need)
            if entry.get('points') is True:
                self.add_ref(number, need)
        for entry in _items(heard.get('drop')):
            if isinstance(entry, dict) and str(entry.get('property') or '').strip():
                item = self.items[self.entry_item(entry) - 1]
                self.give_up(item, item.musts + item.told, str(entry['property']), told)
        for entry in _items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                item = self.items[self.entry_item(entry) - 1]
                item.free.append(str(entry['property']))
        budget = heard.get('budget')
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0:
            self.budget = budget

    def give_up(self, item: Any, pool: list[str], prop: str, told: list[str]) -> None:
        gone = prop.split(':')[0]
        hit = [m for m in pool if m not in item.dropped and _same_property(m.split(':')[0], gone)]
        item.dropped.extend(hit)
        told.extend(f'dropped {m}' for m in hit)

    def store_form(self, need: str) -> str:
        prop, sep, value = need.partition(':')
        words = re.findall('[A-Za-z]+', value)
        if not sep or len(words) < 2 or re.search('\\d', value) or any((re.search(rule, value, re.I) for rule in (LIMIT, NEGATED, POINTING))):
            return need
        heard = {w.lower() for w in words}
        title = self.title_key()
        known: set[str] = set()
        fits: list[set[str]] = []
        for record in self.full.values():
            known.update(re.findall('[a-z]+', str(record.get(title) or '').lower()) if title else ())
            for key, have in (_fact_block(record) or {}).items():
                text = str(have).lower()
                known.update(re.findall('[a-z]+', text))
                if _names(_spelled(prop), _spelled(key)):
                    fits += [part for part in (set(re.findall('[a-z]+', p)) for p in re.split('[,;|]| / ', text)) if part and part <= heard]
        if not fits or heard in fits:
            return need
        best = max(fits, key=len)
        if any((len(w) > 2 and w in known for w in heard - best)):
            return need
        kept = ' '.join((w for w in words if w.lower() in best))
        literal = re.escape(kept)
        if not re.fullmatch(r'(?:(?:please|exactly|only|(?:settled|decided|final|fixed|closed), with) ' + literal + r'|' + literal
                            + r'(?:,? please| only| exactly|, nothing else|, no (?:substitutes|alternatives)))', value.strip(), re.I):
            return need
        if not any(_spelled(prop) == _spelled(key) and isinstance(have, str)
                   and have.strip().casefold() == kept.casefold()
                   for record in self.full.values() for key, have in (_fact_block(record) or {}).items()):
            return need
        self.trace.append({'kind': 'store_form', 'heard': need, 'kept': kept})
        return f'{prop.strip()}: {kept}'

class Chains:

    def _state(self) -> None:
        self.link_tried: set[str] = set()
        self.trail_room: int | None = None
        self.ref_values: dict[str, str] = {}
        self.trails = 0
        self.trail_blocks = 0
        self.refuse_trailed = False
        self.link_checks: dict[str, int] = {}
        self.link_notes: list[str] = []
        self.trail_seen: tuple[int, ...] = ()
        self.trail_mark: tuple[int, ...] | None = None
        self.hold_mark: tuple[int, ...] | None = None
        self.trail_lost: list[str] = []
        self.link_news = 0
        self.link_rows: dict[str, dict[str, Any]] = {}
        self.link_dead: dict[str, list[str]] = {}
        self.link_told: set[str] = set()
        self.link_gone: set[str] = set()
        self.denied: set[str] = set()

    @_part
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
            if self.see(tool, args) is None:
                return
            marks = self.fill_shown(ident, code, keep)

    def fill_shown(self, ident, code, keep):
        self.trace.append({'kind': 'show_link', 'line': ident, 'code': code})
        marks = self.fit_index()['marks']
        self.fill_facts([i for i, mark in marks.items() if mark.get('own') == code], max(keep, self.tail() + self.limits.chain_facts_keep))
        return marks

    def open_refs(self, live: Any) -> list[str]:
        return [need for _, need in self.refs if need in live and need not in self.ref_values]

    def refuse_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or self.left() < self.limits.trail_room or self.clock() > self.limits.hunt_by or (not self.open_refs(live)):
            return ''
        self.refuse_trailed = True
        kept = self.hold_mark
        text, _ = self.trail(self.limits.hunt_by)
        self.hold_mark = kept
        return text + 'Search for those values now and buy what fits; end without a purchase only if nothing does.' if text else ''

    def early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.left() < self.limits.trail_room or self.clock() > self.limits.hunt_by or (not self.open_refs(live)):
            return ''
        kept = (self.trails, self.trail_blocks, self.hold_mark)
        self.trails, self.trail_room = (0, self.limits.early_trails)
        try:
            text, _ = self.trail(self.limits.hunt_by)
        finally:
            (self.trails, self.trail_blocks, self.hold_mark), self.trail_room = (kept, None)
        self.trace.append({'kind': 'early_trail', 'left': self.left(), 'values': list(self.ref_values.values())[:3]})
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
        return (len(self.rows), sum((len(tools) for tools in self.views.values())), len(self.link_notes), self.link_news)

    def trail_due(self) -> bool:
        mark = self.chain_mark()
        if mark == self.trail_mark:
            return False
        return self.trail_spare() or (mark[:2] != self.trail_seen and self.cost < self.limits.spend_soft and (self.clock() <= self.limits.wind_down))

    def trail_spare(self) -> bool:
        return self.trails < min(self.limits.trail_cap if self.left() > self.limits.trail_cap_steps else self.limits.trail_cap_tight, self.trail_room or self.limits.trail_cap)

    def trail_text(self, seen: list[str], asked: bool, lost: list[str], pending: list[str]) -> tuple[str, bool]:
        text = ''
        if seen:
            text += '[Aura opened the pages a requirement points at]\n' + '\n'.join(seen[-6:]) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((f'{k} -> {v}' for k, v in self.ref_values.items())) + '\n'
        if asked:
            self.trail_lost = lost
        lost = [line for line in self.trail_lost if any((line.startswith(p) for p in pending))]
        return self.hold_text(pending, asked, text, lost)

    def hold_text(self, pending, asked, text, lost):
        state = self.chain_mark()
        spare = self.left() - self.finish_steps()
        hold = bool(pending) and state != self.hold_mark and (spare > 0) and (self.clock() <= self.limits.wind_down)
        if pending:
            self.trace.append({'kind': 'chain_open', 'needs': [p[:80] for p in pending[:3]], 'left': self.left(), 'spare': spare, 'room': self.chain_room(), 'asked': asked, 'held': hold})
        if hold:
            self.trail_blocks += 1
            self.hold_mark = state
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3] or pending[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

    def trail_chains(self, got: dict[str, Any], pending: list[str], tool: str | None, target: str | None, mark: Any, stop: float | None) -> tuple[list[str], bool, list[str]]:
        reach: list[str] = []
        again = False
        lost = []
        for chain in _items(got.get('chains')):
            if not isinstance(chain, dict):
                continue
            said = str(chain.get('need') or '').strip()
            need = next((p for p in pending if p == said), None) or (pending[0] if len(pending) == 1 else None) or next((p for p in pending if said and p.partition(':')[2].strip() == said), None)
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
                self.ref_values[need] = self.paired_value(need, ids, kept)
                self.version += 1
                continue
            if gap is not None and words and tool and target and all((self.page_read(i) for i in ids[:gap])):
                opens, news = self.find_link(need, gap, str(hole.get('about') or ''), words, on)
                if opens or news:
                    reach += [i for i in opens if i not in reach]
                    lost.append(f'{need} -> find {about} (search: {words})')
                    continue
            ended, settled = self.chain_ending(chain, links, ids)
            if ended and (not settled):
                note, said = self.doubt_wording(ids, links, need)
                if ids[-1] not in self.link_dead.get(need, []):
                    self.dead_end(need, links, ids, note)
                    lost.append(said)
                    self.trace.append({'kind': 'chain_doubt', 'need': need[:80], 'last': ids[-1]})
                    continue
            doubt = self.recheck_links(need, links, ids, stop)
            if doubt is not None:
                again = again or doubt[0]
                reach += [i for i in doubt[1] if i not in reach]
                continue
            if settled and links and all((self.page_read(i) for i in ids)):
                self.ref_values[need] = self.paired_value(need, ids, str(chain['value']).strip())
                self.version += 1
                continue
            if ended:
                if str(chain.get('value') or '').strip():
                    self.ref_values[need] = self.paired_value(need, ids, str(chain['value']).strip())
                    self.version += 1
                else:
                    lost.append(said)
                    self.trace.append({'kind': 'chain_doubt', 'need': need[:80], 'last': ids[-1]})
                continue
            reach = self.closed_or_lost(ids, reach, lost, need, about, words)
        return (reach, again, lost)

    def paired_value(self, need: str, ids: list[str], value: str) -> str:
        if not value or not ids or self.negated_ref(need) or re.search('\\b(?:any|anything)\\s+but\\b', need, re.I):
            return value
        record = self.full.get(ids[-1]) or {}
        prop = need.partition(':')[0].strip()
        own = next((str(v) for k, v in (_fact_block(record) or {}).items() if _names(_spelled(prop), _spelled(k))), '')
        words = set(re.findall('[a-z0-9]+', value.lower()))
        if own and (not words <= set(re.findall('[a-z0-9]+', own.lower()))):
            return value
        partner = _pair_partner(value, ' '.join((s for s in _strings(record) if len(s.split()) >= 4)), prop)
        if not partner or partner.lower() == value.lower():
            return value
        self.trace.append({'kind': 'paired_value', 'need': need[:80], 'own': value, 'partner': partner})
        return partner

    def chain_hole(self, gap, links, chain, on):
        hole = links[gap] if gap is not None else {}
        about = str(hole.get('about') or '') or 'the listing it points at'
        words = str(hole.get('find') or '').strip()
        look = [i for part in links + [chain] for i in (str(x).strip() for x in _items(part.get('open'))) if i in self.rows and i not in on and (not self.page_read(i))]
        return (about, hole, look, words)

    def chain_ending(self, chain, links, ids):
        settled = chain.get('done') is True and bool(str(chain.get('value') or '').strip())
        ended = bool(links) and all((self.page_read(i) for i in ids)) and (not str(links[-1].get('find') or '').strip())
        return (ended, settled)

    def doubt_wording(self, ids, links, need):
        before = f'the page of {ids[-2]} points at' if len(ids) >= 2 else 'the requirement describes'
        told = str(links[-1].get('about') or '').strip()
        note = f'{ids[-1]} neither states the value this requirement needs nor names a further listing, so it is not the listing {before}'
        said = f'{need} -> {note}; find and open the listing that matches every part of that description' + (f' ({told[:200]})' if told else '')
        return (note, said)

    def closed_or_lost(self, ids, reach, lost, need, about, words):
        closed = [i for i in ids if i in self.rows and (not self.page_read(i))]
        if closed:
            reach += [i for i in closed if i not in reach]
        else:
            lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
        return reach

    @_soft('')
    def walk_kept(self, need: str, chain: dict[str, Any], ids: list[str]) -> str:
        walk = self.walks.get(need)
        if not walk or walk.end != 'done' or (not walk.ids) or (len(walk.shops) != len(walk.ids)) or (len(walk.said) != len(walk.ids)):
            return ''
        if not all((self.page_read(i) for i in walk.ids)):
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
        last, shop = (walk.ids[-1], walk.shops[-1])
        record = self.viewed(last) or self.full.get(last)
        block = (_fact_block(record) if isinstance(record, dict) else None) or {}
        values = list(dict.fromkeys((str(v).strip().lower() for k, v in block.items() if _names(spelled, _spelled(str(k))) and isinstance(v, (str, int, float)) and (not isinstance(v, bool)) and str(v).strip() and (str(v).strip().lower() not in NO_NAME))))
        if len(values) != 1:
            return ''
        later = _sentences(self.shop_note(last, shop))[1:]
        if any((_mentions(s, prop) or _mentions(s, values[0]) for s in later)):
            return ''
        self.trace.append({'kind': 'trail_kept', 'need': need[:80], 'ids': list(walk.ids), 'set_aside': at, 'value': values[0]})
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
        return all((any((_same_amount(a, b) and (not a[1] or a[1] == b[1] or _prefix_apart(a[1], b[1])) for b in mine)) for a in _amounts(tail)))

    def description_words(self, shop, page, prop, tail):
        vocab = set().union(*(_note_words(' '.join((str(v) for v in (_fact_block(r) or {}).values()))) for r in self.full.values()))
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
        lines: list[str] = []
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
        values = [str(v).strip() for k, v in (_fact_block(record) or {}).items() if _names(spelled, _spelled(str(k))) and isinstance(v, (str, int, float)) and str(v).strip()]
        texts = [t for t in [self.shop_note(ident)] + _strings(record) if len(t.strip()) >= NOTE_MIN]
        said = [s for t in texts for s in _sentences(t) if _mentions(s, prop) or any((_mentions(s, v) for v in values))]
        said = list(dict.fromkeys(said))[:PAIR_SENTENCES]
        if said:
            lines.append(f"{ident} (property {prop}; the page's own value: {', '.join(dict.fromkeys(values[:2])) or 'not stated'}): " + ' | '.join((s[:PAIR_CHARS] for s in said)))

    def trail_prompt(self, pending: list[str]) -> str:
        records = self.trail_records(pending)
        prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
        if self.request:
            prompt += TRAIL_REQUEST + self.request
        pairs = self.pair_notes(pending)
        if pairs:
            prompt += TRAIL_PAIRS + '\n'.join(pairs)
            self.trace.append({'kind': 'trail_pairs', 'lines': len(pairs), 'ids': [p.split(' ', 1)[0] for p in pairs]})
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
        guess = self.heavy_guess(prompt)
        if self.cost + guess <= self.limits.spend_hard:
            return [LIGHT, HEAVY]
        self.trace.append({'kind': 'dear_trail_skipped', 'guess': round(guess, 4), 'cost': round(self.cost, 4)})
        return [LIGHT]

    @_part
    def trail(self, stop: float | None=None, read_by: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = self.open_refs(live)
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        asked = False
        if pending and tool and target:
            had = set(self.opened)
            self.follow_chains(pending, stop)
            seen += [f'{i}: ' + self.page_text(i, self.full[i])[:1500] for need in pending for i in self.followed(need) if i in self.full and i not in had]
        while pending and self.trail_due() and (self.cost < self.limits.spend_hard) and (stop is None or self.clock() <= stop) and (read_by is None or self.clock() <= read_by):
            asked, lost, mark, pending, reach = self.ask_trail(pending, tool, target, stop)
            self.open_each(tool, target, reach[:3], lambda ident: bool(tool and target) and (not (self.chain_room() < 1 or self.finished or self.rushed())), lambda ident, page: seen.append(f'{ident}: ' + self.show(page)[:1500]), False, True)
            if self.finished or self.chain_mark() == mark:
                break
        text, hold = self.trail_text(seen, asked, lost, pending)
        return (text, hold)

    def ask_trail(self, pending, tool, target, stop):
        self.trails += 1
        mark, asked = (self.chain_mark(), True)
        self.trail_seen = mark[:2]
        prompt = self.trail_prompt(pending)
        got = self.ask('trail', prompt, self.trail_models(prompt)) or {}
        self.trace.append({'kind': 'trail', 'pending': pending, 'got': _clip(got, 150)})
        reach, again, lost = self.trail_chains(got, pending, tool, target, mark, stop)
        pending = [p for p in pending if p not in self.ref_values]
        if again:
            self.link_news += 1
        return (asked, lost, mark, pending, reach)

    def not_maker_keys(self) -> tuple[Any, ...]:
        return (self.id_key, self.category_key(), self.title_key())

    def name_fields(self, ident: str) -> list[tuple[str, str]]:
        not_names = self.not_maker_keys()
        row = self.rows.get(ident) or {}
        return [(k, v.strip()) for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and (k not in not_names) and (v.strip().lower() not in NO_NAME)]

    def names_in(self, ident: str, about: str) -> bool:
        return any((_mentions(about, value) for _, value in self.name_fields(ident)))

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        return [i for i in ids if i not in self.opened and self.names_in(i, about)]

    def opened_shop(self, about: str) -> list[str]:
        first = {i: n for n, i in enumerate(self.seen_order)}
        return [i for i in sorted(self.opened, key=lambda i: (first.get(i, len(first)), i)) if self.names_in(i, about)]

    def link_parts(self, about: str) -> list[str]:
        text = re.sub('\\s+', ' ', (about or '').lower())
        text = re.sub('\\b(?:or|and) the listing (?:that|its) page points? (?:you )?(?:on )?to\\b.*$', '', text)
        parts = [p.strip(' .;:()') for p in re.split(',|;|\\bwith\\b|\\band\\b|\\bwhere\\b', text)]
        return [p for p in parts if re.search('[a-z]{3,}|\\d', p)]

    def link_values(self, ident: str) -> list[str]:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        out: list[str] = []
        title = self.title_key()
        for key, value in list(record.items()) + list((_fact_block(record) or {}).items()):
            if key in (self.id_key, title) or not isinstance(value, (str, int, float)) or isinstance(value, bool):
                continue
            self.value_pieces(value, out)
        return list(dict.fromkeys(out))

    def value_pieces(self, value, out):
        for piece in re.split('[;,|/]', str(value)) + [str(value)]:
            piece = re.sub('\\s+', ' ', piece.strip().lower())
            if 2 <= len(piece) <= 40 and piece not in NO_NAME and (piece not in ('yes', 'no', 'true', 'false', 'new')):
                out.append(piece)

    def link_fit(self, ident: str, about: str) -> tuple[int, int, list[str]]:
        parts = self.link_parts(about)
        values = self.link_values(ident)
        missing = [part for part in parts if not any((_mentions(part, value) for value in values))]
        return (len(parts) - len(missing), len(parts), missing)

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
        return ' '.join((s for s in _sentences(note) if any((_mentions(s, n) for n in names))))

    @_soft(list)
    def link_check(self, ident: str, said: str, wanted: str) -> list[str]:
        roots = lambda text: [root for root in (next(iter(_note_words(word)), '') for word in re.findall('[a-z0-9]+', str(text).lower())) if root]
        block = _fact_block(self.full.get(ident) or {}) or {}
        want = _spelled(wanted)
        keys: dict[tuple[str, ...], list[tuple[str, str]]] = {}
        for key, value in block.items():
            name = tuple(roots(_words(str(key))))
            if name and (not _names(want, _spelled(_words(str(key))))) and str(value).strip() and (str(value).strip().lower() not in NO_NAME):
                keys.setdefault(name, []).append((str(key), str(value).strip()))
        return self.parts_unshown(said, roots, keys)

    def parts_unshown(self, said, roots, keys):
        others = self.record_words('keys')
        out: list[str] = []
        for part in self.link_parts(said):
            spoken, held, amounts = (roots(part), _note_words(part), _amounts(part))
            places = {name: next((n for n in range(len(spoken) - len(name) + 1) if tuple(spoken[n:n + len(name)]) == name), None) for name in keys}
            named = [name for name in keys if places[name] is not None and set(spoken) != set(name)]
            for name in named:
                place = places[name]
                if any((set(name) < set(other) for other in named)):
                    continue
                beside = spoken[max(0, place - 1):place] + spoken[place + 1:place + 2]
                if len(name) == 1 and any((root in others and root not in name for root in beside)):
                    continue
                shown = False
                for _, value in keys[name]:
                    pieces = [value] + re.split('[;,|/]', value)
                    shown = shown or any((_same_amount(a, b) for a in _amounts(value) for b in amounts)) or any((_note_words(piece) and _note_words(piece) <= held for piece in pieces))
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
            self.trace.append({'kind': 'follow_check', 'named': other[0], 'link': other[1]})
            return (True, [])
        if self.follow_adopt(need, ids):
            self.follow_chains([need], stop)
            return (True, [])
        fixed = self.link_fix(need, links, ids) if spare() else ''
        if fixed:
            noted(fixed)
            return (True, [])
        return self.weigh_links(need, ids, links)

    def weigh_links(self, need, ids, links):
        wanted = need.split(':', 1)[0] if ':' in need else ''
        told = False
        for at, ident in enumerate(ids):
            if not ident or ident not in self.full or (not self.trail_spare()):
                continue
            said = self.link_said(need, ids, at) or (_sentences(str(links[at].get('about') or '')) or [''])[0]
            lines = [line for line in self.link_check(ident, said, wanted) if f'{need}|{ident}|{line}' not in self.link_told]
            if lines:
                self.link_told.update((f'{need}|{ident}|{line}' for line in lines))
                self.link_notes.append(f'Code check of {ident}, for you to weigh: ' + '; '.join(lines[:3]) + f'. Whether {ident} is the listing meant is yours to say: name it again when it is, another listing or "find" when it is not.')
                self.trace.append({'kind': 'link_check', 'named': ident, 'shows': lines[:3]})
                told = True
        return (True, []) if told else None

    def link_known(self, need: str, about: str, words: str, on: set[str]) -> str:
        values = self.search_values(about, words)
        for ident in self.opened_shop(about):
            if ident in on or f'known|{need}|{ident}' in self.link_told:
                continue
            stack, leaves = ([self.full.get(ident) or self.rows.get(ident) or {}], [])
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack += list(node.values()) if isinstance(node, dict) else node
                else:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if values and all((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values)):
                self.link_told.add(f'known|{need}|{ident}')
                self.link_notes.append(f'Code check: {ident} is an opened page of a shop this description names, and its record holds every word of your search ("{words[:120]}"). When it is the listing meant, give its id for that link; when it is not, give "find" again and the search is run.')
                self.trace.append({'kind': 'link_known', 'id': ident})
                return ident
        return ''

    def search_values(self, about, words):
        not_names = self.not_maker_keys()
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40 and (k not in not_names) and (v.strip().lower() not in NO_NAME) for w in re.findall('[a-z0-9]{3,}', v.lower())}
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
        if any((unit in units and other in units for units in under.values())):
            return True
        known = set().union(*under.values()) if under else set()
        return False if unit in known and other in known else None

    def units_by_key(self):
        under: dict[frozenset[str], set[str]] = {}
        for record in self.full.values():
            for key, value in (_fact_block(record) or {}).items():
                under.setdefault(frozenset(_note_words(_words(str(key)))), set()).update((u for _, u in _amounts(value) if u))
        return under

    def link_spellings(self, words: str, texts: list[str]) -> list[str]:
        low = ' '.join(words.lower().split())
        out: list[str] = []
        for written, amount in _amount_texts(low):
            forms = self.other_forms(texts, written, amount)
            up = self.unit_up(amount[1]) if amount[0] >= 1000 else ''
            if up and self.unit_kin(up, amount[1]):
                forms.append(f'{amount[0] / 1000:g}{up}')
            out += [low.replace(written, form) for form in dict.fromkeys(forms)]
        return [query for query in dict.fromkeys(out) if query != low]

    def other_forms(self, texts, written, amount):
        forms: list[str] = []
        for text in texts:
            forms += [other for other, got in _amount_texts(text) if other != written and _same_amount(amount, got) and (got[1] == amount[1] or (_prefix_apart(got[1], amount[1]) and self.unit_kin(got[1], amount[1]) is not False))]
        return forms

    def link_drops(self, words: str, keep: str) -> list[str]:
        tokens = self.amount_tokens(words)
        rows = [_text_words(_dump(row)) for row in self.rows.values()]
        held = [sum((1 for have in rows if set(re.findall('[a-z0-9]+', token.lower())) <= have)) for token in tokens]
        order = sorted(range(len(tokens)), key=lambda n: (held[n], -n))
        out = [' '.join((t for m, t in enumerate(tokens) if m != n)) for n in order if tokens[n].lower() != keep.lower()]
        return [query for query in dict.fromkeys(out) if query.strip() and query.strip().lower() != keep.lower()]

    def amount_tokens(self, words):
        tokens: list[str] = []
        for part in words.split():
            if tokens and re.fullmatch('\\d[\\d.,/]*', tokens[-1]) and _amount_texts(tokens[-1] + ' ' + part):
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
                return (ids, True)
            mark = self.call_mark(tool, more)
            if mark in walked or mark not in self.read_calls:
                return (ids, False)
            walked.add(mark)
            args, seen = (more, self.read_calls[mark])
            ids += [i for i, _ in self.records_in(seen) if i not in ids]

    def link_query(self, query: str, shop_on: bool=False) -> tuple[list[str], int | None, bool] | None:
        plan = self.value_template()
        if not plan or not query.strip():
            return None
        tool, base, field = plan
        faults: list[str] = []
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
            return (ids, page[0] if page else None, whole)
        return self.read_further(page, first, tool, args, seen, query)

    def read_shop_on(self, query, page, tool, args, seen):
        cap, keep = (self.limits.link_shop_pages, self.limits.link_shop_keep)
        event = {'kind': 'link_shop_on', 'words': query[:80], 'count': page[0] if page else None, 'room': self.chain_room()}
        self.trace.append(event)
        took, _ = self.read_on(tool, args, seen, lambda spent: spent < cap and self.chain_room() > keep and (not self.rushed()))
        ids, whole = self.pages_seen(tool, args, seen)
        event.update({'read': len(ids), 'pages': took, 'whole': whole})
        return (ids, whole)

    def read_further(self, page, first, tool, args, seen, query):
        more = -(-(page[0] - len(first)) // len(first)) if page and first and (page[0] > len(first)) else 0
        fits = more <= self.chain_room() - 1
        deeper = 0 if fits or not more else min(more, self.deep_room())
        took, _ = self.read_on(tool, args, seen, lambda spent: (fits or spent < deeper) and (not self.rushed()))
        if deeper:
            self.deep_read += took
            self.trace.append({'kind': 'link_pages', 'words': query[:80], 'count': page[0] if page else None, 'more': more, 'room': deeper, 'pages': took})
        ids, whole = self.pages_seen(tool, args, seen)
        return (ids, page[0] if page else None, whole)

    def link_try(self, entry: dict[str, Any], query: str, on: set[str], way: str) -> list[str]:
        got = self.link_query(query, way == 'shop')
        if got is None:
            return []
        ids, count, whole = got
        return self.keep_try(query, ids, on, entry, count, way, whole)

    def keep_try(self, query, ids, on, entry, count, way, whole):
        key = ' '.join(query.lower().split())
        fresh = [i for i in ids if i not in on and i not in entry['ids'] and (not self.page_read(i))]
        if key not in entry['tries']:
            self.trace.append({'kind': 'link_search', 'words': query[:80], 'rows': ids[:4], 'found': count, 'read': len(ids), 'way': way})
        entry['tries'][key] = (count if isinstance(count, int) else len(ids), len(ids), whole)
        entry['ids'] += fresh
        return fresh

    @_soft(lambda: ([], False))
    def find_link(self, need: str, at: int, about: str, words: str, chain: list[str]) -> tuple[list[str], bool]:
        if not self.value_template() or need in self.link_gone:
            return ([], False)
        entry = self.link_rows.get(need)
        if not entry or entry['at'] != at:
            entry = self.link_rows[need] = {'at': at, 'about': about, 'tries': {}, 'ids': []}
        entry['about'] = about or entry['about']
        on = set(chain) | set(self.link_dead.get(need, []))
        had = (len(entry['tries']), len(entry['ids']))
        if self.trail_spare() and self.link_known(need, about, words, on):
            return ([], True)
        name = self.link_shop_name(about, words, chain, at)
        single = bool(name)
        if single:
            if f'single|{need}|{name}' not in self.link_told:
                self.link_told.add(f'single|{need}|{name}')
                self.trace.append({'kind': 'link_shop_named', 'need': need[:80], 'shop': name, 'words': words[:80]})
            fresh, last = (self.link_try(entry, name, on, 'shop'), name)
        else:
            fresh, last = (self.link_try(entry, words, on, 'named'), words)
        fresh, last = self.wider_tries(fresh, single, name, words, entry, on, last)
        news = (len(entry['tries']), len(entry['ids'])) != had
        if news:
            self.link_news += 1
            self.trace.append({'kind': 'link_rank', 'about': about[:120], 'ranked': [(i, self.link_fit(i, about)[0]) for i in self.link_order([i for i in entry['ids'] if not self.page_read(i)], about + ' ' + need)[:4]]})
        shown = entry['tries'].get(' '.join(last.lower().split()))
        return ([fresh[0]] if len(fresh) == 1 and shown is not None and shown[2] else [], news)

    def link_shop_name(self, about, words, chain, at):
        name = self.link_shop(about, words, {v.lower() for i in chain for _, v in self.name_fields(i)})
        name = self.link_shop(about, words, {v.lower() for i in chain[:at] for _, v in self.name_fields(i)}) or name
        return name

    def wider_tries(self, fresh, single, name, words, entry, on, last):
        if not fresh and (not single):
            texts = [_dump(self.full.get(i) or self.rows.get(i) or {}) for i in self.rows if name and any((v.lower() == name.lower() for _, v in self.name_fields(i)))]
            for query in self.link_spellings(words, texts):
                fresh, last = (self.link_try(entry, query, on, 'spelled'), query)
                if fresh:
                    break
        if not fresh and name and (not single):
            fresh, last = (self.link_try(entry, name, on, 'shop'), name)
        listed = entry['tries'].get(' '.join(name.lower().split())) if name else None
        if not single and (not fresh and (not name) or (listed is not None and (not listed[2]))):
            for query in self.link_drops(words, name):
                if self.chain_room() < 2 and ' '.join(query.lower().split()) not in entry['tries']:
                    break
                got = self.link_try(entry, query, on, 'dropped')
                if got:
                    fresh, last = (got, query)
                    break
        return (fresh, last)

    @_soft(None)
    def dead_end(self, need: str, links: list[dict[str, Any]], ids: list[str], note: str) -> None:
        last, at = (ids[-1], len(ids) - 1)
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
            mine = [i for i in self.shop_ids(key, name) if i not in on and (not self.page_read(i))]
            entry['ids'] = [i for i in entry['ids'] if i in mine] + [i for i in mine if i not in entry['ids']]
        self.link_news += 1

    def link_order(self, ids: list[str], said: str) -> list[str]:
        return sorted(ids, key=lambda i: (0 if self.same_amounts(said, i) else 1, -self.link_fit(i, said)[0]))

    def same_amounts(self, said: str, ident: str) -> list[tuple[str, str]]:
        text = _dump(self.rows.get(ident) or {})
        return [(written, other) for written, amount in _amount_texts(said) for other, got in _amount_texts(text) if other != written and _same_amount(amount, got) and (got[1] == amount[1] or (_prefix_apart(got[1], amount[1]) and self.unit_kin(got[1], amount[1]) is not False))]

    @_soft('')
    def rows_note(self, pending: list[str], room: int) -> str:
        heads: list[str] = []
        lists: list[list[str]] = []
        for need in pending:
            entry = self.link_rows.get(need)
            if not entry or not (entry['tries'] or entry['ids']):
                continue
            self.rows_block(need, entry, heads, lists)
        if not heads:
            return ''
        left = _fit_lists(lists, room - len(TRAIL_ROWS) - len(TRAIL_PICK) - sum((len(head) + 60 for head in heads)))
        if any(left):
            self.trace.append({'kind': 'trail_rows_left_off', 'rows': left})
        blocks = [head + '\n' + '\n'.join(lines + ([f'({gone} more rows were found and are not listed here)'] if gone else [])) for head, lines, gone in zip(heads, lists, left)]
        return TRAIL_ROWS + '\n'.join(blocks) + TRAIL_PICK

    def rows_block(self, need, entry, heads, lists):
        off = set(self.link_dead.get(need, []))
        rows = [i for i in entry['ids'] if i in self.rows and i not in off and (not self.page_read(i))]
        ran = '; '.join((f'"{query}": ' + ('no row' if not count else f'{count} rows, ' + ('all read' if whole or read >= count else f'{read} read')) for query, (count, read, whole) in entry['tries'].items()))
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
        self.next: Any = ''
        self.pages = 0
        self.total: int | None = None
        self.size = 0
        self.blind = False
        self.reach = 0
        self.tried: set[str] = set()
        self.live: set[str] = set()

    @property
    def ended(self) -> bool:
        return self.next is None and (not self.blind)

class _Walk:

    def __init__(self, need: str) -> None:
        self.pointer = need
        self.ids: list[str] = []
        self.shops: list[str] = []
        self.sure: list[bool] = []
        self.said: list[str] = []
        self.open: list[str] = []
        self.end = ''

class _Sweep:

    def __init__(self, pointer: str, about: str, name: str, key: str, shop: _Shop, keep: int, lean: bool, start: int, hold: int):
        self.pointer, self.about, self.name, self.key, self.shop = (pointer, about, name, key, shop)
        self.keep, self.lean, self.start, self.hold = (keep, lean, start, hold)
        self.clear_reads()
        self.vq: str | None = None
        self.vrows: list[str] = []
        self.vnext: Any = ''
        self.vdone = False
        self.sure = ''
        self.picked = ''
        self.judged: tuple[str, ...] | None = None

    def clear_reads(self):
        self.whole: bool | str | None = None
        self.asks: list[tuple[int, int, list[str]]] | None = None
        self.plan: list[tuple[int, int, list[str]]] = []
        self.query: list[str] = []
        self.listed: list[str] | None = None
        self.hits = 0
        self.asked = 0
        self.views = 0
        self.learnt = False
        self.probed: set[str] = set()
        self.passed: list[str] = []
        self.on = ''
        self.reopened = 0

class Follow:

    def _state(self) -> None:
        self.walks: dict[str, _Walk] = {}
        self.walk_links = -1
        self.pointer_checked: set[str] = set()
        self.follow_spent = 0
        self.shop_key: str | None = None
        self.shop_lists: dict[str, _Shop] = {}
        self.shop_tried: set[str] = set()
        self.shop_ranked = False
        self.fix_tried: set[str] = set()
        self.word_cache: tuple[int, set[str]] = (-1, set())
        self.unit_cache: tuple[int, dict[str, list[float]]] = (-1, {})
        self.values_widen = False

    def record_words(self, kind: str) -> set[str]:
        if kind == 'units':
            return set(self.unit_sizes())
        if self.word_cache[0] != len(self.full):
            self.word_cache = (len(self.full), set().union(*(_note_words(' '.join((str(k).replace('_', ' ') for k in _fact_block(record) or {}))) for record in self.full.values())))
        return self.word_cache[1]

    def unit_sizes(self) -> dict[str, list[float]]:
        if self.unit_cache[0] != len(self.full):
            sizes: dict[str, list[float]] = {}
            for record in self.full.values():
                for value in (_fact_block(record) or {}).values():
                    for number, unit in _amounts(value):
                        if unit:
                            sizes.setdefault(unit, []).append(number)
            self.unit_cache = (len(self.full), sizes)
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
        return len(word) > 1 and (not self.amount_word(word)) and (word not in self.record_words('units'))

    def fact_text(self, ident: str) -> str:
        return ' '.join((str(v) for v in (_fact_block(self.viewed(ident) or {}) or {}).values()))

    def fact_words(self, ident: str) -> set[str]:
        return _note_words(self.fact_text(ident))

    def label_words(self, ident: str) -> set[str]:
        cat_key = self.category_key()
        return _note_words((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else set()

    def shop_note(self, ident: str, name: str='') -> str:
        record = self.viewed(ident)
        if not isinstance(record, dict):
            return ''
        names = [name] if name else [v for k, v in self.name_fields(ident) if self.shop_key in (None, k)]
        skip = set(self.not_maker_keys()) | set(self.row_keys)
        texts: list[str] = []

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
        return next((t for t in texts if any((_mentions(t, n) for n in names))), '')

    def note_self(self, note: str, shop: str) -> str:
        kept: list[str] = []
        skip = {shop.lower()}
        for at, sentence in enumerate(_sentences(note)):
            if at and (self.shop_named(sentence, skip) or self.shop_words(sentence, skip)):
                break
            if NOTE_ELSE not in sentence.lower():
                kept.append(re.sub("(?i)\\b(?:and |but )?(?:(?:is|are|was|does) ?)?(?:not\\b|n't)[^,.;]*", ' ', sentence))
        return ' '.join(kept)

    def said_of(self, pointer: str, shop: str) -> str:
        low = pointer.lower()
        if not shop or shop.lower() not in low:
            return ' , ' + pointer
        at = low.find(shop.lower())
        after = re.sub("^'s\\b", '', pointer[at + len(shop):])
        if any((pointer == need for _, need in self.refs)):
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
        said, have = (_note_words(tail), _note_words(text))
        given, plain = self.given_words(shop, ident, ids, said)
        amounts, mine = (_amounts(tail), _amounts(text))
        block = _fact_block(self.viewed(ident) or {}) or {}
        facts = _amounts(' '.join((str(v) for v in block.values())))
        met = [any((_same_amount(a, b) for b in mine)) for a in amounts]
        near = [hit or any((_same_amount(a, b) for b in facts if b[1] or not a[1])) for a, hit in zip(amounts, met)]
        stated, theirs, told = self.own_stated(about, text, block, ident, plain, said, amounts)
        ranks = any((w in NOTE_COUNTS.split() for w in re.findall('[a-z]+', tail.lower())))
        return {'given': given, 'held': given & have, 'amounts': amounts, 'met': met, 'near': near, 'ranks': ranks, 'cover': told / (len(stated) + len(theirs)) if stated or theirs else 1.0}

    def given_words(self, shop, ident, ids, said):
        values = set(self.shop_lists[shop.lower()].live if shop.lower() in self.shop_lists else ())
        for other in dict.fromkeys([ident] + list(ids)):
            values |= self.fact_words(other) or _note_words(self.note_self(self.shop_note(other, shop), shop))
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(ident) | _note_words(NOTE_POINTING)
        given = {w for w in said & values if self.value_word(w)} - plain
        return (given, plain)

    def own_stated(self, about, text, block, ident, plain, said, amounts):
        wanted = _note_words(about)
        first = (_sentences(text) or [''])[0]
        rest = ' '.join((part for part in re.split(',|\\band\\b|\\bwith\\b', first) if not (wanted and wanted <= _note_words(part))))
        asked = ' '.join((str(v) for k, v in block.items() if wanted and wanted <= _note_words(str(k).replace('_', ' '))))
        theirs = [b for b in _amounts(rest) if not any((_same_amount(b, c) for c in _amounts(asked)))]
        own = self.fact_words(ident)
        stated = {w for w in (_note_words(rest) & own if own else _note_words(rest)) if self.value_word(w)} - plain - _note_words(asked)
        told = len(stated & said) + sum((1 for b in theirs if any((_same_amount(a, b) for a in amounts))))
        return (stated, theirs, told)

    def note_denies(self, ident: str, pointer: str, shop: str) -> set[str]:
        note = self.shop_note(ident, shop)
        if not note:
            return set()
        tail = self.said_of(pointer, shop)
        said = _note_words(tail)
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(ident) | _note_words(NOTE_POINTING)
        plain |= {w for span in re.findall("(?i)(?:\\bnot\\b|n't)([^,.;]*)", tail) for w in _note_words(span)}
        out = self.spans_denied(shop, note, said, plain)
        out = self.facts_denied(tail, ident, said, out)
        if out and ident not in self.denied:
            self.denied.add(ident)
            self.trace.append({'kind': 'note_denies', 'id': ident, 'shop': shop, 'words': sorted(out)[:6]})
        return out

    def spans_denied(self, shop, note, said, plain):
        out: set[str] = set()
        skip = {shop.lower()}
        for at, sentence in enumerate(_sentences(note)):
            if at and (self.shop_named(sentence, skip) or self.shop_words(sentence, skip)):
                break
            for span in re.findall("(?i)(?:\\bnot\\b|n't)([^,.;]*)", sentence):
                out |= {w for w in _note_words(span) & said if self.value_word(w)} - plain
        return out

    def facts_denied(self, tail, ident, said, out):
        negated = {w for span in re.findall("(?i)(?:\\bnot\\b|n't)([^,.;]*)", tail) for w in _note_words(span)}
        for key, value in (_fact_block(self.viewed(ident) or {}) or {}).items():
            words = _note_words(_words(str(key)))
            if str(value).strip().lower() in ('no', 'false') and words and (words <= said) and (not words & negated):
                out |= words
        return out

    def note_fit(self, ident: str, pointer: str, shop: str, ids: list[str], about: str) -> bool:
        if self.note_denies(ident, pointer, shop):
            return False
        got = self.note_match(ident, pointer, shop, ids, about)
        if not got or got['ranks'] or (not (got['given'] or got['amounts'])):
            return False
        return got['held'] == got['given'] and all(got['near']) and (got['cover'] >= NOTE_COVER)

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
        self.trace.append({'kind': 'link_pick', 'shop': shop, 'rows': len(viewed), 'pick': pick, 'why': str(got.get('why') or '')[:120]})
        return pick

    def listing_lines(self, viewed, shop):
        title, label = (self.title_key(), self.category_key())
        lines = []
        for ident in viewed:
            record = self.viewed(ident) or {}
            row = self.rows.get(ident) or {}
            lines.append(_dump({'id': ident, 'title': str(row.get(title) or '')[:160] if title else '', 'category': row.get(label) if label else '', 'facts': _fact_block(record) or {}, 'seller_note': self.shop_note(ident, shop)})[:1500])
        return lines

    def note_pick(self, ids: list[str], pointer: str, shop: str, about: str, wide: bool=False) -> tuple[list[str], list[str]]:
        noted = [i for i in ids if self.shop_note(i, shop) and (not self.note_denies(i, pointer, shop))]
        if len(noted) <= 1:
            return (list(noted), noted)
        got, score = self.note_scores(pointer, shop, ids, about, noted)
        top = [i for i in noted if score[i] == max(score.values())]
        if len(top) > 1:
            near = {i: sum(got[i].get('near') or []) for i in top}
            top = [i for i in top if near[i] == max(near.values())]
        if wide and len(top) == 1:
            close = [i for i in noted if i != top[0] and score[i] > NOTE_MARGIN * score[top[0]]]
            top = top + close if close or score[top[0]] <= 0 else top
        return (top, noted)

    def note_scores(self, pointer, shop, ids, about, noted):
        got = {i: self.note_match(i, pointer, shop, ids, about) or {} for i in noted}
        has = {i: set(got[i].get('held') or ()) | {f'#{n}' for n, hit in enumerate(got[i].get('met') or []) if hit} for i in noted}
        counts: dict[str, int] = {}
        for i in noted:
            for word in has[i]:
                counts[word] = counts.get(word, 0) + 1
        score = {i: round(sum((1.0 / counts[w] for w in sorted(has[i]))), 6) for i in noted}
        return (got, score)

    def note_holds(self, ident: str, shop: str, forms: list[str]) -> bool:
        text = self.note_self(self.shop_note(ident, shop), shop) + ' ' + self.fact_text(ident)
        words, amounts = (_note_words(text), _amounts(text))
        for form in forms:
            said = _amounts(form)
            if all((any((_same_amount(a, b) for b in amounts)) for a in said)) if said else _note_words(form) <= words:
                return True
        return False

    def next_pointer(self, note: str, skip: set[str], about: str='') -> str:
        named = [s for s in _sentences(note) if self.shop_named(s, skip) or self.shop_words(s, skip)]
        wanted = _note_words(about)
        return next((s for s in named if wanted and wanted <= _note_words(s)), named[0] if named else '')

    def same_pointer(self, note: str, shop: str) -> str:
        pointing = _note_words(NOTE_POINTING)
        for at, sentence in enumerate(_sentences(note)):
            kept = re.sub("(?i)\\b(?:and |but )?(?:(?:is|are|was|does) ?)?(?:not\\b|n't)[^,.;]*", ' ', sentence)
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
        self.trace.append({'kind': 'next_pointer', 'shop': shop, 'from': page, 'link': link, 'steps': steps, 'onward': bool(onward), 'pointer': pointer[:120]})
        return onward

    def settle_same_link(self, shop, key, walk, page, pointer, about, start):
        state = self.shop_lists.get(shop.lower()) or _Shop()
        link = ''
        while not self.finished and (not self.rushed()):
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
            if not unread and state.next not in (None, '') and (state.pages < self.limits.shop_pages):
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
            walk.end, walk.pointer = ('lost', pointer)
        return onward

    def shop_named(self, text: str, skip: set[str]) -> tuple[str, str] | None:
        low = str(text or '').lower()
        best: tuple[int, int, str, str] | None = None
        for ident in self.seen_order:
            for key, value in self.name_fields(ident):
                if value.lower() in skip:
                    continue
                hit = re.search('(?<![a-z0-9])' + re.escape(value.lower()) + '(?![a-z0-9])', low)
                if hit and str(text)[hit.start():hit.start() + 1].isupper():
                    rank = (0 if key == self.shop_key else 1, hit.start(), key, value)
                    best = rank if best is None or rank[:2] < best[:2] else best
        return (best[2], best[3]) if best else None

    def shop_words(self, text: str, skip: set[str]) -> list[str]:
        plain = self.plain_names()
        stop = NOTE_STOP.split()
        found: list[tuple[int, int, str]] = []
        for hit in re.finditer('(?<![A-Za-z0-9])[A-Z][A-Za-z]{3,}(?![A-Za-z0-9])', str(text or '')):
            word = hit.group(0)
            low = word.lower()
            if low in skip or low in plain or low in stop or (low in self.shop_tried):
                continue
            cued, starts = self.cued_word(text, hit, stop)
            if cued or not starts:
                found.append((0 if cued else 1, hit.start(), word))
        return list(dict.fromkeys((w for _, _, w in sorted(found))))

    def plain_names(self):
        cat_key = self.category_key()
        plain: set[str] = set()
        for row in self.rows.values():
            plain |= set(re.findall('[a-z]+', str(row.get(cat_key) or '').lower())) if cat_key else set()
        for item in self.items:
            plain |= set(re.findall('[a-z]+', (item.name + ' ' + (item.shelf or '')).lower()))
        return plain

    def cued_word(self, text, hit, stop):
        before = text[:hit.start()].rstrip()
        starts = not before or before[-1] in '.!?:'
        last = before.lower().split()[-2:]
        cued = text[hit.end():hit.end() + 2] == "'s" or last[-1:] in (['from'], ['by']) or (len(last) == 2 and last[0] in ('from', 'by') and (last[1] not in stop) and last[1].isalpha())
        return (cued, starts)

    def shop_ids(self, key: str, value: str) -> list[str]:
        return [i for i in self.seen_order if str((self.rows.get(i) or {}).get(key) or '').strip().lower() == value.lower()]

    @_part
    def shop_search(self, query: str, page: tuple[str, Any] | None=None) -> tuple[Any, dict[str, Any] | None]:
        plan = self.value_template()
        if not plan or not query.strip():
            return (None, None)
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query.strip(), **({page[0]: page[1]} if page else {})}, self.schemas.get(tool), 'args', faults)
        if faults:
            return (None, None)
        return self.search_once(tool, args)

    def search_once(self, tool, args):
        mark = self.call_mark(tool, args)
        if mark in self.read_calls:
            return (self.read_calls[mark], args)
        reply = self.see(tool, args)
        if reply is None:
            return (None, None)
        seen = reply.get('observation')
        return (seen, args)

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
            return (self.limits.values_shop_steps, self.limits.values_follow_steps, self.limits.values_shop_pages)
        return (self.limits.shop_steps, self.limits.follow_steps, self.limits.shop_pages)

    def follow_room(self, spent: int, keep: int | None=None, sweep: _Sweep | None=None) -> int:
        if keep is None:
            keep = self.chain_keep()
        shop_steps, follow_steps, _ = self.sweep_caps(sweep)
        return min(shop_steps - spent, follow_steps - self.follow_spent, self.left() - self.tail() - keep)

    def side_room(self) -> int:
        side, many = (self.roles.get('compare'), self.compare_target())
        if not side or not many or self.compare_facts() is False:
            return 1
        shown, whole = (self.tool_keys.get(side), self.tool_keys.get(self.roles.get('offer') or self.roles.get('open') or ''))
        if shown and whole and (not whole <= shown):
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
        seen = reply.get('observation')
        return seen if seen is not None else {}

    def page_view(self, ident: str, keep: int | None=None) -> bool:
        tool = self.roles.get('offer') or self.roles.get('open')
        if not tool or tool in self.views.get(ident, ()) or ident not in self.rows:
            return False
        return self.view_one(tool, ident, self.tail() + 2 if keep is None else keep) is not None

    def facts_view(self, ident: str, keep: int) -> bool:
        tool = self.facts_tool()
        if not tool or tool == (self.roles.get('offer') or self.roles.get('open')) or _fact_block(self.viewed(ident) or {}) or ((tool, ident) in self.factless):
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
        side, many = (self.roles.get('compare'), self.compare_target())
        if self.finished or self.rushed() or self.left() <= keep:
            return 0
        return self.open_batch(side, many, room, batch, before, keep)

    def open_batch(self, side, many, room, batch, before, keep):
        if side and many and (room > 1) and (len(batch) >= 2):
            reply = self.open_ids(side, many, batch, True)
            if reply is not None:
                seen = reply.get('observation')
                rows = self.records_in(seen)
                if rows:
                    self.compare_ok = max(self.compare_ok, len(rows))
                    if any((_fact_block(r) for _, r in rows)):
                        self.note_facts(side, True)
                    return self.step - before
                self.compare_bad = min(self.compare_bad or 999, len(batch))
        if batch:
            self.page_view(batch[0], keep)
        return self.step - before

    def row_rank(self, ids: list[str], pointer: str) -> list[str]:
        said = _note_words(pointer)
        score = {i: len(said & _note_words(' '.join((str(v) for v in (self.rows.get(i) or {}).values() if isinstance(v, str))))) for i in ids}
        return sorted(ids, key=lambda i: -score[i])

    def ask_plan(self, pointer: str, name: str, key: str, about: str) -> list[tuple[int, int, list[str]]]:
        tail = self.said_of(pointer, name)
        labels, mine, titles, values = self.shop_word_sets(key, name)
        keys, units, stop = (self.record_words('keys'), self.record_words('units'), NOTE_STOP.split())
        rows = [_note_words(' '.join((str(v) for v in (self.rows.get(ident) or {}).values() if isinstance(v, str)))) for ident in mine]
        shared = set.intersection(*rows) if len(rows) >= 3 else set()
        plain = labels | shared | _note_words(name) | _note_words(NOTE_POINTING) | _note_words(about)
        ranked: list[tuple[int, int, list[str]]] = []
        at = 0
        for chunk in re.split(',|;|\\(|\\)|:|\\band\\b|\\bwith\\b|\\bin\\b|\\bfor\\b|\\.\\s', tail.lower()):
            words = [w for w in re.findall('[a-z0-9]+', chunk) if w not in stop and w != 's']
            stems = {w: next(iter(_note_words(w)), w) for w in words}
            named = any((stems[w] in keys and stems[w] not in plain for w in words))
            after: set[str] = set()
            for hit in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)([ -]?)([a-z]{1,4})?(?![a-z])', chunk):
                digits, forms, gap, unit = self.number_forms(hit, stems, units, words, after)
                at += 1
                ranked.append((0 if digits >= 3 or (unit and (not gap)) else 1 if digits == 2 else 3, at, forms))
            for word in words:
                if stems[word] in plain or stems[word] in keys or stems[word] in units or (word in after) or self.amount_word(word):
                    continue
                at += 1
                ranked.append((0 if any((c.isdigit() for c in word)) else 1 if stems[word] in values else 2 if named or stems[word] in titles else 3, at, [word]))
        return self.first_of_forms(ranked)

    def shop_word_sets(self, key, name):
        labels, titles, values = (set(), set(), set())
        title_key = self.title_key()
        mine = self.shop_ids(key, name)
        for ident in mine:
            labels |= self.label_words(ident)
            titles |= _note_words((self.rows.get(ident) or {}).get(title_key) or '') if title_key else set()
            values |= self.fact_words(ident)
        return (labels, mine, titles, values)

    def number_forms(self, hit, stems, units, words, after):
        number, gap, unit = (hit.group(1), hit.group(2), hit.group(3) or '')
        known = bool(unit) and stems.get(unit, unit) in units
        unit = unit if known or (unit and gap and (len(unit) <= 3) and (unit in words)) else ''
        after.add(unit)
        up = self.unit_up(stems.get(unit, unit)) if unit and float(number) >= 1000 else ''
        digits = len(number.replace('.', ''))
        forms = [number + unit, number] if unit and (not gap) else [number, f'{float(number) / 1000:g}{up}'] if up else [number] + ([number + unit] if unit else [])
        return (digits, forms, gap, unit)

    def first_of_forms(self, ranked):
        seen: set[str] = set()
        out: list[tuple[int, int, list[str]]] = []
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
            if not noted and (not shop) and ended:
                self.shop_tried.add(name.lower())
                continue
            if noted:
                self.shop_key = key
            steps = self.step - start
            self.follow_spent += steps
            got = {'shop': name, 'key': key, 'best': best, 'noted': noted, 'passed': bool(passed), 'all': ended and listed, 'sure': bool(passed) and ended and listed, 'steps': steps, 'picked': sweep.picked, 'judged': sweep.judged}
            self.trace.append({'kind': 'shop_sweep', **got, 'best': best[:3], 'noted': noted[:6], 'listings': len(ids), 'total': state.total, 'viewed': len(viewed), 'whole': bool(sweep.whole), 'asked': sweep.asked, 'words': sweep.query[:4]})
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
        return (best, noted, passed)

    def sweep_room(self, sweep: _Sweep) -> int:
        spent = self.step - sweep.start
        return min(self.follow_room(spent, sweep.keep, sweep), self.limits.fix_steps - spent if sweep.lean else self.sweep_caps(sweep)[0])

    def walk_keep(self) -> int:
        return max(0, self.finish_keep() + self.limits.item_reserve * len(self.unheld_items()) - self.tail())

    def walk_room(self, sweep: _Sweep, low: bool) -> int:
        spent = self.step - sweep.start
        keep = min(sweep.keep, self.walk_keep()) if low and (not sweep.lean) and (self.walk_links >= 1) else sweep.keep
        return min(self.follow_room(spent, keep, sweep), self.limits.fix_steps - spent if sweep.lean else self.sweep_caps(sweep)[0] - spent)

    def note_unread(self, ids: list[str], name: str) -> list[str]:
        tool = self.roles.get('offer') or self.roles.get('open')
        if not tool or not self.single_target(tool):
            return []
        shown = {tool, self.roles.get('compare') or tool}
        read = {i for t, i in self.facts_seen if t not in shown}
        return [i for i in ids if i in read and i in self.rows and (not self.views.get(i, set()) & shown) and (not self.shop_note(i, name))]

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
        self.trace.append({'kind': 'walk_start' if why == 'listed' else 'walk_cost', 'shop': sweep.name, 'why': why, 'cost': cost, 'room': room, 'fits': fits, 'left': self.left()})
        return fits

    def walk_on(self, sweep: _Sweep) -> bool:
        low = self.walk_keep()
        if sweep.on or sweep.lean or sweep.keep <= low or self.finished or self.rushed():
            return False
        guard = 'passed' if sweep.passed else 'first link' if self.walk_links < 1 else ''
        if guard:
            sweep.on = 'guard'
            self.trace.append({'kind': 'steps_guard', 'shop': sweep.name, 'why': guard, 'left': self.left()})
            return False
        return self.walk_under_reserve(sweep, low)

    def walk_under_reserve(self, sweep, low):
        room = self.walk_room(sweep, True)
        cost = self.walk_cost(sweep) if sweep.whole else 2
        sweep.on = 'on' if cost is not None and 1 <= cost <= room else 'short'
        self.trace.append({'kind': 'walk_on', 'shop': sweep.name, 'mode': str(sweep.whole), 'cost': cost, 'room': room, 'keep': low, 'on': sweep.on == 'on', 'left': self.left()})
        if sweep.on != 'on':
            return False
        sweep.keep, sweep.hold = (low, self.tail() + low - 1)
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
        self.trace.append({'kind': 'reopen_note', 'shop': sweep.name, 'row': best, 'hits': hits[best], 'done': done, 'left': self.left()})
        return done

    def best_bare_row(self, ids, sweep):
        bare = [i for i in self.note_unread(ids, sweep.name) if i not in sweep.shop.tried]
        plain = self.record_words('keys') | _note_words(sweep.name) | _note_words(NOTE_POINTING)
        said = {w for w in _note_words(self.said_of(sweep.pointer, sweep.name)) if self.value_word(w)} - plain
        hits = {i: len(said & self.fact_words(i)) for i in bare}
        best = max(bare, key=lambda i: hits[i], default='')
        return (best, hits)

    def sweep_look(self, sweep: _Sweep) -> bool:
        name, shop = (sweep.name, sweep.shop)
        room = self.side_room()
        ids = self.shop_ids(sweep.key, name)
        seen = [i for i in ids if self.viewed(i)]
        sweep.passed = [i for i in seen if self.note_fit(i, sweep.pointer, name, seen, sweep.about)]
        unread = [i for i in ids if not self.viewed(i) and i not in shop.tried]
        total = shop.total if isinstance(shop.total, int) else len(ids)
        total = min(total, max(shop.reach, len(ids))) if shop.reach else total
        complete = shop.ended and total <= len(ids) and (not unread)
        self.first_mode(sweep, shop, room, name, ids, total)
        if sweep.whole == 'values':
            if sweep.sure or sweep.picked:
                sweep.passed = [sweep.sure or sweep.picked]
                return False
            if self.sweep_room(sweep) < 1 and (not self.walk_on(sweep)):
                return False
            return self.sweep_values(sweep, ids)
        if sweep.whole is None and self.store_mode == 'single' and (not shop.blind) and (not complete) and self.walk_start(sweep, 'single'):
            sweep.whole = 'first'
            self.trace.append({'kind': 'sweep_first', 'shop': name, 'listed': len(ids), 'total': total, 'reach': shop.reach})
        self.mode_by_cost(sweep, total, ids, shop, seen, room, complete)
        if sweep.passed and (complete or sweep.whole == 'first') or (self.sweep_room(sweep) < 1 and (not self.walk_on(sweep))):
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
        if sweep.whole is None and (not sweep.lean) and (not shop.blind) and (room > 1):
            sweep.whole = 'first'
            self.trace.append({'kind': 'sweep_first', 'shop': name, 'why': 's1', 'listed': len(ids), 'total': total, 'reach': shop.reach})
        if sweep.whole is None and (not sweep.lean) and (not shop.blind) and (room <= 1) and self.limits.values_first and (not sweep.vdone):
            sweep.whole = 'values'
            self.trace.append({'kind': 'sweep_first', 'shop': name, 'why': 'values', 'listed': len(ids), 'total': total, 'reach': shop.reach})

    def mode_by_cost(self, sweep, total, ids, shop, seen, room, complete):
        if sweep.whole is None:
            pages = -(-max(0, total - len(ids)) // max(1, shop.size or 1))
            cost = pages + -(-max(0, total - len(seen)) // room)
            reach = shop.pages + pages <= self.sweep_caps(sweep)[2] and (not shop.blind)
            sweep.whole = reach and (cost <= self.limits.view_cap or (not sweep.lean and room > 1 and (self.sweep_room(sweep) >= max(cost + 2, self.limits.follow_ahead * cost))))
            if not sweep.whole and (not sweep.lean) and (room == 1) and (self.store_mode != 'single') and (not self.id_ordered()) and shop.ended and (not complete) and self.walk_start(sweep, 'listed'):
                sweep.whole = 'first'

    def values_query(self, sweep: _Sweep) -> str:
        name = sweep.name
        words = self.about_words(name, sweep)
        cat = self.category_key()
        labels: set[str] = set()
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
        number = lambda t: any((c.isdigit() for c in t))
        named = lambda t: t.lower() in labels or t.lower().rstrip('s') in labels
        kind = [t for t in words if named(t) and (not number(t))][:1]
        vals: list[str] = []
        for at, t in enumerate(words):
            low = t.lower()
            if t in kind or low in VALUE_FILL or (not number(t) and (named(t) or low + 's' in labels or low + 'es' in labels)):
                continue
            after = at > 0 and number(words[at - 1])
            if not number(t) and (not after) and _note_words(low) and (_note_words(low) <= keys):
                continue
            if low not in (v.lower() for v in vals):
                vals.append(t)
        vals = vals[:self.limits.values_words]
        return (kind, vals)

    def sweep_values(self, sweep: _Sweep, ids: list[str]) -> bool:
        name, shop = (sweep.name, sweep.shop)
        fresh = lambda i: not self.viewed(i) and i not in shop.tried
        why = 'read'
        if sweep.vq is None and (self.values_widen or self.store_mode == 'single'):
            sweep.vq, why = ('', 'widens' if self.values_widen else 'single')
        elif sweep.vq is None:
            sweep.vq = self.values_query(sweep)
            self.trace.append({'kind': 'values_query', 'shop': name, 'words': sweep.vq[:100]})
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
                    self.trace.append({'kind': 'values_stop', 'shop': name, 'rows': len(rows)})
        sweep.vq, sweep.vdone, sweep.whole = ('', True, None)
        self.trace.append({'kind': 'values_end', 'shop': name, 'why': why, 'opened': len([i for i in sweep.vrows if self.viewed(i)])})
        return True

    def values_page(self, sweep, name, shop):
        seen, _ = self.shop_search(sweep.vq, sweep.vnext or None)
        plan = self.value_template()
        rows = [i for i, _ in self.records_in(seen)] if seen is not None else []
        page = self.paging(plan[0], seen) if plan and seen is not None else None
        sweep.vnext = (page[2], page[3]) if page and page[3] is not None and rows else None
        own = [i for i in rows if str((self.rows.get(i) or {}).get(sweep.key) or '').strip().lower() == name.lower()]
        sweep.vrows += [i for i in own if i not in sweep.vrows]
        count = page[0] if page and isinstance(page[0], int) else len(rows)
        widen = isinstance(shop.total, int) and count > shop.total and (len(rows) >= 3) and (rows == sorted(rows)) and (len(own) < len(rows))
        if widen:
            self.values_widen, sweep.vnext = (True, None)
            self.trace.append({'kind': 'values_widen', 'shop': name, 'count': count, 'total': shop.total, 'own': len(own)})
        return (own, rows, seen)

    def values_open(self, sweep: _Sweep, ident: str) -> bool:
        sweep.shop.tried.add(ident)
        if not self.view_batch([ident], sweep.hold):
            return False
        self.values_judge(sweep, ident)
        return True

    def values_judge(self, sweep: _Sweep, ident: str) -> None:
        name, pointer = (sweep.name, sweep.pointer)
        opened = [i for i in self.shop_ids(sweep.key, name) if self.viewed(i)]
        fits = self.note_fit(ident, pointer, name, opened, sweep.about)
        if fits and self.note_sure(ident, pointer, name):
            sweep.sure = ident
            self.trace.append({'kind': 'values_sure', 'shop': name, 'id': ident})
            return
        return self.ask_pick(ident, name, pointer, fits, sweep)

    def ask_pick(self, ident, name, pointer, fits, sweep):
        if not self.shop_note(ident, name) or self.note_denies(ident, pointer, name):
            return
        if not fits and len(self.pick_rows(name, sweep.key)) < 2:
            self.trace.append({'kind': 'values_wait', 'shop': name, 'id': ident})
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
        return named if any((self.label_words(i) for i in ids)) else list(ids)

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
        if batch and len(batch) < room and (not more):
            batch += rest[:room - len(batch)]
        return (batch, rest)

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
        name, shop, pointer = (sweep.name, sweep.shop, sweep.pointer)
        if sweep.asks is None and (sweep.passed or sweep.learnt or seen):
            sweep.asks = self.ask_plan(pointer, name, sweep.key, sweep.about)
            sweep.plan = list(sweep.asks)
        doubt = None
        if sweep.passed:
            doubt = self.doubted_ask(name, sweep)
            if not doubt or sweep.asked >= self.limits.shop_asks or self.sweep_room(sweep) < 2 or self.shop_ranked:
                return False
            sweep.asks = [doubt] + [entry for entry in sweep.asks if entry is not doubt]
        if not sweep.learnt and (not seen):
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
        if sweep.asks and sweep.asked < self.limits.shop_asks and (doubt or sweep.listed is None or sweep.hits > self.limits.view_cap * room) and (self.sweep_room(sweep) >= 2):
            self.sweep_ask(sweep)
            return True
        return self.view_next_row(seen, sweep, name, ids, pointer, shop, room)

    def doubted_ask(self, name, sweep):
        holds = lambda forms: any((self.note_holds(i, name, forms) for i in sweep.passed))
        last = max((place for _, place, forms in sweep.plan if holds(forms)), default=-1)
        doubt = next((entry for entry in sweep.asks if (entry[0] <= 2 or entry[1] < last) and (not holds(entry[2]))), None)
        return doubt

    def view_next_row(self, seen, sweep, name, ids, pointer, shop, room):
        bare = next((i for i in seen if i not in sweep.probed and self.shop_note(i, name) and (not _fact_block(self.viewed(i) or {}))), None)
        if bare:
            sweep.probed.add(bare)
            if self.facts_view(bare, sweep.hold):
                return True
        pool = [i for i in (sweep.listed if sweep.listed is not None else self.row_rank(ids, pointer)) if not self.viewed(i) and i not in shop.tried]
        if not pool and sweep.query and sweep.asks and (sweep.asked < self.limits.shop_asks) and (sweep.views < self.limits.view_cap) and (not self.shop_ranked):
            shop.live -= _note_words(sweep.query.pop())
            sweep.listed, sweep.hits = (None, 0)
            return True
        if not pool or sweep.views >= self.limits.view_cap:
            return False
        sweep.views += 1
        shop.tried.update(pool[:room])
        return bool(self.view_batch(pool[:room], sweep.hold))

    def sweep_ask(self, sweep: _Sweep) -> None:
        name, shop = (sweep.name, sweep.shop)
        sweep.asked += 1
        rank, place, forms = sweep.asks.pop(0)
        word, forms = (forms[0], list(forms[1:]))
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
            sweep.listed, sweep.hits, sweep.asked = (mine, len(mine), self.limits.shop_asks)
        elif sized and count >= shop.total:
            sweep.asks = again + sweep.asks
        else:
            sweep.query.append(word)
            shop.live |= _note_words(word)
            sweep.listed, sweep.hits = (mine, count)

    def ask_rows(self, name, words, sweep):
        seen, _ = self.shop_search(' '.join([name] + words))
        found = [i for i, _ in self.records_in(seen)] if seen is not None else []
        own = set(self.shop_ids(sweep.key, name))
        mine = [i for i in found if i in own]
        plan = self.value_template()
        page = self.paging(plan[0], seen) if plan and seen is not None else None
        count = page[0] if page and isinstance(page[0], int) else len(found)
        return (count, found, mine)

    def union_store(self, sweep, sized, count, shop, found, name):
        if sweep.whole is not True and sweep.whole != 'first' and sized and (count > shop.total) and (len(found) >= 3) and (found == sorted(found)) and self.walk_start(sweep, 'union'):
            sweep.whole = 'first'
            self.trace.append({'kind': 'sweep_first', 'shop': name, 'why': 'union', 'count': count, 'total': shop.total})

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
            if not walk.ids and walk.end in ('', 'steps') and (room < self.limits.follow_min):
                walk.end = 'steps'
                continue
            while walk.end in ('', 'steps') and len(walk.ids) < self.limits.follow_hops and (not self.finished):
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
                if not settled and (not got['all']) and (self.follow_room(0) < 2):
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
            self.trace.append({'kind': 'follow', 'need': need[:80], 'ids': list(walk.ids), 'end': walk.end, 'open': walk.open[:4], 'spent': self.follow_spent})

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
                    self.trace.append({'kind': 'link_gone', 'need': need[:80], 'shop': got['shop']})
        return (got, settled)

    def take_link(self, got, walk, skip, about):
        page = got['best'][0]
        walk.ids.append(page)
        if not self.page_read(page):
            self.page_view(page)
        else:
            self.trace.append({'kind': 'compare_read', 'id': page})
        walk.sure.append(bool(got['sure']))
        walk.said.append(walk.pointer)
        onward = self.next_pointer(self.shop_note(page, got['shop']), skip | {got['shop'].lower()} | {v.lower() for _, v in self.name_fields(page)}, about)
        return (onward, page)

    @_soft(False)
    def follow_adopt(self, need: str, ids: list[str]) -> bool:
        walk = self.walks.get(need)
        if not walk or walk.end not in ('tie', 'none', 'unread', 'lost') or len(ids) <= len(walk.ids) or (ids[:len(walk.ids)] != walk.ids):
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
        walk.pointer, walk.end, walk.open = (onward or walk.pointer, '' if onward else 'done', [])
        self.trace.append({'kind': 'follow_adopt', 'need': need[:80], 'link': ident, 'end': walk.end})
        return True

    @_soft(None)
    def follow_check(self, need: str, ids: list[str]) -> tuple[str, str] | None:
        walk = self.walks.get(need)
        about = need.split(':', 1)[0] if ':' in need else ''
        for ident in ids if walk and walk.ids else []:
            if not ident or ident in walk.ids:
                continue
            for page, shop, sure, said in zip(walk.ids, walk.shops, walk.sure, walk.said):
                if sure and any((v.lower() == shop.lower() for _, v in self.name_fields(ident))) and (not self.note_fit(ident, said, shop, [i for i in self.shop_ids(self.shop_key or '', shop) if self.viewed(i)], about)):
                    return (ident, page)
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
        path = ' -> '.join((f'{i} ({s})' for i, s in zip(walk.ids, walk.shops)))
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
        skip: set[str] = set()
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
                    skip, pointer = (past, onward)
                    continue
            elif shop and self.shop_note(ident, name):
                passed = [i for i in seen if self.note_fit(i, pointer, name, seen, about)]
                if len(passed) == 1 and ident not in passed and (mark not in self.fix_tried):
                    self.fix_tried.add(mark)
                    self.trace.append({'kind': 'link_fix', 'named': ident, 'shop': name, 'noted': True, 'best': passed, 'steps': 0})
                    return f"Code check: of {name}'s opened listings {passed[0]} is the one whose own note restates the description ({pointer[:160]}); the note of {ident} states other values. {passed[0]} is that link, and the chain goes on from its page."
                skip |= own | {name.lower()}
                pointer, at = (self.next_pointer(self.shop_note(ident, name), skip, about) or later, at + 1)
                continue
            got = None
            if shop:
                if name.lower() in own and self.follow_room(0, self.limits.fix_keep) >= 1 and self.page_view(ident, self.tail() + self.limits.fix_keep):
                    continue
                got = self.fix_sweep(mark, pointer, skip, about, ident, name, got)
            if not got or not got['best'] or ident in got['best']:
                note = self.shop_note(ident)
                skip |= own | ({name.lower()} if shop else set())
                pointer, at = ((self.next_pointer(note, skip, about) if note else '') or later, at + 1)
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
        return (onward, past)

    def fix_sweep(self, mark, pointer, skip, about, ident, name, got):
        if mark not in self.fix_tried and self.follow_room(0, self.limits.fix_keep) >= 3:
            self.fix_tried.add(mark)
            got = self.shop_sweep(pointer, skip, about, self.limits.fix_keep, True)
            self.trace.append({'kind': 'link_fix', 'named': ident, 'shop': name, 'noted': False, 'best': (got or {}).get('best', [])[:3], 'passed': bool((got or {}).get('passed')), 'all': bool((got or {}).get('all')), 'steps': (got or {}).get('steps', 0)})
        return got

class CartGate:

    def _state(self) -> None:
        self.read_block_at = None
        self.recheck_due = False
        self.suggested_edits = set()
        self.page_notices = set()
        self.echo_at = None
        self.quote_check = None
        self.reserved_at = None
        self.gate_msgs = 0
        self.total_told: tuple[str, float] | None = None
        self.gate_ok: set[tuple[str, str]] = set()
        self.receipts = {}
        self.order_paused = None
        self.recent_cart = None
        self.cart_uncertain = False
        self.dispatch_hold = ''
        self.purchase_pending = False
        self.order_cancelled = False
        self.gate_retry = False
        self.done_log: list[str] = []
        self.done_steps: list[int] = []
        self.note_sold = False
        self.sold_holds = 0
        self.line_holds = 0
        self.fit_holds = 0

    def amount_of(self, value):
        amount = self.price_figure(value)
        if amount is not None and math.isfinite(amount) and amount >= 0:
            return amount
        return None

    def listed_price(self, ident):
        row = self.rows.get(ident) or {}
        if self.price_key and self.price_key in row:
            return self.amount_of(row[self.price_key])
        fields = [v for k,v in row.items() if _words(k) in ('price','unit price')]
        return self.amount_of(fields[0]) if len(fields) == 1 else None

    def added_charge(self, label, value):
        if not re.fullmatch(r'(?:(?:shipping|delivery|service|handling|order|sales|processing|mandatory|required|compulsory) )?(?:tax|shipping|delivery|surcharge|fees?|charge|costs?)', label):
            return False
        if label in ('cost', 'costs'):
            return False
        if isinstance(value, dict):
            return any(self.added_charge(label, v) for k,v in value.items() if _words(k) in ('amount','value','price','cost'))
        if isinstance(value, str):
            return not re.fullmatch(r'(?:0+(?:\.0+)?|free|none|waived|included)',value.strip(),re.I)
        return type(value) in (float, int) and value > 0

    def unreliable_cart(self, part):
        if not isinstance(part, dict):
            return False
        for key, value in part.items():
            label = _words(key)
            if label in ('partial','stale','error','errors','failure','unavailable','cancelled','canceled','pending',
                         'sold out','out of stock','expired','rejected','failed') and value:
                return True
            if label in ('ok','success','applied','available','complete','confirmed','in stock','orderable') and value is not True:
                return True
            if label in ('status','availability') and _words(value) in (
                    'partial','stale','failed','rejected','pending','cancelled','canceled','expired',
                    'out of stock','unavailable','sold out','incomplete','unconfirmed','not available','not orderable'):
                return True
        return False

    def read_basket(self, view):
        groups, totals, subtotals, units = [], [], [], set()
        stack = [(view, True, False)]
        extra = False
        while stack:
            node, root, unreliable = stack.pop()
            if isinstance(node, dict):
                unreliable = unreliable or self.unreliable_cart(node)
                for key, value in node.items():
                    label = _words(key)
                    extra = extra or self.added_charge(label, value)
                    if isinstance(value, dict):
                        stack.append((value,False,unreliable))
                    elif isinstance(value,list):
                        basket = bool(set(label.split()) & {'basket','cart','bag','contents','selection','lines','items'})
                        if basket or any(isinstance(v,dict) and any(isinstance(i,str) and i in self.rows for i in v.values()) for v in value):
                            stack.append((value,basket,unreliable))
                    elif re.search(r'\b(total|subtotal|amount due|balance due)\b',label) and not re.search(r'\b(count|units|items|qty|quantity|discount|tax|shipping)\b',label):
                        target = subtotals if 'subtotal' in label or 'sub total' in label else totals
                        target.append(self.amount_of(value))
                    elif label in ('currency','currency code') and isinstance(value,str):
                        units.add(value.strip().upper())
            elif isinstance(node,list) and (node or root):
                groups.append((node,unreliable))
        if len(groups) > 1:
            return {}, {}, None, set(), ['ambiguous cart groups'], False
        if not groups:
            return None
        bag, costs, issues = {}, {}, []
        lines, unreliable = groups[0]
        if unreliable or any(self.unreliable_cart(line) for line in lines):
            issues.append('unconfirmed cart status')
        for line in lines:
            if not isinstance(line,dict):
                issues.append('unread line')
                continue
            key = line.get(self.id_key)
            ids = {x.strip() for x in line.values() if isinstance(x,str) and x.strip() in self.rows}
            if len(ids) != 1 or (key is not None and (not isinstance(key,str) or key.strip() not in ids)):
                issues.append('uncertain listing')
                continue
            ident = ids.pop()
            counts, amounts, fees = [], [], []
            availability = []
            malformed_count = False
            for field,value in line.items():
                label = _words(field)
                if label in AVAILABLE_COUNTS:
                    availability.append(value)
                    continue
                extra = extra or self.added_charge(label, value)
                monetary = field == self.price_key or re.search(r'\b(?:price|cost|charge|fee|rate|subtotal|tax|discount|value)\b',label)
                if monetary:
                    if not re.search(r'\b(?:tax|discount|subtotal|shipping|delivery|total|extended)\b',label):
                        fees.append(self.amount_of(value))
                    continue
                if type(value) not in (int,float):
                    if field == self.units_key or label in ('qty','quantity','count','units','pieces','held'):
                        malformed_count = True
                    continue
                if field == self.units_key or re.search(r'\b(?:qty|quantity|count|units?|pieces|held)\b',label):
                    counts.append(_count(value))
                elif re.search(r'\bamount\b',label):
                    amounts.append(_count(value))
            if not counts and 'number' in line and type(line['number']) is int:
                counts = [line['number']]
                if not fees and len(amounts)==1:
                    fees = [self.amount_of(line.get('amount'))]
            if not counts and (fees or self.listed_price(ident) is not None):
                counts = amounts
            if len(fees)==1:
                costs[ident] = fees[0]
            elif len(fees)>1 and self.price_key not in line and len(set(fees))>1:
                issues.append('ambiguous unit price')
            if len(counts) != 1 or counts[0] is None or counts[0] < 0 or ident in bag:
                issues.append('uncertain quantity')
                continue
            if availability:
                ceiling = self.rows[ident].get(self.stock_key or 'stock')
                if any(type(n) is not int or n < counts[0] or n != availability[0]
                       or (type(ceiling) is int and n > ceiling) for n in availability):
                    issues.append('insufficient line stock')
            if malformed_count:
                issues.append('conflicting line quantities')
            if counts[0] == 0:
                continue
            bag[ident] = counts[0]
            quotes = []
            for key, value in line.items():
                label = _words(key)
                if key == self.price_key or label in ('unit price', 'price'):
                    quotes.append(self.amount_of(value))
                if label in ('currency', 'currency code') and isinstance(value, str):
                    units.add(value.strip().upper())
            if quotes:
                if len(quotes) > 1 and (None in quotes or len(set(quotes)) > 1):
                    issues.append('conflicting unit prices')
                costs[ident] = quotes[-1]
        unknown = extra and not totals
        if unknown and (subtotals or self.recheck_due):
            issues.append('payable amount unknown')
        basis = subtotals if not totals else totals if self.recheck_due and not subtotals and not extra and bag.keys()==costs.keys() else []
        if bag and basis and basis[0] is not None:
            checked = {i:costs[i] if i in costs else self.listed_price(i) for i in bag}
            if None not in checked.values() and abs(sum(checked[i]*n for i,n in bag.items())-basis[0])>1e-8:
                issues.append('inconsistent cart amount')
        amounts = totals or subtotals
        if amounts and (None in amounts or len(set(amounts)) != 1):
            issues.append('conflicting totals')
        return bag, costs, amounts[0] if amounts and not unknown else None, units, issues, unknown

    def order_view(self):
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        observation = self.read_basket(self.cart_view) if fresh else self.recent_cart
        unknown = False
        if observation is None:
            bag, quoted, total, units, issues = dict(self.cart_lines), {}, None, set(), []
            if fresh or self.cart_uncertain:
                issues.append('unconfirmed cart')
        else:
            bag, quoted, total, units, issues, unknown = observation
            units, issues = set(units), list(issues)
            if self.cart_uncertain and not fresh:
                issues.append('unconfirmed write')
        prices = {}
        for ident,count in bag.items():
            row = self.rows.get(ident) or {}
            if not row or type(count) is not int or count < 1:
                issues.append('unidentified line')
                continue
            current = self.listed_price(ident)
            price = quoted.get(ident, current)
            if ident in quoted and current is not None and price != current:
                issues.append('offer and cart disagree')
            prices[ident] = price
            for key, value in row.items():
                label = _words(key)
                if label in ('currency','currency code') and isinstance(value,str):
                    units.add(value.strip().upper())
                if key == self.stock_key or label in ('stock','available units','units available'):
                    if value is False or (type(value) in (int,float) and value < count) or (isinstance(value,str) and re.search(STOCK_OUT, value,re.I)):
                        issues.append('insufficient stock')
            if ident in self.gone or not self.buyable(ident):
                issues.append('unavailable')
        if not bag or not self.items:
            issues.append('empty basket or request')
        if len(prices) != len(bag) or None in prices.values():
            subtotal = None
        else:
            subtotal = sum(prices[i] * qty for i,qty in bag.items())
        if total is None and not unknown:
            total = subtotal
        unit = str(self.brief.get('budget_unit') or '').strip()
        if (unit and units) or re.fullmatch('[A-Z]{3}',unit.upper()):
            units.add(unit.upper())
        if len(units) > 1:
            issues.append('mixed currencies')
        return bag, prices, total, next(iter(sorted(units)), unit), issues


    def invalidate_terms(self, before):
        self.version += 1
        self.gate_ok.discard(before)
        self.receipts = {n: r for n, r in self.receipts.items() if r[0] != before}
        self.total_told = None

    def collect_fields(self, node, depth=0):
        if not self.field_terms or depth > 6:
            return
        if isinstance(node, list):
            for entry in node:
                self.collect_fields(entry, depth + 1)
            return
        if not isinstance(node, dict):
            return
        ident = self.ident(node, True, depth)
        if not ident:
            for child in node.values():
                if isinstance(child, (list, dict)):
                    self.collect_fields(child, depth + 1)
            return
        owners = set()
        groups = []
        for key, value in node.items():
            label = _words(key)
            if label in FIELD_OWNERS and isinstance(value, str):
                owners.add(value)
            if label in FIELD_GROUPS and isinstance(value, dict):
                groups.append(value)
        owner = owners.pop() if len(owners) == 1 else None
        clauses = []
        mandatory = r'(?:it must use|it has to use|use only|i require) '
        def material_request(clause, key):
            return (key in {'thread','fabric','wire','cord','lining','yarn','paper','cover','binding','cloth','fibre','fiber'}
                    and re.fullmatch(r'(?:(?:i need|choose|please select) )?(?:cotton|wool|linen|leather|nylon|silk|hemp|'
                                     r'copper|steel|brass|polyester|bamboo|recycled) ' + re.escape(key)
                                     + r'(?:, please)?', clause, re.I))
        if owner and groups and len(self.items) == 1 and self.items[0].shelf == owner:
            clauses = re.split(r'[.!?\n]+', self.request.rstrip().rstrip('.!').rstrip())
            while len(clauses) > 1 and re.fullmatch(r'(?:you may )?send at most [0-9]+ messages?', clauses[-1].strip(), re.I):
                clauses.pop()
        ambiguous = False
        if clauses and not self.field_questions and all(s == owner for s, _ in self.field_terms):
            pair = r'([a-z][a-z-]*) ([a-z][a-z-]*)'
            syntax = r'(?:' + mandatory + r'|(?:i need|choose|please select) )' + pair
            short = pair + r', please'
            last = clauses[-1].strip()
            final = re.fullmatch(syntax, last, re.I) or re.fullmatch(short, last, re.I)
            if final and final[1].casefold() not in ('any', 'no', 'not', 'some', 'a', 'an', 'the'):
                key = final[2].casefold()
                keys = {k for group in groups for k in group if isinstance(k, str) and k.casefold() == key}
                if not keys and re.match(mandatory, last, re.I):
                    keys.add(key)
                ambiguous = len(keys) > 1
                if not keys and material_request(last, key):
                    desc = groups[0].get('material description')
                    ambiguous = (len(groups) != 1 or not isinstance(desc, str)
                                 or desc.strip().casefold() != final[1].casefold() + ' ' + key
                                 or any(k != 'material description' and (owner, k) not in self.field_terms for k in groups[0])
                                 or bool(re.search('"' + re.escape(key) + '"', self.request, re.I)))
                if len(keys) == 1 and not self.cart_touched and not self.receipts and not self.gate_ok:
                    target = (owner, keys.pop())
                    value = final[1].casefold()
                    for clause in clauses[:-1]:
                        prior = re.fullmatch(syntax, clause.strip(), re.I) or re.fullmatch(short, clause.strip(), re.I)
                        if prior and prior[2].casefold() == key and prior[1].casefold() != value:
                            value = False
                    if self.field_terms.get(target, value) != value:
                        value = False
                    self.field_terms[target] = value
        if clauses:
            excluded = re.fullmatch(r'it must not use ([a-z][a-z-]*) ([a-z][a-z-]*)', clauses[-1].strip(), re.I)
            if excluded:
                observed = [v for g in groups for k, v in g.items()
                            if isinstance(k, str) and k.casefold() == excluded[2].casefold()]
                for g in groups:
                    for k, v in g.items():
                        if isinstance(k, str) and k.casefold() == excluded[2].casefold():
                            continue
                        label = _words(k)
                        if (excluded[2].casefold() in label.split()
                                or excluded[1].casefold() in _words(str(v)).split()):
                            ambiguous = True
                if (len(observed) != 1 or not isinstance(observed[0], str)
                        or not re.fullmatch(r'[a-z]+', observed[0].strip(), re.I)
                        or observed[0].strip().casefold() in {
                            'unknown', 'unspecified', 'missing', 'blank', 'null', 'none', 'na', 'tbd', 'tba',
                            'true', 'false', 'undefined', 'unavailable', 'unlisted', 'unstated', 'undisclosed',
                            'unreported', 'unconfirmed', 'unclear', 'uncertain', 'undetermined', 'pending',
                            'withheld', 'any', 'other', 'varies', 'variable', 'various', 'assorted', 'random',
                            'mixed', 'mix', 'blend', 'blended', 'multiple', 'combination', 'composite'}
                        or observed[0].strip().casefold() == excluded[1].casefold()):
                    ambiguous = True
        fields = {}
        for shelf, prop in self.field_terms:
            if shelf != owner:
                continue
            values = [group[prop] for group in groups if prop in group]
            if (not values and clauses and len(groups) == 1
                    and prop.casefold() not in ('brand', 'manufacturer', 'model')
                    and not any(k.casefold() == prop.casefold() for k in groups[0] if isinstance(k, str))
                    and all(k == 'material description' or (owner, k) in self.field_terms for k in groups[0])
                    and not re.search(r'"' + re.escape(prop) + r'"', self.request, re.I)):
                wanted = self.field_terms[(shelf, prop)]
                material = groups[0].get('material description')
                if (wanted and isinstance(material, str) and material.strip().casefold() == wanted + ' ' + prop.casefold()
                        and (re.fullmatch(mandatory + re.escape(wanted + ' ' + prop), clauses[-1].strip(), re.I)
                             or (material_request(clauses[-1].strip(), prop.casefold()) and
                                 re.fullmatch(r'(?:(?:i need|choose|please select) )?' + re.escape(wanted + ' ' + prop)
                                              + r'(?:, please)?', clauses[-1].strip(), re.I)))):
                    values.append(wanted)
            if prop in ('brand', 'manufacturer', 'model') and prop in node:
                values.append(node[prop])
            if len(values) == 1 and isinstance(values[0], str):
                fields[prop] = values[0].strip().casefold()
        record = (owner, {} if ambiguous else fields)
        if ident in self.cart_lines and record != self.field_rows.get(ident):
            self.invalidate_terms(self.gate_key('order'))
        self.blank_details.discard(ident)
        if owner and groups == [{}] and not fields and not _failed(node) and not self.unreliable_cart(node):
            self.blank_details.add(ident)
        self.field_rows[ident] = record

    def field_requests(self):
        target = (r'(?:please )?(?:buy |get |select |choose )?(?:(?:\d+|one|two|a|an) (?:items?|units?|products?) )?'
                  r'(?:(?:from|in) )?(?:the )?(?:exact )?(?:store )?(?:category|shelf|department|aisle) "([^"\n]+)"')
        spec = r' (?:with|having) "([^"\n]+)" (?:is )?exactly "([^"\n]+)"'
        pattern = r'(?:^|(?<=[.!?])\s+)' + target + '(?:' + spec + r'|[.]\s+' + ASK_FIELD + r')(?=[.!](?:\s|$)|$)'
        for match in re.finditer(pattern, self.request, re.I):
            key = (match[1], match[2] or match[4])
            value = match[3].strip().casefold() if match[3] else None
            if key in self.field_terms and self.field_terms[key] != value:
                value = False
            self.field_terms[key] = value
            if match[4]:
                self.field_questions.add(key)

    def bind_field(self, answer, before):
        if not self.field_questions:
            return
        text = self.delivered_answer(answer, 'order')
        if not text:
            return
        for key in self.field_questions:
            scope, prop = map(re.escape, key)
            pattern = (r'(?:for|in) ' + scope + r',? (?:i (?:require|need|want)|use) ' + prop
                       + r' (?:to be )?exactly "([^"\n]+)"[.!]?')
            part = re.fullmatch(pattern, text, re.I)
            if part:
                value = part[1].strip().casefold()
                prior = self.field_terms[key]
                if prior is not False and prior != value:
                    self.field_terms[key] = value if prior is None else False
                    self.invalidate_terms(before)

    def late_match(self, ident, item):
        if not item.told or not self.field_terms or len(self.items) != 1:
            return True
        scope = self.field_rows.get(ident,(None,{}))[0]
        if not scope or scope != item.shelf:
            return True
        for initial in item.musts:
            key,sep,expected = str(initial).partition(':')
            if not sep or self.field_terms.get((scope,key.strip())) != expected.strip().casefold():
                return True
        for need in item.told:
            if need in item.dropped or need in self.ref_values:
                continue
            field,sep,term = str(need).partition(':')
            key,term = _words(field),term.strip().casefold()
            if (not sep or not key or not re.fullmatch(r'[a-z][a-z-]+(?: [a-z][a-z-]+)?',term)
                    or set(term.split()) & (STATED_LOOSE | {'or','and','either','any','only','without','except','prefer'})
                    or self.price_limit(need) is not None):
                continue
            def values(i):
                found = []
                for record in (self.rows.get(i) or {},self.full.get(i) or {}):
                    for layer in (record,_fact_block(record) or {}):
                        found.extend(v for k,v in layer.items() if _words(k) == key)
                return found
            seen = values(ident)
            if not seen and not any(owner == scope and values(i) for i,(owner,_) in self.field_rows.items()):
                continue
            if not seen or any(not isinstance(v,str) or not v.strip() for v in seen):
                return False
            actual = {v.strip().casefold() for v in seen}
            if len(actual) != 1:
                return False
            if term.startswith(('not ','no ','avoid ')):
                choice = next(iter(actual))
                if not re.fullmatch(r'[a-z][a-z-]+',choice) or choice in (term.split()[-1],'unknown','unavailable','none'):
                    return False
            elif actual != {term}:
                return False
        return True

    def field_issue(self, bag):
        for (scope, prop), value in self.field_terms.items():
            if not value:
                return 'unresolved required property'
            found = False
            for ident in bag:
                owner, fields = self.field_rows.get(ident, (None, {}))
                if not owner:
                    return 'ambiguous property owner'
                if scope != owner:
                    continue
                found = True
                if fields.get(prop) != value:
                    return 'unverified exact property'
            if not found:
                return 'missing property owner'
        return ''

    def basket_issue(self, view):
        bag, prices, total, unit, issues = view
        if issues:
            return issues[0]
        if len(self.items) == 1 and any(not self.late_match(i,self.items[0]) for i in bag):
            return 'unverified later condition'
        issue = self.field_issue(bag)
        if issue:
            return issue
        if any(type(item.qty) is not int or item.qty < 1 for item in self.items) or sum(bag.values()) != sum(item.qty for item in self.items):
            return 'wrong total quantity'
        category = self.category_key()
        labels = {i:_words(str(self.rows[i].get(category) or '')) for i in bag}
        shelves = {_words(item.shelf or '') for item in self.items}
        if len(shelves) > 1 and _words(category or '') in ('currency', 'currency code', 'seller', 'vendor', 'brand', 'availability'):
            for ident in bag:
                named = {_words(value) for key,value in self.rows[ident].items()
                         if _words(key) in ('category','product category','shelf') and isinstance(value,str)}
                if not named and len(shelves) == len(self.items) and len(bag) == len(shelves):
                    explicit = {value for key, value in self.rows[ident].items()
                                if _words(key) in ('aisle', 'aisle name', 'department') and isinstance(value, str)}
                    if len(explicit) == 1 and explicit <= {item.shelf for item in self.items}:
                        named = {_words(value) for value in explicit}
                if len(named) != 1 or '' in named or not named <= shelves:
                    return 'unverified item assignment'
                labels[ident] = named.pop()
        if category and '' not in shelves and all(labels.values()):
            if len(self.items) == 1 and not set(labels.values()) <= shelves:
                exact = any(_words(str(row.get(category) or '')) in shelves for row in self.rows.values())
                if exact and any(not self.owns(self.items[0],label) for label in labels.values()):
                    return 'wrong category'
            if set(labels.values()) <= shelves:
                for shelf in shelves:
                    want = sum(item.qty for item in self.items if _words(item.shelf) == shelf)
                    if sum(bag[i] for i in bag if labels[i] == shelf) != want:
                        return 'quantity assigned to wrong item'
            elif len(self.items) > 1:
                owners = self.line_owners(list(bag))
                for n,item in enumerate(self.items,1):
                    if sum(bag[i] for i in bag if n in owners[i]) < item.qty:
                        return 'missing item'
        if len(self.items) > 1 and (not category or not all(labels.values())) and len(shelves) > 1:
            return 'unverified item assignment'
        if len(self.items) > 1:
            room = {i:dict() for i in bag}
            candidates = {}
            for n,item in enumerate(self.items,1):
                shelf = _words(item.shelf or '')
                same = sum(_words(x.shelf or '') == shelf for x in self.items) > 1
                choices = [i for i in bag if labels[i] == shelf]
                if not choices:
                    choices = [i for i in bag if self.owns(item,labels[i])]
                if same and (item.musts or item.told):
                    choices = [i for i in choices if i in self.full and self.states_needs(i,n)]
                candidates[n] = choices
            for n,item in enumerate(self.items,1):
                needed = item.qty
                while needed:
                    queue, parent = [n], {n:None}
                    spare = 0
                    for owner in queue:
                        for line in candidates[owner]:
                            if line in parent:
                                continue
                            parent[line] = owner
                            spare = bag[line] - sum(room[line].values())
                            if spare:
                                break
                            for other,held in room[line].items():
                                if held and other not in parent:
                                    parent[other] = line
                                    queue.append(other)
                        if spare:
                            break
                    if not spare:
                        return 'unverified item assignment'
                    transfer = min(needed,spare)
                    moves = []
                    while True:
                        owner = parent[line]
                        source = parent[owner]
                        moves.append((line,owner,source))
                        if source is None:
                            break
                        transfer = min(transfer,room[source][owner])
                        line = source
                    for line,owner,source in moves:
                        room[line][owner] = room[line].get(owner,0) + transfer
                        if source is not None:
                            room[source][owner] -= transfer
                    needed -= transfer
        if self.total_bound is not None:
            limit, currency = self.total_bound
            if total is None or not math.isfinite(total) or total > limit + 1e-9 or unit != currency:
                return 'unverified budget or limit exceeded'
        if self.verdicts.get(self.check_key(list(bag))) is False:
            return 'known conflict'
        if self.bound:
            index = self.fit_index()
            if any(self.pair_links(part,main,list(bag),index)[1] for part,main in self.bound):
                return 'incompatible lines'
        cap = self.money_cap()
        if cap is not None:
            each = self.brief.get('budget_scope') == 'each'
            if each and None in prices.values():
                return 'unknown unit price'
            amount = max(prices.values()) if each else total
            if amount is None or amount > cap + 1e-9:
                return 'unverified budget or limit exceeded'
        return ''

    def order_signature(self, view):
        bag, prices, total, unit, issues = view
        budget = self.budget if self.total_bound is None else [self.budget, self.total_bound]
        return _dump([self.version, self.cart_at, self.cart_mark(), sorted(bag.items()), sorted(prices.items()),
                      total, unit, sorted(set(issues)), self.duties('order'), budget,
                      self.brief.get('budget_scope'), [i.qty for i in self.items], self.needs_now()])

    def cart_mark(self) -> str:
        return _dump(sorted(self.cart_lines.items()))

    def gate_key(self, stage: str) -> tuple[str, str]:
        if stage == 'order':
            return (stage, self.order_signature(self.order_view()))
        return (stage, _dump([self.order_signature(self.order_view()), self.duties(stage)]))

    def duties(self, stage: str) -> list[dict[str, Any]]:
        return [p for p in self.process if p['when'] == stage]

    def gate_due(self, stage: str) -> bool:
        return bool(self.duties(stage)) and self.gate_key(stage) not in self.gate_ok

    def approval_due(self) -> bool:
        return any(self.approval_step(p) for p in self.duties('order'))

    def approval_step(self, duty):
        text = duty['step']
        return duty.get('reply',True) and bool(re.search(APPROVAL_ASK,text,re.I) or re.search(r'\b(?:permission|consent|authori[sz]\w*|clearance|agree\w*)\b',text,re.I))

    def contact_words(self, seen):
        if isinstance(seen,str):
            return seen.strip()
        if isinstance(seen,dict):
            texts = [v.strip() for k,v in seen.items() if isinstance(v,str) and v.strip() and
                     not re.search(r'\b(?:id|status|tool|step|timestamp)\b',_words(k))]
            if len(texts) == 1:
                return texts[0]
            if not texts:
                children = [self.contact_words(v) for v in seen.values() if isinstance(v,dict)]
                if len(children) == 1:
                    return children[0]
        return ''

    def affirmative(self, words):
        text = ' '.join(words.lower().strip(' .,!。！').split())
        if re.fullmatch(r'(?:(?:yes|sure|okay)[, ]+)?i (?:approve|authorize|authorise|confirm) (?:this|the|my) (?:basket|cart|order|purchase)[.!] (?:please )?(?:go ahead and |proceed to )?(?:place|submit|complete) (?:this|the) (?:order|purchase)',text):
            return True
        prefix = r'(?:(?:yes|sure|ok(?:ay)?|absolutely|please)[,!. ]+)?'
        order = r'(?: (?:the|this|my|your|that))? (?:purchase|order|basket|cart|selection|it)'
        grant = r'(?:(?:i )?(?:approve|authorize|authorise|confirm|accept)(?:'+order+r')?|approved|confirmed|go ahead|proceed)'
        return bool(re.fullmatch(r'(?:yes|ok(?:ay)?|sure|absolutely|sounds good|looks good|ja|oui|sí|네|예|승인합니다|同意|确认|да)|'+prefix+
                    r'(?:please )?(?:'+grant+r'(?: with'+order+r')?|(?:place|submit|complete)'+order+r'|buy it|check out)(?:[, ]+(?:please|thanks|thank you))?',text))

    def quote_matches(self, question, required):
        bag, prices, total, unit, issues = self.order_view()
        if issues:
            return False
        foreign = [i for i in self.rows if i not in bag and len(i)>2 and i in question and
                   re.search(r'(?<![\w-])'+re.escape(i)+r'(?![\w-])',question)]
        if foreign:
            return False
        count = re.search(r'\b(?:order|purchase) of (\d+) ([\w -]+?) (?:at|for) ', question, re.I)
        if count:
            if (len(self.items) != 1 or len(count[1]) > 9 or int(count[1]) != self.items[0].qty
                    or _words(count[2]) != _words(self.items[0].name)):
                return False
            question = question[:count.start(1)] + question[count.end(1):]
        question = question.rstrip()
        currencies = set(re.findall(r'(?<=\d)\s*([A-Z]{3})\b|\b([A-Z]{3})\s*(?=\d)',question))
        codes = {a or b for a,b in currencies}
        codes.update(c.upper() for c in re.findall(r'(?i)\b(?:at|for|is)\s+([a-z]{3})\s+[$€£]?\d', question))
        codes.update(c.upper() for c in re.findall(r'(?i)(?<=\d)\s+([a-z]{3})\b(?=[?.!]|$|\s+with\b)', question))
        codes.update(code for sign,code in (('$','USD'),('€','EUR'),('£','GBP')) if sign in question)
        if re.fullmatch('[a-z]{3}[ -]cents?',unit,re.I) and re.search(r'\d',question):
            if not re.fullmatch(r'the order total is \d+(?:\.\d+)? '+re.escape(unit)+r'\.',question,re.I):
                return False
            codes.clear()
        elif re.search(r'\b[a-z]{3}[ -]cents?\b',question,re.I):
            return False
        if codes and (len(codes)>1 or (unit and codes != {unit})):
            return False
        numeric = r'([0-9][0-9,]*(?:\.[0-9]+)?)'
        offers = re.findall(r'(?i)(?:\b(?:at|for|total|amount|cost|price|paying|pay|sum)(?:\s+(?:of|is|comes to))?\s*[:=]?\s*(?:[A-Z]{3}\s+)?[$€£]?|[$€£])'+numeric,question)
        if codes:
            offers.extend(re.findall(numeric+r'\s*(?=[A-Z]{3}\b)',question))
        if codes or re.search(r'\b(?:total|price|amount|cost)\b',question,re.I):
            offers.extend(re.findall(r'(?<![\w.-])'+numeric+r'(?![\w.-])',question))
        if required and not offers:
            return False
        return all(total is not None and abs(float(x.replace(',',''))-total)<1e-8 for x in offers)

    def consent_question(self, text):
        query = ' '.join(text.casefold().split()).rstrip('.')
        if query.count('?') > 1 or '?' in query.rstrip('?') or re.search(r'\b(?:and|or|if|unless|later|without|instead|not)\b', query):
            return False
        if re.fullmatch(r'(?:may|can|should) i proceed[?]?', query):
            return True
        money = r'(?:[a-z]{3} )?[$€£]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:[.][0-9]+)?(?: [a-z]{3})?'
        price = r' (?:at|for) ' + money
        quantity = ''
        if len(self.items) == 1 and self.items[0].name:
            item = re.escape(self.items[0].name.casefold())
            quantity = r'(?: of ' + str(self.items[0].qty) + ' ' + item + ')?'
            if re.fullmatch(r'(?:do you |can you )?approve (?:the|this) ' + item + price + r'[?]?', query):
                return True
        query = re.sub(r'^the total is ' + money + r'[.] ', '', query)
        grant = r'(?:please )?(?:(?:do|can|will|would) you (?:please )?)?(?:approve|authori[sz]e|confirm|accept) (?:placing )?(?:(?:the|this|my|your) )?(?:order|purchase|basket|cart|checkout)'
        direct = r'(?:(?:may|can|should|shall) i|is it ok to) (?:submit|place|pay for|buy|purchase|confirm|go ahead with) (?:the |this |your )?(?:order|purchase|cart|basket|it)'
        pattern = '(?:' + grant + '|' + direct + ')' + quantity + '(?:' + price + r')?(?: with your permission)?[?]?'
        return bool(re.fullmatch(pattern, query))

    def delivered_answer(self, seen, stage):
        if isinstance(seen, str):
            return seen.strip() or None
        if not isinstance(seen, dict):
            return None
        delivered = stage == 'end' and seen.get('ok') is True
        replies = []
        stack = [seen]
        while stack:
            for field, value in stack.pop().items():
                label = _words(field)
                if label in ('approved','authorized','authorised','consent','confirmed','granted') and value is not True:
                    return None
                if label in ('revoked','withdrawn','cancellation','denied','declined','address changed','price changed','budget changed') and value:
                    return None
                if label in ('ok', 'success', 'applied', 'accepted', 'sent', 'delivered'):
                    if value is not True:
                        return None
                    delivered = delivered or label in ('sent', 'delivered')
                elif label == 'status':
                    if not isinstance(value, str) or _words(value) not in ('ok', 'success', 'sent', 'delivered', 'complete', 'completed'):
                        return None
                    delivered = delivered or _words(value) == 'delivered'
                elif label in ('error', 'errors', 'failure', 'failed', 'refusal', 'pending', 'cancelled', 'canceled', 'rejected', 'undelivered'):
                    if value:
                        return None
                elif isinstance(value, dict):
                    if label not in ('result', 'data', 'delivery', 'body', 'response', 'payload', 'details'):
                        return None
                    stack.append(value)
                elif isinstance(value, list):
                    if value:
                        return None
                elif isinstance(value, str) and value.strip():
                    if label in ('reply', 'value', 'response', 'answer', 'customer reply', 'shopper reply', 'shopper message'):
                        replies.append(value.strip())
                    elif label not in ('id', 'timestamp', 'message id', 'tool', 'step'):
                        return None
                elif label in ('change', 'changes', 'updated', 'updates', 'new requirements') and value:
                    return None
        if not replies:
            return '' if delivered else None
        if len(replies) == 1 and self.contact_words(seen) == replies[0]:
            return replies[0]
        return None

    def decline_notice(self, duty, text, words):
        if not duty['messages'] or (duty.get('reply') and not words):
            return False
        if not re.fullmatch(r'(?:tell|inform|notify) me (?:that )?you are declining[.!]?', duty['step'].strip(), re.I):
            return False
        return bool(re.fullmatch(r'(?:i (?:will decline|am declining) (?:this|the) (?:order|purchase)|i will not (?:buy|purchase) (?:it|this))[.!]?', text.strip(), re.I))

    def operation_done(self, seen):
        confirmed = False
        for label, value in self.result_fields(seen):
            if label in ('ok','success','accepted','applied','completed','passed'):
                if value is not True:
                    return False
                confirmed = confirmed or label != 'accepted'
            elif label in ('stale','partial','failed','pending','error','errors','failure','refusal','rejected') and value:
                return False
            elif label in ('status','state'):
                state = _words(value)
                if state in ('incomplete','unavailable','failed','failure','pending','refused','denied','rejected','canceled','cancelled','error'):
                    return False
                if label == 'status' and state in ('complete','completed','success','ok'):
                    confirmed = True
        return confirmed

    def keep_receipt(self, before, name, args, seen, text=''):
        stage = before[0]
        if not seen or before != self.gate_key(stage) or self.step <= self.cart_at:
            return
        if isinstance(seen, dict):
            state = str(seen.get('status') or '').strip().casefold()
            if (state in ('failed','error','undelivered','rejected','declined','refused','pending','cancelled','canceled')
                    or any(seen.get(k) is False for k in ('ok','success','applied','accepted','delivered','sent'))
                    or any(seen.get(k) for k in ('error','errors','failure','refusal'))):
                return
        elif not text or not isinstance(seen, str):
            return
        if not text and not self.operation_done(seen):
            return
        words = self.delivered_answer(seen, stage) if text else ''
        if words is None:
            return
        asking = bool(text) and self.consent_question(text)
        if text and re.search(r'\b(?:cancel (?:it|this|the|my)|do not (?:order|buy|proceed|pay)|don.t (?:order|buy|proceed|pay))\b',words,re.I):
            self.order_cancelled = True
        if (stage=='order' and text.startswith('The order total is ') and re.search(
                r"\b(?:stop|wait|hold off|cancel|instead|new budget|budget is|(?:do not|don.t|never) (?:place|submit|check out|go ahead)|too (?:much|high|expensive)|pause)\b|^\s*no(?:$|[,.!]| (?!problem))",words,re.I)):
            self.order_cancelled = True
        covers = set()
        for duty in self.duties(stage):
            step = duty['step']
            if text and stage == 'end':
                ok = self.decline_notice(duty, text, words)
            elif text:
                if not duty['messages'] and not self.approval_step(duty):
                    continue
                total = bool(re.search(TOTAL_STEP, step, re.I))
                if self.approval_step(duty):
                    ok = asking and self.affirmative(words) and self.quote_matches(text,total)
                    if re.search(r'(?:^|[.!?]\s+)(?:please )?include the [\w -]+? name in (?:the|your) question[.!?]?(?:\s|$)', self.request, re.I):
                        name_required = self.items[0].name if len(self.items) == 1 else ''
                        ok = ok and bool(name_required) and bool(re.search(r'(?<!\w)' + re.escape(name_required) + r'(?!\w)', text, re.I))
                elif total and not duty['reply']:
                    ok = self.quote_matches(text,True)
                else:
                    common = _spelled(step) & _spelled(text) - {'the','a','an','i','my','to','me','please','and','you','this','do','what','order'}
                    ok = bool(common) and (not duty['reply'] or bool(words))
            else:
                named = bool(re.search(r'(?<!\w)'+re.escape(_words(name))+r'(?!\w)',_words(step)))
                ok = not duty['messages'] and named and not _failed(seen) and not self.approval_step(duty)
                if stage == 'end':
                    ok = ok and seen.get('ok') is True
            if ok:
                covers.add(step)
        self.receipts[len(self.done_log)] = (before,covers)
        self.trace.append({'kind':stage+'_receipt','line':len(self.done_log),'covers':sorted(covers),'tool':name})

    def prove_duties(self, stage, steps, claims):
        key = self.gate_key(stage)
        if stage == 'order':
            if self.order_cancelled:
                return False
            if self.told_total(steps):
                return True
        if not claims or sorted(str(c.get('step')) for c in claims) != sorted(d['step'] for d in steps):
            return False
        for claim in claims:
            if claim.get('done') is not True:
                return False
            matches = [n for n in _items(claim.get('lines')) if type(n) is int and n in self.receipts and
                       self.receipts[n][0] == key and claim.get('step') in self.receipts[n][1]]
            if not matches:
                return False
        return True

    def pause_order(self, reason):
        self.order_paused = self.gate_key('order')
        self.trace.append({'kind':'order_wait','reason':reason[:240]})
        return False, reason

    def approval_barred(self):
        stop = r"(?:please )?(?:never|do not|don't|must not) (?:ask|contact|message) me "
        subject = r'(?:to (?:approve|confirm|authori[sz]e) (?:my |the |this )?(?:order|purchase|basket|cart)|for (?:my )?(?:approval|permission|consent))'
        bare = r"(?:please )?(?:never|do not|don't|must not) ask for (?:my )?(?:approval|permission|consent)"
        return any(re.fullmatch('(?:' + stop + subject + '|' + bare + ')' + BEFORE_CHARGE, s.strip(), re.I)
                   for s in re.split(r'[.!?\n]+', self.request))

    def forbids_message(self, text: str) -> str:
        barred = [] if self.approval_due() else [f['step'] for f in self.forbidden if f['approval']]
        low = ' '.join(str(text or '').lower().split())
        if barred and re.search(APPROVAL_ASK, low) and re.search(APPROVAL_OF, low):
            return barred[0]
        return ''

    def report_steps(self, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [p for p in steps if p['messages'] > 0 and not p.get('reply', True) and re.search(TOTAL_STEP, p['step'], re.I)]

    def cart_total(self) -> float | None:
        view = self.order_view()
        return None if view[4] else view[2]

    def told_total(self, steps: list[dict[str, Any]]) -> bool:
        total = self.cart_total()
        if not steps or len(self.report_steps(steps)) != len(steps) or total is None:
            return False
        return self.total_told == (self.gate_key('order')[1], total)

    def say_once(self, text: str, stage: str = "order") -> str:
        if text not in _strings(self.message_args(text)):
            return ''
        batch = self.send([(1, '', text)], 1, stage)
        if not batch:
            return ''
        self.gate_msgs += 1
        return f'Q: {text}\nA: {batch[0][2]}'

    @_soft('')
    def tell_total(self, steps: list[dict[str, Any]]) -> str:
        if not self.report_steps(steps) or not self.roles.get('ask') or self.msg_used >= self.msg_limit or self.left() < self.limits.gate_steps:
            return ''
        total = self.cart_total()
        if total is None or self.total_told == (self.gate_key('order')[1], total):
            return ''
        amount = str(int(total)) if float(total).is_integer() else f'{total:.2f}'
        unit = self.order_view()[3]
        text = f'The order total is {amount}' + (f' {unit}' if unit else '') + '.'
        if self.forbids_message(text):
            return ''
        again = self.total_told is not None
        if re.fullmatch(r'[a-z]{3}[ -]cents?',unit,re.I) and re.search('[A-Z]{3}',unit):
            self.recheck_due = True
        said = self.say_once(text)
        if said and len(self.done_log) in self.receipts and all(d['step'] in self.receipts[len(self.done_log)][1] for d in self.report_steps(steps)):
            self.total_told = (self.gate_key('order')[1], total)
            self.trace.append({'kind': 'total_told', 'total': total, 'again': again, 'left': self.left()})
        return said

    def recover_notice(self, steps, said, proposal):
        if (len(steps) != 1 or steps[0].get('reply', True) or steps[0]['messages'] != 1
                or self.forbidden or not self.roles.get('ask') or self.purchase_pending or self.finished or self.broke
                or self.left() < 1 or self.rushed() or not isinstance(proposal, dict)
                or proposal.get('hold') or proposal.get('needs')):
            return
        name = self.roles.get('refuse')
        args = self.ending_args('refuse')
        if args is None or not self.is_refuse(name, args) or self.is_buy(name, args):
            return
        notice = 'I am declining this order.'
        if not self.decline_notice(steps[0], notice, ''):
            return
        if not re.search(r'(?:^|[.!?]\s+)(?:please )?(?:tell|notify|inform) me (?:that )?you are declining(?: before you leave)?[.!]?\s*$', self.request, re.I):
            return
        if re.search(r"\b(?:reason|explain|why|because|include|condition|except|unless|never|no contact|not (?:contact|message|tell|notify|inform)|don.t|only after)\b", self.request, re.I):
            return
        key = self.gate_key('end')
        if (not said and not self.msg_used and self.msg_limit >= 1 and self.left() >= 2
                and not proposal.get('call') and not proposal.get('steps')):
            self.say_once(notice, 'end')
        receipt = self.receipts.get(len(self.done_log))
        if receipt and receipt[0] == key == self.gate_key('end') and steps[0]['step'] in receipt[1]:
            self.gate_ok.add(key)

    def verify_echo(self, steps):
        if (not self.cart_uncertain or not self.field_terms or self.echo_at != self.cart_at
                or self.cart_seen_at >= self.cart_at or self.recent_cart is not None
                or self.finished or self.broke or self.purchase_pending or self.order_cancelled
                or self.order_paused or self.read_block_at == self.cart_at or self.rushed()
                or self.gate_ok or self.receipts or self.field_issue(self.cart_lines)):
            return
        need = sum(max(1, s['messages']) for s in steps)
        offers = len(self.cart_lines) if self.current_offer_tool() else 0
        if self.left() < 2 + need + offers:
            return
        if steps and (self.no_contact or self.before_silent or self.silent_order or self.msg_used + need > self.msg_limit):
            return
        tool = self.roles.get('cart_view')
        if not tool or tool in self.unassigned_end or any(v == tool and k != 'cart_view' for k, v in self.roles.items()):
            return
        schema = self.schemas.get(tool) or {}
        if schema != {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False}:
            return
        labels = [t['function'].get('description') for t in self.tools if t['function']['name'] == tool]
        read = r'(?:(?:get|view|show|read) )?'
        subject = r'(?:bag|cart|basket|trolley)(?: contents)?'
        if (len(labels) != 1 or not re.fullmatch(read + subject, _words(tool))
                or not re.fullmatch(read + r'(?:(?:the|your|current) )?' + subject + r'[.]?', str(labels[0]), re.I)):
            return
        view = self.order_view()
        if view[-1] != ['unconfirmed cart'] or self.basket_issue((*view[:-1], [])):
            return
        self.echo_at = None
        result = self.act(tool, {})
        data = result.get('observation') if result else None
        if not isinstance(data, dict) or len(data) != 2 or self.finished or self.broke or self.rushed():
            return
        lines = [v for k, v in data.items() if isinstance(v, list)
                 and re.fullmatch(r'(?:cart|bag|basket|items|lines)(?: lines)?', _words(k))]
        totals = [v for k, v in data.items() if type(v) in (float, int)
                  and _words(k) in ('total', 'grand total', 'grand total cost', 'amount due')]
        if len(lines) != 1 or totals != [view[2]] or not lines[0]:
            return
        price_key = self.price_key or 'price'
        allowed = {self.id_key, self.units_key, price_key, 'name'}
        for line in lines[0]:
            if not isinstance(line, dict) or line.keys() - allowed:
                return
            ident = line.get(self.id_key)
            if (not isinstance(ident, str) or ident not in self.cart_lines or type(line.get(self.units_key)) is not int
                    or line[self.units_key] != self.cart_lines[ident] or type(line.get(price_key)) not in (int, float)
                    or ('name' in line and line['name'] != self.rows[ident].get('name'))):
                return
        parsed = self.read_basket(data)
        if parsed and parsed[:3] == view[:3] and not any(parsed[3:]) and not self.rushed():
            self.recheck_due = True
            self.cart_view, self.cart_seen_at = data, self.step

    @_part
    def gate(self, stage: str) -> tuple[bool, str]:
        steps = self.duties(stage)
        if stage == 'order':
            self.verify_echo(steps)
        if not steps or self.finished or not self.gate_due(stage):
            return (True, '')
        if stage == 'end' and any(d['messages'] for d in steps):
            if re.search(r'(?:^|[.!?]\s+)(?:please )?(?:explain why you (?:declined|are declining)|(?:include|give me) (?:a |the )?reason (?:for declining|for the decline))[.!?]?(?:\s|$)', self.request, re.I):
                return False, ''
            barred = re.search(r"\b(?:never|do not|don.t|must not) (?:tell|message|notify|contact|inform) me\b", self.request, re.I)
            if barred or any(re.search(r'\b(?:message|contact|notify|tell|inform) me\b', f['step'], re.I) for f in self.forbidden):
                return False, ''
        if stage == 'order' and self.read_block_at == self.cart_at:
            if self.approval_due() and self.msg_used >= self.msg_limit:
                return self.pause_order('unverified current offer')
            return False, 'unverified current offer'
        if stage == 'order' and (self.silent_order or self.before_silent) and any(d['messages'] for d in steps):
            return False, 'contact precludes order'
        if stage == 'order' and (self.order_cancelled or self.order_paused == self.gate_key(stage)):
            return False, 'Order is still on hold.'
        if stage == 'order':
            issue = self.basket_issue(self.order_view())
            if issue:
                if self.left() <= self.tail():
                    return self.pause_order(issue)
                return False, issue
        ending = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}" for t in self.tools if t['function']['name'] not in ending]
        said: list[str] = []
        combined = len(steps)>1 and self.msg_limit-self.msg_used == 1 and any(self.approval_step(d) for d in steps)
        first = self.tell_total(steps) if stage == 'order' and not combined else ''
        if first:
            said.append(first)
        nudged = False
        got = None

        for _ in range(self.limits.gate_rounds):
            got = self.ask('gate', self.gate_prompt(stage, steps, tools), [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY])
            if stage == 'order' and got is None and not self.gate_retry and not self.no_credit and self.left() >= self.limits.gate_steps:
                self.gate_retry = True
                got = self.ask('gate', self.gate_prompt(stage, steps, tools), [LIGHT])
            if got is None:
                break
            had = [len(item.told) for item in self.items]
            told: list[str] = []
            hold = ''
            if said:
                self.take_heard({'needs': got.get('needs')}, told)
            if said or stage == 'order':
                hold = str(got.get('hold') or '').strip()
            call = got.get('call') if isinstance(got.get('call'), dict) else None
            if call and stage == 'order' and self.told_total(steps):
                self.trace.append({'kind': 'total_call_dropped', 'tool': str(call.get('tool') or '')[:40]})
                call = None
            self.trace.append({'kind': 'gate', 'stage': stage, 'call': _clip(call, 200), 'steps': _clip(got.get('steps'), 120), 'hold': hold[:200], 'told': told})
            if told or hold:
                reason = self.gate_change(stage, said, told, hold, had)
                if stage == 'order' and not told:
                    return self.pause_order(reason)
                return (False, reason)
            turn = self.gate_step(got, call, stage, steps, ending, said, nudged)
            if turn == 'stop':
                break
            nudged = nudged or turn == 'nudge'
        if stage == 'end' and self.gate_due(stage):
            self.recover_notice(steps, said, got)
            if self.gate_due(stage):
                self.trace.append({'kind': 'end_wait', 'reason': 'Missing evidence for declining.'})
                return False, ''
        if stage == 'order' and self.gate_due(stage):
            if self.told_total(steps) and not self.order_cancelled:
                self.gate_ok.add(self.gate_key(stage))
            else:
                return self.pause_order('Required order evidence is incomplete.')
        return (True, 'Before going on, Aura did the steps the request asks for:\n' + '\n'.join(said) if said else '')

    def gate_change(self, stage: str, said: list[str], told: list[str], hold: str, had: list[int]) -> str:
        self.version += 1
        searched = self.late_value_search(had) if told and stage == 'order' else ''
        done = 'Before going on, Aura did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else ''
        return done + "The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.' + ('\n' + searched if searched else '')

    def gate_step(self, got: dict[str, Any], call: dict[str, Any] | None, stage: str, steps: list[dict[str, Any]], ending: set[str], said: list[str], nudged: bool) -> str:
        ask = self.roles.get('ask')
        talk = stage == 'order' and any(p['messages'] > 0 for p in steps)
        proof = {n for n in range(1, len(self.done_log) + 1) if not talk or (n <= len(self.done_steps) and self.done_steps[n - 1] > self.cart_at)}
        claims = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
        unproven = [e for e in claims if e.get('done') is not True or not any((_count(n) or 0) in proof for n in _items(e.get('lines')))]
        proven = bool(call) or self.prove_duties(stage, steps, claims)
        if not proven:
            unproven = unproven or steps
        if stage == 'order' and not call and unproven and not said and not nudged and ask and self.msg_used < self.msg_limit and self.left() >= self.limits.gate_steps:
            self.trace.append({'kind': 'gate_unproven', 'steps': _clip(unproven, 120)})
            self.done_log.append(f'(Aura: no line made since the cart last changed at step {self.cart_at} shows ' + '; '.join(str(e.get('step') or '') for e in unproven)[:200] + f' done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
            self.done_steps.append(-1)
            return 'nudge'
        name = str((call or {}).get('tool') or '')
        if not call:
            if not proven:
                return 'stop'
            self.gate_ok.add(self.gate_key(stage))
            return 'stop'
        if name not in self.schemas or name in ending or self.left() < self.limits.gate_steps or (name == ask and self.msg_used >= self.msg_limit):
            return 'stop'
        faults: list[str] = []
        args = _shape(call.get('args') if isinstance(call.get('args'), dict) else {}, self.schemas[name], 'args', faults)
        if name == ask and _strings(args) != _strings(call.get('args')):
            return 'stop'
        if name != ask and name == self.roles.get('cart'):
            return 'stop'
        line = '' if faults else self.gate_message(args, stage) if name == ask else self.gate_act(name, args, stage)
        if not line:
            return 'stop'
        said.append(line)
        return 'done'

    def approval_context(self, generic=False):
        steps = self.duties('order')
        if len(steps) != 1 or steps[0]['messages'] != 1 or not self.approval_step(steps[0]):
            return False
        duty = (CART_READY + r'ask (?:me|the (?:customer|shopper)) to approve (?:the|this|my) (?:basket|order|cart|purchase)'
                + r'(?: and wait for (?:my |their )?(?:yes|approval|consent))?' + BEFORE_CHARGE + r'[.]?')
        ordinary = (r'(?:obtain|get|request|ask for) (?:my )?(?:explicit |final )?(?:approval|permission|consent)'
                    r'(?: before (?:checkout|ordering|paying|purchasing))?[.]?')
        label = steps[0]['step'].strip()
        if not re.fullmatch(duty, label, re.I) and not (generic and re.fullmatch(ordinary, label, re.I)):
            return False
        if (self.finished or self.order_cancelled or self.order_paused or self.purchase_pending
                or self.gate_msgs or self.gate_ok or self.msg_used >= self.msg_limit or not self.roles.get('ask')
                or self.no_contact or self.before_silent or self.silent_order or self.forbidden
                or not self.cart_lines or self.read_block_at == self.cart_at or any(v[1] for v in self.receipts.values())
                or '?' in self.request or self.rushed()):
            return False
        view = self.order_view()
        if self.basket_issue(view) or view[0] != self.cart_lines:
            return False
        reads = len(view[0]) if self.reserved_at != self.cart_at and self.current_offer_tool() else 0
        if self.left() < 2 + reads:
            return False
        ask = (CART_READY + '(?:' + CART_APPROVAL + r'|(?:get|obtain|request) my (?:explicit )?'
               + r'(?:approval|permission|consent))' + BEFORE_CHARGE)
        terms = set(('a an the this these my from in of for on is are as at per by with that and or all '
                     'buy order get purchase select choose use spend finish following item items product products '
                     'listing listings fields details named matches meets matching requirements combination '
                     'cheapest lowest price prices cost total budget stock available exact exactly category '
                     'shelf department aisle store unit units one two three four five no extra substitutes '
                     'if such fits decline most within tool calls').split())
        unit = str(view[3] or '').strip().casefold()
        if re.fullmatch(r'[a-z]{3}|[a-z]{2,3} cents', unit):
            terms.update(unit.split())
        line = (r'(?:(?:buy|get|select|choose) )?(?:(?:\d+|one|two|a|an) (?:items?|units?|products?) )?'
                r'(?:(?:from|in) )?(?:the )?(?:exact )?(?:store )?(?:category|shelf|department|aisle) "([^"\n]+)"'
                r'(?: (?:with|having) "([^"\n]+)" exactly "([^"\n]+)")?')
        count = 0
        owner = None
        for clause in re.split(r'[.!?](?=\s|$)', self.request):
            clause = clause.strip()
            field = re.fullmatch(ASK_FIELD, clause, re.I)
            if field:
                key = (owner, field[1])
                if key not in self.field_questions or not self.field_terms.get(key):
                    return False
                owner = None
                continue
            owner = None
            if re.fullmatch(ask, clause, re.I):
                count += 1
                continue
            if not clause or re.fullmatch(r'(?:you may )?send at most \d+ messages', clause, re.I):
                continue
            if '"' in clause:
                spec = re.fullmatch(line, clause, re.I)
                if not spec or not any(item.shelf == spec[1] for item in self.items):
                    return False
                if spec[2]:
                    if self.field_terms.get((spec[1],spec[2])) != spec[3].strip().casefold():
                        return False
                else:
                    owner = spec[1]
                continue
            words = set(re.findall('[a-z]+', clause.casefold()))
            if re.search(r'[^a-z0-9 ,.-]', clause, re.I) or words - terms:
                return False
            if 'if' in words or 'decline' in words:
                if not re.fullmatch(r'if no (?:such )?(?:item|product|listing|combination) (?:fits|is available),? decline', clause, re.I):
                    return False
            elif 'no' in words or 'extra' in words:
                if not re.fullmatch(r'(?:one (?:listing|item|product) per (?:category|aisle|shelf|department), )?no (?:substitutes(?: or extra items)?|extra items)', clause, re.I):
                    return False
            elif not re.match(r'(?:(?:buy|get|select|choose|order|purchase) (?:the |these |this )?(?:following|cheapest|lowest|items|products)|(?:my )?(?:total )?budget|prices?|spend at most|use (?:the )?(?:exact |named )*fields|finish within)\b', clause, re.I):
                return False
        return count == 1

    def simple_permission(self, text):
        if not self.approval_context(generic=True) or self.consent_question(text):
            return False
        target = r'(?:basket|cart|order|purchase)'
        request = (r'(?:(?:do|can|will|would) you )?(?:please )?(?:'
                   r'(?:approve|confirm|authori[sz]e) (?:the|this|your|my) ' + target +
                   r'|approve (?:purchasing |buying )?(?:(?:this|the) )?' + target +
                   r'|(?:shall|may|can|should) i buy (?:the|this) (?:basket|cart))')
        amount = r'([0-9]{1,10}(?:[.][0-9]{1,4})?) ([a-z]+(?: [a-z]+)??)'
        price = r'(?: for (?:a total of )?| with a total of | at | totali[sz]ing | totall?ing )' + amount + r'(?: total)?'
        close = r'[?](?: reply yes to (?:buy|purchase|proceed|place the order)[.]?)?'
        offer = re.fullmatch(request + price + close, text.strip(), re.I)
        if len(self.cart_lines) == len(self.items) == 1 and self.items[0].qty == 1:
            title = self.rows[next(iter(self.cart_lines))].get('title')
            if (isinstance(title, str) and re.fullmatch(r'[a-zA-Z-]+(?: [a-zA-Z-]+){0,5}', title)
                    and not re.search(r'\b(?:and|or|if|unless|with|plus|subscription|renewal|order|pay|buy)\b', title, re.I)):
                named = request + r' (?:of|for) (?:1|one) ' + re.escape(title)
                if re.fullmatch(named + r'[?]', text.strip(), re.I):
                    return not offer or (len(title) > 3 and title.casefold() != str(self.order_view()[3]).casefold()
                                         and not re.search(r'\b(?:cents?|dollars?|pounds?|euros?)\b', title, re.I))
                if not offer:
                    offer = re.fullmatch(named + r' (?:costing|for a total of) ' + amount + close, text.strip(), re.I)
                    if offer:
                        text = 'Total ' + offer[1] + ' ' + offer[2]
        if not offer:
            prefix = r'(?:your|the|this) (?:cart|basket|order) totals? '
            question = r'[.] (?:may|can|shall|should) i (?:place|submit) (?:the|this) order(?: now)?'
            offer = re.fullmatch(prefix + amount + question + close, text.strip(), re.I)
            if offer:
                text = 'Total ' + offer[1] + ' ' + offer[2]
        if not offer:
            lead = r'(?:your|the|this) ' + target + r' (?:totals?|is ready with a total of) '
            decision = r'[.] (?:do you )?approve (?:this|the) ' + target
            purpose = r'(?: for purchase| to buy| to place the order)?'
            answer = r'[?](?: (?:please )?reply yes to (?:buy|purchase|confirm|proceed|place the order)[.]?)?'
            offer = re.fullmatch(lead + amount + decision + purpose + answer, text.strip(), re.I)
            if not offer:
                offer = re.fullmatch(request + price + purpose + answer, text.strip(), re.I)
            if offer:
                text = 'Total ' + offer[1] + ' ' + offer[2]
        _, _, total, unit, _ = self.order_view()
        return bool(offer and unit and total is not None and offer[2].casefold() == unit.casefold()
                    and abs(float(offer[1]) - total) <= 1e-8 and self.quote_matches(text, True))

    def gate_message(self, args: dict[str, Any], stage: str) -> str:
        text = max(_strings(args), key=len, default='')
        barred = self.forbids_message(text) if text else ''
        if barred:
            self.trace.append({'kind': 'forbidden_message', 'where': 'gate', 'step': barred, 'text': text[:200]})
            self.done_log.append(f'(Aura did not send it: the request says not to: {barred})')
            self.done_steps.append(-1)
            return ''
        if stage == 'order' and self.simple_permission(text):
            question = 'Do you approve this basket?'
            if not self.forbids_message(question):
                text = question
        if (stage == 'order' and self.approval_context(generic=True) and
                re.search(APPROVAL_OF, text, re.I) and re.search(r'\d|\b(?:and|including|plus|subscription|renewal|costing|total|one|two|three|four|five|six|seven|eight|nine|ten)\b', text, re.I)
                and not (self.consent_question(text) and self.quote_matches(text, False))):
            return ''
        return self.say_once(text, stage) if text else ''

    def gate_act(self, name: str, args: dict[str, Any], stage: str) -> str:
        before = self.gate_key(stage)
        reply = self.act(name, args)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.absorb(seen)
        self.done_log.append(f'step {self.step}: {name} {_dump(args)} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})')
        self.done_steps.append(self.step)
        self.keep_receipt(before, name, args, seen)
        return f'{name} {_dump(args)} -> {self.show(seen)[:400]}'

    def gate_prompt(self, stage: str, steps: list[dict[str, Any]], tools: list[str]) -> str:
        record = '\n'.join(f'{n}. {line}' for n, line in enumerate(self.done_log, 1)) or '(nothing yet)'
        parts = [GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase'),
                 'REQUEST:\n' + self.request,
                 'STEPS DUE NOW:\n' + '\n'.join(f"- {p['step']}" for p in steps)]
        if stage == 'order':
            if self.approval_context():
                parts.append('Only if ready to request this approval and no other content is required, ask just "Do you approve this basket?" Wait for the reply. Keep any hold.')
            view = self.order_view()
            parts.append('Current verified amount and unit if known: ' + _dump(view[2:4] if not view[4] else None))
        if self.forbidden:
            parts.append('STEPS THE REQUEST FORBIDS (never give a call that does one):\n' + '\n'.join(f"- {f['step']}" for f in self.forbidden))
        parts += ['LEDGER:\n' + self.ledger(), 'CART NOW: ' + self.cart_text(), 'RECORD (messages and step calls so far):\n' + record]
        if self.notes:
            parts.append('STORE NOTES SEEN:\n' + '\n'.join(self.notes[-4:]))
        what = 'order' if stage == 'order' else 'ending'
        parts += [f'MESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {what} itself takes one)', 'TOOLS:\n' + '\n'.join(tools)]
        return '\n\n'.join(parts)

    def approved_note(self) -> str:
        if not self.approval_due() or self.gate_key('order') not in self.gate_ok:
            return ''
        if self.msg_limit - self.msg_used > 0:
            return 'The shopper approved the basket as it stood. If you change it, Aura asks for the approval again before the next checkout (a message is kept for that).'
        return 'The shopper approved the basket as it stood, and no message is left to ask again: a changed basket would be ordered unapproved. Check out this same basket again unless the refusal makes one of its lines unbuyable (sold out), puts the total over the budget now in force, or leaves a cheaper fitting listing under a cheapest-first rule.'

class CartLines:

    def _state(self) -> None:
        self.cart_touched = False
        self.cart_at = -1
        self.cart_seen_at = -1
        self.cart_view: Any = None
        self.cart_lines: dict[str, int] = {}
        self.carted_at: dict[str, int] = {}
        self.dropped_from: dict[int, tuple[str, int]] = {}
        self.first_carted: dict[str, int] = {}
        self.lesser_warned: set[tuple[str, str]] = set()
        self.id_args: set[tuple[str, str]] = set()
        self.cart_said = ''
        self.units_key = ''
        self.units_pool: set[str] | None = None

    def cart_text(self) -> str:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        return "lines by Aura's record of the cart calls (listing: units): " + _dump(self.cart_lines)

    @_soft('')
    def cart_account(self) -> str:
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not ids:
            return ''
        memo = dict(self.owners_seen)
        try:
            owners = self.line_owners(ids)
        finally:
            self.owners_seen = memo
        many = len(self.items) > 1
        lines = []
        total = 0.0
        priced = True
        for ident in ids:
            units = self.held_units(ident)
            mine = owners[ident]
            text = (f'item {mine[0]}: ' if many and len(mine) == 1 else '') + f'{ident} x{units}'
            if len(mine) == 1 and sum((1 for other in ids if owners[other] == mine)) == 1 and (units != self.items[mine[0] - 1].qty):
                text += f' (asked: x{self.items[mine[0] - 1].qty})'
            priced, text, total = self.priced_text(ident, total, units, text, priced)
            lines.append(text)
        text = "[cart now, by Aura's count] " + '; '.join(lines)
        if priced and len(lines) > 1 and (self.brief.get('budget_scope') != 'each'):
            text += f' | total {total:.10g}'
        held = {mine[0] for mine in owners.values() if len(mine) == 1}
        missing = [n for n in range(1, len(self.items) + 1) if n not in held]
        if many and missing and all((len(mine) == 1 for mine in owners.values())):
            text += ' | no line yet: ' + ', '.join((f'item {n}' for n in missing))
        return text

    def line_owners(self, ids):
        cat_key = self.category_key()
        owners = {i: [n for n, item in enumerate(self.items, 1) if cat_key and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))] for i in ids}
        return owners

    def priced_text(self, ident, total, units, text, priced):
        price = self.price_of(ident)
        if price is None:
            priced = False
        else:
            total += price * units
            text += f' at {price:.10g}' + (f' = {price * units:.10g}' if units != 1 else '')
        if self.sold_out(ident):
            text += ', sold out'
        return (priced, text, total)

    def held_units(self, ident: str) -> int:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            stack: list[Any] = [self.cart_view]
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
        held = node.get(self.units_key) if self.units_key else None
        if not isinstance(held, (str, bool)) and _count(held) is not None:
            return [_count(held)]
        counts = [_count(v) for k, v in node.items()
                  if k != self.price_key and _words(k) not in AVAILABLE_COUNTS
                  and not isinstance(v, (str, bool)) and _count(v) is not None
                  and re.search(r'\b(?:qty|quantity|count|units?)\b', _words(k))]
        return counts

    def learn_units(self, lines: list[tuple[str, int | None]], seen: Any) -> None:
        sent = {i: c for i, c in lines if isinstance(c, int) and c > 0}
        pool: set[str] | None = None
        stack: list[Any] = [seen] if sent else []
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack += node
                continue
            if not isinstance(node, dict):
                continue
            ident = next((v.strip() for v in node.values() if isinstance(v, str) and v.strip() in sent), None)
            if ident:
                keys = {k for k, v in node.items()
                        if k != self.price_key and _words(k) not in AVAILABLE_COUNTS
                        and not isinstance(v, (str, bool)) and _count(v) == sent[ident]}
                pool = keys if pool is None else pool & keys
            stack += [v for v in node.values() if isinstance(v, (dict, list))]
        if not pool:
            return
        if self.units_pool and self.units_pool & pool:
            pool = self.units_pool & pool
        self.units_pool = pool
        if len(pool) == 1:
            self.units_key = next(iter(pool))

    def cart_ids(self) -> list[str]:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            text = _dump(self.cart_view)
            return [i for i in self.rows if i in text]
        return list(self.cart_lines)

    def cheaper_read(self, cart: list[str]) -> list[str]:
        if self.brief.get('pick') != 'cheapest':
            return []
        out: list[str] = []
        for line in cart:
            number = self.item_number(line)
            price = self.price_of(line)
            if not number or price is None:
                continue
            pool = self.cheaper_fits(number, cart, out, price, line)
            out += sorted(pool, key=lambda i: self.price_of(i) or 0.0)[:self.limits.cheaper_read]
        return out

    def cheaper_fits(self, number, cart, out, price, line):
        pool = [i for i in self.named_ids(number) if i in self.full and i not in cart and (i not in out) and self.buyable(i) and (self.price_of(i) is not None) and ((self.price_of(i) or 0.0) < price - 1e-09)]
        pool = [i for i in pool if self.unstated_need(i, number) is None and self.text_fit(i, number) is not False]
        if self.bound:
            pool = [i for i in pool if not self.fit_faults([c for c in cart if c != line] + [i])]
        stated = self.line_stated_needs(line, number)
        return [i for i in pool if self.states_all(i, stated, number)] if stated else pool

    def line_stated_needs(self, line: str, number: int) -> list[str]:
        pointed = {need for _, need in self.refs}
        plain = [need for owner, need in self.needs_now() if owner == number and need not in pointed and need not in self.ref_values and self.price_limit(need) is None and (not re.search(NEGATED, need, re.I))]
        return [need for need in plain if self.states_all(line, [need], number)]

    def states_all(self, ident: str, needs: list[str], number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return bool(block) and all((self.near_states(ident, need) or self.title_value(ident, block, number, need) for need in needs))

    def others(self, skip: list[str], limit: int=30, first: list[str] | None=None) -> str:
        lines = []
        head, order = self.showing_order(first)
        for ident in head + [i for i in order if i not in head]:
            if ident in skip or self.sold_out(ident):
                continue
            record = self.full.get(ident) or self.rows.get(ident)
            lines.append(_dump(_clip(record, 160))[:900])
            if len(lines) >= limit:
                break
        return '\n'.join(lines)

    def showing_order(self, first):
        order = list(reversed(self.seen_order))
        if self.brief.get('pick') == 'cheapest':
            order.sort(key=lambda i: (i not in self.full, self.price_rank(i)))
        head = list(first or [])
        return (head, order)

    @_part
    def set_cart(self, lines: dict[str, int], keep: int) -> bool:
        cart = self.roles.get('cart') or ''
        calls = self.cart_calls(lines, []) if cart else None
        if not calls or len(calls) + keep > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None:
                return False
            self.note_cart(cart, args, reply.get('observation'))
            if self.finished:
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
            if have > 0 and len(owners) == 1 and (len(mine) == 1) and (have != self.items[owners[0] - 1].qty) and (not self.sold_out(ident)):
                out.append((ident, have, self.items[owners[0] - 1].qty))
        return out

    def sole_owner_lines(self, ident, cat_key):
        owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, str((self.rows.get(ident) or {}).get(cat_key) or ''))]
        mine = [i for i in self.cart_ids() if (self.cart_lines.get(i, 1) or 0) > 0 and len(owners) == 1 and self.owns(self.items[owners[0] - 1], str((self.rows.get(i) or {}).get(cat_key) or ''))]
        return (mine, owners)

    @_part
    def fix_counts(self, wrong: list[tuple[str, int, int]]) -> list[str]:
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        count, mode, target = self.count_keys(props, name, schema)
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
        if len(calls) + self.limits.fix_calls_keep > self.left():
            return []
        return self.run_count_calls(calls, schema, name)

    def count_keys(self, props, name, schema):
        texts = _free_texts(props)
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, v in props.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        mode = next((k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and (len(v['enum']) >= 2)), None)
        return (count, mode, target)

    def run_count_calls(self, calls, schema, name):
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, schema, 'args', faults)
            if faults:
                break
            reply = self.act(name, args)
            if reply is None or self.finished:
                break
            self.note_cart(name, args, reply.get('observation'))
            self.cart_said = _dump(reply.get('observation'))
            self.observe(name, reply.get('observation'))
            done.append(_dump(args) + ' -> ' + self.show(reply.get('observation'))[:300])
        self.trace.append({'kind': 'count_fix', 'calls': done})
        return done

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
        count, mode, target = self.line_keys(props, name, schema)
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
        return self.adding_calls(lines, name, calls, target, mode, props, count)

    def line_keys(self, props, name, schema):
        texts = [k for k, s in props.items() if isinstance(s, dict) and 'string' in _kinds(s) and ('enum' not in s)]
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, s in props.items() if isinstance(s, dict) and 'integer' in _kinds(s)), None)
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get('enum'), list) and (len(s['enum']) >= 2)), None)
        return (count, mode, target)

    def adding_calls(self, lines, name, calls, target, mode, props, count):
        for ident, want in lines.items():
            have = self.cart_lines.get(ident, 0) if ident in self.cart_ids() else 0
            if have == want:
                continue
            if have and (not self.cart_sets(name)):
                return None
            calls.append({target: ident, **({mode: props[mode]['enum'][0]} if mode else {}), **({count: want} if count else {})})
        return calls

    def resolve_ids(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        if name not in {self.roles.get(r) for r in ('cart', 'open', 'offer', 'compare')} - {None} or not self.id_key:
            return (args, '')
        free = self.free_id_keys(name)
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
        return self.mend_values(args, free, fix)

    def free_id_keys(self, name):
        props = (self.schemas.get(name) or {}).get('properties') or {}
        free = [k for k, v in props.items() if isinstance(v, dict) and ('string' in _kinds(v) or 'array' in _kinds(v)) and ('enum' not in v)]
        return free

    def mend_values(self, args, free, fix):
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
        return {**args, count: min(self.cart_lines[ident], spec[count].get('maximum', self.cart_lines[ident]))} if count and removal and ident and (count not in args) else args

    def refused_unchanged(self, seen, snapshot):
        if seen.get('applied') is not False or snapshot is None or snapshot[4] or snapshot[5]:
            return False
        lines = [v for k,v in seen.items() if isinstance(v, list)]
        if len(lines) != 1 or not lines[0] or any(not isinstance(t, dict) or set(t) != {self.id_key, self.units_key} for t in lines[0]):
            return False
        for key in seen:
            if _words(key) not in ('ok','applied','cart','basket','selection','lines','items','amount due','total','order total','cart total'):
                return False
        old = self.order_view()
        return not old[4] and old[2] is not None and snapshot[0] == old[0] and snapshot[2] == old[2]

    def note_cart(self, name: str, args: dict[str, Any], seen: Any=None) -> None:
        if _cart_refused(seen) or (isinstance(seen, dict) and (seen.get('error') or seen.get('partial') is True or
                seen.get('ok') is False or seen.get('success') is False or seen.get('applied') is False)):
            self.trace.append({'kind': 'cart_refused', 'tool': name, 'reply': _clip(seen, 200)})
            receipt = seen
            if not self.field_terms and seen.get('applied') is False and seen.get('ok') is False:
                receipt = {k: v for k, v in seen.items() if k not in ('ok', 'applied')}
            snapshot = self.read_basket(receipt)
            if (seen.get('partial') is True or seen.get('applied') is True or
                    (snapshot is not None and not self.refused_unchanged(seen, snapshot))):
                self.cart_at = self.step
                self.cart_seen_at = -1
                self.recent_cart = None
                self.cart_uncertain = True
            return
        prior_issue = self.cart_touched and bool(self.cart_lines) and bool(self.order_view()[-1])
        reserved = (isinstance(seen, dict) and seen.get('reserved') is True
                    and seen.get('reservation_expired') is not True and seen.get('reservation_valid') is not False
                    and _words(seen.get('reservation_status')) not in ('expired','cancelled','canceled','released'))
        self.reserved_at = self.step if reserved else None
        self.recent_cart = None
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
        self.learn_units(lines, seen)
        self.recent_cart = self.read_basket(seen)
        self.cart_uncertain = self.recent_cart is None and not (isinstance(seen,dict) and (seen.get('ok') is True or seen.get('applied') is True))
        if self.recent_cart is None and self.unreliable_cart(seen):
            self.cart_uncertain = True
            self.reserved_at = None
        if whole:
            self.cart_lines = {i: c for i, c in lines if c and c > 0}
            for ident in self.cart_lines:
                self.first_carted.setdefault(ident, self.step)
            return
        sets = self.cart_sets(name)
        for ident, count in lines:
            self.count_line(ident, removal, spec, count, sets)
        if (self.recent_cart is None and not self.cart_uncertain and not removal
                and len(lines) == 1 and isinstance(seen, dict)):
            target = lines[0][0]
            sizes, totals = [], []
            disputed = self.id_key in seen and seen[self.id_key] != target
            for key, value in seen.items():
                label = _words(key)
                if label in ('qty', 'quantity', 'count', 'units', 'pieces'):
                    sizes.append(value)
                if label in ('total', 'amount due', 'order total', 'cart total'):
                    totals.append(self.amount_of(value))
                if self.added_charge(label, value) or self.unreliable_cart(value):
                    disputed = True
            if (disputed or (sizes and (len(sizes) != 1 or type(sizes[0]) is not int
                    or sizes[0] != self.cart_lines.get(target)))
                    or (totals and (None in totals or set(totals) != {self.order_view()[2]}))):
                self.cart_uncertain = True
                self.reserved_at = None
        incremental = prior_issue and self.recent_cart is None and not self.cart_uncertain
        if incremental:
            self.cart_uncertain = True
            self.reserved_at = None
        if (self.cart_uncertain and not removal and len(lines) == 1 and isinstance(seen, dict)
                and lines[0][1] and lines[0][1] > 0 and self.id_key
                and seen.get(self.id_key) == lines[0][0]
                and _words(self.units_key) in ('qty','quantity','units','count')
                and type(seen.get(self.units_key)) is int and seen[self.units_key] > 0
                and seen[self.units_key] == self.cart_lines.get(lines[0][0])):
            fields = {self.id_key, self.units_key}
            if seen.keys() == fields or (incremental and len(seen) == 3
                    and seen.keys() - fields in ({'ok'}, {'applied'})):
                self.echo_at = self.cart_at

    def count_line(self, ident, removal, spec, count, sets):
        have = self.cart_lines.get(ident, 0)
        if removal:
            have = have - (count or 1) if any(('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict))) else have - count if count else 0
        elif sets:
            have = count if count is not None else 1
        else:
            have = have + (count if count is not None else 1)
        if have > 0:
            if not removal:
                self.carted_at[ident] = self.step
                self.first_carted.setdefault(ident, self.step)
            self.cart_lines[ident] = have
        else:
            self.cart_lines.pop(ident, None)
            self.dropped_from[self.item_number(ident)] = (ident, self.step)

    def second_line(self, name: str, args: dict[str, Any]) -> str:
        spec = (self.schemas.get(name) or {}).get('properties') or {}
        if any((isinstance((spec.get(k) or {}).get('enum'), list) and value in (spec.get(k) or {}).get('enum')[1:] for k, value in args.items())):
            return ''
        new = next((v for v in args.values() if isinstance(v, str) and v in self.rows), None)
        number = self.item_number(new) if new else 0
        cat_key = self.category_key()
        label = str((self.rows.get(new) or {}).get(cat_key) or '') if new and cat_key else ''
        if not number or not label or sum((1 for item in self.items if self.owns(item, label))) != 1 or (number, new) in self.lesser_warned:
            return ''
        held = [i for i in self.cart_ids() if i != new and self.item_number(i) == number and (self.held_units(i) or 0) >= self.items[number - 1].qty]
        if not held:
            return ''
        self.lesser_warned.add((number, new))
        self.trace.append({'kind': 'second_line', 'item': number, 'held': held[0], 'new': new})
        return f'Not run (no step used): item {number} ({self.items[number - 1].name}) is already in the cart as {held[0]} at its quantity {self.items[number - 1].qty}, and each item must be ONE cart line. If {new} should replace it, take {held[0]} off first, then add {new}.\nCart now: ' + self.cart_text()

    def swap_onto_lesser(self, name: str, args: dict[str, Any]) -> str:
        spec = (self.schemas.get(name) or {}).get('properties') or {}
        if any((isinstance((spec.get(k) or {}).get('enum'), list) and value in (spec.get(k) or {}).get('enum')[1:] for k, value in args.items())):
            return ''
        new = next((v for v in args.values() if isinstance(v, str) and v in self.full), None)
        number = self.item_number(new) if new else 0
        old, at = self.dropped_from.get(number, ('', -1))
        if not number or not old or old == new or old in self.cart_ids() or (old, new) in self.lesser_warned:
            return ''
        stated = self.line_stated_needs(old, number)
        missing = [need for need in stated if not self.states_all(new, [need], number)]
        if not missing:
            return ''
        self.lesser_warned.add((old, new))
        self.trace.append({'kind': 'swap_onto_lesser', 'old': old, 'new': new, 'missing': missing})
        return f"Not run (no step used): {new}'s record does not state {'; '.join(missing)}, which {old} (taken off the cart at step {at}) states, and the order is judged on each record's own attributes. Put {old} back, or add a listing whose record states them; send this add again only if you are sure."

class CartFit:

    def _state(self) -> None:
        self.fit_cached: tuple[Any, dict[str, Any]] | None = None
        self.fit_leads: tuple[tuple[str, ...], tuple[str, ...]] = ((), ())
        self.fit_asked: set[tuple[int, int]] = set()
        self.bound: list[tuple[int, int]] = []

    def fit_index(self) -> dict[str, Any]:
        state = (len(self.seen_order), len(self.full), sum((len(v) for v in self.views.values())), self.fit_leads)
        if self.fit_cached and self.fit_cached[0] == state:
            return self.fit_cached[1]
        marks, notes = self.read_fit_marks()
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
        return self.fit_cached[1]

    def read_fit_marks(self):
        marks: dict[str, dict[str, Any]] = {}
        notes: dict[str, set[str]] = {}
        for ident in self.seen_order:
            marks[ident] = _fit_marks(self.fit_text(ident), self.fit_leads)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        return (marks, notes)

    def fit_text(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        text = ' '.join((str(v) for v in record.values() if isinstance(v, str)))
        return text + ' ' + '. '.join((f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str)))

    @_soft(None)
    @_part
    def learn_fit_words(self) -> None:
        for part, main in self.bound:
            if (part, main) in self.fit_asked or self.finished:
                continue
            devices, parts = (self.item_ids(main), self.item_ids(part))
            if len(devices) < LINK_ROWS or len(parts) < LINK_ROWS:
                continue
            index = self.fit_index()
            marks = index['marks']
            if self.link_system(part, main, index) or (any(((marks.get(i) or {}).get('codes') for i in devices)) and any((self.fit_set(i, index) for i in parts))):
                self.fit_asked.add((part, main))
                continue
            if not self.judges() or self.model_room() <= self.limits.call_floor:
                return
            self.fit_asked.add((part, main))
            prompt, shown = self.fit_words_prompt(devices, parts, main, part)
            got = self.ask('fitwords', prompt) or {}
            kept = self.kept_leads(got, shown)
            if len(kept) == 2:
                self.fit_leads = (self.fit_leads[0] + (kept['device'],), self.fit_leads[1] + (kept['part'],))
            self.trace.append({'kind': 'fit_words', 'pair': [part, main], 'got': {k: str(got.get(k) or '')[:60] for k in ('device', 'part')}, 'kept': kept if len(kept) == 2 else {}})

    def fit_words_prompt(self, devices, parts, main, part):
        pick = lambda ids: sorted(ids, key=lambda i: (i not in self.full, ids.index(i)))[:FIT_SAMPLES]
        shown = {'device': pick(devices), 'part': pick(parts)}
        prompt = FITWORDS + f'\n\nDEVICE RECORDS ({self.items[main - 1].name}):\n' + '\n'.join(('- ' + self.fit_text(i)[:FIT_SAMPLE_CHARS] for i in shown['device']))
        prompt += f'\n\nPART RECORDS ({self.items[part - 1].name}):\n' + '\n'.join(('- ' + self.fit_text(i)[:FIT_SAMPLE_CHARS] for i in shown['part']))
        return (prompt, shown)

    def kept_leads(self, got, shown):
        kept: dict[str, str] = {}
        for kind, tail in (('device', '\\s*[:.]?\\s*' + FIT_CODE + '\\b'), ('part', '\\s*:?\\s+[^.;]*?' + FIT_CODE + '\\b')):
            lead = ' '.join(str(got.get(kind) or '').split()).strip(' :.')
            if not lead or len(lead) > FIT_LEAD_CHARS or (not re.search('[A-Za-z]{2}', lead)):
                continue
            if sum((1 for i in shown[kind] if re.search(_lead_pattern(lead) + tail, self.fit_text(i), re.I))) >= 2:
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
            if len(families) > LINK_FAMILIES:
                families = _stem_families([set(marks[i]['fam']) for i in tagged])
            if len(tagged) < LINK_ROWS or 2 * len(tagged) < len(rows) or not families or len(families) > LINK_FAMILIES:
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
            self.series_fault(marks, namer, families, carrier, carried, faults, main)
        return faults

    def series_fault(self, marks, namer, families, carrier, carried, faults, main):
        wanted = set(marks[namer].get('named') or []) & families
        good = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and (not self.sold_out(i)) and (i != carried)][:4]
        faults.append(f"{carried} is of series {', '.join(sorted(set(marks[carried].get('fam') or []) & families))}, while {namer} takes {', '.join(sorted(wanted))}" + (f"; seen listings of that series: {', '.join(good)}" if good else f"; search that series with the item's words, or take another {self.items[main - 1].name} whose series the wanted lines carry"))

    def series_for(self, number: int, exist: list[str] | tuple[str, ...]=()) -> list[str]:
        index = self.fit_index()
        marks = index['marks']
        counts, held, opened = self.count_series(number, index, marks)
        first = list(dict.fromkeys(held + [f for f in exist if f in counts] + opened))
        return (first + [f for f in sorted(counts, key=lambda f: (-counts[f], f)) if f not in first])[:self.limits.link_searches]

    def count_series(self, number, index, marks):
        counts: dict[str, int] = {}
        held: list[str] = []
        opened: list[str] = []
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
                        elif member == main and i in self.full and (family not in opened):
                            opened.append(family)
        return (counts, held, opened)

    def exist_series(self, number: int) -> list[str]:
        mains = {main for part, main in self.bound if number in (part, main)}
        return list(dict.fromkeys((code for main in sorted(mains) for code, _ in self.part_series(main))))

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
            return ('untested', [])
        device = devices[0]
        linked = self.link_faults(part, main, device, parts, index)
        if linked:
            return ('fail', linked)
        system = self.link_system(part, main, index)
        codes = set(index['marks'].get(device, {}).get('codes') or [])
        if system:
            known = all((self.link_holds(*((line, device) if system[0] == part else (device, line)), system[2], index) is not None for line in parts))
        else:
            known = bool(codes) and all((self.fit_set(line, index) for line in parts))
        if not codes:
            return ('ok' if known else 'unknown', [])
        return self.code_faults_of(index, codes, parts, part, lines, device, known)

    def code_faults_of(self, index, codes, parts, part, lines, device, known):
        barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
        covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and (not any((_code_hit(p, c) for p in barred(i) for c in codes)))
        faults = []
        for line in parts:
            fits = self.fit_set(line, index)
            if fits and (not covers(line)):
                good = [i for i in self.item_ids(part) if covers(i) and (not self.sold_out(i)) and (i not in lines)][:4]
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
        return self.verdicts.get(self.check_key(lines)) is False or bool(self.fit_faults(lines))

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
            sets = self.cheapest_sets(main, parts, index) if self.brief.get('pick') == 'cheapest' else ''
            if sets:
                lines.append(sets)
        if not lines:
            return ''
        return ' | '.join(lines) if short else "[fit plan: a device fits a part when the part's text names the device's model code or another name it is sold as, or when the device's text names the series of the part's code; try one search of a code or series with the item's words, and if it finds nothing list the device's category and read the codes on its rows] " + ' | '.join(lines)

    def code_tally(self, parts, index, main):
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
        return tally

    def tally_text(self, tally, main, index):
        ranked = sorted(tally.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1].values())))[:6]
        devices = {code: [i for i in self.item_ids(main) if code in ((index['marks'].get(i) or {}).get('named') or []) or any((_code_hit(code, c) for c in index['marks'].get(i, {}).get('codes') or []))][:2] for code, _ in ranked}
        text = '; '.join((f'{code}: ' + ', '.join((f'{n} {self.items[p - 1].name}' for p, n in sorted(per.items()))) + (f" (device seen: {', '.join(devices[code])})" if devices[code] else ' (device not seen yet)') for code, per in ranked))
        return text

    @_soft('')
    def cheapest_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        options = []
        systems = {part: self.link_system(part, main, index) for part in parts}
        shelves = self.priced_shelves(index, parts)
        for device in self.item_ids(main):
            codes = index['marks'].get(device, {}).get('codes') or []
            price = self.price_of(device)
            if not (codes or index['marks'].get(device, {}).get('named')) or price is None or (not self.buyable(device)):
                continue
            total = price * self.items[main - 1].qty
            picks = [device]
            for part in parts:
                system = systems[part]
                fitting = self.fitting_part(shelves, part, codes, system, device, index)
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

    def priced_shelves(self, index, parts):
        shelves = {part: sorted(((self.price_of(i), i, self.fit_set(i, index), index['marks'].get(i, {}).get('bars') or []) for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i)), key=lambda o: (o[0], o[1])) for part in parts}
        return shelves

    def fitting_part(self, shelves, part, codes, system, device, index):
        fitting = next((i for _, i, fits, bars in shelves[part] if any((_code_hit(p, c) for p in fits for c in codes)) and (not any((_code_hit(p, c) for p in bars for c in codes))) or (system and system[0] == part and (self.link_holds(i, device, system[2], index) is True))), None)
        return fitting

    def missing_items(self) -> list[int]:
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not cat_key or len(ids) >= len(self.items):
            return []
        return self.unheld_kinds(cat_key, ids)

    def unheld_kinds(self, cat_key, ids):
        labels = [str(r.get(cat_key) or '') for r in self.rows.values()]
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids]
        return [n for n, item in enumerate(self.items, 1) if any((self.owns(item, label) for label in labels)) and (not any((self.owns(item, label) for label in held)))]

    def unheld_items(self) -> list[int]:
        return self.missing_items() if self.cart_ids() else list(range(1, len(self.items) + 1))

    def names_item(self, number: int, label: str) -> bool:
        item = self.items[number - 1]
        words = _words(label)
        return bool(words) and (words in {_words(item.shelf or ''), _words(item.name)} - {''} or (bool(_roots(item.name)) and _roots(label) == _roots(item.name)))

    def kind_family(self, number: int, word: str) -> frozenset[str]:
        memo = self.__dict__.setdefault('kind_memo', {})
        ids = [i for i in self.named_ids(number) if i in self.full]
        key = (number, word, len(ids))
        if key in memo:
            return memo[key]
        carriers: dict[str, list[str]] = {}
        for ident in ids:
            for name, value in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if isinstance(value, str):
                    carriers.setdefault(_words(name), []).append(value.lower())
        found: dict[str, int] = {}
        spread = sum((1 for values in carriers.values() if any((word in _kind_set(v) for v in values))))
        if spread <= 4 and (not any((word in _kind_set(name) for name in carriers))):
            for name, values in carriers.items():
                held = [v for v in values if word in _kind_set(v) and len(v.split()) == 1 and (not re.search('\\d', v))]
                if held and len(values) >= 5 and len(held) >= 0.05 * len(values) and sum((1 for v in values if '/' in v)) <= 0.3 * len(values):
                    found[name] = len(held)
        best = max(found.values(), default=0)
        memo[key] = frozenset((name for name, n in found.items() if n * 2 >= best))
        return memo[key]

    def kind_fault(self, ident: str, number: int) -> str:
        item = self.items[number - 1] if 0 < number <= len(self.items) else None
        block = _fact_block(self.full.get(ident) or {}) or {}
        if item is None or not block or re.search('\\bor\\b', str(item.name or '').lower()):
            return ''
        cat_key = self.category_key()
        labels = ' '.join((str((self.rows.get(i) or self.full.get(i) or {}).get(cat_key) or '') for i in self.named_ids(number))) if cat_key else ''
        words = sorted((w for w in _kind_set(item.name) - _kind_set(item.shelf) - _kind_set(labels) if len(w) >= 4))
        held = [_kind_set(v) for v in block.values() if isinstance(v, str)]
        for word in words:
            family = self.kind_family(number, word)
            says = [f'{name}: {value}' for name, value in block.items() if isinstance(value, str) and _words(name) in family]
            if says and (not any((_kind_near(word, h) for h in held))):
                return f'the request names a {word} {item.name}, and its "{says[0]}" names another kind'
        return ''

    def named_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        ids = self.item_ids(number)
        exact = [i for i in ids if cat_key and self.names_item(number, str((self.rows.get(i) or {}).get(cat_key) or ''))]
        return exact or ids

    def stated_fit(self, number: int, taken: Any=()) -> str | None:
        ids = self.named_ids(number)
        if (not ids and number == 1 and len(self.items) == self.msg_used == 1 and self.first_choice
                and self.items[0].shelf and not self.items[0].musts and not self.items[0].dropped
                and len(self.items[0].told) == 1 and self.rows):
            question, raw = self.first_choice
            prop,sep,value = self.items[0].told[0].partition(':')
            correction = re.fullmatch(r'no ([a-z][a-z-]+), only ([a-z][a-z-]+)',raw)
            if (correction and correction[1] != correction[2] and self.items[0].told[0] not in self.ref_values
                    and value.strip().casefold() in (raw,correction[2],'no '+correction[1])):
                raw = value = correction[2]
            if (value.strip().casefold() not in STATED_LOOSE and re.fullmatch(r'[a-z][a-z-]+',value.strip(),re.I)
                    and self.items[0].told[0] not in self.ref_values
                    and raw in ('please '+value.strip().casefold(),value.strip().casefold()+' please',
                                'exactly '+value.strip().casefold(),'only '+value.strip().casefold())):
                raw = value.strip().casefold()
            numbered = (re.fullmatch(r'(?:[a-z][a-z-]+ [0-9]{1,6}(?:\.[0-9]{1,5})?|[0-9]{1,6}(?:\.[0-9]{1,5})? [a-z][a-z-]+)',raw) and self.items[0].told[0] not in self.ref_values
                        and self.price_limit(self.items[0].told[0]) is None
                        and not re.search(POINTING+'|'+NEGATED+'|'+LIMIT,raw,re.I)
                        and not set(raw.split()) & STATED_LOOSE
                        and value.strip().casefold() in (*raw.split(),raw))
            label = self.items[0].shelf.strip().casefold()
            stated = re.findall(r'\b(?:category|shelf|aisle|department) "([^"\n]+)"',self.request,re.I)
            keys = {k for row in self.rows.values() for k in row if _words(k) in FIELD_OWNERS}
            if (sep and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                    and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)
                    and (numbered or raw == value.strip().casefold() and re.fullmatch(r'[a-z][a-z-]+(?: [a-z][a-z-]+)?',raw))
                    and not set(raw.split()) & {'and','or','no','not','never','avoid','any','either','except','without','exclude','prefer'}
                    and len(keys) == 1 and label and len(stated) == 1 and stated[0].strip().casefold() == label):
                key = next(iter(keys))
                if all(isinstance(r.get(key),str) and r[key].strip() for r in self.rows.values()):
                    for i in self.seen_order:
                        if i not in self.full or self.rows[i][key].strip().casefold() != label:
                            continue
                        values = [v for k,v in (_fact_block(self.full[i]) or {}).items() if _words(k) == _words(prop)]
                        if len(values) == 1 and isinstance(values[0],str) and values[0].strip().casefold() == raw:
                            ids.append(i)
        fits = [i for i in ids if i in self.full and i not in taken and self.buyable(i) and (self.price_of(i) is not None) and self.states_needs(i, number)]
        return min(fits, key=lambda i: self.price_of(i) or 0.0) if fits else None

    def value_fit(self, number: int, taken: Any=()) -> str | None:
        fits = [i for i in self.named_ids(number) if i in self.full and i not in taken and self.buyable(i) and (self.price_of(i) is not None) and self.states_needs(i, number, True)]
        return min(fits, key=lambda i: self.price_of(i) or 0.0) if fits else None

    def states_needs(self, ident: str, number: int, anykey: bool = False) -> bool:
        item = self.items[number-1]
        if (self.failed_choice and len(self.items) == self.msg_used == 1 and number == 1
                and item.told and not item.musts and not item.dropped):
            return False
        if item.told and item.shelf and re.search(r'\b(?:category|shelf|aisle|department) "'
                + re.escape(item.shelf) + r'"', self.request, re.I):
            for record in (self.rows.get(ident) or {},self.full.get(ident) or {}):
                for label,value in record.items():
                    if _words(label) in FIELD_OWNERS and (not isinstance(value,str)
                            or value.strip().casefold() != item.shelf.strip().casefold()):
                        return False
        block = _fact_block(self.full.get(ident) or {}) or {}
        if self.kind_fault(ident, number):
            return False
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            cap = self.price_limit(need)
            if cap is not None and (self.price_of(ident) or cap + 1) <= cap:
                continue
            if need in self.ref_values and (not self.negated_ref(need)) and str(self.ref_values[need]).strip():
                value = str(self.ref_values[need]).strip()
            elif need in self.ref_values and self.negated_ref(need):
                if self.states_value(ident, prop, self.ref_values[need]) is False:
                    continue
                return False
            split = lambda text: set(re.sub('[,/;|]', ' ', _words(_screen_text(text))).split())
            if (self.first_choice and number == 1 and len(self.items) == self.msg_used == 1 and not item.musts
                    and not item.dropped and item.told == [need] and need not in self.ref_values):
                question, raw = self.first_choice
                brief = re.fullmatch(r'(?:(?:please|only|exactly) ([a-z][a-z-]+)|([a-z][a-z-]+) please)',raw)
                if (brief and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)):
                    choice = brief[1] or brief[2]
                    if (choice in (STATED_LOOSE | {'cancel','stop','unknown','unavailable','none','refused','denied',
                                                     'failed','error','invalid','no','yes','okay','either','nothing'})
                            or value.strip().casefold() not in (raw,choice)):
                        return False
                correction = re.fullmatch(r'no ([a-z][a-z-]+), only ([a-z][a-z-]+)',raw)
                if (correction and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)):
                    if (value.strip().casefold() not in (raw,correction[2],'no '+correction[1])
                            or set(correction.groups()) & (STATED_LOOSE | {'unknown','unavailable','none','any','either','no','not','yes','only','other','avoid'})):
                        return False
                    chosen = correction[2]
                    options = [v for k,v in block.items() if _words(k) == _words(prop)]
                    if (correction[1] == chosen or len(options) != 1 or not isinstance(options[0],str)
                            or options[0].strip().casefold() != chosen):
                        return False
                    continue
            barred = {'not', 'no', 'avoid', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}
            if (self.first_choice and number == 1 and len(self.items) == self.msg_used == 1 and not item.musts
                    and not item.dropped and item.told == [need] and need not in self.ref_values and cap is None):
                question, raw = self.first_choice
                if (re.fullmatch(r'(?:[a-z][a-z-]+ [0-9]{1,6}(?:\.[0-9]{1,5})?|[0-9]{1,6}(?:\.[0-9]{1,5})? [a-z][a-z-]+)',raw)
                        and not set(raw.split()) & (STATED_LOOSE | {'no','avoid','and','or'})
                        and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)
                        and not re.search(POINTING+'|'+NEGATED+'|'+LIMIT,raw,re.I)):
                    if value.strip().casefold() not in (*raw.split(),raw):
                        return False
                    options = [v for k,v in block.items() if _words(k) == _words(prop)]
                    if len(options) != 1 or not isinstance(options[0],str) or options[0].strip().casefold() != raw:
                        return False
            if (self.first_choice and number == 1 and len(self.items) == self.msg_used == 1 and not item.musts
                    and not item.dropped and item.told == [need] and need not in self.ref_values):
                question, raw = self.first_choice
                literal = value.strip().casefold()
                if (raw in (literal,'only '+literal) and re.fullmatch(r'[a-z][a-z-]+ [a-z][a-z-]+',literal)
                        and not set(literal.split()) & (STATED_LOOSE | barred | {'and','or','except','without','exclude'})
                        and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)):
                    options = [v for k,v in block.items() if _words(k) == _words(prop)]
                    if len(options) != 1 or not isinstance(options[0],str) or options[0].strip().casefold() != literal:
                        return False
            if split(value) & barred:
                return False
            ways = [split(way) for way in re.split('\\s+or\\s+', value.strip(), flags=re.I)]
            ways = [way for way in ways if way and (not way & STATED_LOOSE)]
            if not ways:
                return False
            named = [k for k in block if _names(_spelled(prop), _spelled(k))]
            if not any((k in named and any((way <= split(str(v)) for way in ways)) for k, v in block.items())):
                if not anykey or named:
                    return False
                title = str((self.rows.get(ident) or {}).get(self.title_key() or '') or '')
                alone = any((not re.search('[,/;|]', str(v)) and any((way <= split(str(v)) for way in ways)) for v in block.values()))
                if not (alone or any((way <= split(title) for way in ways))):
                    return False
        return True

    def states_value(self, ident: str, prop: str, value: str) -> bool | None:
        block = _fact_block(self.full.get(ident) or {}) or {}
        split = lambda text: set(re.sub('[,/;|]', ' ', _words(_screen_text(text))).split())
        want = split(value)
        held = [v for k, v in block.items() if _names(_spelled(prop), _spelled(k))]
        if not want or not held:
            return None
        return any((want <= split(str(v)) for v in held))

    def fuller_label(self, number: int, label: str) -> str:
        cat_key = self.category_key()
        mine = _roots(self.items[number - 1].name)
        if len(mine) < 2 or mine <= _roots(label) or (not cat_key) or (self.items[number - 1].shelf and _roots(label) == _roots(self.items[number - 1].shelf)):
            return ''
        return self.label_holding(cat_key, mine)

    def label_holding(self, cat_key, mine):
        return next((seen for seen in sorted({str(r.get(cat_key) or '') for r in self.rows.values()}) if seen and mine <= _roots(seen)), '')

    def named_label(self, number: int, label: str) -> str:
        item = self.items[number - 1]
        cat_key = self.category_key()
        wanted = _words(item.shelf or '')
        mine = _roots(item.name)
        if not wanted and cat_key and mine and (mine < _roots(label)):
            return next((str(r.get(cat_key)) for r in self.rows.values() if _roots(str(r.get(cat_key) or '')) == mine), '')
        return self.label_worded(wanted, cat_key, label)

    def label_worded(self, wanted, cat_key, label):
        if not wanted or not cat_key or _words(label) == wanted:
            return ''
        here = next((str(r.get(cat_key)) for r in self.rows.values() if _words(str(r.get(cat_key) or '')) == wanted), '')
        return here

    def line_faults(self, pointers: bool=False) -> list[str]:
        self.adopt_labels()
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not ids or not cat_key:
            return []
        known, label, owner = self.line_kinds(cat_key, ids)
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
        for i in ids:
            for n in owner[i]:
                for prop, value in self.forbidden_values(n):
                    if self.states_value(i, prop, value):
                        faults.append(f'{i} states {prop} "{value}", the value the shopper rules out for item {n} ({self.items[n - 1].name}): take a listing whose {prop} is another value')
        if pointers:
            faults += self.pointer_faults(ids, owner)
        return self.price_faults(known, ids, owner, faults)

    def line_kinds(self, cat_key, ids):
        label = {i: str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids}
        known = {n for n, item in enumerate(self.items, 1) if any((self.owns(item, str(r.get(cat_key) or '')) for r in self.rows.values()))}
        owner = {i: [n for n, item in enumerate(self.items, 1) if self.owns(item, label[i])] for i in ids}
        return (known, label, owner)

    def price_faults(self, known, ids, owner, faults):
        caps = {n: cap for n in sorted(known) for cap in [self.price_cap(n)] if cap is not None}
        if caps:
            self.know_prices()
        prices = {i: self.price_of(i) for i in ids}
        for n, cap in caps.items():
            for i in ids:
                if owner[i] == [n] and prices[i] is not None and (prices[i] > cap + 1e-09) and (not isinstance(self.budget, (int, float)) or prices[i] <= 10 * self.budget):
                    faults.append(f'{i} costs {prices[i]:g}, over the limit of {cap:g} the request sets for one {self.items[n - 1].name} (item {n}): take a listing of that kind at or under it')
        if isinstance(self.budget, (int, float)) and all((p is not None for p in prices.values())):
            if self.brief.get('budget_scope') == 'each':
                over = [i for i in ids if self.budget < prices[i] <= 10 * self.budget]
                faults += [f'{i} costs {prices[i]:g}, over the {self.budget:g} limit for each item' for i in over]
            else:
                total = sum((prices[i] * self.held_units(i) for i in ids))
                if self.budget + 1e-09 < total <= 10 * self.budget:
                    faults.append(f'the total is {total:g}, over the budget of {self.budget:g}')
        return faults

    def pointer_faults(self, ids: list[str], owner: dict[str, list[int]]) -> list[str]:
        pages = {i for walk in self.walks.values() for i in walk.ids}
        faults: list[str] = []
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
            if number != n or need in self.ref_values or self.price_limit(need) is not None or (not words) or words & loose or re.search('\\bor\\b', value, re.I):
                continue
            if self.states_value(i, prop, value) is False:
                faults.append(f'{i} is a page the pointer chain went through, and its record does not state {prop.strip()} "{value.strip()}", which item {n} ({self.items[n - 1].name}) needs: a pointer page is a line only when it meets the stated rules; take a listing that states it')
                if i not in self.pointer_checked:
                    self.pointer_checked.add(i)
                    self.trace.append({'kind': 'pointer_cart_check', 'line': i, 'item': n, 'need': need[:80]})

class CartCheck:

    def _state(self) -> None:
        self.checked: set[str] = set()
        self.offer_seen: dict[str, int] = {}
        self.gone: dict[str, int] = {}

    def check_key(self, ids: list[str]) -> str:
        return '|'.join(sorted(ids)) + f'#{self.version}'

    def rule_points(self, ids: list[str]) -> list[str]:
        points: list[str] = []
        for rule, numbers, prop, value in self.rule_needs():
            for ident in ids:
                if numbers and self.item_number(ident) not in numbers:
                    continue
                self.compound_point(ident, prop, value, points, rule)
        return points

    def compound_point(self, ident, prop, value, points, rule):
        block = _fact_block(self.full.get(ident) or {}) or {}
        for key, held in block.items():
            if isinstance(held, str) and _rule_key(prop, _spelled(key)) and _and_compound(held, value):
                points.append(f'''{ident}, rule "{rule.strip()}": the attribute states {key}={held[:60]}, a value of its own that covers both sides, not "{value}" alone, so this line does not meet the rule's "{value}". The rule's condition reads the other way: a line whose attribute names a condition value among others (one element of a list, or one side of an "A and B" value) meets the condition, so the rule applies when another line of the cart states its condition that way''')
                break

    def rule_needs(self) -> list[tuple[str, set[int], frozenset[str], str]]:
        out = []
        names = [(n, {w for w in _spelled(item.name) if len(w) >= 3}) for n, item in enumerate(self.items, 1)]
        for rule in _items(self.brief.get('rules')):
            if not isinstance(rule, str) or not re.search('\\b(?:if|when|whenever)\\b', rule, re.I):
                continue
            said = self.must_clause(rule)
            if not said or re.match('\\s*(?:if|when|whenever)\\b', said.group(1), re.I):
                continue
            words = _spelled(re.sub("'s?\\b|'", '', said.group(1)))
            value = re.split('\\b(?:if|when|whenever|unless)\\b', said.group(2), flags=re.I)[0].strip().lower()
            if re.search(OPEN_NOT, value, re.I) or not 0 < len(value.split()) <= 3:
                continue
            self.note_consequence(names, words, out, rule, value)
        return out

    def must_clause(self, rule):
        clauses = re.split('[,;]|\\bthen\\b', rule, flags=re.I)
        said = next((m for m in (re.search("([a-z][a-z0-9 &'-]*?)\\s+(?:must|has to|have to|needs? to|should)\\s+be\\s+([^.;]+)", c.strip(), re.I) for c in clauses) if m), None)
        return said

    def note_consequence(self, names, words, out, rule, value):
        numbers = {n for n, own in names if own and own <= words}
        prop = frozenset((w for w in words if not any((w in own for _, own in names))))
        if prop:
            out.append((rule, numbers, prop, value))

    def check_points(self, ids: list[str]) -> list[str]:
        points: list[str] = self.rule_points(ids)
        pointed = {need for _, need in self.refs}
        tokens = lambda text: {_singular(w) for w in re.findall('[a-z0-9]+', str(text).lower())}
        for ident in ids:
            number = self.item_number(ident) or (1 if len(self.items) == 1 else 0)
            block = _fact_block(self.full.get(ident) or {})
            if not number or not block:
                continue
            item = self.items[number - 1]
            self.need_points(item, tokens, pointed, block, points, ident)
        return points[:8]

    def need_points(self, item, tokens, pointed, block, points, ident):
        for need in item.musts + item.told:
            prop, _, value = need.partition(':')
            wanted = tokens(value)
            if need in item.dropped or need in pointed or (not prop.strip()) or (not wanted):
                continue
            named = {k: v for k, v in block.items() if _names(_spelled(prop), _spelled(k)) or _names(_stem(prop), _stem(k))}
            limit = bool(re.search(POINT_LIMIT, value, re.I) and re.search('\\d', value))
            barred = bool(re.search(POINT_NOT, value, re.I)) and len(wanted) <= 4
            plain = not re.search(OPEN_NOT, value, re.I) and len(wanted) <= 3
            if not named and (limit or barred):
                points.append(f'{ident}, requirement "{need.strip()}": no attribute named like the property')
            elif named and plain and (not any((wanted & tokens(v) for v in named.values()))):
                points.append(f'{ident}, requirement "{need.strip()}": the attribute states ' + ', '.join((f'{k}={str(v)[:60]}' for k, v in list(named.items())[:3])))

    def changes_in_force(self) -> list[str]:
        lines: list[str] = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            whose = f'item {number} ({item.name})' if many else item.name
            self.dropped_changes(item, lines, whose)
            for entry in self.trace:
                if isinstance(entry, dict) and entry.get('kind') == 'name_word_dropped' and (entry.get('item') == number):
                    words = ' '.join(map(str, entry.get('words') or []))
                    lines.append(f'''{whose}: "{words}" dropped from the product name "{entry.get('was')}" (no longer required)''')
        return self.budget_change(lines)

    def dropped_changes(self, item, lines, whose):
        live = [m for m in item.musts + item.told if m not in item.dropped]
        for need in dict.fromkeys(item.dropped):
            prop = need.split(':')[0]
            now = [m for m in live if prop.strip() and _same_property(m.split(':')[0], prop)]
            if now:
                lines.append(f'{whose}: changed {need.strip()} -> now ' + '; '.join((m.strip() for m in now)))
            else:
                lines.append(f'{whose}: dropped {need.strip()} (no longer required)')

    def budget_change(self, lines):
        first = self.brief.get('budget')
        if isinstance(first, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', first):
            first = float(first)
        if isinstance(first, (int, float)) and (not isinstance(first, bool)) and (first > 0) and (self.budget is not None) and (self.budget != first):
            lines.append(f"budget: the REQUEST's {first:g} no longer holds; now " + self.budget_text())
        return lines

    @_part
    def check_cart(self, ids: list[str] | None=None, limit: float | None=None) -> str:
        if limit is None:
            limit = self.limits.spend_soft
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not self.judges(limit) or (not ids):
            return ''
        self.checked.add(key)
        points, prompt = self.check_prompt(lead, ids)
        got = self.judged_check(limit, lead, prompt)
        self.trace.append({'kind': 'check', 'cart': ids, 'got': got, 'points': len(points)})
        ok = got.get('ok') if got else None
        if isinstance(ok, str):
            ok = {'true': True, 'false': False}.get(ok.strip().lower())
        if not got or not isinstance(ok, bool):
            if got:
                self.trace.append({'kind': 'check_unread', 'ok': _clip(got.get('ok'), 40)})
            self.checked.discard(key)
            return ''
        self.verdicts[key] = ok
        if ok:
            return ''
        self.leads = [i for i in self.leads if i not in ids]
        problems = [str(p) for p in _items(got.get('problems'))][:5]
        better = [str(b) for b in _items(got.get('better')) if str(b) in self.rows and (not self.sold_out(str(b)))][:4]
        held = {self.item_number(i): i for i in ids}
        better = [b for b in better if b not in self.full or not held.get(self.item_number(b)) or self.states_all(b, self.line_stated_needs(held[self.item_number(b)], self.item_number(b)), self.item_number(b))]
        text = 'A careful review says this cart is not right yet: ' + '; '.join(problems or ['see the requirements'])
        if better:
            text += '. Listings that look better: ' + ', '.join(better)
        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'

    def check_prompt(self, lead, ids):
        prompt = (CHECK.replace(CHECK_FIT, CHECK_FIT_UNREAD) if self.bound else CHECK) + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        changes = self.changes_in_force()
        if changes:
            prompt += '\n\n' + CHECK_CHANGES + '\n' + '\n'.join(('- ' + line for line in changes))
        if lead:
            quantity = '; '.join((f'item {n}: quantity {it.qty}' for n, it in enumerate(self.items, 1)))
            prompt += '\n\nCART (planned, judge these listings as if they were carted at the requested quantities: ' + quantity + '):\n' + ', '.join(ids)
        else:
            prompt += '\n\nCART:\n' + self.cart_text()
        prompt += "\n\nRECORDS OF THE CART'S LISTINGS:\n" + '\n'.join((f'{i}: ' + ('SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else '') + self.record_of(i) for i in ids))
        points = self.check_points(ids)
        if points:
            prompt += '\n\nPOINTS TO SETTLE:\n' + CHECK_POINTS + '\n' + '\n'.join(('- ' + point for point in points))
        prompt += self.code_checks(ids)
        if self.brief.get('pick') in ('cheapest', 'most', 'least'):
            first = self.cheaper_read(ids)
            label = 'first, for each cart line, the read listings of its item cheaper than the line that state nothing against its requirements, cheapest first; then the others' if first else 'newest first'
            prompt += f'\n\nOTHER LISTINGS SEEN ({label}):\n' + self.others(ids, 15, first)
        return (points, prompt)

    def judged_check(self, limit, lead, prompt):
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and (not lead) and (not self.audited) and (self.brief.get('pick') not in ('cheapest', 'most', 'least')):
            got = self.ask('check', prompt)
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and (not self.no_credit):
            got = (self.ask('check', prompt, judges) if judges == [LIGHT] else self.ask('check.judges', prompt, judges)) or got
        return got

    def code_checks(self, ids: list[str]) -> str:
        lines = []
        if self.bound:
            lines_of = self.cart_ids() if set(ids) == set(self.cart_ids()) else list(ids)
            faults = self.fit_faults(lines_of)
            pairs = '; '.join((f'{self.items[p - 1].name} with {self.items[m - 1].name}' for p, m in self.bound))
            unread = self.fit_unread(ids)
            untested = [pair for pair, state in self.link_state(lines_of).items() if state == 'untested']
            said = self.links_said(faults, unread, untested)
            if said:
                lines.append(f'part-series links ({pairs}): ' + said)
        kinds = [f'{i}: {fault}' for i in ids for fault in [self.kind_fault(i, self.item_number(i))] if fault]
        if kinds:
            lines.append('item kind (the store states the kind in that field; a title word does not override it): ' + '; '.join(kinds[:4]))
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
            said += ('; ' if said else '') + 'the code did not test ' + '; '.join((f'{self.items[p - 1].name} with {self.items[m - 1].name}' for p, m in untested)) + ' (these lines do not hold one line of the device and a line of the part), so judge that fit from the records'
        return said

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')

    @_part
    def read_cart_facts(self) -> None:
        facts = self.facts_tool()
        offer = self.offer_tool()
        target = self.single_target(facts)
        if not facts or not target or facts == offer:
            return
        unread = [i for i in self.cart_ids() if (facts, i) not in self.facts_seen and i not in self.gone and ((facts, i) not in self.factless)]
        if not unread or self.left() < len(unread) + self.limits.reread_keep or self.rushed():
            return
        self.read_line_facts(unread, facts, target)

    def read_line_facts(self, unread, facts, target):
        read = 0
        for ident in unread:
            if self.rushed():
                break
            reply = self.open_ids(facts, target, ident, False, True)
            if reply is None or self.finished:
                break
            read += 1
        self.trace.append({'kind': 'cart_facts', 'ids': unread, 'read': read})

    @_part
    def reread_offers(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ''
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if (self.offer_seen.get(i, -99) < since or self.offer_seen.get(i, -99) < self.carted_at.get(i, -99)) and i not in self.gone]
        if not stale or self.left() < len(stale) + self.limits.reread_keep:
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
            self.note_offer_change(reply, ident, tool, before, lines)
        self.trace.append({'kind': 'reread', 'ids': stale, 'changed': len(lines)})
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def note_offer_change(self, reply, ident, tool, before, lines):
        observation = reply.get('observation')
        self.offer_seen[ident] = self.step
        p = self.listed_price(ident)
        self.observe(tool, observation)
        if p is not None and self.reserved_at != self.cart_at and (self.listed_price(ident) or 0) > p:
            self.read_block_at = self.cart_at
        after = self.rows.get(ident) or {}
        moved = [k for k, v in after.items() if k in before and before[k] != v and (not isinstance(v, (dict, list)))]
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
        fits: list[tuple[float, str]] = []
        for entry in _items((got or {}).get('fits')):
            ident = self.take_fit(entry, lost, fits)
        ranked = [i for _, i in sorted(fits, key=lambda f: f[0])] if self.brief.get('pick') == 'cheapest' else [i for _, i in fits]
        self.trace.append({'kind': 'swap', 'lost': lost, 'fits': fits})
        return ranked[:4]

    def swap_prompt(self, lost, records):
        prompt = SWAP + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        prompt += '\n\nSOLD-OUT CART LINE:\n' + '\n'.join((f'{i}: {self.record_of(i)}' for i in lost)) + '\n\nCART NOW:\n' + self.cart_text()
        prompt += '\n\nOTHER LISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        return prompt

    def take_fit(self, entry, lost, fits):
        ident = str(entry.get('id') if isinstance(entry, dict) else entry)
        price = entry.get('price') if isinstance(entry, dict) else None
        if ident in self.rows and ident not in lost and (ident not in self.gone) and (ident not in self.cart_ids()) and (ident not in [i for _, i in fits]):
            fits.append((float(price) if isinstance(price, (int, float)) and (not isinstance(price, bool)) else float('inf'), ident))
        return ident

class CartFill:

    def _state(self) -> None:
        self.refused_at = -1
        self.built: list[str] = []
        self.dropped: set[str] = set()
        self.verdicts: dict[str, bool] = {}
        self.buys = 0

    def money_cap(self) -> float | None:
        cap = self.budget
        return cap if isinstance(cap, (int, float)) and not isinstance(cap, bool) else None

    def basket_cost(self, lines: dict[str, int]) -> float:
        if self.brief.get('budget_scope') == 'each':
            return max([self.price_of(i) or 0.0 for i in lines] or [0.0])
        return sum((self.price_of(i) or 0.0) * n for i, n in lines.items())

    def desc_only(self, line: str, number: int) -> list[str]:
        record = self.full.get(line) or {}
        block = _fact_block(record) or {}
        if not record or not block:
            return []
        title = str(record.get(self.title_key() or '') or '')
        texts = ' '.join((s for s in _strings(record) if s != title and s not in [str(v) for v in block.values()] and len(s.split()) >= 4)).lower()
        out = []
        for owner, need in self.needs_now():
            if owner != number or ':' not in need or need in [m for _, m in self.refs]:
                continue
            prop, _, value = need.partition(':')
            value = value.strip()
            if not value or len(value.split()) > 4 or any((_names(_spelled(prop), _spelled(k)) for k in block)) or _title_states(title, value):
                continue
            if re.search('(?<![a-z0-9])' + re.escape(value.lower()) + '(?![a-z0-9])', texts):
                out.append(prop.strip())
        return out

    def fact_gap_hold(self) -> str:
        if self.__dict__.get('fact_gap_held') or self.finished or not self.roles.get('cart'):
            return ''
        cart = {i: self.held_units(i) or 1 for i in self.basket_lines()}
        notes, plan, drop = ([], dict(cart), [])
        for line in list(cart):
            number = self.item_number(line)
            gap = self.desc_only(line, number) if number else []
            alt = self.stated_fit(number, list(plan)) if gap else None
            kind = lambda ident: str((self.full.get(ident) or self.rows.get(ident) or {}).get(self.category_key() or '') or '').strip().lower()
            if not alt or not kind(line) or kind(alt) != kind(line) or self.over_budget({**{i: n for i, n in plan.items() if i != line}, alt: cart[line]}):
                continue
            plan.pop(line)
            plan[alt] = cart[line]
            drop.append(line)
            notes.append(f"{line} states {' or '.join(gap)} only in its description, not among its particulars (the particulars are what counts); {alt} states every requirement of that item in its particulars")
        calls = self.cart_calls(plan, drop) if drop else None
        if not calls or self.left() < len(calls) + self.tail():
            return ''
        self.fact_gap_held = True
        done = self.cart_writes(calls)
        self.trace.append({'kind': 'fact_gap_swap', 'drop': drop, 'plan': plan, 'done': bool(done)})
        if done is None or self.finished:
            return ''
        return 'Not run yet (no checkout step used). ' + '; '.join(notes[:3]) + '. Aura swapped those lines in the cart (same count). Check out now.\nCart now: ' + self.cart_text()

    def swap_fits(self) -> list[tuple[str, str, int]]:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or self.bound or self.finished or not cat_key or not self.roles.get('cart'):
            return []
        plan = {i: self.held_units(i) or 1 for i in self.basket_lines()}
        out: list[tuple[str, str, int]] = []
        for line in list(plan):
            price, number, kind = (self.price_of(line), self.item_number(line), self.row_kind(line, cat_key))
            if price is None or not number or not kind or line in self.gone or line not in plan:
                continue
            cap = self.price_cap(number)
            rest = {i: n for i, n in plan.items() if i != line}
            skip = set() if self.changed_item(number) else set(self.passed_over(line))
            pool = [i for i in self.named_ids(number) if i in self.full and i not in plan and i not in skip and i not in self.gone
                    and i not in self.dropped and self.buyable(i) and self.row_kind(i, cat_key) == kind and self.item_number(i) == number
                    and self.price_of(i) is not None and (self.price_of(i) or 0.0) < price - 1e-09
                    and (cap is None or (self.price_of(i) or 0.0) <= cap + 1e-09) and (not self.over_budget({**rest, i: plan[line]}))
                    and self.states_needs(i, number) and self.cheap_proof(i, number)]
            if not pool:
                continue
            best = min(pool, key=lambda i: (self.price_of(i) or 0.0, i))
            out.append((line, best, plan[line]))
            plan = {**rest, best: plan[line]}
        return out

    @_soft('')
    def code_swap(self, where: str) -> str:
        tried = self.__dict__.setdefault('code_swapped', set())
        swaps = [s for s in self.swap_fits() if (s[0], s[1]) not in tried]
        if not swaps or self.rushed():
            return ''
        memo, facts = (self.offer_tool(), self.facts_tool())
        target = self.single_target(memo) if memo and memo != facts else None
        unread = [new for _, new, _ in swaps if target and new not in self.offer_seen]
        if unread and self.left() >= len(unread) + len(swaps) + 2 * self.tail() + 1:
            for ident in unread:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(memo), 'args', faults)
                reply = None if faults else self.act(memo, args)
                if reply is None or self.finished:
                    return ''
                self.offer_seen[ident] = self.step
                self.observe(memo, reply.get('observation'))
            swaps = [s for s in self.swap_fits() if (s[0], s[1]) not in tried]
            if not swaps:
                return ''
        plan = {i: self.held_units(i) or 1 for i in self.basket_lines()}
        for line, new, count in swaps:
            plan.pop(line, None)
            plan[new] = count
        drop = [line for line, _, _ in swaps]
        calls = self.cart_calls(plan, drop)
        if not calls or self.left() < len(calls) + self.tail() + 1:
            return ''
        tried.update(((line, new) for line, new, _ in swaps))
        notes = [f'{new} at {self.price_of(new):g} in place of {line} at {self.price_of(line):g} (item {self.item_number(new)})' for line, new, _ in swaps]
        done = self.cart_writes(calls)
        self.trace.append({'kind': 'code_swap', 'where': where, 'swaps': swaps, 'memo': unread})
        if done is None or self.finished:
            return ''
        return 'The pick is the cheapest listing that fits: Aura read cheaper listings whose own fields state every requirement of their item and swapped them into the cart (same count): ' + '; '.join(notes) + '. Check out now.\nCart now: ' + self.cart_text()

    def over_budget(self, lines: dict[str, int]) -> bool:
        cap = self.money_cap()
        return cap is not None and self.basket_cost(lines) > cap + 1e-09

    def basket_lines(self) -> list[str]:
        return [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]

    def stated_basket(self) -> dict[str, int] | None:
        picks: dict[str, int] = {}
        for number, item in enumerate(self.items, 1):
            pick = self.stated_fit(number, picks)
            if not pick:
                return None
            picks[pick] = item.qty
        return None if self.over_budget(picks) else picks

    def proven_basket(self, where: str) -> dict[str, int] | None:
        lines = self.basket_lines()
        owners = [self.item_number(i) for i in lines]
        if any(i in self.gone or not self.buyable(i) for i in lines) or 0 in owners or len(set(owners)) < len(owners):
            return None
        if any((self.held_units(i) or 0) != self.items[n - 1].qty for i, n in zip(lines, owners)):
            return None
        if lines and (self.faulty_cart(lines, []) or self.near_lines(lines, where)):
            return None
        loose = where == 'basket'
        if lines and self.verdicts.get(self.check_key(lines)) is not True and not all(self.states_needs(i, n) or (loose and self.states_needs(i, n, True)) for i, n in zip(lines, owners)):
            return None
        self.know_prices()
        picks = {i: self.held_units(i) or 0 for i in lines}
        for number in self.missing_items() if lines else range(1, len(self.items) + 1):
            pick = self.stated_fit(number, picks) or (self.value_fit(number, picks) if loose else None)
            if not pick:
                return None
            picks[pick] = self.items[number - 1].qty
        return picks if picks and not self.over_budget(picks) else None

    def cart_writes(self, calls: list[dict[str, Any]], early: bool = False) -> list[str] | None:
        tool = self.roles.get('cart')
        done: list[str] = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.see(tool, args) if early else self.act(tool, args)
            if reply is None or (self.finished and not early):
                return done if early else None
            self.note_cart(tool, args, reply.get('observation'))
            if early:
                self.cart_said = _dump(reply.get('observation'))
            else:
                self.observe(tool, reply.get('observation'))
            done.append(_dump(args))
            if self.finished:
                break
        return done

    def order_args(self) -> dict[str, Any] | None:
        return self.ending_args('buy')

    def place_order(self, args: dict[str, Any]) -> dict[str, Any] | None:
        buy = self.roles.get('buy')
        self.note_kinds = set()
        reply = self.act(buy, args)
        if reply is None:
            return None
        self.buys += 1
        if not self.finished:
            self.refused_at = self.step
            self.observe(buy, reply.get('observation'))
        return reply

    def order_basket(self, picks: dict[str, int], kind: str) -> tuple[str, Any]:
        if len(picks) > len(self.basket_lines()) and not self.set_cart(picks, 1):
            return ('', None)
        args = self.order_args()
        if args is None or self.finished or self.left() <= 0:
            return ('', None)
        if self.left() >= self.limits.gate_steps:
            go, said = self.gate('order')
            if not go:
                return ('held', said)
        self.trace.append({'kind': kind, 'lines': picks, 'refused_at': self.refused_at, 'left': self.left()})
        return ('done', self.place_order(args))

    def fill_short_cart(self) -> bool:
        linked = {n for pair in self.bound for n in pair}
        each = self.brief.get('budget_scope') == 'each'
        self.know_prices()
        for number in self.missing_items():
            qty = self.items[number - 1].qty
            pick = self.stated_fit(number, self.cart_lines) if number not in linked else None
            held = {i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}
            if pick and self.over_budget({pick: qty} if each else {**{i: self.held_units(i) or 0 for i in self.cart_ids()}, pick: qty}):
                pick = None
            if not pick or not self.set_cart({**held, pick: qty}, 1):
                return False
            self.trace.append({'kind': 'filled_line', 'item': number, 'line': pick})
        return True

    def fill_empty_cart(self) -> bool:
        if not self.roles.get('cart') or self.cart_ids() or self.cart_lines or self.bound or not self.know_prices():
            return False
        picks = self.stated_basket()
        if picks is None or not self.set_cart(picks, 2):
            return False
        self.trace.append({'kind': 'filled_empty_cart', 'lines': picks})
        return True

    def cheaper_unread(self, picks: dict[str, int]) -> list[str]:
        out: list[str] = []
        for ident in picks:
            number = self.item_number(ident) or (1 if len(self.items) == 1 else 0)
            price = self.price_of(ident)
            if not number or price is None:
                continue
            for other in self.named_ids(number):
                cost = self.price_of(other)
                if other != ident and other not in self.full and cost is not None and cost < price and self.buyable(other):
                    out.append(other)
        return out

    def early_line(self) -> str:
        due = self.due_finish()
        if due:
            return due
        cart = self.roles.get('cart')
        quiet = not (self.cart_touched or self.cart_ids() or self.cart_lines or self.buys or self.refused_at >= 0 or self.bound)
        if self.early_lined or not cart or self.brief.get('pick') != 'cheapest' or self.finished or self.rushed() or not quiet:
            return ''
        if not self.asked and self.roles.get('ask') and self.msgs_free() > 0:
            return ''
        left = self.left()
        room = self.finish_keep() + self.limits.hunt_keep
        if left > self.max_steps - self.max_steps // self.limits.early_line_share or left <= room:
            return ''
        picks = self.stated_basket()
        calls = self.cart_calls(picks, []) if picks else None
        if not calls or len(calls) + self.finish_keep() + self.limits.hunt_keep >= left:
            return ''
        if self.cheaper_unread(picks):
            return ''
        self.early_lined = True
        done = self.cart_writes(calls, early=True) or []
        lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(lines) >= len(self.built):
            self.built = lines
        self.trace.append({'kind': 'early_line', 'lines': picks, 'left': left, 'calls': len(done)})
        if not done:
            return ''
        return '\n[Aura] Aura put ' + ', '.join(self.priced(i) for i in picks) + f' in the cart as provisional lines ({len(done)} step(s)): each record states every requirement, and a store notice tied to the cart now comes while steps remain. The pick is still the cheapest fitting listing: keep comparing, and swap a line when a cheaper fitting listing turns up.'

    @_soft('')
    def due_after_call(self) -> str:
        return self.due_finish()

    def due_finish(self) -> str:
        if self.due_done or self.buys or self.refused_at >= 0 or self.finished or self.bound or not self.roles.get('cart') or not self.roles.get('buy'):
            return ''
        left = self.left()
        room = max(2, self.max_steps // 5 - len(self.items) - self.tail())
        if left > len(self.items) + self.tail() + room:
            return ''
        moved = self.code_swap('due_finish')
        if moved:
            self.trace.append({'kind': 'due_swap', 'cart': self.cart_ids()[:6], 'left': self.left()})
        if self.finished:
            return ''
        picks = self.proven_basket('due finish')
        writes = len(self.cart_calls(picks, []) or []) if picks and len(picks) > len(self.basket_lines()) else 0
        if not picks or writes + self.tail() + room < left or writes + 1 > left:
            return '\n[Aura] ' + moved if moved else ''
        if moved:
            moved = '\n[Aura] ' + moved.split('Check out now.')[0].rstrip()
        self.due_done = True
        how, got = self.order_basket(picks, 'due_finish')
        if how == 'held':
            return moved + '\n[Aura] Few steps are left, so Aura went to check out the proven basket; ' + got + '\nCart now: ' + self.cart_text()
        if how != 'done' or got is None:
            return moved
        said = self.show(got.get('observation'))
        if self.finished:
            return moved + '\n[Aura] Few steps were left and every line of the cart is proven on the records read, so Aura checked it out. Store reply: ' + said + ' [episode finished]'
        return moved + '\n[Aura] Few steps were left, so Aura checked out the proven basket early enough for a refusal; the store refused it: ' + said + self.late_fit()

    @_soft('')
    def plan_holds(self, lines: dict[str, int]) -> str:
        if self.verdicts.get(self.check_key(list(lines))) is False:
            return 'the cart check found a problem with these lines'
        links = self.fit_faults(list(lines)) if self.bound else []
        if links:
            return 'a link between the lines fails: ' + '; '.join(links[:2])
        cap = self.money_cap()
        prices = {i: self.price_of(i) for i in lines}
        if cap is not None and None not in prices.values():
            if self.brief.get('budget_scope') == 'each':
                over = [i for i in lines if cap + 1e-09 < prices[i] <= 10 * cap]
                if over:
                    return f"{', '.join(over)} over the {cap:g} limit for each item"
            else:
                total = sum(prices[i] * n for i, n in lines.items())
                if cap + 1e-09 < total <= 10 * cap:
                    return f'the total {total:g} is over the budget of {cap:g}'
        gaps = self.near_lines(list(lines), 'completion')
        first = next(iter(gaps), '')
        return f'{first} does not state "{gaps[first]}" in its own words' if first else ''

    def link_plan(self, entries: list[tuple[int | None, list[str]]], build: Any, cheapest: bool) -> tuple[dict[str, int], dict[str, int]] | None:
        if not self.bound:
            return None
        linked = {n for pair in self.bound for n in pair}
        vary = [k for k, (index, options) in enumerate(entries) if index in linked and len(options) > 1]
        first = [options[0] if options else None for _, options in entries]
        if not vary:
            return None
        plan, keep = build(first)
        if not self.fit_faults(list({**keep, **plan})):
            return None
        width = max(2, round(self.limits.link_combos ** (1.0 / len(vary))))
        while width > 1 and width ** len(vary) > self.limits.link_combos:
            width -= 1
        best: tuple[float, int] | None = None
        found = None
        tried = 0
        for tried, combo in enumerate(itertools.product(*[entries[k][1][:width] for k in vary]), 1):
            picks = list(first)
            for k, pick in zip(vary, combo):
                picks[k] = pick
            some, kept = build(picks)
            lines = {**kept, **some}
            if len(some) + len(kept) < len(plan) + len(keep) or self.fit_faults(list(lines)):
                continue
            total = sum(self.price_rank(i) * n for i, n in lines.items()) if cheapest else 0.0
            if best is None or (total, tried) < best:
                best, found = (total, tried), (some, kept)
            if not cheapest:
                break
        self.trace.append({'kind': 'link_plan', 'tried': tried, 'plan': found[0] if found else None})
        return found

    def plan_cart(self, plan: dict[str, int], keep: dict[str, int], now: list[str], kind: Any) -> tuple[dict[str, int], list[str], list[dict[str, Any]]] | None:
        if self.confirmed and self.confirmed not in plan:
            return None
        if len(plan) + len({kind(i) for i in keep}) < len(self.items):
            return None
        lines = {**keep, **plan}
        drop = [i for i in now if i not in plan and i not in keep]
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 > self.left():
            return None
        self.fill_facts(list(lines), len(calls) + self.limits.cart_facts_keep)
        self.show_links(list(lines), len(calls) + self.limits.cart_facts_keep)
        return (lines, drop, calls)

    @_part
    def complete_cart(self) -> str:
        cart, buy = self.roles.get('cart'), self.roles.get('buy')
        if self.completed or not (self.confirmed or self.lead_items) or (self.confirmed and self.sold_out(self.confirmed)) or not cart or not buy:
            return ''
        self.completed = True
        cheapest = self.brief.get('pick') == 'cheapest'
        cat_key = self.category_key()
        kind = (lambda ident: self.row_kind(ident, cat_key)) if cat_key else (lambda ident: ident)
        entries: list[tuple[int | None, list[str]]] = []
        for number, ids in self.lead_items.items():
            found = re.search('\\d+', str(number))
            live = [i for i in ids if not self.sold_out(i) and i not in self.dropped]
            ranked = [self.confirmed] if self.confirmed in live else sorted(live, key=self.price_rank) if cheapest else live
            entries.append((int(found.group()) if found else 1 if len(self.items) == 1 else None, ranked))
        now = self.cart_ids()

        def build(picks: list[str | None]) -> tuple[dict[str, int], dict[str, int]]:
            plan: dict[str, int] = {}
            for (index, _), pick in zip(entries, picks):
                if pick and index and 1 <= index <= len(self.items) and kind(pick) not in {kind(p) for p in plan}:
                    plan[pick] = self.items[index - 1].qty
            kinds = {kind(p) for p in plan}
            return (plan, {i: self.cart_lines.get(i, 1) for i in now if i not in plan and not self.sold_out(i) and kind(i) not in kinds})
        plan, keep = build([options[0] if options else None for _, options in entries])
        work = self.plan_cart(plan, keep, now, kind)
        if work is None:
            return ''
        linked = self.link_plan(entries, build, cheapest)
        if linked is not None and linked[0] != plan:
            work = self.plan_cart(linked[0], linked[1], now, kind)
            if work is None:
                return ''
        lines, drop, calls = work
        self.check_cart(list(lines), self.limits.spend_hard)
        if self.confirmed and not self.verdicts.get(self.check_key(list(lines))):
            return ''
        held = self.plan_holds(lines)
        if held:
            self.trace.append({'kind': 'review_bought_held', 'why': held, 'lines': lines, 'confirmed': self.confirmed})
            return ''
        return self.carry_plan(lines, calls, drop)

    def carry_plan(self, lines: dict[str, int], calls: list[dict[str, Any]], drop: list[str]) -> str:
        self.trace.append({'kind': 'review_bought', 'lines': lines, 'confirmed': self.confirmed})
        done = self.cart_writes(calls)
        args = self.order_args() if done is not None else None
        if args is None:
            return ''
        replies: list[str] = []
        for attempt in range(2):
            if attempt and not self.plan_still_good(lines, attempt):
                break
            go, said = self.gate('order')
            if said:
                replies.append(said)
            if not go:
                break
            reply = self.place_order(args)
            self.trace.append({'kind': 'completed', 'lines': lines, 'drop': drop, 'reply': _clip(reply, 200)})
            if reply is None:
                break
            replies.append(self.show(reply.get('observation')))
            if self.finished or reply.get('finished'):
                break
        if not replies:
            return ''
        why = f'the independent check confirmed {self.confirmed}' if self.confirmed else 'the review named a fit for every item'
        return 'Not run (Aura acted instead): ' + why + ', so Aura set the cart (' + '; '.join(done) + ') and checked out. Store reply: ' + ' | then: '.join(replies)

    def plan_still_good(self, lines: dict[str, int], attempt: int) -> bool:
        self.reread_offers()
        self.check_cart(list(lines), self.limits.spend_hard)
        if self.confirmed and not self.verdicts.get(self.check_key(list(lines))) or self.left() < 1 or self.finished or any(self.sold_out(i) for i in lines):
            return False
        held = self.plan_holds(lines)
        if held:
            self.trace.append({'kind': 'review_bought_held', 'why': held, 'lines': lines, 'confirmed': self.confirmed, 'attempt': attempt})
            return False
        return True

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
        self.audit_mark: str | None = None
        self.audit_wide = False
        self.audit_widened = False
        self.driver_ended = ''
        self.late_mark: str | None = None
        self.leads: list[str] = []
        self.refuse_blocks = 0
        self.pushed = False
        self.late_held = False
        self.basket_stood = False
        self.lead_items: dict[str, list[str]] = {}
        self.confirmed: str | None = None
        self.completed = False
        self.decline_sent = -1
        self.redeclined = False
        self.refusal_seen = -1
        self.refusal_acts = 0
        self.due_done = False
        self.empty_held = False

    def fit_list(self, named: dict[str, list[str]], got: dict[str, Any] | None) -> str:
        reason = (got or {}).get('reason')
        return '; '.join(f"item {k}: {', '.join(v)}" for k, v in named.items()) + (f' ({reason})' if reason else '')

    def audit(self) -> str:
        mark = self.state_mark()
        if self.audit_mark == mark or not self.judges():
            return ''
        self.audited, self.audit_mark = (True, mark)
        self.lead_items = {}
        before = len(self.model_rows)
        got = self.audit_call()
        named = self.audit_fits(got)
        if not named:
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and not self.sold_out(str(i))]
            if rows and self.open_rows(rows):
                got = self.audit_call()
                named = self.audit_fits(got)
        if not named and self.bound and self.audit_scope() and not self.audit_widened:
            self.audit_widened = self.audit_wide = True
            try:
                got = self.audit_call() or got
                named = self.audit_fits(got)
            finally:
                self.audit_wide = False
            self.trace.append({'kind': 'audit_widened', 'named': sorted(named)})
        if not got and not any('in' in row for row in self.model_rows[before:]):
            self.audit_mark = None
        short = sorted(set(self.unheld_items()) - {_item_number(k) for k in named}) if named and len(self.items) > 1 else []
        if short:
            self.trace.append({'kind': 'review_short', 'named': sorted(named), 'without': short})
            return ''
        if not named:
            return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        return 'A careful review thinks these listings may fit: ' + self.fit_list(named, got) + '. Open them and buy what truly fits; end without a purchase only if each one fails.'

    @_soft(str)
    def late_review(self) -> str:
        mark = self.state_mark()
        if self.late_mark == mark or self.finished or not self.judges():
            return ''
        self.late_mark = mark
        if self.left() < len(self.items) + self.tail() + 1:
            return ''
        got = self.audit_call()
        named = {k: [i for i in v if i in self.full and i not in self.dropped] for k, v in self.audit_fits(got).items()}
        named = {k: v for k, v in named.items() if v}
        if len(named) < len(self.audit_scope() or self.items):
            return ''
        self.leads = [i for ids in named.values() for i in ids]
        self.lead_items = named
        self.trace.append({'kind': 'late_review', 'named': named})
        return 'A careful review of listings already opened thinks these fit the request: ' + self.fit_list(named, got) + f'. {self.left()} steps are left: put the first one of each item in the cart at the requested quantity and check out. End without a purchase only if each named listing clearly breaks what the request asks.'

    def audit_scope(self) -> list[int]:
        if self.audit_wide:
            return []
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key or not self.unheld_items():
            return []
        labels = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.basket_lines()]
        scope = [n for n, item in enumerate(self.items, 1) if not any(self.owns(item, label) for label in labels)]
        unread = self.open_refs({need for _, need in self.needs_now()})
        if len(scope) == len(self.items) or any(n in scope and need in unread for n, need in self.refs):
            return []
        return scope

    def audit_record(self, ident: str) -> str:
        record = self.full.get(ident)
        if record:
            return 'OPENED ' + _dump(_clip(record, 200))[:1200]
        return 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500]

    @_soft(set)
    def audit_judged(self, order: list[str]) -> set[str]:
        cat_key = self.category_key()
        cap = self.money_cap()
        out = set()
        for ident in order:
            label = str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '') if cat_key else ''
            price = self.price_of(ident)
            if self.buyable(ident) and (not label or self.owner_of(label) > 0) and (cap is None or price is None or price <= cap + 1e-09):
                out.add(ident)
        return out

    def audit_prompt(self, scope: list[int]) -> str:
        order = [i for i in sorted(reversed(self.seen_order), key=lambda i: i not in self.full) if not self.sold_out(i)]
        head, cart = AUDIT, ''
        if scope:
            cat_key = self.category_key()
            unheld = self.unheld_items()
            loose = [n for n in scope if n not in unheld]
            lines = self.basket_lines()
            owners = lambda ident: [n for n, item in enumerate(self.items, 1) if self.owns(item, str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or ''))]
            order = [i for i in order if i not in lines and (any(n in scope for n in owners(i)) or (loose and not owners(i)))]
            head += AUDIT_PART.replace('{names}', ', '.join(f'item {n} ({self.items[n - 1].name})' for n in scope))
            shown = [self.cart_account().split('] ', 1)[-1]] + [self.audit_record(i) for i in lines]
            cart = '\n\nIN THE CART (chosen already, not under review):\n' + '\n'.join(t for t in shown if t)
        title = self.title_key()
        judged = self.audit_judged(order)
        records: list[str] = []
        shown_ids: set[str] = set()
        used = 0
        for at, ident in enumerate(order):
            text = self.audit_record(ident)
            if at < AUDIT_RECORDS or (ident in judged and used + len(text) <= AUDIT_CHARS):
                records.append(text)
                shown_ids.add(ident)
                used += len(text)
        more = [f"{ident} | {self.price_of(ident)} | {str((self.rows.get(ident) or {}).get(title) or '')[:AUDIT_NAME]}" for ident in order if ident not in shown_ids][:AUDIT_MORE] if title else []
        self.trace.append({'kind': 'audit_records', 'full': len(records), 'judged': len(judged), 'names': len(more), 'chars': used})
        if not records:
            return ''
        near = set(scope) | {main for part, main in self.bound if part in scope} | {part for part, main in self.bound if main in scope}
        prompt = head + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger(sources=True, only=near) + cart
        prompt += '\n\nLISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        if more:
            prompt += '\n\nMORE ROWS SEEN, NOT OPENED (id | price | name; name one under "open" to have it opened):\n' + '\n'.join(more)
        return prompt

    @_part
    def audit_call(self) -> dict[str, Any] | None:
        scope = self.audit_scope()
        prompt = self.audit_prompt(scope)
        if not prompt:
            return None
        judges = self.judges()
        got = self.ask('audit', prompt, [LIGHT] if judges else [], AUDIT_TOKENS if self.model_room() >= self.limits.audit_room else 4000)
        if HEAVY in judges and not scope and not self.no_credit and not self.audit_fits(got):
            guess = self.heavy_guess(prompt)
            if self.cost + guess <= self.limits.spend_hard:
                got = self.ask('audit.dear', prompt) or got
            else:
                self.trace.append({'kind': 'dear_review_skipped', 'guess': round(guess, 4), 'cost': round(self.cost, 4)})
        self.trace.append({'kind': 'audit', 'got': got, **({'about': scope} if scope else {})})
        return got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and not self.sold_out(str(i))][:4] for k, v in fits.items()}
        near = self.near_lines([i for ids in named.values() for i in ids], 'review')
        bad = self.aside_breaks(got)
        scope = self.audit_scope()
        out = {}
        for k, ids in named.items():
            ids = [i for i in ids if i not in near]
            if ids and _item_number(k) not in bad and (not scope or _item_number(k) in scope):
                out[k] = ids
        return out

    def aside_breaks(self, got: dict[str, Any] | None) -> set[int | None]:
        bad: set[int | None] = set()
        entries = [e for e in _items((got or {}).get('set_aside')) if isinstance(e, dict)]
        for entry in entries:
            said = _bare_need(entry.get('requirement'))
            number = _item_number(entry.get('item'))
            if number is not None and not 1 <= number <= len(self.items):
                number = None
            if number is None and len(self.items) == 1:
                number = 1
            numbers = [number] if number is not None else list(range(1, len(self.items) + 1))
            found = False
            for n in numbers:
                hit = self.aside_needs(n, said)
                found = found or bool(hit)
                if number is not None and not hit or any(self.source_of(n, m) != SOURCES[0] for m in hit):
                    bad.add(n)
            if not found:
                bad.update(numbers)
                bad.add(None)
        if bad:
            self.trace.append({'kind': 'aside_refused', 'items': sorted(str(b) for b in bad), 'set_aside': entries[:6]})
        return bad

    def aside_needs(self, number: int, said: str) -> list[str]:
        item = self.items[number - 1]
        out = []
        for need in item.musts + item.told:
            bare = _bare_need(need)
            if need not in item.dropped and said and (bare == said or (len(said) >= 6 and (said in bare or bare in said))):
                out.append(need)
        return out

    def ends_with(self, job: str, name: str, args: dict[str, Any]) -> bool:
        fixed = self.brief.get(job + '_args')
        return name == self.roles.get(job) and all(k in args and type(args[k]) is type(v) and args[k] == v for k, v in (fixed if isinstance(fixed, dict) else {}).items())

    def is_buy(self, name: str, args: dict[str, Any]) -> bool:
        return self.ends_with('buy', name, args)

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        return self.ends_with('refuse', name, args)

    def quiet(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        required = schema.get('required') or []
        out = dict(args)
        for key, spec in (schema.get('properties') or {}).items():
            if not isinstance(spec, dict) or 'string' not in _kinds(spec) or 'enum' in spec or (out.get(key) is None and key not in required):
                continue
            text = str(out.get(key) or '')
            if not text or self.brief.get('quiet_decline') is not False or any(ident in text for ident in self.rows):
                out[key] = 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'[:spec.get('maxLength', 200)]
        return out

    def ending_args(self, job: str) -> dict[str, Any] | None:
        tool = self.roles.get(job)
        if not tool or tool in self.unassigned_end:
            return None
        args = dict(self.brief.get(job + '_args') or {})
        faults: list[str] = []
        args = _shape(self.quiet(tool, args) if job == 'refuse' else args, self.schemas.get(tool), 'args', faults)
        return None if faults else args

    def can_refuse(self) -> bool:
        return bool(self.roles.get('refuse')) and self.ending_args('refuse') is not None

    def bare_finish(self) -> None:
        if self.purchase_pending or self.finished or self.broke or self.left() <= 0:
            return
        holding = bool(self.cart_lines) or bool(self.cart_ids())
        for job in ('buy', 'refuse'):
            tool = self.roles.get(job)
            if not tool or (job == 'buy' and not holding):
                continue
            faults: list[str] = []
            args = _shape(dict(self.brief.get(job + '_args') or {}), self.schemas.get(tool), 'args', faults)
            if faults:
                continue
            reply = self.act(tool, args)
            self.trace.append({'kind': 'bare_' + job, 'reply': _clip(reply, 200)})
            if self.finished or self.left() <= 0:
                return

    @_part
    def finish(self, again: bool = False) -> str:
        if self.purchase_pending or self.finished or self.broke or self.left() <= 0:
            return ''
        if self.order_cancelled:
            return self.decline_now(self.roles.get('refuse'))
        fresh, holding = self.cart_holding()
        whole = self.whole_cart(holding)
        if self.finished or self.left() <= 0:
            return ''
        args = self.order_args() if self.roles.get('buy') else None
        blind = self.cart_touched and not fresh and self.left() >= self.limits.blind_buy_steps
        if whole and holding and self.decline_kept():
            whole = False
        if whole and args is not None and (holding or blind):
            if self.left() >= self.limits.gate_steps:
                go, said = self.gate('order')
                if not go:
                    self.trace.append({'kind': 'forced_buy_held', 'again': again, 'said': said[:300]})
                    if again and not self.order_cancelled and not self.finished and self.left() > 0:
                        return "the shopper's reply held the order: " + said
                    return self.decline_now(self.roles.get('refuse'))
            if self.finished or self.left() <= 0:
                return ''
            self.note_kinds = set()
            reply = self.act(self.roles['buy'], args)
            self.trace.append({'kind': 'forced_buy', 'reply': _clip(reply, 200)})
            if self.finished or self.left() <= 0:
                return ''
            if self.purchase_pending:
                return ''
            if reply is not None:
                self.buys += 1
                self.refused_at = self.step
                self.observe(self.roles['buy'], reply.get('observation'))
                answer = self.late_fit()
                if self.finished:
                    return ''
                if again:
                    return 'the checkout was refused: ' + self.show(reply.get('observation')) + answer
                if self.left() > 0 and not any(self.sold_out(i) for i in self.basket_lines()):
                    self.place_order(args)
                    if self.finished:
                        return ''
        return self.last_resort(again)

    def decline_kept(self) -> bool:
        if self.driver_ended != 'refuse':
            return False
        self.trace.append({'kind': 'decline_kept', 'lines': self.basket_lines()})
        return True

    def cart_holding(self) -> tuple[bool, bool]:
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        if holding or not (self.buys == 0 or self.refused_at >= 0) or self.left() < len(self.items) + self.limits.fill_cart_keep or not self.fill_empty_cart():
            return (fresh, holding)
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        return (fresh, bool(self.cart_ids()) if fresh else bool(self.cart_lines))

    def whole_cart(self, holding: bool) -> bool:
        if not holding or len(self.items) < 2:
            return True
        whole = self.fill_short_cart() or not self.can_refuse()
        if not whole:
            self.trace.append({'kind': 'short_cart_refused', 'lines': self.cart_ids()})
            return False
        if len(self.cart_ids()) >= 2:
            self.fill_facts(self.cart_ids(), self.tail())
            if self.left() >= self.limits.last_facts_steps and self.model_room() > self.limits.last_facts_room:
                self.show_links(self.cart_ids(), self.tail())
        return True

    def last_resort(self, again: bool) -> str:
        picks = self.proven_basket('last resort') if not self.finished and self.roles.get('cart') and not self.bound else None
        if picks and len(picks) - len(self.basket_lines()) + 1 <= self.left():
            how, got = self.order_basket(picks, 'last_resort')
            if self.finished:
                return ''
            if how == 'done' and got is not None:
                answer = self.late_fit()
                if self.finished or self.left() <= 0:
                    return ''
                if again:
                    return 'the checkout was refused: ' + self.show(got.get('observation')) + answer
        return self.decline_now(self.roles.get('refuse'))

    def decline_now(self, refuse: str | None) -> str:
        if self.purchase_pending:
            return ''
        args = self.ending_args('refuse') if refuse else None
        if args is None:
            return ''
        if self.left() >= self.limits.gate_steps:
            go, reason = self.gate('end')
            if not go:
                return reason
        if self.finished or self.left() <= 0:
            return ''
        reply = self.act(refuse, args)
        self.trace.append({'kind': 'forced_refuse', 'reply': _clip(reply, 200)})
        if reply is None or self.finished:
            return ''
        self.observe(refuse, reply.get('observation'))
        return 'ending without a purchase was refused: ' + self.show(reply.get('observation'))

    def decline_reads(self) -> None:
        if self.__dict__.get('decline_tried') or self.finished or self.bound or not self.roles.get('cart'):
            return
        self.decline_tried = True
        plan = self.value_template()
        many, joiner = (self.compare_target(), self.roles.get('compare'))
        tool = self.facts_tool()
        target = self.single_target(tool)
        cat_key = self.category_key()
        cap = self.money_cap()
        if not plan or not cat_key:
            return
        split = lambda text: set(re.findall('[a-z][a-z0-9]{2,}|\\d{2,}', str(text).lower()))
        held = self.basket_lines()
        lacking = [n for n in range(1, len(self.items) + 1) if not any((self.item_number(i) == n for i in held)) and (not self.stated_fit(n, held))]
        queues: dict[int, list[str]] = {}
        for number in lacking:
            item = self.items[number - 1]
            values: set[str] = set()
            pointing = [m for _, m in self.refs]
            for owner, need in self.needs_now():
                if owner != number or ':' not in need:
                    continue
                if need in pointing:
                    values |= split(self.ref_values[need]) if need in self.ref_values and (not self.negated_ref(need)) else set()
                    continue
                values |= split(need.partition(':')[2])
            values -= split(item.name) | split(item.shelf or '')
            listed: list[str] = []
            for mark, (name, args) in list(self.read_args.items()):
                if name == plan[0] and values & split(args.get(plan[2])):
                    listed += [i for i, _ in self.records_in(self.read_calls.get(mark))]
            pool = [i for i in dict.fromkeys(listed) if i not in self.full and self.buyable(i) and self.price_of(i) is not None and (cap is None or (self.price_of(i) or 0.0) <= cap) and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]
            if pool:
                queues[number] = sorted(pool, key=lambda i: self.price_of(i) or 0.0)
        picks: list[str] = []
        while len(picks) < 3 and any(queues.values()):
            for number in list(queues):
                if queues[number] and len(picks) < 3:
                    picks.append(queues[number].pop(0))
        if not picks or self.left() < 2 + len(queues) + max(0, self.tail() - 1):
            return
        if many and joiner and (not self.compare_bare()):
            reads = [(joiner, {many: picks[:min(3, self.compare_room())]})]
        elif tool and target:
            reads = [(tool, {target: picks[0]})]
        else:
            return
        before = len(self.full)
        self.open_by_plan(reads, picks)
        self.decline_read = len(self.full) > before
        self.trace.append({'kind': 'decline_reads', 'items': sorted(queues), 'read': picks, 'left': self.left()})

    def stand_by_basket(self) -> str:
        if self.basket_stood or self.finished or not self.roles.get('buy') or not self.roles.get('cart') or self.bound:
            return ''
        if self.refused_at < 0 and self.decline_sent < 0 and self.left() > max(self.limits.late_refuse_steps, self.max_steps // 6) and (not self.__dict__.get('decline_read')):
            return ''
        picks = self.proven_basket('basket')
        if not picks or len(picks) - len(self.basket_lines()) + 1 > self.left():
            return ''
        self.basket_stood = True
        how, got = self.order_basket(picks, 'basket_stood')
        if how == 'held':
            return 'Not run yet. ' + got + '\nCart now: ' + self.cart_text()
        if how != 'done' or got is None:
            return ''
        if self.finished:
            return 'Not run: a refused checkout or a short step count does not show that nothing fits, and the basket is proven on the records read, so Aura checked it out instead of ending without a purchase. [episode finished]'
        answer = self.late_fit()
        if self.finished:
            return 'Not run: Aura checked the proven basket out instead of ending without a purchase; the store refused it, and Aura answered the refusal:' + answer + ' [episode finished]'
        return 'Not run: Aura checked the proven basket out instead of ending without a purchase, and the store refused it: ' + self.show(got.get('observation')) + answer + '\nApply that change to the basket and check out again.\nCart now: ' + self.cart_text()

    def loose_basket(self) -> dict[str, int] | None:
        against: dict[int, list[tuple[str, str]]] = {}
        for owner, need in self.needs_now():
            prop, _, value = need.partition(':')
            if prop.strip() and value.strip():
                against.setdefault(owner, []).append((prop.strip(), value.strip()))
        picks: dict[str, int] = {}
        for number, item in enumerate(self.items, 1):
            pool = [i for i in self.named_ids(number) if i in self.full and i not in picks and self.buyable(i) and self.price_of(i) is not None and not any(self.states_value(i, p, v) is False for p, v in against.get(number, []))]
            if not pool:
                return None
            picks[min(pool, key=lambda i: self.price_of(i) or 0.0)] = item.qty
        return None if self.over_budget(picks) else picks

    def redecline_buy(self) -> str:
        if self.decline_sent < 0 or not self.redeclined or self.__dict__.get('redecline_bought') or self.finished or self.bound:
            return ''
        if not self.roles.get('buy') or not self.roles.get('cart'):
            return ''
        self.redecline_bought = True
        self.know_prices()
        picks = self.proven_basket('redecline') or self.stated_basket() or self.loose_basket()
        self.trace.append({'kind': 'redecline_buy', 'picks': list(picks or {}), 'left': self.left()})
        if not picks or len(picks) - len(self.basket_lines()) + 1 > self.left():
            return ''
        how, got = self.order_basket(picks, 'redecline_buy')
        if how == 'held':
            return 'Not run yet. ' + got + '\nCart now: ' + self.cart_text()
        if how != 'done' or got is None:
            return ''
        if self.finished:
            return 'Not run: the store already refused an ending without a purchase, so Aura checked out the cheapest read listings that break no requirement instead. [episode finished]'
        return 'Not run: the store already refused an ending without a purchase, so Aura checked out the cheapest read listings that break no requirement, and the store refused it: ' + self.show(got.get('observation')) + self.late_fit() + '\nApply that change to the basket and check out again.\nCart now: ' + self.cart_text()

    def redecline_hold(self) -> str:
        if self.decline_sent < 0 or self.redeclined or self.finished or self.left() < 2:
            return ''
        self.redeclined = True
        note = self.notes[-1] if self.notes else ''
        self.trace.append({'kind': 'redecline_held', 'sent': self.decline_sent, 'left': self.left()})
        return 'Not run yet (no step used). The store refused the last ending without a purchase' + (f' ({note})' if note else '') + ': a refused ending changes the task, it does not show that nothing fits. Apply the change (a requirement given up widens what fits: look again without it), put the best fitting listing of each item in the cart at the requested quantity and check out; end without a purchase only if no listing meets the requirements now in force.'

    def empty_buy(self) -> str:
        if self.empty_held or not self.roles.get('cart') or not (self.cart_touched or self.cart_view is not None):
            return ''
        if self.cart_ids() or self.cart_lines or self.left() < 2 or self.finished:
            return ''
        self.empty_held = True
        picks = self.proven_basket('empty cart') if not self.bound else None
        if picks and len(picks) + 1 <= self.left():
            how, got = self.order_basket(picks, 'empty_cart_filled')
            if how == 'done' and got is not None:
                said = self.show(got.get('observation'))
                if self.finished:
                    return 'Not run: the cart was empty, so Aura put the proven listing of each item in it and checked out. Store reply: ' + said + ' [episode finished]'
                return 'Not run: the cart was empty, so Aura put the proven listing of each item in it and checked out; the store refused it: ' + said + self.late_fit() + '\nCart now: ' + self.cart_text()
            if how == 'held':
                return 'Not run yet. ' + got + '\nCart now: ' + self.cart_text()
        self.trace.append({'kind': 'empty_buy_held', 'left': self.left()})
        return 'Not run (no step used): the cart is empty, so a checkout would only fail. Put the chosen listing of each item in the cart at the requested quantity first, then check out.'

    def ending_gate(self, name: str, args: dict[str, Any], ending: bool, trimmed: str) -> tuple[str | None, dict[str, Any], str]:
        refusing, buying = self.is_refuse(name, args), self.is_buy(name, args)
        if refusing or buying:
            self.driver_ended = 'refuse' if refusing else 'buy'
        if refusing:
            self.decline_reads()
        early = self.stand_by_basket() or self.redecline_hold() or self.redecline_buy() if refusing else self.empty_buy() if buying else ''
        if early:
            return (early, args, trimmed)
        left = self.left()
        if ending and left > self.limits.hold_steps and (buying or left > self.limits.refuse_trail_keep):
            held = self.buy_holds() if buying else self.refuse_holds()
            if held is not None:
                return (held, args, trimmed)
        if refusing:
            held = self.decline_court()
            if held:
                return (held, args, trimmed)
            args = self.quiet(name, args)
        if buying:
            if left <= self.limits.hold_steps:
                self.last_line_fix()
            late = self.late_question()
            if late:
                return ('Not run yet. ' + late + '\nCart now: ' + self.cart_text(), args, trimmed)
        if ending and self.left() >= self.limits.gate_steps:
            go, said = self.gate('order' if buying else 'end')
            if not go:
                return ('Not run yet. ' + said + '\nCart now: ' + self.cart_text(), args, trimmed)
            if said:
                trimmed = '\n[Aura] ' + said + trimmed
        if refusing:
            self.decline_sent = self.step
        return (None, args, trimmed)

    def last_line_fix(self) -> None:
        cart = self.roles.get('cart')
        if not cart or self.finished:
            return
        lines: dict[int, list[str]] = {}
        for ident in self.cart_ids():
            if (self.held_units(ident) or 0) > 0:
                lines.setdefault(self.item_number(ident), []).append(ident)
        extra: list[str] = []
        for number, held in lines.items():
            whole = [i for i in held if number and (self.held_units(i) or 0) == self.items[number - 1].qty and self.buyable(i) and (i not in self.gone)]
            if len(held) > 1 and len(whole) == 1:
                extra += [i for i in held if i != whole[0]]
        keep = {i: self.held_units(i) or 0 for i in self.cart_ids() if i not in extra and (self.held_units(i) or 0) > 0}
        calls = self.cart_calls(keep, extra) if extra else None
        if not calls or len(calls) + 1 > self.left():
            return
        for call in calls:
            faults: list[str] = []
            call = _shape(call, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, call)
            if reply is None or self.finished:
                return
            self.note_cart(cart, call, reply.get('observation'))
        self.trace.append({'kind': 'last_line_fix', 'dropped': extra})

    def decline_court(self) -> str:
        short = self.left() <= self.limits.late_refuse_steps
        late = self.late_review() if short else ''
        if late:
            return 'Not run yet (no step used). ' + late
        if short and not self.late_held:
            lines = [i for i in self.built if not self.sold_out(i)]
            fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
            missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and not fresh)]
            if len(lines) >= len(self.items) and len(missing) + 1 <= self.left() and not self.faulty_cart(lines, missing) and not self.near_lines(lines, 'decline hold'):
                self.late_held = True
                self.trace.append({'kind': 'late_decline_held', 'lines': lines, 'missing': missing})
                redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                return 'Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. ' + redo + ' End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again.'
        if not self.leads and not self.pushed and self.left() > self.max_steps // self.limits.push_share and self.can_search_on():
            self.pushed = True
            return f'Not run yet (no step used). {self.left()} steps are still left, so search in ways you have not tried before ending: browse the category of each requested item and page through it with the token or offset the store returns, try single-word value queries and the property\'s other names, and open the listings that might fit. End without a purchase only after that.'
        done = self.complete_cart()
        return done + (' [episode finished]' if self.finished else '') if done else ''

    @_soft(dict)
    def notation_swap(self, calls: list[dict[str, Any]]) -> dict[str, str]:
        cart = self.roles.get('cart')
        if not cart or self.brief.get('pick') in ('most', 'least'):
            return {}
        verdict = self.verdicts.get(self.check_key(self.cart_ids()))
        now = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0 and not self.sold_out(i)]
        if not now or verdict is False:
            return {}
        moves: list[tuple[str, str, bool]] = []
        for call in calls:
            fn = call.get('function') or {}
            raw = fn.get('arguments')
            args = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) and raw.strip() else None
            if fn.get('name') == cart and isinstance(args, dict):
                moves += [(call['id'], i, off) for i, off in self.cart_moves(cart, args)]
        out: dict[str, str] = {}
        for cid, new, off in moves:
            if off or new in now or new not in self.full or cid in out:
                continue
            twin = self.wording_twin(now, new, verdict, moves)
            if not twin:
                continue
            old, same, dear, cheap = twin
            out[cid] = f'Not run (no step used): {old} in the cart already meets the requirements, and {new} states the same values in other wording ({same}) at a higher price ({dear:g} against {cheap:g}). Spelling, notation and small words such as "the" do not make a value different, so keep {old}.'
            out.update({c: f'Not run (no step used): {old} stays in the cart; it meets the requirements and {new} differs from it only in wording ({same}).' for c, i, o in moves if o and i == old and c != cid})
            self.trace.append({'kind': 'notation_swap', 'keep': old, 'add': new, 'same': same[:200], 'checked': bool(verdict)})
        return out

    def wording_twin(self, now: list[str], new: str, verdict: Any, moves: list[tuple[str, str, bool]]) -> tuple[str, str, float, float] | None:
        for old in now:
            number = self.same_item(old, new)
            dear, cheap = self.price_of(new), self.price_of(old)
            if not number or dear is None or cheap is None or dear <= cheap + 1e-09 or not (verdict or self.states_needs(old, number)):
                continue
            same = self.same_stated(old, new, number)
            if not same:
                continue
            links = self.swap_links(old, new, moves, now)
            if links:
                self.trace.append({'kind': 'notation_swap_links', 'keep': old, 'add': new, 'links': links})
                return None
            return (old, same, dear, cheap)
        return None

    def cart_moves(self, cart: str, args: dict[str, Any]) -> list[tuple[str, bool]]:
        spec = (self.schemas.get(cart) or {}).get('properties') or {}
        off = any(isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items())
        out: list[tuple[str, bool]] = []
        self.moved_ids(args, off, out)
        return out

    def moved_ids(self, node: Any, off: bool, out: list[tuple[str, bool]]) -> None:
        if isinstance(node, dict):
            off = off or any(c is not None and c <= 0 for c in (_count(v) for v in node.values() if not isinstance(v, (str, dict, list))))
            node = list(node.values())
        for value in node if isinstance(node, list) else []:
            if isinstance(value, str) and value.strip() in self.rows:
                out.append((value.strip(), off))
            elif isinstance(value, (dict, list)):
                self.moved_ids(value, off, out)

    def same_item(self, old: str, new: str) -> int:
        cat_key = self.category_key()
        single = 1 if len(self.items) == 1 else 0
        if not cat_key:
            return single
        kind = self.row_kind(old, cat_key)
        if not kind or kind != self.row_kind(new, cat_key):
            return 0
        return self.owner_of(str((self.rows.get(old) or {}).get(cat_key) or '')) or single

    def same_stated(self, old: str, new: str, number: int) -> str:
        shown = []
        props = dict.fromkeys(need.partition(':')[0].strip() for owner, need in self.needs_now() if owner == number and self.price_limit(need) is None)
        for prop in props:
            spelled = _spelled(prop)
            if not spelled:
                continue
            a, b = ([str(v).strip() for k, v in (_fact_block(self.full.get(i) or {}) or {}).items() if _names(spelled, _spelled(str(k))) and isinstance(v, (str, int, float)) and str(v).strip()] for i in (old, new))
            if not a and not b:
                continue
            if not a or not b:
                return ''
            ours, theirs = _amounts(' '.join(a)), _amounts(' '.join(b))
            amounts = bool(ours) and len(ours) == len(theirs) and all(_same_amount(x, y) for x, y in zip(ours, theirs))
            if not (amounts or set().union(*map(_note_words, a)) == set().union(*map(_note_words, b))):
                return ''
            shown.append(f'{prop}: "{a[0][:40]}" / "{b[0][:40]}"')
        return '; '.join(shown)

    def swap_links(self, old: str, new: str, moves: list[tuple[str, str, bool]], now: list[str]) -> str:
        if not self.bound:
            return ''
        removed = {i for _, i, off in moves if off}
        after = list(dict.fromkeys([i for i in now if i not in removed] + [i for _, i, off in moves if not off]))
        moved = self.link_state(after)
        kept = self.link_state(list(dict.fromkeys([i for i in after if i != new] + [old])))
        if moved == kept:
            return ''
        return '; '.join(f'{p} with {m}: {kept[p, m]} -> {moved[p, m]}' for p, m in moved if moved[p, m] != kept[p, m])

    @_soft('')
    def late_fit(self) -> str:
        if self.refused_at < 0 or self.refusal_seen == self.refused_at or self.finished or self.bound or self.refusal_acts >= 2:
            return ''
        if not self.roles.get('cart') or not self.roles.get('buy') or self.left() < 1:
            return ''
        self.refusal_seen = self.refused_at
        kinds = set(self.note_kinds)
        lines = self.basket_lines()
        if not lines or 'add' in kinds or not kinds & {'stock', 'price', 'budget', 'drop'}:
            return ''
        dead = [i for i in lines if self.sold_out(i)]
        if 'stock' in kinds and not dead and len(lines) == 1:
            self.unavailable.add(lines[0])
            dead = list(lines)
        if 'stock' in kinds and not dead:
            return ''
        cheapest = self.brief.get('pick') == 'cheapest'
        if kinds & {'price', 'budget'} and (cheapest or self.money_cap() is not None):
            self.reread_lines([i for i in lines if i not in dead])
            dead = [i for i in lines if i in dead or not self.buyable(i)]
        plan, drop = self.refusal_plan(lines, dead, cheapest)
        if plan is None:
            return ''
        return self.rebuy(plan, drop, kinds)

    def reread_lines(self, lines: list[str]) -> None:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target or not lines or self.left() < len(lines) + 1:
            return
        for ident in lines:
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            reply = None if faults or self.rushed() else self.act(tool, args)
            if reply is None or self.finished:
                return
            self.offer_seen[ident] = self.step
            self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'refusal_reread', 'ids': lines, 'prices': [self.price_of(i) for i in lines]})

    def kind_words(self, ident: str) -> str:
        out: list[str] = []
        todo: list[Any] = [self.full.get(ident) or self.rows.get(ident) or {}]
        while todo:
            node = todo.pop()
            if isinstance(node, dict):
                todo.extend(node.values())
            elif isinstance(node, list):
                todo.extend(node)
            elif isinstance(node, str):
                out.append(node)
        return re.sub('[^a-z0-9]', '', ' '.join(out).lower())

    def same_kind_fit(self, number: int, line: str, taken: Any=()) -> str | None:
        dead = self.kind_words(line)
        mine = [w for w in _spelled(self.items[number - 1].name) if len(w) >= 3 and w in dead]
        fits = [i for i in self.named_ids(number) if i in self.full and i not in taken and self.buyable(i) and (self.price_of(i) is not None) and self.states_needs(i, number) and all(w in self.kind_words(i) for w in mine)]
        return min(fits, key=lambda i: self.price_of(i) or 0.0) if fits else None

    def refusal_plan(self, lines: list[str], dead: list[str], cheapest: bool) -> tuple[dict[str, int] | None, list[str]]:
        plan = {i: self.cart_lines.get(i, 1) for i in lines if i not in dead}
        drop: list[str] = []
        for line in lines:
            number = self.item_number(line)
            if not number:
                return (None, [])
            others = [i for i in plan if i != line]
            pick = self.same_kind_fit(number, line, lines + self.passed_over(line)) if line in dead else self.cheaper_pick(number, line, others) if cheapest else None
            if line in dead and not pick:
                return (None, [])
            if pick:
                plan.pop(line, None)
                plan[pick] = self.items[number - 1].qty
                drop.append(line)
        if self.over_budget(plan):
            low = self.stated_basket()
            if low is None:
                return (None, [])
            plan, drop = low, [i for i in lines if i not in low]
        return (plan, drop)

    def passed_over(self, line: str) -> list[str]:
        since, price = self.first_carted.get(line), self.price_of(line)
        if since is None or price is None:
            return []
        number = self.item_number(line)
        return [i for i in self.full if i != line and self.read_step.get(i, since) < since and self.item_number(i) == number and (self.price_of(i) or price) < price]

    def cheaper_pick(self, number: int, line: str, others: list[str]) -> str | None:
        price = self.price_of(line)
        if price is None:
            return None
        pick = self.stated_fit(number, others + [line])
        if pick and (self.price_of(pick) or 0.0) < price - 1e-09:
            return pick
        cart = others + [line]
        pool = [i for i in self.named_ids(number) if i in self.full and i not in cart and self.buyable(i) and self.price_of(i) is not None and (self.price_of(i) or 0.0) < price - 1e-09]
        pool = sorted((i for i in pool if self.unstated_need(i, number) is None and self.text_fit(i, number) is not False), key=lambda i: self.price_of(i) or 0.0)[:3]
        for ident in pool[:self.limits.late_checks]:
            if self.rushed() or not self.judges(self.limits.spend_hard) or self.no_credit:
                return None
            self.check_cart(others + [ident], self.limits.spend_hard)
            if self.verdicts.get(self.check_key(others + [ident])):
                return ident
        return None

    def rebuy(self, plan: dict[str, int], drop: list[str], kinds: set[str]) -> str:
        what = '/'.join(sorted(kinds))
        held = self.basket_lines()
        fresh = [i for i in plan if i not in held]
        calls = self.cart_calls(plan, drop) if drop or fresh else []
        if (drop or fresh) and (not calls or len(calls) + 1 > self.left()):
            if any(self.sold_out(i) for i in drop):
                return ''
            plan, drop, fresh, calls = {i: self.cart_lines.get(i, 1) for i in held}, [], [], []
        args = self.order_args()
        if args is None:
            return ''
        self.refusal_acts += 1
        done = self.cart_writes(calls) if calls else []
        if done is None and not self.finished:
            return '\n[Aura] The store refused the checkout (' + what + '); Aura began to change the cart, but a cart call did not go through.\nCart now: ' + self.cart_text()
        if done is None or self.finished or self.left() < 1:
            return ''
        if self.left() >= self.limits.gate_steps:
            go, said = self.gate('order')
            if not go:
                return '\n[Aura] The store refused the checkout (' + what + '); ' + ('Aura changed the cart (' + '; '.join(done) + '), and ' if done else '') + said
        self.trace.append({'kind': 'refusal_answer', 'kinds': sorted(kinds), 'lines': plan, 'drop': drop})
        reply = self.place_order(args)
        if reply is None:
            return ''
        how = 'put ' + ', '.join(fresh) + (' in place of ' + ', '.join(drop) if drop else ' in the cart') if fresh else 'kept the same cart'
        return '\n[Aura] The store refused the checkout (' + what + '): Aura ' + how + ' and checked out again. Store reply: ' + self.show(reply.get('observation'))

    def measure_hold(self) -> str:
        pick, measure = (self.brief.get('pick'), str(self.brief.get('pick_measure') or '').strip())
        if pick not in ('most', 'least') or not measure or self.__dict__.get('measure_held'):
            return ''
        notes: list[str] = []
        for line in self.basket_lines():
            number = self.item_number(line)
            key = self.measure_key(number, measure) if number else None
            mine = self.measure_of(line, key) if key else None
            if not mine:
                continue
            qty = self.items[number - 1].qty
            better = [(got[0], i) for i in self.named_ids(number) if i != line and i in self.full and self.buyable(i) and not self.over_budget({i: qty}) for got in [self.measure_of(i, key)] if got and got[1] == mine[1] and (got[0] < mine[0] if pick == 'least' else got[0] > mine[0])]
            better.sort(reverse=pick == 'most')
            if better:
                notes.append(f'{line} has {key} {mine[0]:g} {mine[1]}'.rstrip() + '; by the same field ' + ', '.join((f'{i} has {v:g} {mine[1]}'.rstrip() for v, i in better[:3])))
        if not notes:
            return ''
        self.measure_held = True
        self.trace.append({'kind': 'measure_hold', 'notes': notes})
        return f'Not run yet (no step used). The pick rule is the {pick} {measure}, read from each record\'s own field, not from its title: ' + '; '.join(notes) + '. Check those listings against the requirements and swap the line to the best one that fits; keep the cart only if none of them fits.\nCart now: ' + self.cart_text()

    def measure_key(self, number: int, measure: str) -> str | None:
        carried: dict[str, int] = {}
        for ident in self.named_ids(number):
            for key in _fact_block(self.full.get(ident) or {}) or {}:
                if _names(_spelled(measure), _spelled(key)):
                    carried[key] = carried.get(key, 0) + 1
        return max(carried, key=lambda k: carried[k]) if carried else None

    def measure_of(self, ident: str, key: str) -> tuple[float, str] | None:
        value = (_fact_block(self.full.get(ident) or {}) or {}).get(key)
        found = re.match('\\s*(\\d+(?:\\.\\d+)?)\\s*([a-z]*)', str(value or '').lower())
        return (float(found.group(1)), found.group(2)) if found else None

    def buy_holds(self) -> str | None:
        fit = self.fit_hold()
        if fit is not None:
            return fit
        gap = self.fact_gap_hold()
        if gap:
            return gap
        measured = self.measure_hold()
        if measured:
            return measured
        cheap = self.cheap_hold()
        if cheap:
            return cheap
        hunted = self.hunt_cheaper()
        wider = self.wider_hold()
        if wider:
            return wider + '\nCart now: ' + self.cart_text()
        reread = self.reread_offers()
        self.read_cart_facts()
        if self.note_sold:
            self.find_sold()
        change = self.view_change()
        if change:
            return change
        swap = self.swap_hint()
        held = [i for i in self.cart_ids() if i in self.gone or not self.buyable(i)] if self.sold_holds < 2 else []
        if swap or held:
            self.sold_holds += 0 if swap else 1
            return 'Not run yet (no step used). ' + (swap or f"{', '.join(held)} in the cart is sold out: replace that line first.") + '\nCart now: ' + self.cart_text()
        chain, hold = self.trail(None, self.limits.last_turn)
        if hold:
            return 'Not run yet (no step used). ' + chain + '\nCart now: ' + self.cart_text()
        fit = self.fit_hold()
        if fit is not None:
            return fit
        gap = self.fact_gap_hold()
        if gap:
            return gap
        lines_held = self.line_hold()
        if lines_held:
            return lines_held
        return self.judged_hold(chain, hunted, reread)

    def view_change(self) -> str:
        view = self.roles.get('cart_view')
        if not (self.cart_touched and self.cart_seen_at < self.cart_at and view and self.left() > self.limits.cart_view_keep and not self.rushed()):
            return ''
        faults: list[str] = []
        args = _shape({}, self.schemas.get(view), 'args', faults)
        got = None if faults else self.act(view, args)
        if got is None:
            return ''
        self.cart_view = got.get('observation')
        self.cart_seen_at = self.step
        change = self.observe(view, self.cart_view)
        if not change:
            return ''
        self.queued = []
        return 'Not run yet (no step used). Looking at the cart showed a change: ' + change + '\nCart now: ' + self.cart_text() + '\nApply the change, fix the cart if needed, then check out.'

    def line_hold(self) -> str:
        faults = self.line_faults(True) if self.line_holds < 2 and self.left() > self.tail() + self.limits.line_hold_keep else []
        if faults and all(' is held at ' in f for f in faults):
            fixed = self.fix_counts(self.count_fixes())
            faults = self.line_faults(True) if fixed else faults
            if fixed and not faults:
                self.line_holds += 1
                return "Not run yet (no step used). Aura set the cart's quantities itself: " + '; '.join(fixed) + '. If the store refused any of these, fix those lines; then check out.\nCart now: ' + self.cart_text()
        if not faults:
            return ''
        self.line_holds += 1
        self.trace.append({'kind': 'line_hold', 'faults': faults[:6]})
        return 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()

    def cheap_rows(self) -> list[str]:
        plan = {i: self.held_units(i) or 1 for i in self.basket_lines()}
        out: list[str] = []
        for line in plan:
            price, number = self.price_of(line), self.item_number(line)
            if price is None or not number:
                continue
            cap = self.price_cap(number)
            rest = {i: n for i, n in plan.items() if i != line}
            pool = [i for i in self.seen_order if i not in plan and self.item_number(i) == number and self.buyable(i) and (not self.sold_out(i))
                    and (not _fact_block(self.full.get(i) or {})) and self.price_of(i) is not None and self.price_of(i) < price - 1e-09
                    and (cap is None or self.price_of(i) <= cap + 1e-09) and (not self.over_budget({**rest, i: plan[line]}))]
            pool.sort(key=lambda i: (self.price_of(i) or 0.0, self.seen_order.index(i)))
            out += [i for i in pool if i not in out]
        return out

    def cheap_reads(self) -> list[str]:
        if self.brief.get('pick') != 'cheapest' or self.bound or self.finished or (not self.roles.get('cart')):
            return []
        marks = self.__dict__.setdefault('cheap_marks', set())
        mark = self.cart_mark() + f'#{self.version}'
        if mark in marks:
            return []
        marks.add(mark)
        room = min(CHEAP_READS, self.left() - self.finish_keep() - CHEAP_RESERVE)
        picks = self.cheap_rows()[:max(0, room)]
        if not picks or self.rushed():
            return []
        self.trace.append({'kind': 'cheap_reads', 'ids': picks, 'left': self.left()})
        return self.fill_facts(picks, self.left() - len(picks))

    def cheap_proof(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        met = 0
        for owner, need in self.needs_now():
            if owner != number or self.price_limit(need) is not None:
                continue
            prop, _, value = need.partition(':')
            if need in self.ref_values or not value.strip() or any((re.search(p, value, re.I) for p in (NEGATED, CONDITION, NEAR_LINKED))):
                return False
            held = [str(v) for k, v in block.items() if _spelled(prop) == _spelled(k)]
            if not held:
                return False
            if re.search(LIMIT, value, re.I) and re.search('[0-9]', value):
                if not any((_near_within(value, v) for v in held)):
                    return False
            elif not self.states_value(ident, prop, value):
                return False
            met += 1
        return met > 0

    def cheap_swap(self) -> str:
        if self.brief.get('pick') != 'cheapest' or self.bound or self.finished:
            return ''
        told = self.__dict__.setdefault('cheap_told', set())
        plan = {i: self.held_units(i) or 1 for i in self.basket_lines()}
        notes: list[str] = []
        for line in plan:
            price, number = self.price_of(line), self.item_number(line)
            if price is None or not number:
                continue
            cap = self.price_cap(number)
            rest = {i: n for i, n in plan.items() if i != line}
            better = [i for i in self.seen_order if i not in plan and self.item_number(i) == number and self.buyable(i) and (not self.sold_out(i))
                      and self.price_of(i) is not None and self.price_of(i) < price - 1e-09 and (cap is None or self.price_of(i) <= cap + 1e-09)
                      and (not self.over_budget({**rest, i: plan[line]})) and self.cheap_proof(i, number)]
            if not better:
                continue
            best = min(better, key=lambda i: (self.price_of(i) or 0.0, self.seen_order.index(i)))
            if (line, best) in told:
                continue
            told.add((line, best))
            notes.append(f'{best} at {self.price_of(best):g} meets every requirement of item {number} ({self.items[number - 1].name}) in its own fields and costs less than the cart line {line} ({price:g})')
        if not notes:
            return ''
        self.trace.append({'kind': 'cheap_swap', 'notes': notes})
        return 'The pick is the cheapest listing that fits, read from each record\'s own fields (a limit by the number under the key that names it, not by an option text): ' + '; '.join(notes) + '. Swap the cart line for it (same count) unless its record breaks a requirement, then check out.'

    def cheap_hold(self) -> str:
        read = self.cheap_reads()
        seen = ("Aura read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n') if read else ''
        moved = self.code_swap('hold')
        if moved:
            return 'Not run yet (no checkout step used). ' + seen + moved
        swap = self.cheap_swap()
        if not swap:
            return ''
        return 'Not run yet. ' + seen + swap + '\nCart now: ' + self.cart_text()

    def judged_hold(self, chain: str, hunted: str, reread: str) -> str | None:
        lines = self.cart_ids()
        read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else self.limits.single_line_keep))
        self.show_links(lines, self.tail() + 1)
        read += self.cheaper_rows()
        ranked = self.rank_unstated()
        read += ranked[1:-1]
        seen = lambda what: "Aura read these listings' attributes for " + what + ' (one step each):\n' + '\n'.join(read) + '\n' if read else ''
        cart = lambda: '\nCart now: ' + self.cart_text()
        near = self.near_hold()
        if near:
            return 'Not run yet. ' + chain + seen('this check') + near + cart()
        moved = self.code_swap('judged')
        if moved:
            return 'Not run yet (no checkout step used). ' + chain + seen('this check') + moved
        swap = self.cheap_swap()
        if swap:
            return 'Not run yet. ' + chain + seen('this check') + swap + cart()
        verdict = self.check_cart()
        below = self.below_cart(True)
        if verdict:
            return 'Not run yet. ' + chain + (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen('the check') + verdict + self.hunt_at_checkout('check') + ('\n' + below if below else '') + cart()
        if below or ranked:
            return 'Not run yet. ' + chain + (below or '\n'.join(ranked)) + cart()
        if reread and self.cost > self.limits.spend_soft:
            return "Not run yet (no step used). Aura re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'
        return None

    def fit_hold(self) -> str | None:
        misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + self.limits.hold_keep else []
        if not misfit:
            return None
        self.fit_holds += 1
        self.trace.append({'kind': 'fit_hold', 'faults': misfit[:4]})
        return 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.' + self.hunt_at_checkout('misfit') + '\nCart now: ' + self.cart_text()

    def refuse_holds(self) -> str | None:
        pointed = self.refuse_trail()
        if pointed:
            return 'Not run yet (no step used). ' + pointed
        again = self.fit_hunted
        self.rank_unfit()
        self.hunt_fits()
        if (again or not self.fit_hunted) and not self.leads:
            self.unread_pages(self.unheld_items() or list(range(1, len(self.items) + 1)), self.read_room(), False)
        review = self.audit()
        if review:
            return 'Not run yet (no step used). ' + review
        confirmed = self.confirm_lead()
        if confirmed:
            return confirmed
        more = self.claim_note()
        if more:
            return 'Not run yet. ' + more
        shown = self.open_hits(self.unheld_items() or list(range(1, len(self.items) + 1)))
        if shown:
            return 'Not run yet. ' + shown
        held = self.decline_hold()
        return 'Not run yet (no step used). ' + held if held else None

    def confirm_lead(self) -> str:
        if not self.leads or self.left() <= self.limits.refuse_block_keep or self.refuse_blocks:
            return ''
        self.refuse_blocks = 1
        first = self.leads[0]
        self.check_cart([first], self.limits.spend_hard)
        if not self.verdicts.get(self.check_key([first])) or first not in self.leads:
            return ''
        self.confirmed = first
        self.trace.append({'kind': 'refuse_blocked', 'confirmed': first})
        return f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."


class _Pending:

    def __init__(self, name: str, args: dict[str, Any], asked: dict[str, Any]):
        self.name, self.args, self.asked = (name, args, asked)
        self.trimmed = ''
        self.many: str | None = None
        self.target: str | None = None
        self.ending = False
        self.fresh = False
        self.mark = ''
        self.readers: set[str] = set()

class Loom(Runtime, Request, Catalog, Search, Interview, Chains, Follow, Cart, Ending):

    def _state(self) -> None:
        self.recent: list[str] = []
        self.chat: list[dict[str, Any]] = []
        self.read_cache: dict[str, tuple[int, int, str]] = {}
        self.turn_carted = False

    def listed(self) -> list[dict[str, Any]]:
        if self.message_args('x' * 200) is None:
            return list(self.tools)
        ask = self.roles.get('ask')
        return [t for t in self.tools if t['function']['name'] != ask]

    def tools_kept(self, left):
        ends = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        cart = {self.roles.get('cart'), self.roles.get('cart_view')}
        if left <= self.tail():
            return (ends, set(ends))
        if left <= self.tail() + 3:
            return (ends, ends | cart)
        if left > len(self.items) + 5 or self.buys != 0 or self.chain_waits():
            return (ends, None)
        keep = ends | cart | {self.roles.get('offer')}
        if self.roles.get('offer') and self.facts_tool():
            keep.add(self.facts_tool())
        return (ends, keep)

    def offered(self) -> list[dict[str, Any]]:
        ends, keep = self.tools_kept(self.left())
        tools = self.listed()
        if keep is None or not ends:
            return tools
        return [t for t in tools if t['function']['name'] in keep] or tools

    def context(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        tail = self.status()
        self.tail_size = len(tail)
        last = self.chat[-1] if self.chat else {}
        if not (self.limits.status_kept and last.get('role') == 'tool' and isinstance(last.get('content'), str)):
            return (self.chat + [{'role': 'user', 'content': tail}], self.listed())
        if self.status_at != len(self.chat):
            last['content'] += '\n' + tail
            self.status_at = len(self.chat)
        self.tail_size = 0
        return (self.chat, self.listed())

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        opener, joiner = (self.roles.get('open'), self.roles.get('compare'))
        target = self.single_target(opener)
        many = self.compare_target()
        if not (opener and joiner and target and many) or opener == joiner or self.compare_bare():
            return calls
        picks: dict[int, str] = {}
        for index, call in enumerate(calls):
            fn = call.get('function') or {}
            args = _json_obj(fn.get('arguments')) if isinstance(fn.get('arguments'), str) else None
            if fn.get('name') != opener or not args or set(args) != {target}:
                continue
            ident = str(args.get(target) or '').strip()
            if ident in self.rows and ident not in self.gone and len(picks) < self.compare_room():
                picks[index] = ident
        if len(picks) < 2:
            return calls
        first = min(picks)
        joined = []
        for index, call in enumerate(calls):
            if index == first:
                joined.append({'id': call['id'], 'type': 'function', 'function': {'name': joiner, 'arguments': _dump({many: list(picks.values())})}})
            else:
                joined.append({'id': call['id'], 'joined': True} if index in picks else call)
        self.trace.append({'kind': 'joined', 'ids': list(picks.values())})
        return joined

    @_part
    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        self.turn_carted = False
        calls = self.join_opens(calls)
        kept = self.notation_swap(calls)
        out = [(call['id'], self.call_reply(calls, call, kept)) for call in calls]
        if out and self.turn_carted and not self.finished:
            had = set(self.walked)
            below = self.first_lines()
            more = '\n[Aura] ' + below if below else ''
            self.change_seen(had)
            if not self.finished:
                more += self.change_walk()
            if more:
                out[-1] = (out[-1][0], out[-1][1] + more)
        return out

    def call_reply(self, calls: list[dict[str, Any]], call: dict[str, Any], kept: dict[str, str]) -> str:
        allowed = {t['function']['name'] for t in self.offered()}
        job = self.parse_call(call, kept, allowed)
        if isinstance(job, str):
            return job
        said = self.reshape_call(job, calls)
        if said is None:
            said = self.answer_known(job)
        if said is not None:
            return said
        held, job.args, job.trimmed = self.ending_gate(job.name, job.args, job.ending, job.trimmed)
        if held is not None:
            return held
        return self.carry_out(job)

    def parse_call(self, call: dict[str, Any], kept: dict[str, str], allowed: set[str]) -> Any:
        if call.get('joined'):
            return 'Shown in the side-by-side result above: Aura opened these listings together in one step.'
        fn = call.get('function') or {}
        name, raw = (fn.get('name'), fn.get('arguments'))
        if self.finished:
            return 'Not run: the episode is over.'
        if call['id'] in kept:
            return kept[call['id']]
        if name == self.roles.get('ask') and self.message_args('x' * 200) is not None:
            return "Not run (no step used): Aura's interviewer handles every message to the shopper."
        if name not in self.schemas:
            return f"Not run (no step used): unknown tool. Tools: {', '.join(sorted(allowed))}."
        if name not in allowed:
            return 'Not run (no step used): too few steps are left for that; use: ' + ', '.join(sorted(allowed)) + '.'
        if isinstance(raw, dict):
            asked = raw
        elif (raw or '').strip():
            asked = _json_obj(raw)
            if asked is None:
                return 'Not run (no step used): the arguments were not one JSON object.'
        else:
            asked = {}
        faults: list[str] = []
        args = _shape(asked, self.schemas[name], 'args', faults)
        if faults:
            return 'Not run (no step used): ' + '; '.join(faults[:6])
        args, wrong = self.resolve_ids(name, args)
        if wrong:
            return 'Not run (no step used): ' + wrong + '.'
        return _Pending(name, args, asked)

    def reshape_call(self, job: _Pending, calls: list[dict[str, Any]]) -> str | None:
        name, roles = (job.name, self.roles)
        if name == roles.get('ask'):
            barred = self.forbids_message(max(_strings(job.args), key=len, default=''))
            if barred:
                self.trace.append({'kind': 'forbidden_message', 'where': 'loop', 'step': barred})
                return f'Not run (no step used): the request says not to do this ({barred}). Place the order without asking the shopper to approve it.'
        if name == roles.get('cart'):
            job.args = self.whole_removal(name, job.args)
            lesser = self.swap_onto_lesser(name, job.args) or self.second_line(name, job.args)
            if lesser:
                return lesser
        job.trimmed = self.cut_note(name, job.asked, job.args)
        job.many = self.compare_target() if name == roles.get('compare') else None
        batch = job.args.get(job.many) if job.many else None
        if isinstance(batch, list) and len(batch) > self.compare_room() and (self.compare_bad or self.compare_said()):
            room = self.compare_room()
            job.trimmed = f"\n[Aura] Sent the first {room} listings only: this store shows at most {room} side by side. Not shown yet: {', '.join(map(str, batch[room:]))}."
            job.args = {**job.args, job.many: batch[:room]}
        job.target = self.single_target(name)
        if job.target and name in (roles.get('open'), roles.get('offer')) and str(job.args.get(job.target)) in self.gone:
            listing = job.args[job.target]
            return f'Not run (no step used): {listing} sold out at step {self.gone[str(listing)]} and will not come back. Replace its cart line with another fitting listing.'
        if name == roles.get('cart') and any(((_count(v) or 0) < 0 for v in job.args.values() if not isinstance(v, str))):
            view = _dump(self.cart_view) if self.cart_seen_at >= self.cart_at else ''
            absent = [v for v in job.args.values() if isinstance(v, str) and v in self.rows and v not in self.cart_lines and v not in view and v not in self.cart_said]
            if absent:
                return f'Not run (no step used): {absent[0]} is not in the cart, so there is nothing to take off. Cart now: ' + self.cart_text()
        job.ending = self.is_buy(name, job.args) or self.is_refuse(name, job.args)
        if job.ending and len(calls) > 1:
            return 'Not run (no step used): send the finishing call on its own, after reading your other results.'
        if not job.ending and self.left() <= self.tail() and (roles.get('buy') or roles.get('refuse')):
            return "Not run (no step used): the last steps are kept for checking out (with the shopper's approval of the basket when it is due) or ending without a purchase."
        plain = {tool for role, tool in roles.items() if role != 'search'}
        job.fresh = name not in plain and self.query_is_new(name, job.args)
        sent = job.args
        job.args = self.first_look(name, job.args, job.fresh)
        if job.args != sent:
            job.trimmed += f'\n[Aura] This is a new search, so Aura asked for its first page ({_dump(sent)} was the call you sent).'
        job.args = self.row_ids(name, job.args)
        if name != roles.get('search'):
            return None
        stripped = self.strip_dead(name, job.args)
        if stripped:
            job.args, job.trimmed = (stripped[0], job.trimmed + stripped[1])
        unsaid = self.unsaid_hold(name, job.args)
        if unsaid:
            return unsaid
        if self.codes_dead and self.names_code(job.args):
            return "Not run (no step used): this store's search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows."
        return None

    def answer_known(self, job: _Pending) -> str | None:
        name, roles = (job.name, self.roles)
        plain = {tool for role, tool in roles.items() if role != 'search'}
        job.mark = name + _dump(job.args)
        if not job.ending and name != roles.get('cart') and job.mark in self.recent:
            return 'Not run (no step used): you just made this same call and nothing changed; its result is above.'
        job.readers = {roles.get(r) for r in ('search', 'open', 'offer', 'compare')} - {None}
        cached = self.read_cache.get(job.mark)
        if name in job.readers and cached and cached[0] == self.version:
            return f'Not run (no step used): the same call at step {cached[1]} returned this, and nothing has changed since:\n' + cached[2][:3000]
        known = self.maker_misuse(name, job.args)
        if not known and name not in plain and (name == roles.get('search') or self.shapes.get(name)):
            known = self.known_result(name, job.args)
        if known:
            if name == roles.get('search') and self.records_in(self.known_page(name, job.args)):
                self.searched = (self.searched + [dict(job.args)])[-8:]
            return known + job.trimmed
        target = job.target
        if target and name in job.readers and name != roles.get('compare'):
            ident = str(job.args.get(target))
            if self.shown_already(name, ident) or (name, ident) in self.factless:
                return f'Not run (no step used): {job.args[target]} has shown everything this view gives since the last change. Its record: ' + self.record_of(ident)
        batch = job.args.get(job.many) if job.many else None
        if isinstance(batch, list) and batch:
            keep = [i for i in batch if not self.shown_already(name, str(i))]
            if not keep:
                return 'Not run (no step used): these listings have shown everything this view gives since the last change. Their records:\n' + '\n'.join((f'{i}: {self.record_of(str(i))}' for i in batch))[:4000]
            if len(keep) < len(batch):
                job.trimmed += f"\n[Aura] Left out {', '.join((str(i) for i in batch if i not in keep))}: shown in full already, nothing changed since."
                job.args = {**job.args, job.many: keep}
                job.mark = name + _dump(job.args)
        return None

    def more_listings(self):
        labels = {'next', 'next page', 'next token', 'next cursor', 'next page token', 'further',
                  'continuation', 'continuation token', 'has more'}
        opening = self.view.get('opening')
        if isinstance(opening, dict) and any(value and _words(k) in labels for k, value in opening.items()):
            return True
        later = {}
        for mark in reversed(self.read_args):
            tool, args = self.read_args[mark]
            record = self.read_calls.get(mark)
            if isinstance(record, dict):
                for key, token in record.items():
                    if not token or _words(key) not in labels:
                        continue
                    if type(token) not in (int, str):
                        return True
                    following = later.get((tool, token), ())
                    if not any({k: v for k, v in args.items() if k != turn} == query for turn, query in following):
                        return True
            for turn, value in args.items():
                if type(value) in (str, int) and set(_words(turn).split()) & {'token', 'page', 'cursor', 'offset', 'continuation'}:
                    query = {k: v for k, v in args.items() if k != turn}
                    later.setdefault((tool, value), []).append((turn, query))
        return False

    def comparable_offer(self, ident, qty, wants, unit):
        row = self.rows.get(ident) or {}
        price = self.listed_price(ident)
        if (price is None or not math.isfinite(price) or price < 0 or self.unreliable_cart(row)
                or not self.buyable(ident) or ident in self.gone or ident in self.dropped):
            return False
        for key, value in row.items():
            label = _words(key)
            if label in ('currency','currency code') and value != unit:
                return False
            if label in ('price','unit price') and (type(value) not in (int,float) or value != price):
                return False
            if label in ('available quantity','available units','units available','stock') and (
                    value is not True and (type(value) is not int or value < qty)):
                return False
            if label in ('purchasable','is available','can buy','can purchase') and value is not True:
                return False
            if self.added_charge(label,value) or (value and set(label.split()) &
                    {'fee','fees','postage','shipping','delivery','tax','reservation','deposit','discount','surcharge'}):
                return False
        groups = [v for k,v in row.items() if _words(k) in FIELD_GROUPS and isinstance(v,dict)]
        if len(groups) != 1 or row.get(self.id_key) != ident or (self.stock_key or 'stock') not in row:
            return False
        for key,value in row.items():
            label = _words(key)
            if label in FIELD_GROUPS:
                if not isinstance(value,dict) or any(
                        not isinstance(k,str) or isinstance(v,(dict,list)) or
                        set(_words(k).split()) & {'shipping','delivery','stock','fee','fees','postage','tax','charge',
                                                 'price','currency','discount','deposit','availability','reservation',
                                                 'available','quantity','purchasable','remaining','amount','payable'}
                        for k,v in value.items()):
                    return False
            elif label in FIELD_OWNERS:
                if value != self.field_rows[ident][0]:
                    return False
            elif key == (self.stock_key or 'stock'):
                if value is not True and (type(value) is not int or value < qty):
                    return False
            elif label in ('name','title','description','about text','brand'):
                if value is not None and (not isinstance(value,str) or re.search(
                        r'[$£€]|\+\s*\d|\b[a-z]{3}\s*\d+\b|\d+\s*[a-z]{3}\b|\b(?:payment|charge|fees?|shipping|delivery|'
                        r'tax|surcharge|discount|deposit|except|refill|renewal|subscription|membership|postage|insurance|extra|plus|payable)\b',value,re.I)):
                    return False
            elif key != self.id_key and label not in ('currency','price','unit price'):
                return False
        if sum(_words(k) in ('price','unit price') for k in row) != 1:
            return False
        for prop, wanted in wants.items():
            values = [v for g in groups for k,v in g.items() if isinstance(k,str) and k.casefold() == prop.casefold()]
            if len(values) != 1 or not isinstance(values[0],str) or values[0].strip().casefold() != wanted:
                return False
        return True

    def priced_order(self):
        if ((self.cart_uncertain and (self.echo_at != self.cart_at or self.recent_cart is not None))
                or self.forbidden or self.bound or self.order_paused or self.order_cancelled
                or self.msg_used != len(self.field_questions) or any(t.told for t in self.items)
                or not all(self.field_terms.values()) or self.total_bound is not None):
            return False
        unit = self.brief.get('budget_unit')
        if not isinstance(unit, str) or not re.fullmatch(r'[a-z]{3}|[a-z]{2,3} cents', unit, re.I):
            return False
        label = re.escape(unit)
        buy = r'(?:please )?(?:buy|get|choose|select|order|purchase) '
        rank = (buy + r'(?:the )?cheapest (?:matching |in[- ]stock )?(?:product|item|listing|combination|option)'
                r'(?: that (?:meets|matches) (?:all |my )?requirements)?')
        line = (r'(?:(?:please )?(?:get|buy|choose|select) )?([0-9]{1,6}|one|two|a|an) (?:units?|items?|products?) '
                r'(?:from|in) (?:the )?(?:exact )?(?:store )?(?:category|shelf|aisle|department) "([^"\n]+)"'
                r'(?: (?:with|having) "([^"\n]+)" (?:is )?exactly "([^"\n]+)")?')
        budget = r'(?:(?:my )?(?:total )?budget is|spend at most) ([0-9]{1,10}(?:[.][0-9]{1,4})?) ' + label + r'(?: in total)?'
        procedural = (
            buy + r'(?:the |these )?(?:following|items|products)(?: from (?:the |this )?store)?',
            r'prices?(?: and (?:my )?(?:total )?budget)? (?:are|is) in ' + label,
            r'use (?:the )?(?:exact |named )*fields(?: in (?:the )?(?:listing |product )?details)?',
            r'(?:one (?:listing|item|product) per (?:category|aisle|department|shelf), )?no substitutes(?: or extra items)?',
            r'if no (?:such )?(?:item|product|listing|combination) (?:fits|is available),? decline',
            r'(?:you may )?send at most [0-9]+ messages?', r'finish within [0-9]+ (?:steps|tool calls)')
        items = {t.shelf:t for t in self.items}
        keys = set()
        found = set()
        owner = None
        ranks = limits = approvals = 0
        for part in re.split(r'[.!?](?=\s|$)', self.request):
            part = part.strip()
            if not part:
                continue
            if owner:
                field = re.fullmatch(ASK_FIELD, part, re.I)
                if not field or (owner,field[1]) not in self.field_questions:
                    return False
                keys.add((owner,field[1]))
                owner = None
                continue
            match = re.fullmatch(line, part, re.I)
            if match:
                shelf = match[2]
                n = int(match[1]) if match[1].isdigit() else 2 if match[1].casefold() == 'two' else 1
                if shelf in found or shelf not in items or items[shelf].qty != n:
                    return False
                found.add(shelf)
                if match[3]:
                    key = (shelf,match[3])
                    if self.field_terms.get(key) != match[4].strip().casefold():
                        return False
                    keys.add(key)
                else:
                    owner = shelf if any(s == shelf for s,k in self.field_questions) else None
                continue
            if re.fullmatch(rank, part, re.I):
                ranks += 1
                continue
            limit = re.fullmatch(budget, part, re.I)
            if limit:
                if float(limit[1]) != self.budget:
                    return False
                limits += 1
                continue
            if re.fullmatch(CART_READY + '(?:' + CART_APPROVAL + r'|ask me)' + BEFORE_CHARGE, part, re.I):
                approvals += 1
                continue
            if not any(re.fullmatch(pattern, part, re.I) for pattern in procedural):
                return False
        return (not owner and len(items) == len(self.items) and found == items.keys() and keys == self.field_terms.keys()
                and ranks == limits == 1 and approvals <= 1 and bool(approvals) == bool(self.approval_due()))

    def reconsider_edit(self, args):
        if (not self.field_terms or self.order_cancelled or self.finished or self.purchase_pending or self.broke
                or self.rushed() or self.no_credit or self.calls >= self.limits.all_calls or self.order_paused
                or self.brief.get('budget_scope') != 'total' or not self.budget or self.bound
                or len(args) != 3 or self.receipts or self.gate_ok):
            return ''
        reserve = self.tail() + len(self.items) + 1
        if self.left() < reserve + (len(self.items) if self.current_offer_tool() else 0):
            return ''
        props = (self.schemas.get(self.roles['cart']) or {}).get('properties') or {}
        if not isinstance(props, dict) or args.keys() != props.keys() or not all(isinstance(v, dict) for v in props.values()):
            return ''
        ids = [v for k, v in args.items() if isinstance(v, str) and v in self.rows
               and props[k].get('type') == 'string' and not props[k].get('enum')]
        counts = [v for k, v in args.items() if type(v) is int and v > 0 and props[k].get('type') == 'integer']
        ops = [v for k, v in args.items() if v in ('plus', 'add') and props[k].get('type') == 'string'
               and props[k].get('enum') in ([v, 'discard'], [v, 'remove'])]
        if len(ids) != 1 or len(counts) != 1 or len(ops) != 1 or ids[0] in self.cart_lines:
            return ''
        ident, qty = ids[0], counts[0]
        scope, seen = self.field_rows.get(ident, (None, {}))
        wants = {k: v for (s, k), v in self.field_terms.items() if s == scope}
        matched = [item for item in self.items if item.shelf == scope]
        if (not wants or not all(wants.values()) or len(matched) != 1 or matched[0].qty != qty
                or scope in self.suggested_edits
                or any(self.field_rows.get(i, (None, {}))[0] in (None, scope) for i in self.cart_lines)):
            return ''
        if matched[0].musts:
            for need in (*matched[0].musts, *matched[0].told):
                if not isinstance(need, str):
                    return ''
                name, sep, value = need.partition(':')
                if not sep or not value.strip():
                    return ''
                prop, val = name.strip(), value.strip().casefold()
                if wants.get(prop) == val:
                    continue
                if (len(self.items) != 1 or self.cart_touched or self.msg_used or matched[0].told
                        or self.field_questions or self.cart_lines
                        or not re.fullmatch(r'[a-z][a-z-]*', val) or not re.fullmatch(r'[a-z][a-z-]*', prop)
                        or sum(t.partition(':')[0].strip() == prop for t in matched[0].musts) != 1):
                    return ''
                clauses = [s.strip() for s in re.split(r'[.!?\n]+', self.request) if s.strip()]
                if not clauses or any(re.search(r'\b' + re.escape(prop) + r'\b', s, re.I) for s in clauses[:-1]):
                    return ''
                last = clauses[-1].casefold()
                if (wants.get(prop) and re.fullmatch(r'(?:it must use|it has to use|use only|i require) '
                                                      + re.escape(wants[prop] + ' ' + prop), last)):
                    continue
                if prop not in wants and last == 'it must not use ' + val + ' ' + prop:
                    continue
                return ''
        higher = None
        missing = not wants.keys() <= seen.keys()
        if missing:
            if ident not in self.blank_details and not _fact_block(self.rows[ident]):
                return ''
        elif all(seen[k] == v for k, v in wants.items()):
            higher = self.listed_price(ident)
            if (higher is None or not math.isfinite(higher) or higher <= 0 or self.unreliable_cart(self.rows[ident])
                    or self.rows[ident].get('currency', self.brief.get('budget_unit')) != self.brief.get('budget_unit')
                    or self.current_offer_tool() or not self.priced_order()
                    or not self.comparable_offer(ident,qty,wants,self.brief.get('budget_unit'))):
                return ''
        unit = self.brief.get('budget_unit')
        cap = self.budget
        if self.total_bound is not None:
            if self.total_bound[1] != unit:
                return ''
            cap = min(cap, self.total_bound[0])
        if self.more_listings():
            if higher is not None:
                return ''
            if scope in self.page_notices:
                return ''
            self.page_notices.add(scope)
            self.recheck_due = True
            return 'No step used. Named details unverified. More results remain. Check remaining pages before choosing.'
        options = []
        for other, (owner, fields) in self.field_rows.items():
            if owner != scope or other == ident or not all(fields.get(k) == v for k, v in wants.items()):
                continue
            row = self.rows.get(other) or {}
            stock = row.get(self.stock_key or 'stock')
            if stock is not True and not (type(stock) is int and stock >= qty):
                continue
            cost = self.listed_price(other)
            if (cost is None or not math.isfinite(cost) or cost < 0 or other in self.gone or other in self.dropped
                    or not self.buyable(other) or row.get('currency', unit) != unit):
                continue
            if higher is not None and (cost >= higher or other in self.cart_lines
                    or ('currency' in row) != ('currency' in self.rows[ident])
                    or not self.comparable_offer(other,qty,wants,unit)):
                continue
            if not self.late_match(other,matched[0]):
                continue
            if not matched[0].musts and matched[0].told:
                conflict = False
                for requirement in matched[0].told:
                    if requirement in matched[0].dropped:
                        continue
                    field,sep,asked = str(requirement).partition(':')
                    if not sep or not re.fullmatch(r'[A-Za-z]+',asked.strip()):
                        continue
                    for record in (row, _fact_block(row) or {}):
                        for k,v in record.items():
                            if (_words(k) == _words(field) and isinstance(v,str) and re.fullmatch(r'[A-Za-z]+',v)
                                    and v.casefold() != asked.strip().casefold()):
                                conflict = True
                if conflict:
                    continue
            options.append((cost, other))
        if not options:
            return ''
        options.sort()
        best, choice = options[0]
        if higher is not None:
            checked = {i for cost,i in options}
            for other, (owner, fields) in self.field_rows.items():
                if owner != scope or other == ident or other in checked:
                    continue
                if any(k in fields and fields[k] != v for k,v in wants.items()):
                    continue
                row = self.rows.get(other) or {}
                stock = row.get(self.stock_key or 'stock')
                if stock is False or type(stock) is int and stock == 0:
                    for key,value in row.items():
                        if key in (self.id_key, self.stock_key or 'stock'):
                            continue
                        label = _words(key)
                        if label in FIELD_GROUPS and isinstance(value,dict):
                            if any(isinstance(v,(dict,list)) or set(_words(k).split()) &
                                   {'stock','available','availability','quantity','inventory','units','remaining',
                                    'orderable','purchasable','buy','purchase'} for k,v in value.items()):
                                return ''
                        elif (label not in FIELD_OWNERS and label not in
                              ('title','name','description','about text','brand','price','unit price','currency')):
                            return ''
                    continue
                price = self.listed_price(other)
                if (price is None or not math.isfinite(price) or price <= best
                        or ('currency' in row) != ('currency' in self.rows[ident])
                        or any(_words(k) in ('currency','currency code') and v != unit
                               or _words(k) in ('price','unit price') and (type(v) not in (int,float) or v != price)
                               for k,v in row.items())):
                    return ''
        tied = [i for cost, i in options if cost == best]
        if len(tied) > 1:
            if (len(tied) > 8 or not re.search(r'(?:^|[.!?]\s+)(?:please )?(?:buy|choose|get|select) (?:the )?cheapest\b', self.request, re.I)
                    or re.search(r'\b(?:ties|tie|prefer|favo[u]?rite|priority|break ties|second cheapest)\b', self.request, re.I)
                    or matched[0].told or any(len(str(i)) > 64 for i in tied)):
                return ''
        amount = best * qty
        for line, count in self.cart_lines.items():
            price = self.listed_price(line)
            if price is None or self.rows.get(line, {}).get('currency', unit) != unit:
                return ''
            amount += price * count
        if not math.isfinite(amount) or amount > cap:
            return ''
        self.suggested_edits.add(scope)
        self.recheck_due = True
        if higher is not None:
            return 'No step used. Lower observed price for the named requirements. Verify all terms before choosing. Inspect ' + _dump(tied if len(tied)>1 else choice)
        reason = 'unverified' if missing else 'conflict'
        if len(tied) > 1:
            return f'No step used. Named details {reason}. Equal observed prices. Check all terms and choose separately. Inspect ' + _dump(tied)
        return f'No step used. Named details {reason}. Recheck all requirements and price before choosing. Inspect ' + _dump(choice)

    def carry_out(self, job: _Pending) -> str:
        name, args, roles = (job.name, job.args, self.roles)
        if name == roles.get('cart'):
            note = self.reconsider_edit(args)
            if note:
                return note
        reply = self.act(name, args)
        if reply is None:
            if self.dispatch_hold:
                return 'No step used. ' + self.dispatch_hold + '. Correct the cause before continuing.'
            if self.purchase_pending:
                return 'The store has not confirmed the terminal outcome. Stop here.'
            return 'No confirmed step. Stop until the store outcome is known.'
        observation = reply.get('observation')
        trimmed = job.trimmed + self.batch_learned(job, observation)
        self.recent = (self.recent + [job.mark])[-3:]
        for key, value in args.items():
            listed = value if isinstance(value, list) else [value]
            if listed and all((isinstance(x, str) and x in self.rows for x in listed)):
                self.id_args.add((name, key))
        self.absorb(observation)
        if name == roles.get('compare'):
            rows = self.records_in(observation)
            if rows:
                self.facts_from[name] = self.facts_from.get(name, False) or any((_fact_block(r) for _, r in rows))
        if name in job.readers - {roles.get('search')}:
            self.note_view(name, observation)
        plain = {tool for role, tool in roles.items() if role != 'search'}
        searching = name not in plain and (not job.ending)
        paged = ''
        if searching:
            self.judge_store(name, args, observation)
            self.tally_order(name, observation)
            paged = self.more_pages(name, args, observation) or self.change_any(name, args, observation)
            paged += self.single_stated()
        if job.fresh and (not job.ending):
            paged += self.last_page_first(name, args, observation)
        if searching:
            paged += self.shorter_search(name, args, observation)
        self.learn_roles(name, observation)
        if name == roles.get('cart'):
            self.cart_learned(name, args, observation)
        if name == roles.get('search') and self.names_code(args):
            self.code_tries.append(bool(self.records_in(observation)))
            self.codes_dead = len(self.code_tries) >= 2 and (not any(self.code_tries))
        if name == roles.get('search') and self.records_in(observation):
            self.searched = (self.searched + [dict(args)])[-8:]
        if name == roles.get('cart_view'):
            self.cart_view, self.cart_seen_at = (observation, self.step)
        buying = self.is_buy(name, args)
        refused = buying and (not reply.get('finished'))
        if buying:
            self.buys += 1
            if refused:
                self.refused_at = self.step
        text = self.show(observation) + paged + trimmed
        probe = self.take_probe()
        if probe:
            text += '\n' + probe
        if searching:
            text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation) + self.unsaid_note(name, args, observation)
        base = text
        text += self.reply_notes(job, reply, observation, refused)
        if name in job.readers:
            self.read_cache[job.mark] = (self.version, self.step, base)
        if reply.get('finished'):
            text += ' [episode finished]'
        return text

    def batch_learned(self, job: _Pending, observation: Any) -> str:
        batch = job.args.get(job.many) if job.many else None
        if not isinstance(batch, list) or len(batch) <= 1:
            return ''
        shown = _dump(observation)
        if any((str(i) in shown for i in batch)):
            self.compare_ok = max(self.compare_ok, len(batch))
            return ''
        self.compare_bad = min(self.compare_bad or 999, len(batch))
        return f'\n[Aura] The side-by-side view showed nothing for {len(batch)} listings: send at most {self.compare_room()} per call.'

    def learn_roles(self, name: str, observation: Any) -> None:
        roles = self.roles
        if not self.single_target(name) or name in (roles.get('cart'), roles.get('buy'), roles.get('refuse'), roles.get('ask')):
            return
        listing = self.ident(observation) if isinstance(observation, dict) else None
        if not listing:
            return
        self.note_facts(name, bool(_fact_block(observation)))
        if name == roles.get('open') and self.facts_from.get(name) is False:
            barred = (roles.get('cart'), roles.get('buy'), roles.get('refuse'), roles.get('ask'), roles.get('search'))
            other = next((t for t in self.schemas if t != name and self.single_target(t) and self.facts_from.get(t) is not False and t not in barred and (not self.lists_things(t))), None)
            if other:
                roles['open'] = other
        if self.facts_from.get(name) is False and name != roles.get('open') and (not roles.get('offer')):
            roles['offer'] = name
        if name == self.offer_tool():
            self.offer_seen[listing] = self.step

    def cart_learned(self, name: str, args: dict[str, Any], observation: Any) -> None:
        refused_cart = _cart_refused(observation)
        self.note_cart(name, args, observation)
        self.cart_said = _dump(observation)
        self.recent = []
        counts = [_count(v) for v in args.values() if not isinstance(v, str) and _count(v) is not None]
        if counts and not refused_cart:
            for value in args.values():
                if not isinstance(value, str) or value not in self.rows:
                    continue
                if counts[0] <= 0 and (not _in_rows(observation, value)):
                    self.dropped.add(value)
                elif counts[0] > 0:
                    self.dropped.discard(value)
        lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(lines) >= len(self.built):
            self.built = lines

    def reply_notes(self, job: _Pending, reply: dict[str, Any], observation: Any, refused: bool) -> str:
        name, args, roles = (job.name, job.args, self.roles)
        text = ''
        proof = self.evidence(observation)
        if proof:
            text += '\n' + proof
        if name == roles.get('cart') and any((_count(v) == 0 for v in args.values() if not isinstance(v, str))):
            if any((isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values())):
                text += '\n[Aura] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off.'
        self.note_sold = False
        lines = self.loose_lines(observation, refused)
        if lines:
            before = self.version
            meaning = self.take_note(lines)
            if meaning:
                text += '\n[note read] ' + meaning + '. Apply this change to your picks before checking out.'
                if self.version > before and refused and (not self.finished):
                    text += self.late_fit()
        again = refused and any((line in self.spoken(observation) for line in self.sold_lines))
        loose = self.note_sold and (refused or (not self.note_named and (not self.is_buy(name, args))))
        if (loose or again) and self.cart_ids() and (not self.finished):
            seen = self.find_sold()
            if seen:
                text += "\n[Aura re-read the cart's lines after the refusal]\n" + seen
        self.note_sold = False
        swap = self.swap_hint()
        if swap:
            text += '\n' + swap
        if refused and (not self.finished):
            approved = self.approved_note()
            if approved:
                text += '\n[Aura] ' + approved
        carting = name == roles.get('cart') and (not self.finished)
        if carting and self.bound:
            misfit = self.fit_faults()
            if misfit:
                text += '\n[Aura] These lines do not work together yet: ' + '; '.join(misfit)
        if carting:
            self.turn_carted = True
        if name in job.readers and (not job.ending) and (not self.finished):
            text += self.early_line()
        elif name != roles.get('ask') and (not job.ending) and (not self.finished):
            text += self.due_after_call()
        if not self.turn_carted and (not self.finished) and (not job.ending or not reply.get('finished')):
            text += self.change_walk()
        if self.queued:
            text += "\n[notes seen on Aura's own calls] " + ' | '.join(self.queued)
            self.queued = []
        return text

    def run(self) -> list[dict[str, Any]]:
        if not self.finished:
            self.read_request()
            self.trace.append({'kind': 'brief', 'brief': self.brief})
            if self.roles.get('buy') in self.unassigned_end and self.roles.get('refuse') in self.unassigned_end:
                self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
                return self.trace
            opening = self.view.get('opening')
            if opening is not None:
                opening = _restore(opening)
                self.absorb(opening)
                self.collect_fields(self.view.get('opening'))
            moved = '' if self.finished else self.first_moves()
            self.env.gap = self.limits.env_gap
            self.chat = [{'role': 'system', 'content': GUIDE + (SEVERAL if self.limits.several_asked else '')}, {'role': 'user', 'content': self.intro_text(opening, moved)}]
            self.work(self.limits.loop_calls, self.limits.spend_hard)
            self.end_episode()
            self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def intro_text(self, opening, moved):
        parts = ["SHOPPER'S REQUEST:\n" + self.request]
        if opening is not None:
            parts.append('\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening))
        if moved:
            parts.append('\n\nAura has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.')
        else:
            parts.append('\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.')
        return ''.join(parts) + self.aside()

    def end_episode(self):
        if self.purchase_pending:
            self.trace.append({'kind':'ending_pending'})
            return
        if self.finished:
            return
        turned = self.finish(again=True)
        if turned and not (self.finished or self.broke or self.no_credit) and self.left() > 1:
            self.chat.append({'role': 'user', 'content': '[Aura] Aura tried to end the episode and ' + turned + '\nApply what the store says, then finish.' + self.aside()})
            self.work(self.loop_calls + self.limits.again_calls, self.limits.spend_hard + self.limits.again_spend)
        if not self.finished and not self.purchase_pending:
            self.finish()

    def work(self, loop_cap: int, spend_cap: float) -> None:
        lives = self.limits.crash_turns
        while lives > 0:
            lives -= 1
            try:
                self.turns(loop_cap, spend_cap)
            except Exception as exc:
                self.trace.append({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
                self.answer_open_calls()
            else:
                return

    def answer_open_calls(self) -> None:
        at = len(self.chat) - 1
        while at >= 0 and not self.chat[at].get('tool_calls'):
            at -= 1
        if at < 0:
            return
        done = {m.get('tool_call_id') for m in self.chat[at + 1:]}
        for call in self.chat[at]['tool_calls']:
            if call['id'] in done:
                continue
            self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'The call may not have run: something went wrong on the way. Look at the state before you repeat it.'})
        note = self.aside().strip()
        if note:
            self.chat.append({'role': 'user', 'content': note})

    def turn_open(self, loop_cap: int, spend_cap: float) -> bool:
        if self.purchase_pending or self.order_cancelled or (self.order_paused is not None and self.order_paused == self.gate_key('order')):
            return False
        if self.finished or self.broke or self.left() <= 0 or self.loop_calls >= loop_cap or self.cost >= spend_cap:
            return False
        return self.clock() < self.limits.last_turn or (not self.cart_ids() and self.model_room() > self.limits.empty_room)

    def turns(self, loop_cap: int, spend_cap: float) -> None:
        idle = 0
        while self.turn_open(loop_cap, spend_cap):
            if self.ready_to_ask():
                summary = self.interview()
                if summary:
                    self.chat.append({'role': 'user', 'content': summary + self.aside()})
                continue
            self.trim()
            self.loop_calls += 1
            messages, tools = self.context()
            before_request = self.calls
            message = self.think('loop', messages, tools=tools)
            if message is None:
                self.misses += 1
                if before_request == self.calls or self.no_credit or self.calls >= self.limits.all_calls:
                    break
                if self.misses <= self.limits.miss_turns:
                    continue
                if self.clock() >= self.limits.outage_by:
                    break
                time.sleep(self.limits.brief_gap)
                continue
            calls: list[dict[str, Any]] = []
            for number, call in enumerate(message.get('tool_calls') or []):
                if isinstance(call, dict):
                    self.clean_call(call, calls, number)
            content = message.get('content')
            if not isinstance(content, str):
                content = _dump(content) if content else ''
            if calls:
                idle = 0
                if not self.shopper_first(content, calls):
                    self.answer_turn(content, calls)
                continue
            idle += 1
            self.chat.append({'role': 'assistant', 'content': content or '(no call)'})
            self.chat.append({'role': 'user', 'content': 'Call one of the tools to continue.' + self.aside()})
            if idle >= 3:
                break

    def shopper_first(self, content: str, calls: list[dict[str, Any]]) -> bool:
        committing = {self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse')} - {None}
        if self.asked or not self.roles.get('ask') or self.msgs_free() <= 0 or not any((c['function']['name'] in committing for c in calls)):
            return False
        if self.left() <= self.limits.ask_keep or self.clock() > self.limits.ask_by:
            return False
        self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
        for call in calls:
            self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'Not run (no step used): the shopper is asked first.'})
        summary = self.interview()
        self.chat.append({'role': 'user', 'content': (summary or 'The interviewer had nothing to ask.') + self.aside()})
        return True

    def clean_call(self, call, calls, number):
        fn = call.get('function') if isinstance(call.get('function'), dict) else {}
        raw = fn.get('arguments')
        if isinstance(raw, dict):
            parsed = raw
        else:
            parsed = _json_obj(raw) if isinstance(raw, str) and raw.strip() else {}
        cid = str(call.get('id') or f'k{self.loop_calls}_{number}')
        calls.append({'id': cid, 'type': 'function', 'function': {'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})}})

    def answer_turn(self, content, calls):
        self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
        self.trace.append({'kind': 'turn', 'text': content[:300], 'calls': [c['function'] for c in calls]})
        replies = self.run_calls(calls)
        last = len(replies) - 1
        for at, (cid, text) in enumerate(replies):
            self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text + (self.aside() if at == last else '')})

def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        episode = Loom(problem_data)
    except Exception as exc:
        return [{'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]}]
    try:
        episode.run()
    except Exception as exc:
        episode.trace.append({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
        try:
            if not episode.finished:
                episode.finish()
        except Exception as again:
            episode.trace.append({'kind': 'crash', 'error': f'{type(again).__name__}: {again}'[:400]})
            try:
                episode.bare_finish()
            except Exception as last:
                episode.trace.append({'kind': 'crash', 'error': f'{type(last).__name__}: {last}'[:400]})
    try:
        for ticket in list(episode.exposure):
            episode.account(ticket, ticket.body['messages'])
        episode.trace.append(episode.record())
    except Exception as exc:
        episode.trace.append({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
    return list(episode.trace)
__all__ = ['agent_main']
