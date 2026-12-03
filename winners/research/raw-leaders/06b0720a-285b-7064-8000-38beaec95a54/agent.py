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
QUIET_WORD = 4
OPEN_LATER = 2
PAGE_ATTR_CHARS = 700
PAGE_REST_CHARS = 300
NO_NAME = ('none', 'null', 'n/a', 'unknown')
ASK_TURNS = 2
MESSAGE_FIELD = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'
NOT_MESSAGE = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'
TRAIL_ROOM = 15
CRASH_TURNS = 3
OPEN_MIN_STEPS = 20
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
LIST_SIZE = 12
LIST_MIXED = 8
QUESTION_FIRST = 8
PROBE_LABELS = 3
CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to)(?:_|$)'
CAP_NOT = 'result|row|page|count|size|num|item|step'
CAP_PRICED = 'price|cost|budget|spend|money|amount'
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
EARLY_TRAILS = 3
CAP_CHANCE = 0.05
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'
LIST_MODE = 'field|filter|facet|brows|categor|list|structured'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\']{1,12}'
FLOOR = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + AMOUNT + ')\\s*$'
QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_llm_short: dict[int, ProxyClient] = {}
_env = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
GUIDE = 'You are Aura, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Aura knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.\n- Questions to the shopper are handled for you by Aura\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Aura carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Aura\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Aura adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. When the wanted value is anything but that other listing\'s value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.\n- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Aura reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Aura re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Keep your text short: what you know, then the next move.'
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. Words that only explain or restate a requirement already given (what it means, how it works, what it rules out) belong to that one must and are never a must of their own ("a cordless drill, one that runs on its own battery with no plug needed" is the one must "power source: cordless"). A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements.\n"budget": the most the shopper will pay in total as a number in the request\'s own unit, or null.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none), "duty": "total" when the step is telling the shopper the cost of the whole basket before checking out, "okay" when the shopper must okay or approve the basket before checking out (whether or not they also want its cost), else ""}; [] when the request asks for no such step. A procedure the request sets for the moment just before checkout (the shopper wants to hear what the whole basket costs first, or wants to okay the basket first) is always such a step, with "when": "order" and "messages": 1. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of those listings carry the key and example values. An unwritten preference may be on a property that no listed key names.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\nName a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item\'s three most carried keys.\n2. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item\'s listings; once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the property\'s plain name: for a listed key, all of the key\'s words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property\'s name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}, each item\'s picks in rank order'
IRONY = 'Shoppers are sometimes ironic or sarcastic: read what a reply means as an answer to the message it replies to, not its literal words, and take it literally when it plainly says what it wants.'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note. ' + IRONY
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.\nReading rules: a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole; a rule of being unlike another listing\'s value counts as met unless the records show that same value. Fit between two items of the order is judged only from a requirement in force that states it (a model, a code, a series) and from KATO\'S CODE CHECKS below: what a listing says it is meant for (a kind of chair, a room, a size, a power rating) does not make it unfit for another item unless a requirement says so. A requirement whose value comes from another listing is met unless the records show that value and the line differs from it; a value the records do not show is not a problem here (Aura\'s chain check holds the order until it is read). Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses.'
FITWORDS = 'Two kinds of listings of one store must work together: a device, and a part that is made for certain devices. Below are sample records of each kind. Find how these records say which device a part is for, and copy from them letter for letter: "device" = the few words that stand directly before a device\'s own model or series code in the device records; "part" = the few words that stand directly before the code of the device or devices a part is for in the part records. Copy only words that are in the records; give "" for a kind whose records do not state it. Return one JSON object: {"device": "...", "part": "..."}.'
FIT_SAMPLES = 5
FIT_SAMPLE_CHARS = 500
FIT_LEAD_CHARS = 40
CHECK_POINTS = 'These rules were worked out from the verdicts stores of this kind really gave on listings whose attributes leave a requirement open. Use them for every point listed underneath, and let them win wherever the earlier reading rules say something else. Points labelled "no attribute named like the property": if what is wanted is a word value and not a figure, count it as satisfied once that word appears in the title of the listing or as the value of an attribute describing the very same property (an attribute about something merely related, such as a different part, a port or a device it works with, is not enough); if what is wanted is a numeric bound, count it as satisfied solely on the strength of an attribute that clearly names that same measure and gives a number inside the bound, while figures in the title and numbers spelled out as words never satisfy it; if what is wanted is that the property should not be some value, count it as satisfied solely when the title or some attribute gives a different value for that property; when the record says nothing at all about the property it is unsatisfied; and when the category label already states the requirement, the category keeps it satisfied. Points labelled "the attribute states": the named attribute settles the matter, and the title and the remaining attributes are left aside; count the requirement as satisfied solely when the value there says the wanted value differently (as a synonym, as a short form or its spelled-out form, or as an equal quantity given with another unit), so a value that is different, broader or a mix does not satisfy it. A point that is not met is a problem; if one of the listings shown satisfies all requirements through its own attributes, give it in "better".'
POINT_LIMIT = '\\b(?:at most|at least|under|over|below|above|less|more|between|within|up to)\\b'
POINT_NOT = '\\b(?:not|no|other than|unlike)\\b'
AUDIT_RECORDS = 30
AUDIT_MORE = 150
AUDIT_NAME = 110
CHECK_FIT = "Fit between two items of the order is judged only from a requirement in force that states it (a model, a code, a series) and from KATO'S CODE CHECKS below: what a listing says it is meant for"
CHECK_FIT_UNREAD = "Fit between two items of the order is judged from a requirement in force that states it (a model, a code, a series) and from AURA'S CODE CHECKS below; where those checks say the code could not read a fit, judge that fit yourself from what the two records say they are or go with (a model reference, a series, a line naming what the part goes with or fits), and a part whose record names another model or series than the device's own is a problem. Apart from such a stated fit, what a listing says it is meant for"
READING = 'the listing\'s attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value\'s words counts, such as "deep teal" for teal, limits include the edge); a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts (a bare figure that does not say what it measures counts for nothing); a requirement the category label itself states is met by that category; the category label must match the item; a rule of being unlike another listing\'s value counts as met unless the records show that same value; out-of-stock listings and listings that break the budget do not fit.'
AUDIT = 'A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: ' + READING + '\nEach requirement in REQUIREMENTS IN FORCE ends with where it comes from. One marked [from the shopper] or [read from another listing] is firm: judge every listing by it, even where the REQUEST does not mention it. One marked [from the request] was read from the REQUEST by another model and can be wrong in only two ways: it only restates another requirement of the same item in other words, or it is a fit or match that the REQUEST asks only of other items. Set such a requirement aside only when the REQUEST\'s own words show it, and list it under "set_aside"; judge by every other requirement. The budget, stock and the rules from the request are not requirements of an item: they always apply and are never set aside.\nRecords marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.\nReturn ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement not set aside, cheapest first, at most 4]}, "set_aside": [{"item": item number, "requirement": "an item requirement set aside, as written"}], "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}'
FIT_NAMED = 'A shopper\'s request was read into the products below, each with its firm requirements. A request sometimes names, together with one product, the model, make, vehicle or device that this product is meant for ("a cover for the X5 model", "wiper blades for the Corolla"), and a reader can drop those words. For each product, give every such model, make, vehicle or device the request ties to that product when neither the product\'s name nor its requirements already hold it, as one requirement "compatible model: <the request\'s own words for it>". Never give a shop, a listing the request points at, a place, a person, a date or an amount. Return ONE JSON object and nothing else: {"add": [{"item": item number, "must": "compatible model: ..."}]}, with an empty list when nothing was dropped.'
UNMIX = 'A shopper\'s request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request\'s wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}'
TRAIL = 'A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing\'s page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement\'s chain from the requirement\'s own description, link by link, through the pages\' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).\nReturn ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing, "find": "for a link not found: search words (its shop and the values the description gives)"}], "done": true when the last link is an OPENED page that states the property\'s value itself (also when the requirement asks for a value other than or unlike that one: the page\'s value is what it is measured against), else false, "value": the property\'s value as stated on that last page; when the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or ""}]}\nA record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop\'s listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop\'s name and the description\'s values, as a few search words.\nList each chain\'s links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.'
TRAIL_ROWS = '\n\nSEARCHES THE AGENT\'S CODE RAN FOR A LINK NOT SETTLED YET (your "find" words as you gave them; where they found no row: an amount spelled as the store spells it, the shop\'s own list, or your words with one left out; below each line, every row found whose page is not opened):\n'
TRAIL_PICK = '\nWhen one of these rows is the listing meant, give its id as that link\'s "id" and the agent opens its page. When the rows do not show enough to tell, add to that link "open": [the ids of the rows that may be it, the most likely first] and the agent opens those pages. A search that found no row is not run again: give other "find" words only when no listed row can be the listing.'
GATE = "A shopping agent is about to STAGE. The shopper's request asks for the steps below along the way. Decide from the numbered RECORD of what the agent has done whether each step due before this STAGE is done for the cart as it is now. A step counts as done only when a RECORD line shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product's properties do not do a step.\nWhen a step is still missing, give the one store call that does it next: a tool from TOOLS with its arguments. A message to the shopper goes through the messaging tool: one short sentence or question about that step alone, in plain words, naming no product properties or values the step does not need. Give no call when every due step is done or when the messages or steps left cannot do the missing one. " + IRONY + '\nReturn ONE JSON object and nothing else: {"steps": [{"step": the step, "done": true or false, "lines": [the RECORD line numbers that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}'
SWAP = "A listing in a shopping agent's cart has just sold out. Find replacements for that cart line among the other listing records shown, with these reading rules: " + READING + '\nReturn ONE JSON object and nothing else: {"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line\'s item, at most 6], "reason": "one sentence"}'
LIMIT = '(?:at most|at least|up to|under|over|below|above|within|(?:less|more|fewer) than|minimum|maximum)'
FIRM = '(?:at most|at least)'
DENIED = "(?:\\b(?:no|not|never|nothing)|n't)\\s*$"
NUMBER = '\\d+(?:,\\d{3})*(?:\\.\\d+)?(?:/\\d+)?(?:[ -]?[a-z]{1,8}(?![a-z]))?'
HEARD_NOT = '\\b(?:not|no|without|other than|unlike|never)\\b'
REHEAR = "Two readings of a shopper's answer disagree, and yours settles it. Below are the first reader's instructions, the questions and answers, and under SECOND LOOK what the two readings said. Read the answers again by those instructions, weigh the doubt, and return the JSON object the instructions ask for and nothing else.\n\n"
WEIGH = 'This store gives no way to verify one of the requirements that a shopping agent drew out of a shopper\'s request: none of the opened listings of the relevant kind has a property like it or shows such a value, and searching for it turned up nothing either. Go back to the request and judge how the request itself treats this requirement. Call it firm if the request presents it as a feature of the product, something the product has to be or to have: a value, a bound, a type, a size, or, if the request says so, the thing it has to fit or is meant for. Call it not firm if its only source is the background story (the user, the place, earlier events, companion items, delivery time), a comparison or figurative wording, or a phrase whose sole role is to explain a different requirement.\nReturn ONE JSON object and nothing else: {"quote": "the exact request words it came from", "firm": true or false}'
DROPPED = 'A note to a shopping agent gives up something that was asked of a product, but no requirement in force is named after what it gives up. Say which stated words of the request the note means: a word of the product\'s name can itself state a property\'s value (in "cordless drill", "cordless" states the power source), and a wish is something the shopper would merely like.\nReturn ONE JSON object and nothing else: {"name_words": [the words of PRODUCT NAME, copied exactly, that state what the note gives up; [] when none does], "wishes": [the entries of WISHES, copied exactly, that the note gives up; [] when none]}'
SPELL = 'A store\'s search matches words as they are written. A shopping agent searched a store for a product by the value below and saw no listing that shows it. List the other ways a store may write this same value: another accepted spelling of the same word, the same words written as one word or as two, with or without a hyphen, a number with its unit joined or apart. No synonyms, no related, broader or narrower values, no translations.\nReturn ONE JSON object and nothing else: {"forms": [at most 3 strings, the likeliest first; [] when the value has no other usual way of being written]}'
TABLE = 'A shopping agent is buying several products in one order. Below is ONE of them: its requirements in force, numbered, the listings of its kind whose pages were opened, and the search rows of its kind that were not opened. Fill in a table: for every opened listing, one mark per numbered requirement.\nReading rules: ' + READING + '\nMarks, one character per requirement in the order of the numbers: "+" the record meets it by the rules; "-" the record says otherwise (what decides by the rules states something that breaks it); "?" the record does not state it (nothing that counts by the rules says it is met, and nothing says otherwise); "~" only for a requirement that hangs on which listing is bought for another product of the order, when this record meets it with some such listing and not with another (there too "+" when it meets it whichever is bought, "-" when it does not whichever is bought). Judge each requirement on its own and as it is written; the brackets say where it came from and change nothing. Whether this product works with another product of the order is not judged here, and neither are the price, the budget and the stock: the agent\'s code keeps those.\nRows not opened show a name and a price only, so they get no marks. Under "open" name the rows whose page could show a listing that meets every requirement, the most promising first, at most as many as the line above the rows says; leave out a row whose own text plainly breaks a requirement, and name none when no row is promising.\nReturn ONE JSON object and nothing else, no explanation: {"marks": {"listing id": "+-?", ...}, "open": [row ids]}'
TABLE_POINTS = CHECK_POINTS.partition(' A point that is not met')[0] + ' A point that is not met is marked "-" where an attribute or the title states another value, and "?" where the record states nothing that counts.'
TABLE_CELL = 120
PAIRS = "A shopping agent is buying several products in one order, and two of them are tied to each other: by a fit the request asks for between them, or by a requirement of one that hangs on which listing is bought for the other. Below are the request, what ties the two, candidate listings of each product (each meets the other requirements of its own product) and the pairs to judge.\nA fit between the two is judged from what the two records say they are or go with (a model reference, a series, a line naming what the part goes with or fits): a part whose record names another model or series than the device's own does not go with it; apart from such a stated fit, what a listing says it is meant for (a kind of chair, a room, a size, a power rating) does not make it unfit for the other. A requirement that hangs on the other listing is read from the two records by these rules: " + READING + '\nFor each pair say whether everything under WHAT TIES THEM holds when these two listings are bought together. A pair the records do not settle goes in neither list.\nReturn ONE JSON object and nothing else, no explanation: {"together": [[listing id, listing id], ...], "apart": [[listing id, listing id], ...]}'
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
LINK_SEARCHES = 3
LINK_ROWS = 3
LINK_FAMILIES = 12
LOOP_EFFORT = 'low'
LOOP_NONE = 'none'
AUDIT_TOKENS = 8000
AUDIT_ROOM = 45.0
HALF_TIME = 130.0
HUNT_AFTER_REFUSAL = 232.0
CONDITION = '\\b(?:unless|if|when|whenever|provided|otherwise)\\b'
POINTING = '\\b(?:pages?|listings?|carr(?:y|ies)|sells?|sold|shops?|store|points|pointed|named|names)\\b'
SAME_VALUE_MIN = 3
ENUM_ROWS = 72
STEM_PAGES = 8
HUNT_FORMS = 2
GLUE_MAX = 3
WORD_IDLE = 3
WORD_DRY = 2
FIT_DEEP = 8
EARLY_PAGES = 7
EARLY_SHARE = 5
EARLY_SHOWN = 6
CODE_PROBES = 3
CODE_PROBE_KEEP = 8
CODE_FRAME = '^(?:fits?|fitting|every|models?|series)$'
LINK_CHECKS = 3
NOTE_MIN = 20
NOTE_STOP = 'the a an of for and with from this that not to in on is are its it by or as at be has have'
NOTE_POINTING = 'refer check use go look take taken see product listing item page instead rather than different other another one which whose made sold come comes'
NOTE_ELSE = 'elsewhere'
NOTE_COUNTS = 'two three four both lowest highest'
NOTE_MARGIN = 0.5
NOTE_COVER = 0.6
HEAD_WORDS = 6
FOLLOW_STEPS = 48
FOLLOW_MIN = 30
FOLLOW_HOPS = 8
FOLLOW_KEEP = 12
FOLLOW_AHEAD = 3
FOLLOW_WORDS = 5
FIX_STEPS = 7
FIX_KEEP = 5
SHOP_STEPS = 16
SHOP_PAGES = 8
SHOP_ASKS = 3
SHOP_PROBES = 2
VIEW_CAP = 4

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
    for hit in re.finditer('\\b(?:also sold as|also known as|sold also as)\\s+([^.;]+)', text, re.I):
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
    also = [(hit.group(1).upper(), _codes(hit.group(2))) for hit in re.finditer('\\bpart\\s+(' + PART_CODE + ')\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I)]
    more = re.search('\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+(' + PART_CODE + ')', text, re.I)
    fam, named = _series_marks(text)
    return {'own': own.group(1).upper() if own else '', 'codes': codes, 'works': works, 'bars': bars, 'also': also, 'more': more.group(1).upper() if more else '', 'fam': fam, 'named': named}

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
FAIL_KEY = 'error|fail|(?<!de)fault|trouble(?!shoot)|denied|refus|invalid'

def _failed(observation: Any) -> bool:
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any((value and re.search(FAIL_KEY, str(key), re.I) for key, value in observation.items())):
        return True
    only = next(iter(observation.values()))
    return len(observation) == 1 and isinstance(only, str) and (0 < len(only) <= 40) and (' ' not in only)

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
            if found and 0 < len(name.strip()) <= BLOCK_NAME and (name.strip() not in out):
                last = name.strip()
                out[last] = _block_value(value)
            elif last:
                out[last] = f'{out[last]}; {part.strip()}'
            else:
                return None
        return out if len(out) >= 2 or (out and ':' not in last and (len(last) <= 30) and (len(bare) <= 90)) else None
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
    lines = [line.strip().strip('|').strip() for line in text.splitlines() if line.strip() and (not re.fullmatch('[\\s|:+=-]+', line))]
    if len(lines) < 2:
        return None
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
    return {k: str(v) if isinstance(v, int) and (not isinstance(v, bool)) and re.search(ID_FIELD, k, re.I) and (abs(v) >= 100) else v for k, v in record.items()}

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or not all((isinstance(r, dict) and len(r) >= RECORD_FIELDS for r in rows)) or (not all((re.search('\\d', str(k)) and ' ' not in str(k) for k in node))):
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
        node = _id_texts(_column_rows(value))
        carded = len(node) >= RECORD_FIELDS or _holds_id(node)
        keyed = {k: _keyed_rows(v) if isinstance(v, dict) else None for k, v in node.items()}
        node = {k: keyed[k] or v for k, v in node.items()}
        listing = _holds_id(node) or any((_id_like(v) for v in node.values()))
        out = {k: _restore_field(v, depth, carded, page) if not isinstance(v, str) or len(node) <= 2 else _block_text(v) if listing else v for k, v in node.items()}
        if depth <= 3:
            out = {k: _flat_block(v) if isinstance(v, dict) and any((isinstance(x, dict) for x in v.values())) and (not any((isinstance(x, list) for x in v.values()))) and isinstance(next(iter(v.values()), None), (dict, str, int, float)) and (len(node) >= RECORD_FIELDS) and (not _holds_id(v)) else v for k, v in out.items()}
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
        elif isinstance(out[first], str) and isinstance(value, str) and (not re.search(ID_FIELD, name, re.I)):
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

def _note_words(text: Any) -> set[str]:
    out = set()
    stop = NOTE_STOP.split()
    for word in re.findall('[a-z0-9]+', str(text or '').lower()):
        if word in stop:
            continue
        if len(word) > 7 and word.endswith('ness'):
            word = word[:-4]
        elif len(word) > 3 and word.endswith('s') and (not word.endswith('ss')):
            word = word[:-1]
        out.add(word[:-1] if len(word) > 4 and word.endswith('e') else word)
    return out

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
    said = [(theirs, phrase, bool(re.search(DENIED, reply[:at], re.I))) for reply in replies for theirs, phrase, other, at, _ in _limits(reply, False, FIRM) if other == amount]
    if len({theirs for theirs, _, _ in said}) != 1 or any((denied for _, _, denied in said)) or said[0][0] == word:
        return ''
    return f'{prop}:{value[:start]}{said[0][1]}{value[end:]}'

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

def _bare_need(value: Any) -> str:
    text = str(value or '')
    for source in SOURCES:
        text = re.sub(re.escape(f'[{source}]'), ' ', text, flags=re.I)
    text = re.sub('\\(the page it points at gives:[^)]*\\)', ' ', text, flags=re.I)
    return ' '.join(re.findall('[a-z0-9]+', text.lower()))

def _no_link() -> tuple[list[str], bool]:
    return ([], False)

def _link_sizes(entry: dict[str, Any]) -> tuple[int, int]:
    return (len(entry['tries']), len(entry['ids']))

def _figure_rank(digits: int, glued: bool) -> int:
    if glued or digits >= 3:
        return 0
    return 1 if digits == 2 else 3

def _word_rank(word: str, is_value: bool, is_named: bool) -> int:
    if any((c.isdigit() for c in word)):
        return 0
    if is_value:
        return 1
    return 2 if is_named else 3

class _Spend:

    def __init__(self, room: int) -> None:
        self.room = room
        self.share = 0
        self.total = 0
        self.here = 0

    def turn(self, share: int) -> None:
        self.share, self.here = (share, 0)

    def add(self, steps: int=1) -> None:
        self.total += steps
        self.here += steps

    def out(self) -> bool:
        return self.total >= self.room or self.here >= self.share

    def fits(self, steps: int, slack: int=0) -> bool:
        return self.total + steps < self.room and self.here + steps < self.share + slack

class _Mend:

    def __init__(self, need: str) -> None:
        self.about = need.partition(':')[0] if ':' in need else ''
        self.pointer = need
        self.skip: set[str] = set()
        self.at = 0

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
        value = _cut_words(value, schema['maxLength'])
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

class Runtime:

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
        self.env_gap = ENV_GAP
        self.env_spent = 0.0
        self.env_count = 0
        self.env_at = 0.0
        self.turn_secs: list[float] = []
        self.fast_turns = False
        self.fast_failed = False
        self.cut = False
        self.effort_refused = False
        self.plain_asks = False
        self.priced: dict[str, list[float]] = {}
        for part in (Request, Catalog, Search, Interview, Chains, Follow, Cart, Ending, Aura):
            part._state(self)

    def turns_in_time(self) -> float | None:
        recent = self.turn_secs[-3:]
        if not recent:
            return None
        return max(0.0, LAST_TURN - self.clock()) / max(sum(recent) / len(recent), 0.5)

    def loop_effort(self) -> str:
        if not LOOP_EFFORT or self.fast_failed:
            return LOOP_EFFORT
        room = self.turns_in_time()
        fast = room is not None and room < 2 * (len(self.unheld_items()) + len(self.refused_lines())) + 2
        if fast != self.fast_turns:
            pass
        self.fast_turns = fast
        return LOOP_NONE if fast else LOOP_EFFORT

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

    def tail(self) -> int:
        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        if self.cost <= limit and self.cost + HEAVY_ROOM <= SPEND_HARD:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= SPEND_HARD else []

    @_soft(None)
    def call_price(self, model: str, prompt: str, max_tokens: int) -> float | None:
        seen = self.priced.get(model)
        if not seen or seen[0] <= 0 or seen[3] <= 0:
            return None
        return len(prompt) * seen[1] / seen[0] + max_tokens * seen[2] / seen[3]

    @_soft(None)
    def note_price(self, model: str, messages: list[dict[str, Any]], max_tokens: int, usage: dict[str, Any]) -> None:
        parts = usage.get('cost_details') if isinstance(usage.get('cost_details'), dict) else {}
        number = lambda word: next((float(v) for k, v in parts.items() if word in str(k) and isinstance(v, (int, float)) and (not isinstance(v, bool))), None)
        read, written = (number('prompt'), number('completion'))
        chars = sum((len(m['content']) for m in messages if isinstance(m.get('content'), str)))
        if read is None or written is None or chars <= 0 or (max_tokens <= 0):
            return
        seen = self.priced.setdefault(model, [0.0, 0.0, 0.0, 0.0])
        for index, value in enumerate((chars, read, written, max_tokens)):
            seen[index] += value

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None, effort: str='') -> dict[str, Any] | None:
        for model in models:
            if self.calls >= ALL_CALLS:
                return None
            if self.model_room() < CALL_FLOOR:
                return None
            self.calls += 1
            tries = 0
            while True:
                message, status = self.call_model(model, messages, max_tokens, tools, effort)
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

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None, effort: str='') -> tuple[dict[str, Any] | None, Any]:
        self.cut = self.effort_refused = False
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
            if model == LIGHT and LOOP_EFFORT:
                body['reasoning'] = {'effort': self.loop_effort()}
        elif effort:
            body['reasoning'] = {'effort': effort}
        result = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
        data = result.data
        if tools and (body.get('reasoning') or {}).get('effort') == LOOP_NONE and (not (isinstance(data, dict) and data.get('choices'))):
            self.fast_failed = True
            body['reasoning'] = {'effort': LOOP_EFFORT}
            result = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
            data = result.data
        if isinstance(data, dict) and data.get('choices'):
            usage = data.get('usage') or {}
            if isinstance(usage.get('cost'), (int, float)):
                self.cost += float(usage['cost'])
            if not tools:
                self.note_price(model, messages, max_tokens, usage)
            message = data['choices'][0].get('message') or {}
            self.cut = data['choices'][0].get('finish_reason') == 'length' or not (message.get('content') or message.get('tool_calls'))
            if message.get('content') or message.get('tool_calls'):
                return (message, 200)
            return (None, 0)
        error = result.error or {}
        status = error.get('status')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status = _count(data['error'].get('code'))
            error = {'body': data['error'].get('message')}
        self.effort_refused = bool(effort) and (not tools) and (not (status is None or status in (402, 408, 425, 429) or (isinstance(status, int) and status >= 500)))
        return (None, status)

    def ask_json(self, prompt: str, models: list[str], max_tokens: int=1800, effort: str='') -> dict[str, Any] | None:
        messages = [{'role': 'user', 'content': prompt}]
        for model in models:
            if model == HEAVY:
                price = self.call_price(model, prompt, max_tokens)
                if price is not None and self.cost + price >= SPEND_HARD:
                    continue
            light = model == LIGHT and bool(LOOP_EFFORT)
            asked = effort if light and effort and (not (self.fast_failed if effort == LOOP_NONE else self.plain_asks)) else ''
            self.cut = self.effort_refused = False
            message = self.think(messages, [model], max_tokens, None, asked)
            if message is None and asked and self.effort_refused:
                message = self.think(messages, [model], max_tokens)
                if message is not None:
                    self.fast_failed, self.plain_asks = (self.fast_failed or asked == LOOP_NONE, self.plain_asks or asked != LOOP_NONE)
            got = _json_obj((message or {}).get('content'))
            if got is None and self.cut and light and (asked != LOOP_NONE) and (not self.fast_failed):
                self.cut = self.effort_refused = False
                message = self.think(messages, [model], max_tokens, None, LOOP_NONE)
                if message is None and self.effort_refused:
                    self.fast_failed = True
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
                seen = data.get('observation')
                self.note_read(name, args, seen)
                if name == self.facts_tool() and isinstance(seen, dict) and (not _failed(seen)) and self.ident(seen) and (not _fact_block(seen)):
                    self.factless.add((name, self.ident(seen)))
                if name in self.page_tools() and (not (isinstance(seen, dict) and seen.get('error'))) and (not _failed(seen)):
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

class Request:

    def _state(self) -> None:
        self.brief: dict[str, Any] = {}
        self.roles: dict[str, str] = {}
        self.items: list[Item] = []
        self.budget: Any = None
        self.msg_limit = 0
        self.msg_used = 0
        self.process: list[dict[str, Any]] = []
        self.reserve = 0
        self.version = 0
        self.refs: list[tuple[int, str]] = []
        self.weighed: set[tuple[int, str]] = set()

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
        while not brief and (not self.no_credit) and (self.calls < ALL_CALLS) and (self.clock() < BRIEF_BY):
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
            written = self.written_quantity(str(entry.get('name') or ''))
            if written and written != count:
                count = written
            musts = [str(m) for m in _items(entry.get('musts')) if m]
            self.items.append(Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), count, musts))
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
        self.items = merged
        self.promote_wishes(brief)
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
            if text:
                self.add_ref(number, text)
        self.unmix()
        self.fit_named()
        self.drop_conditions()
        budget = brief.get('budget')
        if isinstance(budget, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', budget):
            budget = float(budget)
        if isinstance(budget, (int, float)) and (not isinstance(budget, bool)) and (budget > 0):
            self.budget = budget
        for item in self.items:
            twice = [m for m in item.musts if self.budget is not None and self.price_limit(m) == self.budget]
            if twice:
                item.musts = [m for m in item.musts if m not in twice]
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
                self.process.append({'step': str(entry['step']).strip(), 'when': when if when in ('choose', 'order', 'end') else 'order', 'messages': max(0, _count(entry.get('messages')) or 0), 'duty': str(entry.get('duty') or '').strip().lower() if when == 'order' and str(entry.get('duty') or '').strip().lower() in ('total', 'okay') else ''})
                if self.process[-1]['duty']:
                    self.process[-1]['messages'] = 1
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['when'] in ('order', 'end') and p['messages'] and (not (p.get('duty') == 'okay' and self.msg_limit == 1))]
            self.reserve = min(max(talk), self.msg_limit) if talk else 0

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
        if moved:
            self.items[0].musts += moved
            brief['wishes'] = [w for w in _items(brief.get('wishes')) if not (isinstance(w, str) and w.strip() in moved)]

    def add_ref(self, number: int, need: str) -> None:
        if (number, need) not in self.refs and (not self.own_condition(number, need)):
            self.refs.append((number, need))

    def own_condition(self, number: int, need: str) -> bool:
        value = (need.partition(':')[2] or need).lower()
        if not re.search(CONDITION, value) or re.search(POINTING, value):
            return False
        words = lambda text: {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+', text.lower())}
        said = words(value)
        return any((words(item.name) and words(item.name) <= said for other, item in enumerate(self.items, 1) if other != number))

    def hangs_on(self, number: int, need: str) -> int:
        if not self.own_condition(number, need):
            return 0
        words = lambda text: {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+', text.lower())}
        said = words(need.partition(':')[2] or need)
        return next((other for other, item in enumerate(self.items, 1) if other != number and words(item.name) and (words(item.name) <= said)), 0)

    def source_of(self, number: int, need: str) -> str:
        if (number, need) in self.refs or need in [str(x) for x in _items(self.brief.get('lookups'))]:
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

    def drop_conditions(self) -> None:
        conds: list[tuple[int, str]] = []
        for j, item in enumerate(self.items):
            for must in item.musts:
                value = must.partition(':')[2]
                hit = re.search(CONDITION, value, re.I)
                if hit:
                    conds.append((j, value[hit.end():]))
        if not conds:
            return
        dropped = []
        for i, item in enumerate(self.items):
            keep = []
            for must in item.musts:
                prop, _, value = must.partition(':')
                said = [text for j, text in conds if j != i and _words(prop) and (_words(prop) in _words(text)) and _roots(value) - _roots(prop) & _roots(text)]
                if said and (not re.search(CONDITION, value, re.I)):
                    dropped.append((i + 1, must))
                    continue
                keep.append(must)
            item.musts = keep
        if dropped:
            pass

    def fit_named(self) -> None:
        if self.no_credit or not self.items:
            return
        held = _roots(' '.join((item.name + ' ' + ' '.join(item.musts) for item in self.items)))
        names = [_roots(item.name) for item in self.items]
        spoken = [m.group(0) for part in re.split('(?<=[.!?;])\\s+', self.request) if any((n and n & _roots(part) for n in names)) for m in re.finditer('(?<=[a-z,;] )[A-Z][a-z][A-Za-z0-9-]+', part)]
        if not [w for w in spoken if not _roots(w) & held]:
            return
        listing = '\n'.join((f'item {n}: {item.name} - requirements: ' + ('; '.join(item.musts) or 'none') for n, item in enumerate(self.items, 1)))
        got = self.ask_json(FIT_NAMED + '\n\nREQUEST:\n' + self.request + '\n\nPRODUCTS:\n' + listing, [LIGHT, HEAVY], 1200) or {}
        said = _roots(self.request)
        added = []
        for entry in _items(got.get('add')):
            if not isinstance(entry, dict):
                continue
            number = _count(entry.get('item')) or 0
            must = str(entry.get('must') or '').strip()
            value = must.partition(':')[2].strip()
            if not 1 <= number <= len(self.items) or not value or len(value.split()) > 4:
                continue
            item = self.items[number - 1]
            mine = _roots(item.name + ' ' + ' '.join(item.musts))
            if not _roots(value) or not _roots(value) <= said or _roots(value) <= mine or any((_roots(value) <= _roots(m) for _, m in self.refs)):
                continue
            item.musts.append(must)
            added.append((number, must))
        if added:
            pass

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
        if not prop.strip() or len(re.findall('[a-z0-9]+', value.lower())) < 4 or self.price_limit(need) is not None:
            return False
        if re.search('\\b(?:listing|page|shown|other than|unlike|same as)\\b', value, re.I):
            return False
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

    def untested_to_wishes(self) -> str:
        lines = []
        for number, item in enumerate(self.items, 1):
            for need in list(item.musts):
                proof = None if (number, need) in self.weighed else self.untested(number, need)
                if not proof or HEAVY not in self.judges() or self.no_credit:
                    continue
                self.weighed.add((number, need))
                keys = ', '.join(sorted(self.item_keys(number)[1]))[:600]
                got = self.ask_json(WEIGH + '\n\nREQUEST:\n' + self.request + f'\n\nPRODUCT: {item.name}\nREQUIREMENT AS READ: {need}\nATTRIBUTE KEYS OF THE {proof[0]} OPENED LISTINGS OF THAT KIND: {keys}\nSEARCHES NAMING ITS VALUE: {proof[1]}, none showed a listing of that kind', [HEAVY], 1500) or {}
                if got.get('firm') is not False:
                    continue
                item.musts = [m for m in item.musts if m != need]
                self.brief['wishes'] = list(_items(self.brief.get('wishes'))) + [need if len(self.items) == 1 else f'{need} (for the {item.name})']
                lines.append(f'"{need}" was read from the request, but none of the {proof[0]} opened {item.name} listings names such a property or states that value, no search for it showed one ({proof[1]} made), and a second reading of the request does not find it firm')
        if not lines:
            return ''
        self.version += 1
        return '[requirement set aside] ' + '; '.join(lines) + ': it is a wish now, so judge and pick the listings without it.'

    def ledger(self, sources: bool=False) -> str:
        parts = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [m + (f' (the page it points at gives: {self.ref_values[m]})' if m in self.ref_values else '') + (f' [{self.source_of(number, m)}]' if sources else '') for m in live if m not in told]
            head = f'item {number}: {item.name}' if many else f'item: {item.name}'
            if item.shelf:
                head += f' (store label: {item.shelf})'
            head += f', quantity {item.qty}'
            text = head + '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if told:
                text += "; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told)
            parts.append(text)
        for part, main in self.bound:
            parts.append(f'fit the request asks for: the {self.items[part - 1].name} (item {part}) must work with the {self.items[main - 1].name} (item {main}) that is bought')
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
        for entry in self.process:
            when = {'choose': 'before choosing', 'order': 'at the order (Aura does it when you check out)', 'end': 'at an ending without a purchase (Aura does it then)'}[entry['when']]
            parts.append(f"step the request asks for, {when}: {entry['step']}")
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.roles.get('offer')):
            bare = sorted((t for t in self.page_tools() | {self.roles.get('offer') or ''} if t and self.facts_from.get(t) is False))
            pages = sorted((t for t in self.page_tools() if t != facts))
            parts.append(f'listing attributes come from {facts}' + (f"; {', '.join(bare)} show none" if bare else '') + (f"; a listing's page (what a chain of pages or a page check means) is shown by {' or '.join(pages)}" if pages else ''))
        return '\n'.join(('- ' + p for p in parts))

    def status(self) -> str:
        aside = self.untested_to_wishes()
        left = self.left()
        text = f'[Aura] step {self.step} of {self.max_steps} used, {left} left.'
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (left <= len(self.items) + 5 and self.buys == 0):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and (not self.cart_touched) and (self.step >= self.max_steps // 2):
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        short = self.unheld_items() if HALF_TIME <= self.clock() < WIND_DOWN and self.buys == 0 and (left > self.tail() + 1) else []
        if short:
            names = ', '.join((f'item {n} ({self.items[n - 1].name})' if len(self.items) > 1 else self.items[n - 1].name for n in short))
            text += f' Half the time is used and {names} still has no cart line: cart the best fitting listing you have read for each now, then improve the picks only while time remains (an order missing an item earns nothing, and neither does running out of time).'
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
        if aside:
            text += '\n' + aside
        text += '\n[ledger]\n' + self.ledger()
        return text

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        return out

class Catalog:

    def _state(self) -> None:
        self.rows_rev = 0
        self.key_memo: dict[str, tuple[int, Any]] = {}
        self.rows: dict[str, dict[str, Any]] = {}
        self.full: dict[str, dict[str, Any]] = {}
        self.seen_order: list[str] = []
        self.heard: set[str] = set()
        self.notes: list[str] = []
        self.note_named = False
        self.unavailable: set[str] = set()
        self.sold_lines: set[str] = set()
        self.adopted: dict[str, int] = {}
        self.factless: set[tuple[str, str]] = set()
        self.id_key: str | None = None
        self.facts_from: dict[str, bool] = {}
        self.queued: list[str] = []
        self.opened: set[str] = set()
        self.views: dict[str, set[str]] = {}
        self.owners_seen: dict[tuple[str, int], int] = {}
        self.compare_ok = 0
        self.compare_bad = 0
        self.tool_keys: dict[str, set[str]] = {}
        self.view_keys: dict[str, tuple[int, set[str]]] = {}
        self.shapes: dict[str, dict[str, Any] | None] = {}
        self.price_key: str | None = None
        self.stock_key: str | None = None
        self.read_calls: dict[str, Any] = {}
        self.read_args: dict[str, tuple[str, dict[str, Any]]] = {}
        self.read_at: dict[str, tuple[int, int]] = {}
        self.row_keys: set[str] = set()
        self.bare_pages: dict[str, int] = {}
        self.page_args: dict[str, str] = {}
        self.page_queries: dict[str, set[str]] = {}
        self.page_steps: dict[str, tuple[str, str, int, int, bool, int]] = {}
        self.jump_bad: set[str] = set()

    def row_ids(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in {self.roles.get(job) for job in ('open', 'offer', 'compare', 'cart')} or not self.rows:
            return args
        title = self.title_key()
        if not title:
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def known(value: Any, key: str) -> Any:
            if not isinstance(value, str) or value.strip() in self.rows or (not 3 <= len(value.strip()) <= 30) or (not re.search('\\d', value)) or ('enum' in (props.get(key) or {})):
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
            listed = sum((1 for v in values if v.strip().lower() in known)) / len(values)
            mean = sum((len(v) for v in values)) / len(values)
            score = (-listed, len(values), -present[key], -mean)
            if best is None or score < best[0]:
                best = (score, key)
        self.key_memo['category'] = (self.rows_rev, best[1] if best else None)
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
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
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
            reply = self.act(tool, args)
            spent += 1
            if reply is None:
                return (spent, False)
            seen = reply.get('observation')
            self.observe(tool, seen)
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
        while side and many and (self.compare_facts() is True) and (len(wanted) >= 2) and (self.left() > keep) and (not self.finished) and (not self.rushed()):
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
            pass
        return texts

    def title_key(self) -> str | None:
        memo = self.key_memo.get('title')
        if memo and memo[0] == self.rows_rev:
            return memo[1]
        cat_key = self.category_key()
        totals: dict[str, list[Any]] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if key != cat_key and isinstance(value, str) and (len(value) <= TITLE_CHARS):
                    slot = totals.setdefault(key, [0, 0, 0, set()])
                    slot[0] += len(value.split())
                    slot[1] += 1
                    slot[2] += len(value)
                    slot[3].add(value)
        kept = [(slot[2] / slot[1], key, len(slot[3])) for key, slot in totals.items() if slot[1] * 5 >= len(self.rows) * 4 and slot[0] >= slot[1] * 2 and (len(slot[3]) * 2 >= slot[1])]
        most = max((distinct for _, _, distinct in kept), default=0)
        ranked = [(mean, key) for mean, key, distinct in kept if distinct * 10 >= most * 9]
        self.key_memo['title'] = (self.rows_rev, min(ranked)[1] if ranked else None)
        return self.key_memo['title'][1]

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        kept: dict[str, Any] = {}
        for key, value in sorted(args.items()):
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            first = value in (spec.get('minimum'), spec.get('default')) or (value == 1 and key == self.page_args.get(name) and (spec.get('minimum') is None) and (spec.get('default') is None))
            if isinstance(value, int) and (not isinstance(value, bool)) and first:
                continue
            kept[key] = ' '.join(value.lower().split()) if isinstance(value, str) else value
        return name + _dump(kept)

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

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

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
        self.owners_seen[label, len(self.items)] = best
        return best

    def owns(self, item: Item, label: str) -> bool:
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or ''))

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or '')) and _fact_block(record)))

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
            self.budget = budget
            changed.append(f'budget now {budget}')
        added: set[str] = set()
        drops = [e for e in _items(got.get('drop')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        adds = [e for e in _items(got.get('add')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        for entry in drops:
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            item = self.items[number - 1]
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
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any((c.startswith('budget now') for c in changed))):
            self.wider_held = False
            self.cheaper_marks = set()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    @_soft('')
    def dropped_words(self, number: int, target: str, lines: list[str]) -> str:
        item = self.items[number - 1]
        words = item.name.split()
        wishes = [w for w in _items(self.brief.get('wishes')) if isinstance(w, str) and w.strip()]
        if len(words) < 2 and (not wishes):
            return ''
        prompt = DROPPED + '\n\nTHE NOTE:\n' + '\n'.join(lines) + f'\n\nWHAT THE NOTE READER TOOK AS GIVEN UP: {target}\nPRODUCT NAME' + (f' (item {number})' if len(self.items) > 1 else '') + f': {item.name}\nWISHES:\n' + ('\n'.join((f'- {w}' for w in wishes)) or '(none)')
        got = self.ask_json(prompt, [LIGHT, SPARE], 2500) or {}
        named = {str(w).strip().lower() for w in _items(got.get('name_words')) if isinstance(w, str)}
        gone = [w for w in words if w.lower() in named]
        rest = [w for w in words if w.lower() not in named]
        out = []
        if gone and re.search('[a-z0-9]', ' '.join(rest), re.I):
            item.name = ' '.join(rest)
            out.append(f'''"{' '.join(gone)}" no longer holds for ''' + (f'item {number}' if len(self.items) > 1 else 'the item') + f': any {item.name} will do on that point')
        given = [w for w in wishes if w.strip() in {str(x).strip() for x in _items(got.get('wishes'))}]
        if given:
            self.brief['wishes'] = [w for w in _items(self.brief.get('wishes')) if w not in given]
            out.append('dropped the wish ' + '; '.join(given))
        return '; '.join(out)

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

    def record_of(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident)
        return _dump(_clip(record, 400))[:3000] if record else '(no record seen)'

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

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
        if self.compare_bad:
            room = max(2, min(self.compare_bad - 1, max(self.compare_ok, 2)))
            return min(room, spec['maxItems']) if isinstance(spec.get('maxItems'), int) else room
        if isinstance(spec.get('maxItems'), int):
            return spec['maxItems']
        if self.compare_bad:
            return max(2, min(self.compare_bad - 1, max(self.compare_ok, 2)))
        return max(4, self.compare_ok)

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if cat_key and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    def part_shelves(self) -> None:
        cat_key = self.category_key()
        labels = sorted({str(row.get(cat_key) or '').strip() for row in self.rows.values()} - {''}) if cat_key else []
        moved = False
        for item in self.items:
            name = _roots(item.name)
            if not name or not item.shelf.strip() or (not any((other is not item and _words(other.shelf) == _words(item.shelf) for other in self.items))):
                continue
            if any((other is not item and _roots(other.name) == name for other in self.items)):
                continue
            own = [label for label in labels if _roots(label) == name and _words(label) != _words(item.shelf)]
            if len(own) == 1 and (not any((_words(other.shelf) == _words(own[0]) for other in self.items))):
                item.shelf = own[0]
                moved = True
        if moved:
            self.owners_seen = {}
            self.fit_cached = None

class Search:

    def _state(self) -> None:
        self.shelf_told: set[str] = set()
        self.shelf_browsed: set[int] = set()
        self.values_searched: set[int] = set()
        self.shelf_linked: dict[str, Any] = {}
        self.top_opened: set[str] = set()
        self.walked: set[str] = set()
        self.claim_rows: set[str] = set()
        self.claim_told: set[str] = set()
        self.unsaid_sent: set[str] = set()
        self.pages_read = 0
        self.cheaper_marks: set[str] = set()
        self.wider_held = False
        self.paged_obs: list[Any] = []
        self.searched: list[dict[str, Any]] = []
        self.hunts = 0
        self.value_rows: set[str] = set()
        self.hunt_stem: dict[tuple[int, tuple[str, ...]], str] = {}
        self.hunt_no_noun: set[int] = set()
        self.code_tries: list[bool] = []
        self.codes_dead = False
        self.fit_hunted = False
        self.hunt_mark = ''
        self.hunt_tried: dict[int, set[str]] = {}
        self.dead_codes: set[str] = set()
        self.shelf_memo: tuple[Any, set[str]] | None = None
        self.chain_searched: set[str] = set()
        self.forms_asked: dict[str, list[str]] = {}
        self.form_rows: set[str] = set()
        self.need_seen: dict[int, tuple[str, frozenset[str]]] = {}
        self.code_probed: set[str] = set()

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
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = -(-(count - shown) // shown)
        if pages > 2 and self.pages_read + 2 <= AUTO_PAGES and (self.left() - self.tail() - 2 >= 12):
            pages = 2
        if pages > 2 or self.pages_read + pages > AUTO_PAGES or self.left() - self.tail() - pages < 12:
            return f"\n[Aura] This search matched {count} listings and showed {shown}, in no price order. The pick counts every fitting listing: search with narrower words (the requirement's value) or page on with {param}={_dump(value)}."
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
        rest = f"\n[Aura] {count} listings matched and Aura has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None and texts else ''
        return '\n[Aura read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest if texts else ''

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
        modes = {k: v for k, v in args.items() if isinstance(v, str) and isinstance((props.get(k) or {}).get('enum'), list)}
        others = {k: [o for o in props[k]['enum'] if o != v] for k, v in modes.items()}
        hint = '; list the category with ' + ', '.join((f'{k}={_dump(o[0])}' for k, o in others.items() if o)) + f' and the same {caps[0]} to see only cheaper listings' if any(others.values()) else ''
        return f'\n[Aura] This search did not apply {caps[0]}={cap:g}: {len(over)} of its rows cost more{hint}.'

    def stated_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if len(self.items) != 1 or 1 in self.values_searched or self.finished or _failed(observation):
            return ''
        plan = self.value_template()
        rows = [i for i, _ in self.records_in(observation)]
        if not plan or not rows or len(rows) < 3:
            return ''
        tool, base, field = plan
        browse = self.browse_plan(tool)
        if name != tool and (not browse or name != browse[0]):
            return ''
        if name == tool and rows == sorted(rows):
            self.values_searched.add(1)
            return ''
        item = self.items[0]
        pointed = [need for _, need in self.refs]
        wanted = [m.split(':', 1)[1].strip() for m in item.musts + item.told if ':' in m and m not in pointed]
        wanted = [w for w in wanted if w and len(w.split()) <= 3 and (not re.search(OPEN_NOT, w, re.I)) and (w.lower() not in self.dead_codes)]
        said = ' '.join((v for v in args.values() if isinstance(v, str))).lower()
        if not wanted or all((_roots(w) <= _roots(said) for w in wanted)):
            return ''
        if self.left() <= self.tail() + 8 or self.clock() > LATE_BY or self.rushed():
            return ''
        self.values_searched.add(1)
        noun = item.name
        query = ' '.join(wanted[:2] + [noun])
        if len(query) > 60 or len(noun.split()) > 3:
            query = self.fit_query(tool, field, wanted[:2] + [noun], wanted[:2]) or query
        faults: list[str] = []
        call = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults or self.call_mark(tool, call) == self.call_mark(name, args):
            return ''
        reply = self.act(tool, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(tool, seen)
        found = [i for i, _ in self.records_in(seen)]
        if found:
            self.searched = (self.searched + [dict(call)])[-8:]
        ranked = bool(found) and found != sorted(found)
        read = 0
        if ranked and self.left() > self.tail() + 8:
            read, _ = self.read_on(tool, call, seen, lambda spent: spent < 1 and (not self.rushed()))
        more = [i for i in self.seen_order if i not in found and i not in rows and (self.item_number(i) == 1)][-10:] if read else []
        text = f'\n[Aura] searched the stated values with {tool} {_dump(call)} (one step): ' + self.show(seen)
        if more:
            text += f'\n[Aura] read {read} more page of it: ' + ', '.join(more)
        return text

    def browse_plan(self, words_tool: str) -> tuple[str, dict[str, Any], str, str | None] | None:
        plan = self.cap_template()
        if plan:
            return plan
        busy = {v for k, v in self.roles.items() if isinstance(v, str) and k != 'search'}
        for tool, schema in self.schemas.items():
            if tool == words_tool or tool in busy:
                continue
            props = (schema or {}).get('properties') or {}
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and re.search(SHELF_ARG, _snake(k), re.I)]
            if len(shelves) == 1:
                caps = self.cap_keys(tool)
                return (tool, {}, shelves[0], caps[0] if len(caps) == 1 else None)
        return None

    def shelf_link(self, query: str, words_tool: str) -> tuple[list[str], int | None, bool] | None:
        shop = self.link_shop(query, query, set())
        plan = self.browse_plan(words_tool)
        if not shop or not plan:
            return None
        tool, base, shelf, _ = plan
        if tool == words_tool:
            return None
        cat_key = self.category_key()
        labels = {str(r.get(cat_key)).strip() for r in self.rows.values() if cat_key and str(r.get(cat_key) or '').strip()}
        named = [label for label in labels if _roots(label) and _roots(label) <= _roots(query)]
        label = max(named, key=lambda label: (len(_roots(label)), label)) if named else ''
        mark = shop.lower() + '|' + label.lower()
        if mark in self.shelf_linked:
            return self.shelf_linked[mark]
        schema = self.schemas.get(tool) or {}
        props = schema.get('properties') or {}
        turn = {self.page_args.get(tool), (self.shapes.get(tool) or {}).get('next_arg')}
        free = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and (k != shelf) and (k not in turn) and (k not in base) and (not re.search(QUERY_WORDS, _snake(k), re.I))]
        if not free:
            return None
        held = self.shop_named(query, set())
        near = _roots(held[0]) if held else set()
        key = max(free, key=lambda k: (bool(_roots(k + ' ' + str(props[k].get('description') or '')) & near), props[k].get('maxLength') or 0, k))
        call: dict[str, Any] = {**base, key: shop}
        if label:
            call[shelf] = label
        for need in schema.get('required') or []:
            if need not in call:
                call[need] = _filler(props.get(need) or {})
        faults: list[str] = []
        call = _shape(call, schema, 'args', faults)
        self.shelf_linked[mark] = None
        if faults or self.left() <= self.tail() + 4 or self.rushed():
            return None
        reply = self.act(tool, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        first = [i for i, _ in self.records_in(seen)]
        mine = [i for i in first if any((v.lower() == shop.lower() for _, v in self.name_fields(i)))]
        if not mine or len(mine) * 2 < len(first):
            return None
        self.read_on(tool, call, seen, lambda spent: spent < 3 and (not self.rushed()))
        ids, whole = self.pages_seen(tool, call, seen)
        page = self.paging(tool, seen)
        self.shelf_linked[mark] = (ids, page[0] if page else None, whole)
        return self.shelf_linked[mark]

    def top_open(self, query: str, first: list[str]) -> None:
        shop = self.link_shop(query, query, set())
        top = (first or [''])[0]
        if not shop or not top or first == sorted(first) or (top in self.full) or (top in self.top_opened) or (shop.lower() in self.request.lower()):
            return
        if not any((v.lower() == shop.lower() for _, v in self.name_fields(top))) or self.left() <= self.tail() + 6 or self.rushed():
            return
        self.top_opened.add(top)
        opened = self.fill_facts([top], self.tail() + 4)

    def shelf_browse(self, name: str, args: dict[str, Any], observation: Any) -> str:
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        words_tool = str(told.get('tool') or self.roles.get('search') or '')
        if name != words_tool or self.finished or _failed(observation):
            return ''
        query = ' '.join((v for k, v in args.items() if isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I)))
        if not query.strip():
            return ''
        if len(self.items) == 1:
            number = 1
        else:
            scores = [len(_roots(query) & (_roots(item.name) | _roots(item.shelf or ''))) for item in self.items]
            number = scores.index(max(scores)) + 1 if max(scores, default=0) > 0 and scores.count(max(scores)) == 1 else 0
        if not number or number in self.shelf_browsed:
            return ''
        item = self.items[number - 1]
        rows = self.records_in(observation)
        cat_key = self.category_key()
        labelled = [r for _, r in rows if cat_key and str(r.get(cat_key) or '').strip()]
        own = sum((1 for r in labelled if self.owns(item, str(r.get(cat_key)).strip()))) if labelled else len(rows)
        if own >= 3 and 2 * own >= len(rows):
            return ''
        plan = self.browse_plan(words_tool)
        if not plan or self.left() <= self.tail() + 6 or self.clock() > LATE_BY or self.rushed():
            return ''
        tool, base, shelf, cap = plan
        label = self.home_label(number) or (item.shelf or '').strip() or item.name
        label = next((str(r.get(cat_key)).strip() for r in list(self.full.values()) + list(self.rows.values()) if cat_key and _words(str(r.get(cat_key) or '')) == _words(label)), label)
        call: dict[str, Any] = {**base, shelf: label}
        budget = self.brief.get('budget')
        if cap and isinstance(budget, (int, float)) and (not isinstance(budget, bool)) and (budget > 0) and (len(self.items) == 1 or self.brief.get('budget_scope') == 'each'):
            call[cap] = int(budget) if float(budget).is_integer() else budget
        schema = self.schemas.get(tool) or {}
        for key in schema.get('required') or []:
            if key not in call:
                call[key] = _filler((schema.get('properties') or {}).get(key) or {})
        faults: list[str] = []
        call = _shape(call, schema, 'args', faults)
        if faults or self.call_mark(tool, call) == self.call_mark(name, args):
            return ''
        self.shelf_browsed.add(number)
        reply = self.act(tool, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(tool, seen)
        found = self.records_in(seen)
        if found:
            self.searched = (self.searched + [dict(call)])[-8:]
        return f'\n[Aura] This word search was weak for {item.name}: only {own} of its {len(rows)} rows are of that category. Aura listed the category with {tool} {_dump(call)} (one step): ' + self.show(seen)

    def shelf_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        cat_key = self.category_key()
        shelves = [(k, v.strip()) for k, v in args.items() if isinstance(v, str) and v.strip() and re.search(SHELF_ARG, k, re.I)]
        rows = self.records_in(observation)
        if not cat_key or not shelves or name in self.shelf_told or (len(rows) < 3):
            return ''
        key, value = shelves[0]
        other = [str(row.get(cat_key)).strip() for _, row in rows if str(row.get(cat_key) or '').strip() and _spelled(str(row.get(cat_key))) != _spelled(value)]
        if 2 * len(other) <= len(rows):
            return ''
        self.shelf_told.add(name)
        return f"\n[Aura] This search did not keep to {key}={_dump(value)}: {len(other)} of its {len(rows)} rows carry another label ({', '.join(sorted(set(other))[:3])}). Sent with words, the store does not narrow by it: put the item's own words into the search text to keep to the item."

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ''
        return '\n[Aura] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' for p, i in sorted(rows)[:6]))

    def wider_hold(self) -> str:
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < 14 + 2 * len(self.items):
            return ''
        self.wider_held = True
        lines = [f'{i} at {self.price_of(i):g}' for i in self.cart_ids() if self.price_of(i) is not None]
        return f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. Searches may read only part of a listing, so a requirement's value finds only some of the fitting listings, and rows come in no price order. Before checking out, run a few more searches for each item under other names for the product (its plain one-word name, synonyms, words from fitting titles you have seen) and look only at buyable rows priced below the cart's line" + (f" ({'; '.join(lines)})" if lines else '') + '; read the attributes of the cheapest such rows, swap in any that fits, then check out.'

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool)
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and re.search(SHELF_ARG, _snake(k), re.I)]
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
                    pick = next((a[key] for a in reversed(self.searched) if shelves[0] in a and key in a and (not any((k != shelves[0] and (not (isinstance(props.get(k), dict) and 'enum' in props[k])) and isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())))), None)
                    named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
                    worded = {a[key] for a in self.searched if key in a and any((isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items()))}
                    unworded = [o for o in options if o not in worded]
                    pick = pick if pick is not None else named[0] if len(named) == 1 else unworded[0] if single and worded and (len(unworded) == 1) else None
                    if pick is None and single and (len(options) == 2):
                        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
                        words_mode = (told.get('args') or {}).get(key) if isinstance(told.get('args'), dict) and told.get('tool') in (None, tool) else None
                        pick = next((o for o in options if o != words_mode), None) if words_mode in options else None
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
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and (not re.search(CAP_NOT, k, re.I)) and (not re.search(CAP_LOW, _snake(k), re.I))]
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
        turns = {self.page_args.get(tool), (self.shapes.get(tool) or {}).get('next_arg')}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and (k not in turns)]
        told = CAP_ARG + '|' + CAP_LOW
        unsaid = [k for k in numbers if not str(props[k].get('description') or '').strip() and (not re.search(CAP_NOT + '|' + CAP_PRICED, k, re.I)) and (not re.search(told, _snake(k), re.I))]
        shown = self.cap_modes(tool)
        failed = {key for (key, _), ok in shown.items() if not ok} - {key for (key, _), ok in shown.items() if ok}
        return [k for k in unsaid if k not in failed] if len(unsaid) == 1 else []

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
                if key not in props or isinstance(value, bool) or (not isinstance(value, (int, float))):
                    continue
                pool = [p for label in labels for p in prices.get(label, [])]
                if max(shown) > value:
                    out[key, mode] = False
                elif out.get((key, mode)) is not False and pool and ((sum((p <= value for p in pool)) / len(pool)) ** len(rows) < CAP_CHANCE):
                    out[key, mode] = True
        return out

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
        for cover in sets.values():
            cover.reach = reach.get(cover.tool, 0)
            if cover.cap is not None:
                shown = {i for c in sets.values() if c.cap is not None and c.tool == cover.tool and (c.plain == cover.plain) for i in c.ids}
                cover.known = max(cover.known, sum((1 for i in shown if (self.price_of(i) if self.price_of(i) is not None else cover.cap + 1) <= cover.cap)))
        return list(sets.values())

    def reach_rows(self, tool: str, nexts: list[Any], size: int) -> int:
        shape = self.shapes.get(tool) or {}
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(shape.get('next_arg') or '') or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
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
        top = int(price) - 1 if float(price).is_integer() else int(price)
        mine = self.call_mark(tool, {**base, shelf: label})
        same = [c for c in self.coverage() if c.tool == tool and c.plain == mine]
        works = any((c.ids for c in same))
        return any((c.cap is not None and c.cap >= top and c.whole() and (c.count or works) for c in same))

    def claim_sets(self, number: int, learn: set[str] | None=None, buying: bool | None=None) -> list[_Cover]:
        cat_key = self.category_key()
        lines = [i for i in self.cart_ids() if self.item_number(i) == number and (self.held_units(i) or 0) > 0] if buying is not False else []
        if lines and self.brief.get('pick') != 'cheapest':
            return []
        read = {str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() for i in lines} if lines and all((self.below_read(i) for i in lines)) else set()
        left = [c for c in self.coverage(learn) if number in c.items and c.unread() > 0 and (not read or c.labels[number] - read)]
        return sorted(left, key=lambda c: (c.unread(), c.step))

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
        return bool(offered & {self.facts_tool(), self.roles.get('open'), self.roles.get('offer'), self.roles.get('compare')} - {None})

    def row_name(self, ident: str, title: str | None) -> str:
        name = str((self.rows.get(ident) or {}).get(title) or '').strip() if title else ''
        return f' ({name[:60]})' if name else ''

    def wanted_words(self, number: int) -> set[str]:
        return {w for value, _ in self.value_words(number) for w in _value_tokens(value)} if number else set()

    def need_tick(self) -> None:
        opened = frozenset(set(self.full) | set(self.opened))
        for number, item in enumerate(self.items, 1):
            needs = [need for n, need in self.needs_now() if n == number]
            given = [self.ref_values[need] for need in needs if self.ref_values.get(need)]
            mark = _dump([needs, given])
            if number not in self.need_seen:
                self.need_seen[number] = (mark, opened if item.told or item.dropped or given else frozenset())
            elif self.need_seen[number][0] != mark:
                self.need_seen[number] = (mark, opened)

    def no_candidate(self) -> list[int]:
        self.need_tick()
        judged = self.audit_mark is not None and self.audit_mark == self.state_mark()
        opened = set(self.full) | set(self.opened)
        return [n for n in self.unpicked() if judged or not any((self.item_number(i) == n for i in opened - self.need_seen[n][1]))]

    def unpicked(self) -> list[int]:
        held = {self.item_number(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        named = {_item_number(k) for k, ids in self.lead_items.items() if ids}
        return [n for n in range(1, len(self.items) + 1) if n not in held and n not in named]

    def read_set(self, cover: _Cover, room: int) -> int:
        spent = 0
        args = cover.next
        walked: set[str] = set()
        while args and spent < room and (not self.finished):
            mark = self.call_mark(cover.tool, args)
            if mark in walked:
                break
            walked.add(mark)
            seen = self.read_calls.get(mark)
            if seen is None:
                reply = self.act(cover.tool, args)
                spent += 1
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(cover.tool, seen)
            args = self.next_page(cover.tool, args, seen)
        return spent

    @_soft(0)
    def unread_pages(self, numbers: list[int], room: int, buying: bool | None=None) -> int:
        spent = 0
        had = set(self.rows)
        tried: set[str] = set()
        learn = {w for number in numbers for w in self.wanted_words(number)}
        bare = set(self.no_candidate()) if buying is False else set()
        while spent < room and (not self.finished):
            sets = [(number not in bare, c) for number in numbers for c in self.claim_sets(number, learn, buying) if c.next is not None and c.mark not in tried]
            if not sets:
                break
            cover = min(sets, key=lambda s: (s[0], s[1].unread(), s[1].step))[1]
            tried.add(cover.mark)
            spent += self.read_set(cover, room - spent)
        self.claim_rows.update((i for i in self.rows if i not in had))
        if spent:
            pass
        return spent

    @_soft(0)
    def list_below(self, cart: list[str], room: int | None=None) -> int:
        plan = self.cap_template()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return 0
        tool, base, shelf, cap = plan
        lines = [(line, price, str((self.rows.get(line) or {}).get(cat_key) or '')) for line in cart for price in [self.price_of(line)] if price is not None and price >= 2]
        lines = [entry for entry in lines if entry[2]]
        had = set(self.rows)
        spent = 0
        for at, (line, price, label) in enumerate(lines):
            share = (self.read_room() if room is None else room - spent) // (len(lines) - at)
            spent += self.walk_below(tool, {**base, shelf: label}, cap, share, line, price)
        self.claim_rows.update((i for i in self.rows if i not in had))
        return spent

    def walk_below(self, tool: str, listing: dict[str, Any], cap: str, room: int, line: str, price: float) -> int:
        cat_key = self.category_key()
        shelf = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
        need = int(price) - 1 if float(price).is_integer() else int(price)
        top = need + 1
        mine = self.call_mark(tool, listing)
        spent = 0
        tried: set[int] = set()
        while spent < room and (not self.finished) and (not self.rushed()):
            ledger = self.coverage()
            sets = {c.cap: c for c in ledger if c.tool == tool and c.cap is not None and (c.plain == mine)}
            done = max((limit for limit, c in sets.items() if c.whole()), default=None)
            if done is not None and done >= need:
                break
            if not any((need <= limit <= top for limit in sets)):
                limit = top
            else:
                above = min((limit for limit, c in sets.items() if not c.whole() and limit <= top and (done is None or limit > done)))
                cover = sets[above]
                prices = [self.price_of(i) for i in cover.ids]
                ordered = len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))
                if cover.next is not None and (ordered or (cover.pages_left() <= room - spent and (not cover.reach or (cover.count or 0) <= cover.reach))):
                    took = self.read_set(cover, 1 if ordered else room - spent)
                    spent += took
                    if not took:
                        break
                    continue
                floor = done if done is not None else min((p for i, row in self.rows.items() if str(row.get(cat_key) or '').strip().lower() == shelf for p in [self.price_of(i)] if p is not None), default=None)
                if floor is None:
                    break
                limit = int((floor + above) // 2)
                if limit >= above or (done is not None and limit <= done) or limit in sets:
                    break
            if limit < 1 or limit in tried:
                break
            tried.add(limit)
            faults: list[str] = []
            args = _shape({**listing, cap: limit}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            spent += 1
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            rows = self.records_in(seen)
            if any(((self.price_of(i) or 0) > limit for i, _ in rows)):
                break
            if rows and (not self.paging(tool, seen)) or (not rows and limit == top):
                break
        return spent

    @_soft('')
    def first_lines(self) -> str:
        cat_key = self.category_key()
        if self.brief.get('pick') != 'cheapest' or not cat_key or (not self.cap_template()):
            return ''
        before = len(self.walked)
        new = []
        for line in self.cart_ids():
            label = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if label and label not in self.walked and (self.price_of(line) is not None):
                self.walked.add(label)
                new.append(line)
        if not new:
            return ''
        self.list_below(new, self.read_room() * len(new) // max(len(new), len(self.items) - before))
        return self.below_cart(True)

    def cheaper_rows(self, skip: Any=()) -> list[str]:
        if self.brief.get('pick') != 'cheapest':
            return []
        mark = self.cart_mark() + f'#{self.version}' + (_dump(sorted(skip)) if skip else '')
        cat_key = self.category_key()
        if mark in self.cheaper_marks or not cat_key:
            return []
        self.cheaper_marks.add(mark)
        cart = [i for i in self.cart_ids() if i not in skip]
        room = self.read_room()
        room -= self.list_below(cart, room)
        self.unread_pages(sorted({self.item_number(line) for line in cart} - {0}), room)
        picks: list[str] = []
        room = self.compare_room() if self.compare_facts() is True else 0
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and (str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind) and ((self.price_of(i) if self.price_of(i) is not None else float('inf')) < price)]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            wanted = self.wanted_words(self.item_number(line))
            pool.sort(key=lambda i: -len(wanted & _text_words(_dump(self.rows.get(i) or {}))))
            pool = self.without_misfits(pool, self.item_number(line))
            lowest = [i for i in pool if i in self.value_rows][:1]
            pool = lowest + [i for i in pool if i not in lowest]
            picks += [i for i in pool[:room or 2] if i not in picks]
        return self.fill_facts(picks[:room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart)))], self.finish_keep())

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
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower() if cat_key else ''
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and (str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind) and ((self.price_of(i) if self.price_of(i) is not None else float('inf')) < price)]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            number = self.item_number(line)
            pool = [i for i in pool if self.text_fit(i, number) is not False]
            if not fresh:
                lines += [f'{i} at {self.price_of(i):g}' for i in pool[:CHEAPER_SHOWN]]
                continue
            new = [i for i in pool if i in self.claim_rows and i not in self.claim_told]
            wanted = self.wanted_words(number)
            new.sort(key=lambda i: -len(wanted & _text_words(_dump(self.rows.get(i) or {}))))
            self.claim_told.update(new)
            if new:
                shown = '; '.join((f'{i} at {self.price_of(i):g}' + self.row_name(i, title) for i in new[:room]))
                lines.append(f'{len(new)} listings cost less than the cart line {line} ({price:g}) and are not opened' + (f', the first {room} of them' if len(new) > room else '') + ': ' + shown)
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
            new = [i for i in self.seen_order if i in self.claim_rows and i not in self.claim_told and (i not in self.full) and self.buyable(i) and (self.item_number(i) == number) and (self.text_fit(i, number) is not False) and (cap is None or (self.price_of(i) or 0) <= cap)]
            if self.brief.get('pick') == 'cheapest':
                new.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
            wanted = self.wanted_words(number)
            new.sort(key=lambda i: -len(wanted & _text_words(_dump(self.rows.get(i) or {}))))
            self.claim_told.update(new)
            if new:
                shown = '; '.join(((f'{i} at {self.price_of(i):g}' if self.price_of(i) is not None else str(i)) + self.row_name(i, title) for i in new[:room]))
                parts.append(f'{len(new)} more listings for {self.items[number - 1].name}, not opened' + (f', the first {room} of them' if len(new) > room else '') + ': ' + shown)
        return 'Aura read on the searches that still had unread rows, one step a page. ' + ' | '.join(parts) + '. Open those whose own text may meet the requirements and buy one that fits; end without a purchase only when none does, by sending the ending call again.' if parts else ''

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
        noun = '' if number in self.hunt_no_noun else max(nouns, key=len) if nouns else ''
        if not names:
            return (noun, [])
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
        props = (self.schemas.get(name) or {}).get('properties') or {}
        notes = []
        for key, value in asked.items():
            now = sent.get(key)
            if isinstance(value, str) and isinstance(now, str) and (now != value) and value.startswith(now) and isinstance((props.get(key) or {}).get('maxLength'), int):
                notes.append(f"{key} takes at most {props[key]['maxLength']} characters, so this call ran with {now!r} (whole words kept); put the deciding words first and leave out the rest")
        return '\n[Aura] ' + '; '.join(notes) + '.' if notes else ''

    @_soft(None)
    def probe_code(self, word: str) -> None:
        low = word.strip().lower()
        codes = [c.lower() for c in self.need_codes()]
        if low in self.code_probed or not any((low == c or _code_hit(low, c) or _code_hit(c, low) for c in codes)):
            return
        plan = self.value_template()
        if not plan or self.finished or len(self.code_probed) >= CODE_PROBES or (self.left() <= self.tail() + CODE_PROBE_KEEP):
            return
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: word.strip()}, self.schemas.get(tool), 'args', faults)
        if faults:
            return
        self.code_probed.add(low)
        reply = self.act(tool, args)
        if reply is None:
            return
        seen = reply.get('observation')
        self.observe(tool, seen)
        rows = len(self.records_in(seen))
        if not rows and (not _failed(seen)):
            self.dead_codes.add(low)

    def probe_needs(self) -> None:
        for code in self.need_codes():
            self.probe_code(code)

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
            return f'Not run (no step used): the tool does not say what {key} does, and no search here has shown it yet. If it is a price ceiling, this call shows only listings priced at {args[key]:g} or less and hides every other one; whether it is something else (a number of rows, say) is not known. ' + again
        prices = [p for p in (self.price_of(i) for i in self.rows) if p is not None]
        if not prices or args[key] >= min(prices):
            return ''
        self.unsaid_sent.add(mark)
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and (self.budget > args[key]) else None
        return f'Not run (no step used): searches here have shown that {key} is a price ceiling, and no listing seen costs {args[key]:g} or less (the lowest price seen is {min(prices):g}), so this call would likely show nothing. ' + (f'The budget is {cap:g}: {key}={cap:g} keeps every listing within it. ' if cap is not None else '') + again

    @_soft('')
    def unsaid_note(self, name: str, args: dict[str, Any], observation: Any) -> str:
        keys = [k for k in self.unsaid_numbers(name) if isinstance(args.get(k), (int, float)) and (not isinstance(args.get(k), bool))]
        if not keys or self.call_mark(name, args) not in self.unsaid_sent or (not self.shows_nothing(observation)):
            return ''
        return f'\n[Aura] This call ran as written and showed no row. If {keys[0]} is a price ceiling, nothing this search matches costs {args[keys[0]]:g} or less; the same call without {keys[0]} shows all its rows.'

    def wants_all(self, same: list[tuple[list[str], str]]) -> tuple[bool, int, str]:
        counts: dict[str, int] = {}
        for _, mark in same:
            seen = self.read_calls.get(mark)
            told = self.told_count(self.read_args[mark][0], seen)
            if told is not None or self.shows_nothing(seen):
                counts[mark] = told or 0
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
        if more or not (fewer or read):
            return (False, 0, '')
        return (True, read, fewer or 'every row of its searches of several words holds each of the words')

    @_soft('')
    def known_result(self, name: str, args: dict[str, Any]) -> str:
        seen = self.known_page(name, args)
        mark = self.call_mark(name, args)
        if seen is not None:
            at = self.read_at[mark][1]
            turn = (self.shapes.get(name) or {}).get('next_arg') or self.page_args.get(name)
            key = self.call_mark(name, {k: v for k, v in args.items() if k != turn})
            cover = next((c for c in self.coverage() if c.mark == key), None)
            note = ''
            if cover is not None and cover.count is not None:
                note = f'\n[Aura] rows read of this search: {cover.known} of {cover.count}' + (f'; its first unread page: {_dump(cover.next)}' if cover.next is not None else '') + '.'
            return f'Not run (no step used): this same search was read at step {at} and nothing has changed since. It showed:\n' + self.show(seen) + note
        plan = self.value_template()
        field = plan[2] if plan and plan[0] == name else None
        text = args.get(field) if field else None
        if not isinstance(text, str) or not text.split():
            return ''
        words = text.lower().split()
        rest = self.call_mark(name, {k: v for k, v in args.items() if k != field})
        same = [(a[field].lower().split(), m) for m, (tool, a) in self.read_args.items() if tool == name and isinstance(a.get(field), str) and a[field].split() and (self.read_at.get(m, (None, 0))[0] == self.version) and (self.call_mark(name, {k: v for k, v in a.items() if k != field}) == rest)]
        empty = [(other, m) for other, m in same if other != words and self.shows_nothing(self.read_calls.get(m))]
        if not empty:
            return ''
        every, read, proof = self.wants_all(same)
        shown = [max(map(len, other)) for other, m in same if self.records_in(self.read_calls.get(m))]
        for other, m in empty if every and shown else []:
            if max(map(len, other)) < min(shown):
                continue
            if words[:len(other)] == other or (len(other) <= read and len(words) <= read and (set(other) <= set(words))):
                return f'''Not run (no step used): this store's search shows only rows that hold every word ({proof}), and "{' '.join(other)}" showed no row at step {self.read_at[m][1]}, so the same words with more added can show none either. Search with fewer or other words.'''
        return ''

    @_soft(None)
    def strip_dead(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str] | None:
        plan = self.value_template()
        text = args.get(plan[2]) if plan and plan[0] == name else None
        if not isinstance(text, str):
            return None
        bare = lambda word: word.strip('.,;:()[]')
        words = text.split()
        named = [w for w in words if re.fullmatch(FIT_CODE, bare(w), re.I)]
        for word in named:
            self.probe_code(bare(word))
        gone = [w for w in named if bare(w).lower() in self.dead_codes]
        rest = [w for w in words if w not in gone and (not re.match(CODE_FRAME, w.lower().strip('.,;:')))]
        if not gone or not rest:
            return None
        note = f"\n[Aura] Left {', '.join(dict.fromkeys(gone))} out of this search: the store's search does not read it (a search for it alone shows no row), and with it the rows only come in another order. Keep it out of searches; each listing's own text says what it fits, so read that on the rows."
        return ({**args, plan[2]: ' '.join(rest)}, note)

    @_soft(0)
    def seen_prefix(self, tool: str, field: str, stem: str, word: str) -> int:
        title = self.title_key()
        low = word.lower()
        return sum((1 for i in self.listed_by(tool, field, stem) if title and low in {w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", str((self.rows.get(i) or {}).get(title) or ''))}))

    def hunt_by(self) -> float:
        return HUNT_AFTER_REFUSAL if self.refused_at >= 0 else HUNT_BY

    @_soft('')
    def hunt_cheaper(self) -> str:
        cart = self.cart_ids()
        mark = self.state_mark() + _dump(sorted(((i, self.price_of(i)) for i in cart), key=str))
        if self.brief.get('pick') != 'cheapest' or self.hunts >= HUNT_ROUNDS + (1 if self.refused_at >= 0 else 0) or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > self.hunt_by():
            return ''
        tool, base, field = plan
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
        if room < 3:
            return ''
        self.probe_needs()
        self.hunts += 1
        self.hunt_mark = mark
        share = max(3, room // max(1, len(self.items)))
        spent = fresh_total = 0
        for number in range(1, len(self.items) + 1):
            if spent >= room or self.finished:
                break
            used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
            spent += used
            fresh_total += gained
        if spent:
            self.wider_held = True
        return f'Aura ran {spent} more searches for the lowest price, one step each, and they showed {fresh_total} more rows.' if spent else ''

    def hunt_open(self, hunt: _Hunt) -> bool:
        return hunt.spent < hunt.room and (not hunt.refused) and (not self.finished) and (self.clock() <= self.hunt_by() + HUNT_GRACE)

    def read_through(self, hunt: _Hunt, query: str, whole: int=HUNT_WHOLE, pages: int=0, holds: bool=True, deep: bool=False, start: int=0, dry_stop: int=0) -> bool:
        low = query.lower()
        hunt.tried.add(low)
        hunt.issued = False
        faults: list[str] = []
        args = _shape({**hunt.base, hunt.field: query}, self.schemas.get(hunt.tool), 'args', faults)
        hunt.refused = hunt.refused or bool(faults)
        if faults or hunt.spent >= hunt.room or self.finished:
            return False
        hunt.issued = True
        valued = holds and bool(hunt.values) and all((any((form.lower() in low for form in [value] + hunt.forms.get(value, []))) for value in hunt.values))
        jump = self.page_value(hunt.tool, start) if start else None
        if jump:
            args = _shape({**args, jump[0]: jump[1]}, self.schemas.get(hunt.tool), 'args', faults)
            if faults:
                return False
        found = False
        walked: set[str] = set()
        nexts: list[Any] = []
        dry = fresh = 0
        while args and (not self.finished) and (self.clock() <= self.hunt_by() + HUNT_GRACE):
            mark = self.call_mark(hunt.tool, args)
            if mark in walked or (pages and len(walked) >= pages):
                break
            walked.add(mark)
            if mark in self.read_calls:
                seen, new = (self.read_calls[mark], HUNT_PAGE_NEW)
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
                    break
            rows = self.records_in(seen)
            found = found or bool(rows)
            if valued:
                self.value_rows.update((i for i, _ in rows))
            page = self.paging(hunt.tool, seen)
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
            if fresh >= STEM_PAGES if deep else new < min(HUNT_PAGE_NEW, max(1, page[1])) and page[0] > whole:
                break
            args = self.next_page(hunt.tool, args, seen)
        return found

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        hunt = _Hunt(number, tool, base, field, room, [value for value, _ in self.value_words(number)], self.value_forms(number), self.hunt_tried.setdefault(number, set()))
        noun, _ = self.hunt_words(number)
        main = self.hunt_main(hunt, noun)
        if main is not None:
            stem, noun = main
            alone = [q for q in dict.fromkeys((self.fit_query(tool, field, [value, noun]) for value in (hunt.values if len(hunt.values) >= 2 else []))) if q and q.lower() not in hunt.tried]
            self.hunt_spellings(hunt, stem, noun, alone)
            self.hunt_values(hunt, alone)
            self.hunt_by_words(hunt, stem, noun)
        return (hunt.spent, hunt.gained)

    def hunt_main(self, hunt: _Hunt, noun: str) -> tuple[str, str] | None:
        key = (hunt.number, tuple(hunt.values))
        stem = self.hunt_stem.get(key)
        if stem is not None:
            if stem:
                self.read_through(hunt, stem, deep=True)
            return (stem, noun)
        values = hunt.values
        fit = lambda parts, optional: self.fit_query(hunt.tool, hunt.field, parts, optional)
        tries = ([fit(values + [noun], values), fit(values, values[1:])] if values else []) + ([fit(values[:-1] + [noun], values[:-1])] if len(values) >= 2 else []) + ([noun] if noun else [])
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
        spelled = [fit(values[:at] + [form] + values[at + 1:]) for at, value in enumerate(values) for form in forms.get(value, [])]
        floors = self.floor_values(hunt.number)
        rest = [v for v in values if v not in floors]
        loose = [fit([(forms.get(v) or [v])[0] for v in rest]), fit(rest)] if rest and len(rest) < len(values) else []
        skip = {q.lower() for q in alone}
        for query, holds in [(q, True) for q in list(dict.fromkeys((q for q in spelled if q)))[:HUNT_FORMS]] + [(q, False) for q in dict.fromkeys((q for q in loose if q))]:
            if not self.hunt_open(hunt):
                break
            if query.lower() not in hunt.tried and query.lower() not in skip:
                self.read_through(hunt, query, holds=holds)

    def hunt_values(self, hunt: _Hunt, alone: list[str]) -> None:
        for first_page in (True, False):
            for query in alone if first_page else sorted(alone, key=lambda q: hunt.counts.get(q.lower(), 0)):
                if not self.hunt_open(hunt):
                    break
                if first_page or hunt.counts.get(query.lower()) is not None or query.lower() not in hunt.tried:
                    self.read_through(hunt, query, ENUM_ROWS, pages=1 if first_page else 0)

    def hunt_by_words(self, hunt: _Hunt, stem: str, noun: str) -> None:
        tool, field = (hunt.tool, hunt.field)
        parts = [v for v in hunt.values if v.lower() in stem.lower()] + ([noun] if noun and noun.lower() in stem.lower().split() else [])
        barren = 0
        while barren < WORD_IDLE and self.hunt_open(hunt):
            words = [w for w in self.hunt_words(hunt.number)[1] if f'{w} {stem}'.strip().lower() not in hunt.tried and w not in stem.lower().split()]
            if not words:
                break
            query = self.fit_query(tool, field, [words[0]] + parts, [p for p in parts if p != noun]) if parts else words[0]
            known = not query or query.lower() in hunt.tried
            hunt.tried.add(f'{words[0]} {stem}'.strip().lower())
            if known:
                continue
            before = hunt.gained
            size = self.page_size(tool)
            again = self.seen_prefix(tool, field, stem, words[0]) if size and stem else 0
            lead = min((again - 1) // size, max(0, -(-len(self.listed_by(tool, field, stem)) // size) - 1)) if again > 0 else 0
            self.read_through(hunt, query, deep=True, dry_stop=WORD_DRY if size else 0, start=lead)
            barren = 0 if hunt.gained > before else barren + 1

    def hunt_plan(self, number: int, tool: str, field: str) -> tuple[str, dict[str, str], list[str]]:
        values = [value for value, _ in self.value_words(number)]
        noun, words = self.hunt_words(number)
        with_noun = bool(noun)
        pairs = [self.fit_query(tool, field, [value, noun], [value] if with_noun else []) for value in values]
        tries: list[str] = []
        for family in self.series_for(number):
            for value in values[:1] or ['']:
                tries.append(self.fit_query(tool, field, [family, value, noun], [family, value] if with_noun else [value]))
        tries.extend(pairs)
        if with_noun:
            tries.extend((self.fit_query(tool, field, [value], ()) for value in values))
        tries.extend((self.fit_query(tool, field, [word, noun], [word]) for word in words[:HUNT_FIT_WORDS]))
        if with_noun:
            tries.append(noun)
        value_of: dict[str, str] = {}
        for query, value in zip(pairs, values):
            if query:
                value_of[query] = value
        return (noun, value_of, tries)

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
        self.probe_needs()
        cat_key = self.category_key()
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.cart_ids() if (self.held_units(i) or 0) > 0] if cat_key else []
        numbers = [n for n, item in enumerate(self.items, 1) if not any((self.owns(item, label) for label in held))] or list(range(1, len(self.items) + 1))
        bare = self.no_candidate()
        unpicked = self.unpicked()
        numbers = [n for n in numbers if n in bare] + [n for n in numbers if n not in bare]
        wanted = {number: {w for value, _ in self.value_words(number) for w in _value_tokens(value)} for number in numbers}
        paged = self.unread_pages(numbers, self.read_room(), False)
        steps = _Spend(min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP))
        for number in numbers if steps.room >= 3 else []:
            noun, value_of, tries = self.hunt_plan(number, tool, field)
            steps.turn(max(2, steps.room // max(1, len(numbers))))
            formed: set[str] = set()
            queue = [q for q in dict.fromkeys(tries) if q]
            while queue:
                query = queue.pop(0)
                if steps.out() or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
                    break
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                seen = self.known_page(tool, args)
                if seen is None:
                    reply = self.act(tool, args)
                    steps.add()
                    if reply is None:
                        return []
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                if query in value_of:
                    more, alive = self.read_on(tool, args, seen, lambda n: steps.fits(n, FIT_DEEP), FIT_DEEP - 1)
                    steps.add(more)
                    if not alive:
                        return []
                    if query in formed:
                        self.form_rows.update(self.pages_seen(tool, args, seen)[0])
                    value = value_of[query]
                    if value and number in unpicked and (not self.value_shown(value, self.row_texts(tool, args, seen))):
                        loose = lambda form: [form] if noun else []
                        forms = [self.fit_query(tool, field, [form, noun], loose(form)) for form in self.other_forms(number, value)]
                        forms = [q for q in dict.fromkeys(forms) if q and q not in value_of and (q not in queue)]
                        value_of.update(dict.fromkeys(forms, ''))
                        formed.update(forms)
                        queue = forms + queue
        picks: list[str] = []
        for number in numbers:
            item = self.items[number - 1]
            pool = [i for i in self.seen_order if i not in self.full and self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))]
            cap = self.budget if isinstance(self.budget, (int, float)) else None
            pool = [i for i in pool if cap is None or (self.price_of(i) or 0) <= cap]
            words = wanted.get(number) or set()
            pool.sort(key=lambda i: (-len(words & _text_words(_dump(self.rows.get(i) or {}))), i not in self.form_rows, self.price_of(i) if self.price_of(i) is not None else float('inf')))
            picks += self.without_misfits(pool, number)[:HUNT_FIT_OPENS]
        read: list[str] = []
        for start in range(0, len(picks), HUNT_FIT_OPENS):
            if self.clock() > HUNT_BY + HUNT_GRACE:
                break
            read += self.fill_facts(picks[start:start + HUNT_FIT_OPENS], keep)
        return read

    @_soft('')
    def last_page_first(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if name in self.page_args or not isinstance(observation, dict):
            return ''
        props = (self.schemas.get(name) or {}).get('properties') or {}
        numeric = [k for k, v in args.items() if isinstance(v, int) and (not isinstance(v, bool)) and (k in props) and (v > (props[k].get('minimum') if isinstance(props[k].get('minimum'), int) else 1))]
        if len(numeric) != 1 or self.left() <= self.tail() + 4:
            return ''
        shape = self.read_shape(name, observation)
        if not shape or not shape.get('count') or shape.get('next') is None or (observation.get(shape['next']) is not None):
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
        return f'\n[Aura] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen)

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
        if not key or not fresh or (not isinstance(args.get(key), int)):
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        low = props.get(key, {}).get('minimum') if isinstance(props.get(key, {}).get('minimum'), int) else 1
        return {**args, key: low}

    @_soft('')
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not plan or plan[0] != name or self.left() <= self.tail() + SHORT_KEEP or self.finished or (not isinstance(observation, dict)):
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
        faults: list[str] = []
        call = _shape({k: v for k, v in {**args, field: short}.items() if isinstance(v, bool) or not isinstance(v, int)}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        seen = self.known_page(name, call)
        if seen is not None:
            return f'\n[Aura] Nothing has all those words; the same search with {short!r} was read before (no step used) and showed:\n' + self.show(seen)
        reply = self.act(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        return f'\n[Aura] Nothing has all those words; the same search with {short!r} shows:\n' + self.show(seen)

    @_soft('')
    def first_moves(self) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < OPEN_ITEMS:
            return ''
        tool, base, field = plan
        self.env_gap = OPEN_GAP
        self.probe_needs()
        shown: list[str] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - OPEN_LATER * len(self.items) - HUNT_KEEP // 2
        for number, item in enumerate(self.items, 1):
            wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
            wanted = [w for w in wanted if w and len(w.split()) <= 3 and (not re.search(OPEN_NOT, w, re.I)) and (w.lower() not in self.dead_codes)]
            noun = item.name
            tries = list(dict.fromkeys(([' '.join(wanted[:2] + [noun])] if wanted else []) + [noun]))
            if len(noun.split()) > 3:
                tries = list(dict.fromkeys(([self.fit_query(tool, field, wanted[:2] + [noun], wanted[:2]) or noun] if wanted else []) + [noun]))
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
                browsed = self.shelf_browse(tool, args, seen)
                if browsed:
                    shown.append(browsed.strip())
                if self.records_in(seen):
                    self.searched = (self.searched + [dict(args)])[-8:]
                    shown.append(f'{query}: ' + self.show(seen))
                    shown += self.more_rows_for_keys(tool, args, seen, stop_at, number)
                    shown += self.early_pages(tool, args, query, number, stop_at)
                    if self.rows_of_item(number) >= OPEN_EACH:
                        break
                else:
                    shown.append(f"{query}: {('the store refused the call: ' + self.show(seen) if _failed(seen) else 'no rows')}")
        if self.rows and self.roles.get('ask') and (self.msgs_free() > 0):
            start = self.step
            found = [n for n in range(1, len(self.items) + 1) if self.rows_of_item(n)]
            while self.step - start < self.max_steps // OPEN_SHARE and self.step < stop_at and (not self.finished):
                if min((self.records_of_item(n) for n in found), default=OPEN_EACH) >= OPEN_EACH:
                    break
                had = len(self.full)
                self.widen()
                if len(self.full) == had:
                    break
        self.env_gap = ENV_GAP
        shown += self.code_rows()
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join(shown + ([proof] if proof else []))

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        page = self.paging(tool, seen)
        if not page or page[3] is None or self.rows_of_item(number) >= OPEN_EACH or self.finished or (self.step >= stop_at):
            return []
        faults: list[str] = []
        call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        if faults:
            return []
        reply = self.act(tool, call)
        if reply is None:
            return []
        self.observe(tool, reply.get('observation'))
        return ['next page: ' + self.show(reply.get('observation'))]

    @_soft(list)
    def early_pages(self, tool: str, args: dict[str, Any], query: str, number: int, stop_at: int) -> list[str]:
        if self.brief.get('pick') != 'cheapest' and (not self.need_codes(number)):
            return []
        if self.refs and self.max_steps - self.max_steps // EARLY_SHARE < FOLLOW_STEPS + FOLLOW_MIN:
            return []
        seen = self.read_calls.get(self.call_mark(tool, args))
        if seen is None:
            return []
        room = min(EARLY_PAGES, self.max_steps // EARLY_SHARE // max(1, len(self.items)))
        had = set(self.rows)
        read, _ = self.read_on(tool, args, seen, lambda n: n < room and self.step < stop_at)
        fresh = [i for i in self.seen_order if i not in had and self.item_number(i) == number and self.buyable(i) and (self.price_of(i) is not None)]
        if not read or not fresh:
            return []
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
            rows = sorted((i for i in mine if self.text_fit(i, number)), key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
            others = sum((1 for i in mine if self.text_fit(i, number) is False))
            named = ', '.join((f'{i} at {self.price_of(i):g}' if self.price_of(i) is not None else str(i) for i in rows[:8])) or 'none yet'
            out.append(f"[Aura] {item.name}: rows whose own text says they fit {', '.join(codes)}: {named}; {others} rows state another fit.")
        return out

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

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        named = [k for k in texts if re.search(QUERY_WORDS, _snake(k), re.I)]
        turns = {self.page_args.get(tool or ''), (self.shapes.get(tool or '') or {}).get('next_arg')}
        labels: list[set[str]] = []

        def shelf(value: Any) -> bool:
            if not labels:
                labels.append(self.shelf_labels())
            return isinstance(value, str) and bool(value.strip()) and (_words(value) in labels[0])
        alone = lambda a: not any((k not in named and k not in turns and (v not in (None, '')) and (not isinstance((props.get(k) or {}).get('enum'), list) or shelf(v)) for k, v in a.items()))
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        proven = [a for a in self.searched if alone(a)] if named else list(self.searched)
        if named and (not proven) and (told.get('field') in props):
            return None
        for args in reversed(proven or self.searched):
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
                worded = [a for a in proven or self.searched if isinstance(a.get(field), str) and re.search('[a-z]', a[field], re.I)]
                for k in list(keep):
                    if isinstance((props.get(k) or {}).get('enum'), list):
                        used = [_dump(a[k]) for a in worded if k in a]
                        if used:
                            best = max(used, key=used.count)
                            keep[k] = next((a[k] for a in worded if k in a and _dump(a[k]) == best))
                if named and told.get('field') in props and self.mode_dry(tool, keep, field, told.get('args')):
                    return None
                return (tool, keep, field)
        return None

    def shelf_labels(self) -> set[str]:
        mark = (self.rows_rev, _dump([[item.shelf, item.name] for item in self.items]))
        if self.shelf_memo is None or self.shelf_memo[0] != mark:
            cat_key = self.category_key()
            labels = {_words(item.shelf or '') for item in self.items} | {_words(item.name) for item in self.items}
            labels |= {_words(str(row.get(cat_key) or '')) for row in self.rows.values()} if cat_key else set()
            self.shelf_memo = (mark, labels - {''})
        return self.shelf_memo[1]

    def mode_dry(self, tool: str, keep: dict[str, Any], field: str, told: Any) -> bool:
        if not isinstance(told, dict) or (all((told.get(k) == v for k, v in keep.items())) and all((k in keep for k in told))):
            return False
        turn = (self.shapes.get(tool) or {}).get('next_arg') or self.page_args.get(tool)
        labels = self.shelf_labels()
        empty = 0
        for mark, (name, args) in list(self.read_args.items()):
            plain = {k: v for k, v in args.items() if k != turn}
            if name != tool or set(plain) != set(keep) | {field} or any((plain[k] != v for k, v in keep.items())) or (not isinstance(plain.get(field), str)) or (_words(plain[field]) in labels):
                continue
            if self.records_in(self.read_calls.get(mark)):
                return False
            empty += 1 if plain == args or args.get(turn) in (None, '') else 0
        return empty >= WORD_IDLE

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
        told = self.items[number - 1].told
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            pointed = need in [m for _, m in self.refs]
            if pointed and (not self.ref_values.get(need)):
                continue
            value = self.ref_values[need].strip() if pointed else need.split(':', 1)[1].strip()
            edge = re.search(FLOOR, value, re.I)
            if edge:
                if need in told or pointed:
                    out.append((edge.group(1).strip(), True))
                continue
            if not value or re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                continue
            if value.lower() not in self.dead_codes:
                out.append((value, need in told or pointed))
        return out

    def value_forms(self, number: int) -> dict[str, list[str]]:
        floors = self.floor_values(number)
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
        if said in spec and 'string' in _kinds(spec[said]) and ('enum' not in spec[said]):
            faults: list[str] = []
            base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return (named_tool, base, said)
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

    def row_texts(self, tool: str, args: dict[str, Any], seen: Any) -> dict[str, str]:
        texts: dict[str, str] = {}
        walked = {self.call_mark(tool, args)}
        while True:
            for ident, record in self.records_in(seen):
                texts.setdefault(ident, _dump(record))
            more = self.next_page(tool, args, seen) if self.shapes.get(tool) else None
            mark = self.call_mark(tool, more) if more else ''
            if not more or mark in walked or mark not in self.read_calls:
                return texts
            walked.add(mark)
            args, seen = (more, self.read_calls[mark])

    def value_shown(self, value: str, texts: dict[str, str]) -> bool:
        tokens = set(_value_tokens(value))
        return any((tokens & _text_words(text) for text in texts.values()))

    def other_forms(self, number: int, value: str) -> list[str]:
        key = value.lower()
        if key not in self.forms_asked:
            self.forms_asked[key] = []
            if self.judges() and (not self.rushed()):
                got = self.ask_json(SPELL + f'\n\nPRODUCT: {self.items[number - 1].name}\nVALUE: {value}', [LIGHT], 600, LOOP_NONE) or {}
                forms = [' '.join(f.split()) for f in _items(got.get('forms')) if isinstance(f, str)]
                self.forms_asked[key] = [f for f in dict.fromkeys(forms) if f and f.lower() != key and (len(f) <= HUNT_VALUE_CHARS)][:HUNT_FORMS]
        return self.forms_asked[key]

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
        return len(self.full) > before
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer is about how many things the message asked at once instead of the product: it asks for the questions fewer at a time, one at a time, in turn, split up or the first only, or objects to how many came together, in any tone, thanks or praise for holding the others back after a message that asked about several things included; not answers that only say they did not follow it, or want the message again, shorter, slower, simpler or in other words, and not answers that leave the choice to the agent], "budget": new total limit as a number or null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write "not X" only when the answer rejects X itself.\n- Shoppers are sometimes ironic or sarcastic: read what each answer means as a reply to its question and to how many things that message asked, not its literal words. Thanks or praise for something the message did not do asks for it; mock enthusiasm or mock agreement about a value rejects that value. Take an answer literally when it plainly says what it wants.'
PACE = 'A shopping agent sent a shopper one message that asked about SIZE things at once, and the shopper replied. Decide whether the reply asks for the questions to come fewer at a time, one at a time or the first one only, or objects to how many came together. Any tone counts: plain, polite, joking, ironic or sarcastic; thanks or praise for holding the other questions back, or for keeping to one, after a message that asked about several things is such a request. A reply that only says it did not understand, or asks for the message again, shorter, slower, simpler or in other words, is not, and neither is one that answers a question, says the shopper does not mind or leaves the choice to the agent.\nReturn ONE JSON object and nothing else: {"pace": true or false}'
SENSE = 'A shopper answered a question from a shopping agent, and a reader wrote down what the answer asks of a listing. Hold each requirement the reader wrote against the answer itself. For each one, first write a value, as a listing would state it, that meets the requirement as written, and a value that breaks it; then say, going only by what the shopper\'s answer means, whether the shopper would accept a listing with each of the two values.\nGo by what the shopper wants to end up with, not by the turn of phrase. A sentence about what will be refused, skipped or sent back names the listings the shopper does not want: when those are the listings without a value, or the ones that fall short of it or fail to give it, that value is what the shopper wants; when they are the listings with a value, the shopper wants anything else. A limit keeps its own words ("at most N" takes N and anything below it, "at least N" takes N and anything above it) whatever the sentence around it says. ' + IRONY + '\nReturn ONE JSON object and nothing else: {"checks": [{"n": the requirement\'s number, "meets": "a value that meets it as written", "breaks": "a value that breaks it", "accepts_meets": true or false, "accepts_breaks": true or false}]}'

class Interview:

    def _state(self) -> None:
        self.asked = False
        self.qa: list[tuple[str, str]] = []
        self.lane_misses: dict[int, int] = {}
        self.plan_order: list[int] = []
        self.lanes: dict[int, list[str]] = {}
        self.lane_found: dict[int, int] = {}
        self.lane_spent: dict[int, int] = {}
        self.lane_used: dict[int, set[str]] = {}
        self.late_asked = False
        self.one_product: set[int] = set()
        self.list_asks = 0
        self.follow_up: list[tuple[int, list[str], bool]] = []
        self.ask_mode = 'lists'
        self.probe_sent = False
        self.stage_read: set[str] = set()
        self.hear_reads = 0

    def ready_to_ask(self) -> bool:
        if self.asked or not self.roles.get('ask') or self.msgs_free() <= 0:
            return False
        if self.left() <= 8 or self.clock() > ASK_BY:
            return False
        opened = len(self.full)
        if self.loop_calls < ASK_TURNS and (not all((self.records_of_item(n) for n in range(1, len(self.items) + 1)))):
            return False
        if opened >= 3 * len(self.items) + 1:
            return True
        return self.step >= max(8, self.max_steps // 4)

    def message_args(self, text: str) -> dict[str, Any] | None:
        name = self.roles.get('ask')
        schema = self.schemas.get(name or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v) and ('const' not in v)]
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
        self.nb_widen()
        self.ask_stage('plan')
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
            self.ask_stage('send')
            self.ask_stage('harvest')
            while groups and self.listing and (not batch):
                batch = self.ask_group(groups.pop(0), told)
            batch = batch or self.ask_next(told)
            if not batch:
                break
            sent += batch
        found_items = [n for n in self.lane_found if self.lane_found[n] > 0]
        chain = self.nb_early_trail()
        searched = self.nb_value_search(found_items) if found_items else ''
        if told:
            self.version += 1
        lines = [f'Q: {q}\nA: {a}' for _, q, a in sent]
        summary = "Aura's interviewer asked the shopper (each question used one step):\n" + '\n'.join(lines)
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
        if self.left() < LATE_STEPS or self.clock() > LATE_BY or (not self.judges()):
            return ''
        self.late_asked = True
        if not self.lanes:
            self.ask_stage('plan')
            self.lanes = self.plan_lanes(self.list_cap() if self.listing else 1)
            self.lane_found = {n: 0 for n in self.lanes}
            self.lane_spent = {n: 0 for n in self.lanes}
            self.lane_used = {n: set() for n in self.lanes}
        told: list[str] = []
        budget = self.budget
        self.ask_stage('send')
        self.ask_stage('harvest')
        batch = self.ask_next(told, LATE_STEPS - 2)
        if not batch:
            return ''
        if self.budget != budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
        if not told:
            return ''
        self.version += 1
        summary = f'Aura asked the shopper one more question before checking out (one step):\nQ: {question}\nA: {answer}\nNew firm requirements from this answer: ' + '; '.join(told) + '. The cart was not checked out: check each line against them (search again with the new values where needed), fix the cart, then check out.'
        pointed = [need for _, need in self.refs if any((need in t for t in told))]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value.'
        searched = self.nb_value_search([number])
        return summary + ('\n' + searched if searched else '')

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
        self.count_ask()
        had = [len(item.told) for item in self.items]
        size = sum((len(labels) for _, labels in parts))
        heard = self.hear([(0, text, batch[0][2])], (LIGHT, HEAVY), [size])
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
        if not crowded and (not answered):
            crowded = self.pace_check(text, batch[0][2], size)
        if crowded and (not answered):
            self.lists_off(first)
            return batch
        if not answered:
            self.lane_used.setdefault(first, set()).add(_words(parts[0][1][0]))
        return batch

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.count_ask()
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (LIGHT, HEAVY), [len(labels)] * len(batch))
        if len(labels) > 1:
            heard.pop('free', None)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        if len(labels) > 1 and (not crowded) and (not new) and batch:
            crowded = self.pace_check(batch[0][1], batch[0][2], len(labels))
        self.settle(number, labels, shown, new, crowded)

    def list_cap(self) -> int:
        return LIST_SIZE if len(self.items) == 1 else LIST_MIXED

    def list_now(self) -> int:
        if self.list_asks == 0 and self.ask_mode == 'probe':
            return min(PROBE_LABELS, self.list_cap())
        if self.list_asks == 0 and len(self.items) == 1:
            return min(QUESTION_FIRST, self.list_cap())
        return self.list_cap()

    @property
    def listing(self) -> bool:
        return self.ask_mode != 'single'

    def lists_off(self, number: int) -> None:
        if self.listing:
            self.ask_mode = 'single'

    def count_ask(self) -> None:
        if self.ask_mode == 'probe':
            self.ask_mode, self.probe_sent = ('lists', True)
        self.list_asks += 1

    def ask_stage(self, stage: str) -> None:
        harvest = stage == 'harvest'
        if stage in self.stage_read or not self.listing or (not self.roles.get('ask')):
            return
        if not self.probe_sent if harvest else self.msg_used > 0:
            return
        self.stage_read.add(stage)
        if not harvest:
            self.ask_mode = 'probe'

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        for number in sorted(lanes, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0), first.get(n, len(first) + n))):
            left = [label for label in lanes[number] if _words(label) not in used[number] and (not self.told_about(number, label))]
            if left:
                return (number, left[:self.list_now() if self.listing else 1])
        return (0, [])

    def told_about(self, number: int, label: str) -> bool:
        mine = _spelled(label)
        return any((_names(mine, _spelled(t.split(':', 1)[0])) for t in self.items[number - 1].told))

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            return f"What {', '.join(labels[:-1])} or {labels[-1]} would you like for the {self.item_said(number)}?"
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
            if crowded:
                self.lists_off(number)
            if new or not crowded:
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.follow_up.insert(0, (number, labels, shown))
            return
        if crowded and (not new):
            self.lists_off(number)
            self.follow_up.insert(0, (number, labels[:1], False))
            return
        hit = self.answered_label(labels, new) if new else -1
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        used.update((_words(label) for label in labels[:max(hit, 0) + 1]))
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        if self.lane_misses[number] and self.lane_misses[number] % 2 == 0:
            ahead = [label for _, _, label in sorted(((abs(i - (len(ahead) - 1) / 2), i, label) for i, label in enumerate(ahead)))]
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
        rows.sort(key=lambda r: (r[3] <= 1 and r[2] >= SAME_VALUE_MIN, -r[2], measured.get(r[1], False), -r[3]))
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
        plan = self.nb_ask_json(prompt, [HEAVY, LIGHT], 3500) or {}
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
        self.exact_first(lanes, table, hinted)
        return lanes

    def budget_as_written(self, sent: list[tuple[int, str, str]], heard: dict[str, Any]) -> dict[str, Any]:
        got = heard.get('budget') if isinstance(heard, dict) else None
        if not isinstance(got, (int, float)) or isinstance(got, bool) or got <= 0:
            return heard
        written = [value for _, _, answer in sent for value, _ in _amounts(answer)]
        if any((abs(w - got) < 0.005 for w in written)):
            return heard
        scaled = [w for w in written if abs(w - got * 100) < 0.5]
        if scaled:
            heard = {**heard, 'budget': scaled[0]}
        return heard

    def exact_first(self, lanes: dict[int, list[str]], table: list[tuple[str, str, int, list[str]]], hinted: dict[int, set[str]]) -> None:
        if len(self.items) != 1 or not lanes.get(1):
            return
        rows = [(key, carried, values) for label, key, carried, values in table if self.owner_of(label) == 1] or [(key, carried, values) for _, key, carried, values in table]
        if not rows:
            return
        carried: dict[str, int] = {}
        varied: dict[str, int] = {}
        for key, count, values in rows:
            if count > carried.get(key, 0):
                carried[key], varied[key] = (count, len(set(values)))
        read = max(1, self.records_of_item(1))

        def exact(label: str) -> str:
            if _words(label) in carried:
                return _words(label)
            near = [k for k in carried if _names(_spelled(label), _spelled(k)) or _names(_spelled(k), _spelled(label))]
            return max(near, key=lambda k: (carried[k], -len(k))) if near else label
        before = list(lanes[1])
        lane: list[str] = []
        for label in before:
            key = exact(label)
            if all((_words(key) != _words(other) for other in lane)) and (not self.told_about(1, key)):
                lane.append(key)
        splits = lambda k: k in carried and 2 * carried[k] >= read and (varied[k] >= 2)
        same = lambda k: k in carried and carried[k] >= 3 and (varied[k] <= 1)
        front = [k for k in lane[:PROBE_LABELS] if _words(k) not in {_words(exact(h)) for h in hinted.get(1) or set()} and same(k)]
        if len(front) >= 2:
            lane = [k for k in lane if k not in front] + front
        named = _roots(self.items[0].name)
        own = [k for k in lane if k in carried and _roots(k) & named and (carried[k] >= 2) and (varied[k] >= 2)]
        if own and all((k not in lane[:PROBE_LABELS] for k in own)) and (len(lane) > PROBE_LABELS):
            lane.remove(own[0])
            lane.insert(1, own[0])
        hints = {_words(exact(h)) for h in hinted.get(1) or set()}
        head = lane[0] if lane else ''
        if lane and _words(head) not in hints and (not splits(head)):
            pick = next((k for k in lane[1:QUESTION_FIRST] if splits(k)), None)
            if pick is not None:
                lane.remove(pick)
                lane.insert(0, pick)
        lanes[1] = lane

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
            if entry.get('points') is True:
                self.add_ref(number, need)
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

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), sizes: list[int] | None=None) -> dict[str, Any]:
        sizes = (list(sizes or []) + [1] * len(sent))[:len(sent)]
        if max(sizes + [1]) <= 1 and self.quiet_reply(sent):
            return {}
        self.hear_reads += 1
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        heads = [(f'about item {n}' if n else 'about several items') + (f'; the message asked about {size} things at once' if size > 1 else '') for (n, _, _), size in zip(sent, sizes)]
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f'{i}. ({head}) Q: {q}\nA: {a}' for i, ((_, q, a), head) in enumerate(zip(sent, heads), 1)))
        heard = self.nb_ask_json(prompt, list(models), 2500) or {}
        checked = self.check_heard(sent, prompt[len(HEAR):], heard)
        return self.budget_as_written(sent, checked if isinstance(checked, dict) else heard)

    @_soft(None)
    def check_heard(self, sent: list[tuple[int, str, str]], asked: str, heard: dict[str, Any]) -> dict[str, Any]:
        replies = [answer for _, _, answer in sent]

        def by_letters(needs: Any) -> list[dict[str, Any]]:
            unsettled = []
            for entry in _items(needs):
                if not isinstance(entry, dict) or not str(entry.get('need') or '').strip() or entry.get('points') is True:
                    continue
                fixed = _reply_limit(str(entry['need']).strip(), replies)
                if fixed:
                    entry['need'] = fixed
                else:
                    unsettled.append(entry)
            return unsettled
        unsettled = [e for e in by_letters(heard.get('needs')) if re.search(HEARD_NOT, str(e['need']).partition(':')[2], re.I)]
        if not unsettled or LIGHT not in self.judges():
            return heard
        many = len(self.items) > 1
        listed = [(f"(item {min(max(1, _count(e.get('item')) or 1), len(self.items))}) " if many else '') + str(e['need']).strip() for e in unsettled]
        got = self.nb_ask_json(SENSE + asked + '\n\nREQUIREMENTS THE READER WROTE:\n' + '\n'.join((f'{n}. {text}' for n, text in enumerate(listed, 1))), [LIGHT], 2500) or {}
        doubts = []
        for check in _items(got.get('checks')):
            n = _count(check.get('n')) if isinstance(check, dict) else None
            if n is None or not 1 <= n <= len(unsettled):
                continue
            meets, breaks = (check.get('accepts_meets'), check.get('accepts_breaks'))
            if not isinstance(meets, bool) or not isinstance(breaks, bool) or (meets and (not breaks)):
                continue
            doubts.append(f'''- the first reader wrote "{listed[n - 1]}"; asked about it, a second reader said the shopper would {('' if meets else 'not ')}accept a listing with "{str(check.get('meets') or '')[:80]}" and would {('' if breaks else 'not ')}accept one with "{str(check.get('breaks') or '')[:80]}"''')
        if not doubts:
            return heard
        again = self.nb_ask_json(REHEAR + HEAR + asked + '\n\nSECOND LOOK:\n' + '\n'.join(doubts), [HEAVY], 2500) if HEAVY in self.judges() and (not self.no_credit) else None
        settled = isinstance(again, dict) and isinstance(again.get('needs'), list)
        if not settled:
            return heard
        by_letters(again['needs'])
        return {**heard, 'needs': again['needs']}

    @_soft(False)
    def pace_check(self, question: str, reply: str, size: int) -> bool:
        if size <= 1 or not reply.strip():
            return False
        got = self.nb_ask_json(PACE.replace('SIZE', str(size)) + f'\n\nMESSAGE: {question}\nREPLY: {reply}', [HEAVY, LIGHT], 600) or {}
        pace = got.get('pace') is True
        return pace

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

    def nb_think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= ALL_CALLS:
                return None
            if self.model_room() < CALL_FLOOR:
                return None
            self.calls += 1
            tries = 0
            while True:
                message, status = self.nb_call_model(model, messages, max_tokens, tools)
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

    def nb_call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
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
            if model == LIGHT and LOOP_EFFORT:
                body['reasoning'] = {'effort': LOOP_EFFORT}
        result = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
        data = result.data
        if isinstance(data, dict) and data.get('choices'):
            usage = data.get('usage') or {}
            if isinstance(usage.get('cost'), (int, float)):
                self.cost += float(usage['cost'])
            message = data['choices'][0].get('message') or {}
            if message.get('content') or message.get('tool_calls'):
                return (message, 200)
            return (None, 0)
        error = result.error or {}
        status = error.get('status')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status = _count(data['error'].get('code'))
            error = {'body': data['error'].get('message')}
        return (None, status)

    def nb_ask_json(self, prompt: str, models: list[str], max_tokens: int=1800) -> dict[str, Any] | None:
        for model in models:
            message = self.nb_think([{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _json_obj((message or {}).get('content'))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= ALL_CALLS:
                return None
        return None

    def nb_read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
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
        got = self.nb_ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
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
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        return shape

    def nb_paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        shape = self.nb_read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
        if shape['rows'] not in observation:
            observation = next((v for v in observation.values() if isinstance(v, dict) and shape['rows'] in v), observation)
        rows, count, value = (observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next']))
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or (not isinstance(count, int)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return (count, len(rows), shape['next_arg'], value)

    def nb_next_page(self, tool: str, args: dict[str, Any], seen: Any) -> dict[str, Any] | None:
        page = self.nb_paging(tool, seen)
        if not page or page[3] is None:
            return None
        faults: list[str] = []
        args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        return None if faults else args

    def nb_read_on(self, tool: str, args: dict[str, Any], seen: Any, may_spend: Any, pages: int | None=None) -> tuple[int, bool]:
        spent = 0
        walked = {self.call_mark(tool, args)}
        while not self.finished and (pages is None or len(walked) <= pages):
            args = self.nb_next_page(tool, args, seen)
            mark = self.call_mark(tool, args) if args else ''
            if not args or mark in walked:
                break
            walked.add(mark)
            if mark in self.read_calls:
                seen = self.read_calls[mark]
                continue
            if not may_spend(spent):
                break
            reply = self.act(tool, args)
            spent += 1
            if reply is None:
                return (spent, False)
            seen = reply.get('observation')
            self.nb_observe(tool, seen)
        return (spent, True)

    def nb_fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if (not tool or not target) and self.compare_facts() is not True:
            return []
        texts = []
        wanted = [i for i in ids if i in self.rows and i not in self.full and (not self.sold_out(i))]
        side = self.roles.get('compare')
        many = self.compare_target()
        unread: list[str] = []
        while side and many and (self.compare_facts() is True) and (len(wanted) >= 2) and (self.left() > keep) and (not self.finished) and (not self.rushed()):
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
            self.nb_observe(side, seen)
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
            self.nb_observe(tool, seen)
            self.note_view(tool, seen)
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_fact_block(seen)))
            texts.append(f'{ident}: ' + self.show(seen)[:1500])
        if texts:
            pass
        return texts

    def nb_observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.nb_take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    def nb_take_note(self, lines: list[str]) -> str:
        self.heard.update(lines)
        prompt = NOTE + '\n\nITEMS AND REQUIREMENTS NOW:\n' + self.ledger() + '\n\nTHE NOTE:\n' + '\n'.join(lines)
        got = self.nb_ask_json(prompt, [LIGHT, SPARE], 2500) or {}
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
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            item = self.items[number - 1]
            target = str(entry['need']).strip()
            live = [m for m in item.musts + item.told if m not in item.dropped]
            hit = [m for m in live if m == target]
            if not hit:
                hit = [m for m in live if _words(m.split(':')[0]) == _words(target.split(':')[0])][:1]
            named = '' if hit else self.nb_dropped_words(number, target, lines)
            if named:
                changed.append(named)
                continue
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
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any((c.startswith('budget now') for c in changed))):
            self.wider_held = False
            self.cheaper_marks = set()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    @_soft('')
    def nb_dropped_words(self, number: int, target: str, lines: list[str]) -> str:
        item = self.items[number - 1]
        words = item.name.split()
        wishes = [w for w in _items(self.brief.get('wishes')) if isinstance(w, str) and w.strip()]
        if len(words) < 2 and (not wishes):
            return ''
        prompt = DROPPED + '\n\nTHE NOTE:\n' + '\n'.join(lines) + f'\n\nWHAT THE NOTE READER TOOK AS GIVEN UP: {target}\nPRODUCT NAME' + (f' (item {number})' if len(self.items) > 1 else '') + f': {item.name}\nWISHES:\n' + ('\n'.join((f'- {w}' for w in wishes)) or '(none)')
        got = self.nb_ask_json(prompt, [LIGHT, SPARE], 2500) or {}
        named = {str(w).strip().lower() for w in _items(got.get('name_words')) if isinstance(w, str)}
        gone = [w for w in words if w.lower() in named]
        rest = [w for w in words if w.lower() not in named]
        out = []
        if gone and re.search('[a-z0-9]', ' '.join(rest), re.I):
            item.name = ' '.join(rest)
            out.append(f'''"{' '.join(gone)}" no longer holds for ''' + (f'item {number}' if len(self.items) > 1 else 'the item') + f': any {item.name} will do on that point')
        given = [w for w in wishes if w.strip() in {str(x).strip() for x in _items(got.get('wishes'))}]
        if given:
            self.brief['wishes'] = [w for w in _items(self.brief.get('wishes')) if w not in given]
            out.append('dropped the wish ' + '; '.join(given))
        return '; '.join(out)

    def nb_coverage(self, learn: set[str] | None=None) -> list[_Cover]:
        cat_key = self.category_key()
        caps: dict[str, list[str]] = {}
        sets: dict[str, _Cover] = {}
        first: dict[str, tuple[dict[str, Any], Any]] = {}
        reach: dict[str, int] = {}
        for mark, (tool, args) in list(self.read_args.items()):
            seen = self.read_calls.get(mark)
            if learn and tool not in self.shapes and learn & _text_words(' '.join((v for v in args.values() if isinstance(v, str)))):
                self.nb_paging(tool, seen)
            shape = self.shapes.get(tool)
            if not shape:
                continue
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
        for key, cover in sets.items():
            tool = cover.tool
            args, seen = first[key]
            walked = {self.call_mark(tool, args)}
            nexts: list[Any] = []
            while True:
                page = self.nb_paging(tool, seen)
                if not page or page[3] is None:
                    cover.ends = bool(page)
                    break
                nexts.append(page[3])
                after = self.nb_next_page(tool, args, seen)
                mark = self.call_mark(tool, after) if after else ''
                if not after or mark in walked:
                    break
                walked.add(mark)
                if mark not in self.read_calls:
                    cover.next = after
                    break
                args, seen = (after, self.read_calls[mark])
            reach[tool] = max(reach.get(tool, 0), len(cover.ids) if cover.ends and cover.count is not None and (len(cover.ids) < cover.count) else 0, self.reach_rows(tool, nexts, cover.size))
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
        for cover in sets.values():
            cover.reach = reach.get(cover.tool, 0)
            if cover.cap is not None:
                shown = {i for c in sets.values() if c.cap is not None and c.tool == cover.tool and (c.plain == cover.plain) for i in c.ids}
                cover.known = max(cover.known, sum((1 for i in shown if (self.price_of(i) if self.price_of(i) is not None else cover.cap + 1) <= cover.cap)))
        return list(sets.values())

    def nb_widen(self) -> None:
        tool = self.roles.get('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])) or self.compare_bare():
            self.nb_widen_singly()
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
            self.nb_fill_facts(picks, 12)
            return
        faults: list[str] = []
        args = _shape({target: picks}, schema, 'args', faults)
        if faults:
            return
        before = len(self.full)
        reply = self.act(tool, args)
        if reply is not None:
            seen = reply.get('observation')
            self.nb_observe(tool, seen)
            self.note_view(tool, seen)
            rows = self.records_in(seen)
            if rows:
                self.facts_from[tool] = self.facts_from.get(tool, False) or any((_fact_block(r) for _, r in rows))
                self.compare_ok = max(self.compare_ok, len(rows))
            else:
                self.compare_bad = min(self.compare_bad or 999, len(picks))
            if rows and self.facts_from.get(tool) is False:
                self.nb_widen_singly()
                return
            if len(self.full) == before and len(picks) > 2 and (self.left() > 12):
                faults = []
                args = _shape({target: picks[:2]}, schema, 'args', faults)
                if not faults:
                    reply = self.act(tool, args)
                    if reply is not None:
                        self.nb_observe(tool, reply.get('observation'))
                        self.compare_ok = max(self.compare_ok, len(self.records_in(reply.get('observation'))))

    def nb_widen_singly(self) -> None:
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
        read = self.nb_fill_facts(first[:cap][:8], 22)
        self.nb_fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], 30)

    def nb_search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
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
                labels = {str(r.get(self.category_key()) or '').strip().lower() for r in self.rows.values()} - {''} if self.category_key() else set()
                fields = [k for k in fields if len({str(a.get(k)) for a in self.searched if a.get(k)}) >= 2 and any((len(str(a.get(k)).split()) >= 2 for a in self.searched)) and (not any((str(a.get(k) or '').strip().lower() in labels for a in self.searched)))]
            if fields and tool:
                field = fields[0]
                keep = {k: v for k, v in args.items() if k != field and (isinstance((props.get(k) or {}).get('enum'), list) or k in (schema.get('required') or []))}
                cat_key = self.category_key()
                shelves = {_words(item.shelf or '') for item in self.items} | {_words(item.name) for item in self.items}
                shelves |= {_words(str(row.get(cat_key) or '')) for row in self.rows.values()} if cat_key else set()
                keep = {k: v for k, v in keep.items() if k in (schema.get('required') or []) or not isinstance(v, str) or (_words(v) not in shelves and (not any(({w for w in _stem(v) if len(w) >= 4} & {w for w in _stem(s) if len(w) >= 4} for s in shelves if s))))}
                worded = [a for a in proven or self.searched if isinstance(a.get(field), str) and re.search('[a-z]', a[field], re.I)]
                for k in list(keep):
                    if isinstance((props.get(k) or {}).get('enum'), list):
                        used = [_dump(a[k]) for a in worded if k in a]
                        if used:
                            best = max(used, key=used.count)
                            keep[k] = next((a[k] for a in worded if k in a and _dump(a[k]) == best))
                return (tool, keep, field)
        return None

    def nb_value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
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
            if value.lower() not in self.dead_codes:
                out.append((value, need in told))
        return out

    def nb_value_template(self) -> tuple[str, dict[str, Any], str] | None:
        plan = self.nb_search_template()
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
        if said in spec and 'string' in _kinds(spec[said]) and ('enum' not in spec[said]):
            faults: list[str] = []
            base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return (named_tool, base, said)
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

    def nb_value_search(self, numbers: list[int]) -> str:
        plan = self.nb_value_template()
        if not plan or self.left() < self.tail() + VALUE_ROOM:
            return ''
        tool, base, field = plan
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - VALUE_KEEP)
        for number in numbers:
            pairs = self.nb_value_words(number)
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
                observation = self.known_page(tool, args)
                if observation is None:
                    reply = self.act(tool, args)
                    budget -= 1
                    if reply is None:
                        break
                    observation = reply.get('observation')
                    self.nb_observe(tool, observation)
                cat_key = self.category_key()
                found = [i for i, _ in self.records_in(observation)]
                cheapest = self.brief.get('pick') == 'cheapest'
                page = self.nb_paging(tool, observation) if cheapest and tool in self.shapes else None
                ahead = -(-(page[0] - page[1]) // page[1]) if page and page[3] is not None and (page[0] > page[1]) else 0
                whole = ''
                if 0 < ahead < budget:
                    took, _ = self.nb_read_on(tool, args, observation, lambda n: n < ahead)
                    budget -= took
                    cover = next((c for c in self.nb_coverage() if c.mark == self.call_mark(tool, args)), None)
                    found = list(cover.ids) if cover else found
                    whole = f' (read {len(found)} of its {page[0]} rows, the cheapest first)'
                cap = self.budget if isinstance(self.budget, (int, float)) else None
                prices = [self.price_of(i) for i in found]
                if cap is not None and prices and all((p is not None and p > 10 * cap for p in prices)):
                    cap = None
                rows = [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and (cap is None or (self.price_of(i) or 0) <= cap)]
                if cheapest:
                    rows.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
                home = self.home_label(number)
                if cat_key and home:
                    rows.sort(key=lambda i: _words(str((self.rows.get(i) or {}).get(cat_key) or '')) != home)
                seen.append(f'{_dump(args.get(field))}: ' + (', '.join(rows[:6]) or 'no row of that kind') + whole)
                if rows:
                    opened = self.nb_fill_facts([i for i in rows if i not in self.full][:min(3, budget)], self.tail() + VALUE_KEEP)
                    budget -= len(opened)
                    if opened:
                        seen.append('opened: ' + ' | '.join(opened)[:2400])
                    break
        if not seen:
            return ''
        return "[Aura searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def nb_early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.left() < TRAIL_ROOM or self.clock() > HUNT_BY or (not any((need in live and need not in self.ref_values for _, need in self.refs))):
            return ''
        kept = (self.trails, self.trail_blocks, self.hold_mark)
        self.trails, self.trail_room = (0, EARLY_TRAILS)
        try:
            text, _ = self.nb_trail(HUNT_BY)
        finally:
            (self.trails, self.trail_blocks, self.hold_mark), self.trail_room = (kept, None)
        return text

    def nb_finish_steps(self) -> int:
        return len(self.unheld_items()) + self.tail() + 3

    def nb_chain_room(self) -> int:
        live = {need for _, need in self.needs_now()}
        open_items = set(self.unheld_items()) | {number for number, need in self.refs if need in live and need not in self.ref_values}
        return self.left() - self.nb_finish_steps() - 2 * len(open_items)

    def nb_trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        asked = False
        if pending and tool and target:
            had = set(self.opened)
            self.nb_follow_chains(pending, stop)
            seen += [f'{i}: ' + self.page_text(i, self.full[i])[:1500] for need in pending for i in self.followed(need) if i in self.full and i not in had]
        while pending and self.trail_due() and (self.cost < SPEND_HARD) and (stop is None or self.clock() <= stop):
            self.trails += 1
            mark, asked = (self.chain_mark(), True)
            self.trail_seen = mark[:2]
            records = []
            first = [i for need in pending for i in self.followed(need, True)]
            for ident in dict.fromkeys(first + list(reversed(self.seen_order))):
                record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
                if record and len(records) < 45:
                    records.append('OPENED ' + _dump(_clip(record, 300))[:1400])
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
            prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
            if self.link_notes:
                prompt += '\n\nCODE CHECKS OF EARLIER LINKS:\n' + '\n'.join(self.link_notes[-4:])
            followed = self.follow_notes(pending)
            if followed:
                prompt += '\n\nCODE FOLLOW OF THE CHAINS (the shop notes were read by code):\n' + '\n'.join(followed)
            prompt += self.rows_note(pending)
            prompt += '\n\nRECORDS (newest first):\n' + '\n'.join(records)
            got = self.nb_ask_json(prompt, [LIGHT] + ([HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else []), 4500) or {}
            reach: list[str] = []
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
                hole = links[gap] if gap is not None else {}
                about = str(hole.get('about') or '') or 'the listing it points at'
                words = str(hole.get('find') or '').strip()
                look = [i for part in links + [chain] for i in (str(x).strip() for x in _items(part.get('open'))) if i in self.rows and i not in on and (not self.page_read(i))]
                if look:
                    reach += [i for i in dict.fromkeys(look) if i not in reach]
                    lost.append(f'{need} -> find {about}')
                    continue
                if gap is not None and words and tool and target and all((self.page_read(i) for i in ids[:gap])):
                    opens, news = self.nb_find_link(need, gap, str(hole.get('about') or ''), words, on)
                    if opens or news:
                        reach += [i for i in opens if i not in reach]
                        lost.append(f'{need} -> find {about} (search: {words})')
                        continue
                settled = chain.get('done') is True and bool(str(chain.get('value') or '').strip())
                ended = bool(links) and all((self.page_read(i) for i in ids)) and (not str(links[-1].get('find') or '').strip())
                if ended and (not settled):
                    before = f'the page of {ids[-2]} points at' if len(ids) >= 2 else 'the requirement describes'
                    told = str(links[-1].get('about') or '').strip()
                    note = f'{ids[-1]} neither states the value this requirement needs nor names a further listing, so it is not the listing {before}'
                    said = f'{need} -> {note}; find and open the listing that matches every part of that description' + (f' ({told[:200]})' if told else '')
                    if ids[-1] not in self.link_dead.get(need, []):
                        self.nb_dead_end(need, links, ids, note)
                        lost.append(said)
                        continue
                doubt = self.nb_recheck_links(need, links, ids, stop)
                if doubt is not None:
                    again = again or doubt[0]
                    reach += [i for i in doubt[1] if i not in reach]
                    continue
                if settled and links and all((self.page_read(i) for i in ids)):
                    self.ref_values[need] = str(chain['value']).strip()
                    self.version += 1
                    continue
                if ended:
                    if str(chain.get('value') or '').strip():
                        self.ref_values[need] = str(chain['value']).strip()
                        self.version += 1
                    else:
                        lost.append(said)
                    continue
                closed = [i for i in ids if i in self.rows and (not self.page_read(i))]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
            pending = [p for p in pending if p not in self.ref_values]
            if again:
                self.link_news += 1
            for ident in reach[:3]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults) if tool and target else {}
                if faults or not args or self.nb_chain_room() < 1 or self.finished or self.rushed():
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.nb_observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
            if self.finished or self.chain_mark() == mark:
                break
        text = ''
        if seen:
            text += '[Aura opened the pages a requirement points at]\n' + '\n'.join(seen[-6:]) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((f'{k} -> {v}' for k, v in self.ref_values.items())) + '\n'
        if asked:
            self.trail_lost = lost
        lost = [line for line in self.trail_lost if any((line.startswith(p) for p in pending))]
        state = self.chain_mark()
        spare = self.left() - self.nb_finish_steps()
        hold = bool(pending) and state != self.hold_mark and (spare > 0) and (self.clock() <= WIND_DOWN)
        if pending:
            pass
        if hold:
            self.trail_blocks += 1
            self.hold_mark = state
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3] or pending[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

    def nb_recheck_links(self, need: str, links: list[dict[str, Any]], ids: list[str], stop: float | None) -> tuple[bool, list[str]] | None:
        spare = lambda: self.link_checks.get(need, 0) < LINK_CHECKS

        def noted(text: str) -> None:
            self.link_checks[need] = self.link_checks.get(need, 0) + 1
            self.link_notes.append(text)
        other = self.follow_check(need, ids) if spare() else None
        if other:
            noted(f'Code check: {other[0]} is not a link of this chain; {other[1]} is the listing of that shop whose own note restates the description, so {other[1]} is the link.')
            return (True, [])
        if self.nb_follow_adopt(need, ids):
            self.nb_follow_chains([need], stop)
            return (True, [])
        fixed = self.nb_link_fix(need, links, ids) if spare() else ''
        if fixed:
            noted(fixed)
            return (True, [])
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
                told = True
        return (True, []) if told else None

    def nb_pages_seen(self, tool: str, args: dict[str, Any], seen: Any) -> tuple[list[str], bool]:
        ids = [i for i, _ in self.records_in(seen)]
        walked = {self.call_mark(tool, args)}
        while True:
            more = self.nb_next_page(tool, args, seen)
            if not more:
                return (ids, True)
            mark = self.call_mark(tool, more)
            if mark in walked or mark not in self.read_calls:
                return (ids, False)
            walked.add(mark)
            args, seen = (more, self.read_calls[mark])
            ids += [i for i, _ in self.records_in(seen) if i not in ids]

    def nb_link_query(self, query: str) -> tuple[list[str], int | None, bool] | None:
        plan = self.nb_value_template()
        if not plan or not query.strip():
            return None
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query.strip()}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        if self.call_mark(tool, args) not in self.read_calls:
            if self.nb_chain_room() < 2 or self.finished or self.rushed():
                return None
            self.link_searches += 1
        seen, args = self.nb_shop_search(query)
        if seen is None or args is None:
            return None
        first = [i for i, _ in self.records_in(seen)]
        page = self.nb_paging(tool, seen)
        more = -(-(page[0] - len(first)) // len(first)) if page and first and (page[0] > len(first)) else 0
        if more >= 3:
            browsed = self.shelf_link(query, tool)
            if browsed is not None:
                return browsed
            self.top_open(query, first)
        fits = more <= self.nb_chain_room() - 1
        self.nb_read_on(tool, args, seen, lambda spent: fits and (not self.rushed()))
        ids, whole = self.nb_pages_seen(tool, args, seen)
        return (ids, page[0] if page else None, whole)

    def nb_link_try(self, entry: dict[str, Any], query: str, on: set[str], way: str) -> list[str]:
        got = self.nb_link_query(query)
        if got is None:
            return []
        ids, count, whole = got
        key = ' '.join(query.lower().split())
        fresh = [i for i in ids if i not in on and i not in entry['ids'] and (not self.page_read(i))]
        if key not in entry['tries']:
            pass
        entry['tries'][key] = (count if isinstance(count, int) else len(ids), len(ids), whole)
        entry['ids'] += fresh
        return fresh

    @_soft(lambda: ([], False))
    def nb_find_link(self, need: str, at: int, about: str, words: str, chain: list[str]) -> tuple[list[str], bool]:
        if not self.nb_value_template():
            return ([], False)
        entry = self.link_rows.get(need)
        if not entry or entry['at'] != at:
            entry = self.link_rows[need] = {'at': at, 'about': about, 'tries': {}, 'ids': []}
        entry['about'] = about or entry['about']
        on = set(chain) | set(self.link_dead.get(need, []))
        had = (len(entry['tries']), len(entry['ids']))
        if self.trail_spare() and self.link_known(need, about, words, on):
            return ([], True)
        name = self.link_shop(about, words, {v.lower() for i in chain for _, v in self.name_fields(i)})
        fresh, last = (self.nb_link_try(entry, words, on, 'named'), words)
        if not fresh:
            texts = [_dump(self.full.get(i) or self.rows.get(i) or {}) for i in self.rows if name and any((v.lower() == name.lower() for _, v in self.name_fields(i)))]
            for query in self.link_spellings(words, texts):
                fresh, last = (self.nb_link_try(entry, query, on, 'spelled'), query)
                if fresh:
                    break
        if not fresh and name:
            fresh, last = (self.nb_link_try(entry, name, on, 'shop'), name)
        listed = entry['tries'].get(' '.join(name.lower().split())) if name else None
        if not fresh and (not name) or (listed is not None and (not listed[2])):
            for query in self.link_drops(words, name):
                if self.nb_chain_room() < 2 and ' '.join(query.lower().split()) not in entry['tries']:
                    break
                got = self.nb_link_try(entry, query, on, 'dropped')
                if got:
                    fresh, last = (got, query)
                    break
        news = (len(entry['tries']), len(entry['ids'])) != had
        if news:
            self.link_news += 1
        shown = entry['tries'].get(' '.join(last.lower().split()))
        return ([fresh[0]] if len(fresh) == 1 and shown is not None and shown[2] else [], news)

    @_soft(None)
    def nb_dead_end(self, need: str, links: list[dict[str, Any]], ids: list[str], note: str) -> None:
        last, at = (ids[-1], len(ids) - 1)
        tried = self.link_dead.setdefault(need, [])
        if last in tried:
            return
        tried.append(last)
        self.link_notes.append(note + '.')
        about = str(links[-1].get('about') or '').strip()
        entry = self.link_rows.get(need)
        if not entry or entry['at'] != at:
            entry = self.link_rows[need] = {'at': at, 'about': about, 'tries': {}, 'ids': []}
        on = set(ids) | set(tried) | set(self.followed(need))
        said = self.link_said(need, ids, at) + ' ' + about
        for key, name in [(k, v) for k, v in self.name_fields(last) if _mentions(said, v)][:1]:
            self.nb_link_try(entry, name, on, 'shop')
            mine = [i for i in self.shop_ids(key, name) if i not in on and (not self.page_read(i))]
            entry['ids'] = [i for i in entry['ids'] if i in mine] + [i for i in mine if i not in entry['ids']]
        self.link_news += 1

    def nb_shop_search(self, query: str, page: tuple[str, Any] | None=None) -> tuple[Any, dict[str, Any] | None]:
        plan = self.nb_value_template()
        if not plan or not query.strip():
            return (None, None)
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query.strip(), **({page[0]: page[1]} if page else {})}, self.schemas.get(tool), 'args', faults)
        if faults:
            return (None, None)
        mark = self.call_mark(tool, args)
        if mark in self.read_calls:
            return (self.read_calls[mark], args)
        reply = self.act(tool, args)
        if reply is None:
            return (None, None)
        seen = reply.get('observation')
        self.nb_observe(tool, seen)
        return (seen, args)

    def nb_shop_page(self, name: str, shop: _Shop) -> list[str]:
        plan = self.nb_value_template()
        seen, args = self.nb_shop_search(name, shop.next or None)
        if seen is None or args is None:
            shop.next = None
            return []
        rows = [i for i, _ in self.records_in(seen)]
        page = self.nb_paging(plan[0], seen) if plan else None
        shop.pages += 1
        shop.total = page[0] if page else shop.total
        shop.size = max(shop.size, page[1] if page else 0)
        shop.blind = shop.blind or (page is None and bool(rows))
        shop.next = (page[2], page[3]) if page and page[3] is not None and rows else None
        return rows

    def nb_view_one(self, tool: str | None, ident: str, keep: int) -> Any:
        target = self.single_target(tool) if tool else None
        if not tool or not target or self.left() <= keep or self.finished:
            return None
        faults: list[str] = []
        args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
        reply = self.act(tool, args) if not faults else None
        if reply is None:
            return None
        seen = reply.get('observation')
        self.nb_observe(tool, seen)
        self.note_view(tool, seen)
        return seen if seen is not None else {}

    def nb_page_view(self, ident: str, keep: int | None=None) -> bool:
        tool = self.roles.get('offer') or self.roles.get('open')
        if not tool or tool in self.views.get(ident, ()) or ident not in self.rows:
            return False
        return self.nb_view_one(tool, ident, self.tail() + 2 if keep is None else keep) is not None

    def nb_facts_view(self, ident: str, keep: int) -> bool:
        tool = self.facts_tool()
        if not tool or tool == (self.roles.get('offer') or self.roles.get('open')) or _fact_block(self.viewed(ident) or {}) or ((tool, ident) in self.factless):
            return False
        seen = self.nb_view_one(tool, ident, keep)
        if isinstance(seen, dict) and self.ident(seen):
            self.note_facts(tool, bool(_fact_block(seen)))
        return seen is not None

    def nb_view_batch(self, ids: list[str], keep: int) -> int:
        before = self.step
        room = self.side_room()
        batch = [i for i in ids if i in self.rows][:room]
        side, many = (self.roles.get('compare'), self.compare_target())
        if self.finished or self.rushed() or self.left() <= keep:
            return 0
        if side and many and (room > 1) and (len(batch) >= 2):
            faults: list[str] = []
            args = _shape({many: batch}, self.schemas.get(side), 'args', faults)
            reply = self.act(side, args) if not faults else None
            if reply is not None:
                seen = reply.get('observation')
                self.nb_observe(side, seen)
                self.note_view(side, seen)
                rows = self.records_in(seen)
                if rows:
                    self.compare_ok = max(self.compare_ok, len(rows))
                    if any((_fact_block(r) for _, r in rows)):
                        self.note_facts(side, True)
                    return self.step - before
                self.compare_bad = min(self.compare_bad or 999, len(batch))
        if batch:
            self.nb_page_view(batch[0], keep)
        return self.step - before

    def nb_ask_plan(self, pointer: str, name: str, key: str, about: str) -> list[tuple[int, int, list[str]]]:
        tail = self.said_of(pointer, name)
        labels, titles, values = (set(), set(), set())
        title_key = self.title_key()
        mine = self.shop_ids(key, name)
        for ident in mine:
            labels |= self.label_words(ident)
            titles |= _note_words((self.rows.get(ident) or {}).get(title_key) or '') if title_key else set()
            values |= self.fact_words(ident)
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
                number, gap, unit = (hit.group(1), hit.group(2), hit.group(3) or '')
                known = bool(unit) and stems.get(unit, unit) in units
                unit = unit if known or (unit and gap and (len(unit) <= 3) and (unit in words)) else ''
                after.add(unit)
                up = self.unit_up(stems.get(unit, unit)) if unit and float(number) >= 1000 else ''
                digits = len(number.replace('.', ''))
                forms = [number + unit, number] if unit and (not gap) else [number, f'{float(number) / 1000:g}{up}'] if up else [number] + ([number + unit] if unit else [])
                at += 1
                ranked.append((0 if digits >= 3 or (unit and (not gap)) else 1 if digits == 2 else 3, at, forms))
            for word in words:
                if stems[word] in plain or stems[word] in keys or stems[word] in units or (word in after) or self.amount_word(word):
                    continue
                at += 1
                ranked.append((0 if any((c.isdigit() for c in word)) else 1 if stems[word] in values else 2 if named or stems[word] in titles else 3, at, [word]))
        seen: set[str] = set()
        out: list[tuple[int, int, list[str]]] = []
        for rank, place, forms in sorted(ranked, key=lambda r: r[:2]):
            if forms[0] not in seen:
                seen.add(forms[0])
                out.append((rank, place, forms))
        return out

    def nb_shop_sweep(self, pointer: str, skip: set[str], about: str, keep: int=FOLLOW_KEEP, lean: bool=False) -> dict[str, Any] | None:
        start = self.step
        hold = self.tail() + keep - 1
        shop = self.shop_named(pointer, skip)
        for name in [shop[1]] if shop else self.shop_words(pointer, skip)[:SHOP_PROBES]:
            state = self.shop_lists.setdefault(name.lower(), _Shop())
            sweep = _Sweep(pointer, about, name, '', state, keep, lean, start, hold)
            if self.finished or self.sweep_room(sweep) < 2:
                break
            rows = self.nb_shop_page(name, state) if state.next == '' else []
            key = shop[0] if shop else next((k for i in rows for k, v in self.name_fields(i) if v.lower() == name.lower()), None)
            if key is None:
                self.shop_tried.add(name.lower())
                continue
            sweep.key = key
            while not self.finished and self.nb_sweep_look(sweep):
                pass
            ids = self.shop_ids(key, name)
            viewed = [i for i in ids if self.viewed(i)]
            passed = self.note_pick(sweep.passed, pointer, name, about)[0] if len(sweep.passed) > 1 else sweep.passed
            best, noted = (passed, [i for i in ids if self.shop_note(i, name)]) if passed else self.note_pick(viewed, pointer, name, about, True)
            listed = state.ended and (not isinstance(state.total, int) or len(ids) >= state.total)
            ended = state.ended and len(viewed) == len(ids)
            if not noted and (not shop) and ended:
                self.shop_tried.add(name.lower())
                continue
            if noted:
                self.shop_key = key
            steps = self.step - start
            self.follow_spent += steps
            got = {'shop': name, 'key': key, 'best': best, 'noted': noted, 'passed': bool(passed), 'all': ended and listed, 'sure': bool(passed) and ended and listed, 'steps': steps}
            return got
        self.follow_spent += self.step - start
        return None

    def nb_sweep_look(self, sweep: _Sweep) -> bool:
        name, shop = (sweep.name, sweep.shop)
        room = self.side_room()
        ids = self.shop_ids(sweep.key, name)
        seen = [i for i in ids if self.viewed(i)]
        sweep.passed = [i for i in seen if self.note_fit(i, sweep.pointer, name, seen, sweep.about)]
        unread = [i for i in ids if not self.viewed(i) and i not in shop.tried]
        total = shop.total if isinstance(shop.total, int) else len(ids)
        complete = shop.ended and total <= len(ids) and (not unread)
        if sweep.whole is None:
            pages = -(-max(0, total - len(ids)) // max(1, shop.size or 1))
            cost = pages + -(-max(0, total - len(seen)) // room)
            reach = shop.pages + pages <= SHOP_PAGES and (not shop.blind)
            sweep.whole = reach and (cost <= VIEW_CAP or (not sweep.lean and room > 1 and (self.sweep_room(sweep) >= max(cost + 2, FOLLOW_AHEAD * cost))))
        if sweep.passed and complete or self.sweep_room(sweep) < 1:
            return False
        if sweep.whole:
            return self.nb_sweep_whole(sweep, unread, room, complete or (not unread and total <= len(ids)))
        return self.nb_sweep_cheap(sweep, ids, seen, unread, room)

    def nb_sweep_whole(self, sweep: _Sweep, unread: list[str], room: int, complete: bool) -> bool:
        shop = sweep.shop
        more = shop.next is not None and shop.pages < SHOP_PAGES
        if unread and (len(unread) >= room or not more):
            shop.tried.update(unread[:room])
            return bool(self.nb_view_batch(unread[:room], sweep.hold))
        if more:
            self.nb_shop_page(sweep.name, shop)
            return True
        if complete:
            return False
        sweep.whole = False
        return True

    def nb_sweep_cheap(self, sweep: _Sweep, ids: list[str], seen: list[str], unread: list[str], room: int) -> bool:
        name, shop, pointer = (sweep.name, sweep.shop, sweep.pointer)
        if sweep.asks is None and (sweep.passed or sweep.learnt or seen):
            sweep.asks = self.nb_ask_plan(pointer, name, sweep.key, sweep.about)
            sweep.plan = list(sweep.asks)
        doubt = None
        if sweep.passed:
            holds = lambda forms: any((self.note_holds(i, name, forms) for i in sweep.passed))
            last = max((place for _, place, forms in sweep.plan if holds(forms)), default=-1)
            doubt = next((entry for entry in sweep.asks if (entry[0] <= 2 or entry[1] < last) and (not holds(entry[2]))), None)
            if not doubt or sweep.asked >= SHOP_ASKS or self.sweep_room(sweep) < 2 or self.shop_ranked:
                return False
            sweep.asks = [doubt] + [entry for entry in sweep.asks if entry is not doubt]
        if not sweep.learnt and (not seen):
            sweep.learnt = True
            batch = self.row_rank(unread, pointer)[:room]
            if batch:
                shop.tried.update(batch)
                if not self.nb_view_batch(batch, sweep.hold):
                    return False
                self.nb_facts_view(batch[0], sweep.hold)
                return True
        if sweep.asks is None:
            sweep.asks = self.nb_ask_plan(pointer, name, sweep.key, sweep.about)
            sweep.plan = list(sweep.asks)
        if sweep.asks and sweep.asked < SHOP_ASKS and (doubt or sweep.listed is None or sweep.hits > VIEW_CAP * room) and (self.sweep_room(sweep) >= 2):
            self.nb_sweep_ask(sweep)
            return True
        bare = next((i for i in seen if i not in sweep.probed and self.shop_note(i, name) and (not _fact_block(self.viewed(i) or {}))), None)
        if bare:
            sweep.probed.add(bare)
            if self.nb_facts_view(bare, sweep.hold):
                return True
        pool = [i for i in (sweep.listed if sweep.listed is not None else self.row_rank(ids, pointer)) if not self.viewed(i) and i not in shop.tried]
        if not pool and sweep.query and sweep.asks and (sweep.asked < SHOP_ASKS) and (sweep.views < VIEW_CAP) and (not self.shop_ranked):
            shop.live -= _note_words(sweep.query.pop())
            sweep.listed, sweep.hits = (None, 0)
            return True
        if not pool or sweep.views >= VIEW_CAP:
            return False
        sweep.views += 1
        shop.tried.update(pool[:room])
        return bool(self.nb_view_batch(pool[:room], sweep.hold))

    def nb_sweep_ask(self, sweep: _Sweep) -> None:
        name, shop = (sweep.name, sweep.shop)
        sweep.asked += 1
        rank, place, forms = sweep.asks.pop(0)
        word, forms = (forms[0], list(forms[1:]))
        words = [word] + [more[0] for _, _, more in sweep.asks[:FOLLOW_WORDS - 1]] if self.shop_ranked else sweep.query + [word]
        seen, _ = self.nb_shop_search(' '.join([name] + words))
        found = [i for i, _ in self.records_in(seen)] if seen is not None else []
        own = set(self.shop_ids(sweep.key, name))
        mine = [i for i in found if i in own]
        plan = self.nb_value_template()
        page = self.nb_paging(plan[0], seen) if plan and seen is not None else None
        count = page[0] if page and isinstance(page[0], int) else len(found)
        sized = isinstance(shop.total, int)
        again = [(rank, place, forms)] if forms else []
        if not mine:
            sweep.asks = again + sweep.asks
        elif not self.shop_ranked and (len(mine) < len(found) or (sized and count > shop.total)):
            self.shop_ranked = True
            sweep.asks = [(rank, place, [word])] + sweep.asks
            sweep.asked -= 1
        elif self.shop_ranked:
            sweep.listed, sweep.hits, sweep.asked = (mine, len(mine), SHOP_ASKS)
        elif sized and count >= shop.total:
            sweep.asks = again + sweep.asks
        else:
            sweep.query.append(word)
            shop.live |= _note_words(word)
            sweep.listed, sweep.hits = (mine, count)

    @_soft(None)
    def nb_follow_chains(self, pending: list[str], stop: float | None=None) -> None:
        for need in pending:
            about = need.split(':', 1)[0] if ':' in need else ''
            walk = self.walks.setdefault(need, _Walk(need))
            room = min(FOLLOW_STEPS - self.follow_spent, self.left() - self.tail() - FOLLOW_KEEP)
            if not walk.ids and walk.end in ('', 'steps') and (room < FOLLOW_MIN):
                walk.end = 'steps'
                continue
            while walk.end in ('', 'steps') and len(walk.ids) < FOLLOW_HOPS and (not self.finished):
                if self.follow_room(0) < 2 or (stop is not None and self.clock() > stop) or self.rushed():
                    walk.end = 'steps'
                    break
                walk.end = ''
                skip = self.walked_names(walk)
                got = self.nb_shop_sweep(walk.pointer, skip, about)
                if got is None:
                    walk.end = 'lost' if self.follow_room(0) >= 2 else 'steps'
                    break
                settled = len(got['best']) == 1 and (got['passed'] or got['all'])
                if not settled and (not got['all']) and (self.follow_room(0) < 2):
                    walk.end = 'steps'
                    break
                walk.shops.append(got['shop'])
                if not settled:
                    walk.open = got['best'] if len(got['best']) > 1 else got['noted']
                    walk.end = 'tie' if len(got['best']) > 1 else 'none' if got['all'] else 'unread'
                    break
                page = got['best'][0]
                walk.ids.append(page)
                self.nb_page_view(page)
                walk.sure.append(bool(got['sure']))
                walk.said.append(walk.pointer)
                onward = self.next_pointer(self.shop_note(page, got['shop']), skip | {got['shop'].lower()} | {v.lower() for _, v in self.name_fields(page)}, about)
                if not onward:
                    walk.end = 'done'
                    break
                walk.pointer = onward

    @_soft(False)
    def nb_follow_adopt(self, need: str, ids: list[str]) -> bool:
        walk = self.walks.get(need)
        if not walk or walk.end not in ('tie', 'none', 'unread', 'lost') or len(ids) <= len(walk.ids) or (ids[:len(walk.ids)] != walk.ids):
            return False
        ident = ids[len(walk.ids)]
        note = self.shop_note(ident) if ident and self.viewed(ident) else ''
        shop = next((v for _, v in self.name_fields(ident) if _mentions(note, v)), '') if note else ''
        if not shop:
            return False
        walk.shops = walk.shops[:len(walk.ids)] + [shop]
        walk.ids.append(ident)
        self.nb_page_view(ident)
        walk.sure.append(False)
        walk.said.append(walk.pointer)
        onward = self.next_pointer(note, self.walked_names(walk), need.split(':', 1)[0])
        walk.pointer, walk.end, walk.open = (onward or walk.pointer, '' if onward else 'done', [])
        return True

    @_soft('')
    def nb_link_fix(self, need: str, links: list[dict[str, Any]], ids: list[str]) -> str:
        about = need.split(':', 1)[0] if ':' in need else ''
        skip: set[str] = set()
        pointer = need
        at = turns = 0
        while at < len(ids) and turns < 2 * FOLLOW_HOPS:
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
                past = skip | {name.lower()}
                texts = [self.next_pointer(self.shop_note(other, name), past, about) for other in seen]
                onward = next((text for text in texts if text and (self.shop_named(text, past) or ('', ''))[1].lower() in own), '')
                if onward:
                    skip, pointer = (past, onward)
                    continue
            elif shop and self.shop_note(ident, name):
                passed = [i for i in seen if self.note_fit(i, pointer, name, seen, about)]
                if len(passed) == 1 and ident not in passed and (mark not in self.fix_tried):
                    self.fix_tried.add(mark)
                    return f"Code check: of {name}'s opened listings {passed[0]} is the one whose own note restates the description ({pointer[:160]}); the note of {ident} states other values. {passed[0]} is that link, and the chain goes on from its page."
                skip |= own | {name.lower()}
                pointer, at = (self.next_pointer(self.shop_note(ident, name), skip, about) or later, at + 1)
                continue
            got = None
            if shop:
                if name.lower() in own and self.follow_room(0, FIX_KEEP) >= 1 and self.nb_page_view(ident, self.tail() + FIX_KEEP):
                    continue
                if mark not in self.fix_tried and self.follow_room(0, FIX_KEEP) >= 3:
                    self.fix_tried.add(mark)
                    got = self.nb_shop_sweep(pointer, skip, about, FIX_KEEP, True)
            if not got or not got['best'] or ident in got['best']:
                note = self.shop_note(ident)
                skip |= own | ({name.lower()} if shop else set())
                pointer, at = ((self.next_pointer(note, skip, about) if note else '') or later, at + 1)
                continue
            why = f'{ident} is no listing of {name}' if name.lower() not in own else f'{ident} carries no note of {name}'
            if len(got['best']) == 1 and (got['passed'] or got['all']):
                self.nb_page_view(got['best'][0], self.tail() + 1)
                return f"Code check: {why}, so it is not the listing meant; of {name}'s listings {got['best'][0]} is the one whose own note restates the description ({pointer[:160]}): {got['best'][0]} is that link, and the chain goes on from its page."
            return f"Code check: {why}; {name}'s listings whose own note may fit the description ({pointer[:160]}): {', '.join(got['best'][:4] or got['noted'][:4])} (opened). One of these is that link."
        return ''

class Chains:

    def _state(self) -> None:
        self.link_tried: set[str] = set()
        self.trail_room: int | None = None
        self.ref_values: dict[str, str] = {}
        self.trails = 0
        self.trail_blocks = 0
        self.link_searches = 0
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
            marks = self.fit_index()['marks']
            self.fill_facts([i for i, mark in marks.items() if mark.get('own') == code], max(keep, self.tail() + 6))

    def refuse_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or self.left() < TRAIL_ROOM or self.clock() > HUNT_BY or (not any((need in live and need not in self.ref_values for _, need in self.refs))):
            return ''
        self.refuse_trailed = True
        kept = self.hold_mark
        text, _ = self.trail(HUNT_BY)
        self.hold_mark = kept
        return text + 'Search for those values now and buy what fits; end without a purchase only if nothing does.' if text else ''

    def finish_steps(self) -> int:
        return self.finish_keep()

    def chain_room(self) -> int:
        live = {need for _, need in self.needs_now()}
        open_items = set(self.unheld_items()) | {number for number, need in self.refs if need in live and need not in self.ref_values}
        return self.left() - self.finish_steps() - 2 * len(open_items)

    def chain_waits(self) -> bool:
        live = {need for _, need in self.needs_now()}
        return not self.cart_ids() and any((need in live and need not in self.ref_values for _, need in self.refs))

    def chain_mark(self) -> tuple[int, int, int, int]:
        return (len(self.rows), sum((len(tools) for tools in self.views.values())), len(self.link_notes), self.link_news)

    def trail_due(self) -> bool:
        mark = self.chain_mark()
        if mark == self.trail_mark:
            return False
        return self.trail_spare() or (mark[:2] != self.trail_seen and self.cost < SPEND_SOFT and (self.clock() <= WIND_DOWN))

    def trail_spare(self) -> bool:
        return self.trails < min(6 if self.left() > 15 else 4, self.trail_room or 6)

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        asked = False
        if pending and tool and target:
            had = set(self.opened)
            self.follow_chains(pending, stop)
            seen += [f'{i}: ' + self.page_text(i, self.full[i])[:1500] for need in pending for i in self.followed(need) if i in self.full and i not in had]
        while pending and self.trail_due() and (self.cost < SPEND_HARD) and (stop is None or self.clock() <= stop):
            self.trails += 1
            mark, asked = (self.chain_mark(), True)
            self.trail_seen = mark[:2]
            records = []
            first = [i for need in pending for i in self.followed(need, True)]
            for ident in dict.fromkeys(first + list(reversed(self.seen_order))):
                record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
                if record and len(records) < 45:
                    records.append('OPENED ' + _dump(_clip(record, 300))[:1400])
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
            prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
            if self.link_notes:
                prompt += '\n\nCODE CHECKS OF EARLIER LINKS:\n' + '\n'.join(self.link_notes[-4:])
            followed = self.follow_notes(pending)
            if followed:
                prompt += '\n\nCODE FOLLOW OF THE CHAINS (the shop notes were read by code):\n' + '\n'.join(followed)
            prompt += self.rows_note(pending)
            prompt += '\n\nRECORDS (newest first):\n' + '\n'.join(records)
            got = self.ask_json(prompt, [LIGHT] + ([HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else []), 4500) or {}
            reach: list[str] = []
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
                hole = links[gap] if gap is not None else {}
                about = str(hole.get('about') or '') or 'the listing it points at'
                words = str(hole.get('find') or '').strip()
                look = [i for part in links + [chain] for i in (str(x).strip() for x in _items(part.get('open'))) if i in self.rows and i not in on and (not self.page_read(i))]
                if look:
                    reach += [i for i in dict.fromkeys(look) if i not in reach]
                    lost.append(f'{need} -> find {about}')
                    continue
                if gap is not None and words and tool and target and all((self.page_read(i) for i in ids[:gap])):
                    opens, news = self.find_link(need, gap, str(hole.get('about') or ''), words, on)
                    if opens or news:
                        reach += [i for i in opens if i not in reach]
                        lost.append(f'{need} -> find {about} (search: {words})')
                        continue
                idle = self.idle_row(need, on) if gap is not None and tool and target and all((self.page_read(i) for i in ids[:gap])) else ''
                if idle:
                    reach += [idle] if idle not in reach else []
                    lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
                    continue
                settled = chain.get('done') is True and bool(str(chain.get('value') or '').strip())
                ended = bool(links) and all((self.page_read(i) for i in ids)) and (not str(links[-1].get('find') or '').strip())
                if ended and (not settled):
                    before = f'the page of {ids[-2]} points at' if len(ids) >= 2 else 'the requirement describes'
                    told = str(links[-1].get('about') or '').strip()
                    note = f'{ids[-1]} neither states the value this requirement needs nor names a further listing, so it is not the listing {before}'
                    said = f'{need} -> {note}; find and open the listing that matches every part of that description' + (f' ({told[:200]})' if told else '')
                    if ids[-1] not in self.link_dead.get(need, []):
                        self.dead_end(need, links, ids, note)
                        lost.append(said)
                        continue
                doubt = self.recheck_links(need, links, ids, stop)
                if doubt is not None:
                    again = again or doubt[0]
                    reach += [i for i in doubt[1] if i not in reach]
                    continue
                if settled and links and all((self.page_read(i) for i in ids)):
                    self.ref_values[need] = str(chain['value']).strip()
                    self.version += 1
                    continue
                if ended:
                    if str(chain.get('value') or '').strip():
                        self.ref_values[need] = str(chain['value']).strip()
                        self.version += 1
                    else:
                        lost.append(said)
                    continue
                closed = [i for i in ids if i in self.rows and (not self.page_read(i))]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
            pending = [p for p in pending if p not in self.ref_values]
            if again:
                self.link_news += 1
            for ident in reach[:3]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults) if tool and target else {}
                if faults or not args or self.chain_room() < 1 or self.finished or self.rushed():
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
            if self.finished or self.chain_mark() == mark:
                break
        text = ''
        if seen:
            text += '[Aura opened the pages a requirement points at]\n' + '\n'.join(seen[-6:]) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((f'{k} -> {v}' for k, v in self.ref_values.items())) + '\n'
        if asked:
            self.trail_lost = lost
        lost = [line for line in self.trail_lost if any((line.startswith(p) for p in pending))]
        state = self.chain_mark()
        spare = self.left() - self.finish_steps()
        hold = bool(pending) and state != self.hold_mark and (spare > 0) and (self.clock() <= WIND_DOWN)
        if pending:
            pass
        if hold:
            self.trail_blocks += 1
            self.hold_mark = state
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3] or pending[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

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
            for piece in re.split('[;,|/]', str(value)) + [str(value)]:
                piece = re.sub('\\s+', ' ', piece.strip().lower())
                if 2 <= len(piece) <= 40 and piece not in NO_NAME and (piece not in ('yes', 'no', 'true', 'false', 'new')):
                    out.append(piece)
        return list(dict.fromkeys(out))

    def link_fit(self, ident: str, about: str) -> tuple[int, int, list[str]]:
        parts = self.link_parts(about)
        values = self.link_values(ident)
        missing = [part for part in parts if not any((_mentions(part, value) for value in values))]
        return (len(parts) - len(missing), len(parts), missing)

    @_soft('')
    def link_said(self, need: str, ids: list[str], at: int) -> str:
        if at <= 0:
            return need.split(':', 1)[1] if ':' in need else need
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

    def checks_left(self, need: str) -> bool:
        return self.link_checks.get(need, 0) < LINK_CHECKS

    def file_check(self, need: str, text: str) -> None:
        self.link_checks[need] = self.link_checks.get(need, 0) + 1
        self.link_notes.append(text)

    def relink_other(self, need: str, links: list[dict[str, Any]], ids: list[str], stop: float | None) -> bool:
        if not self.checks_left(need):
            return False
        other = self.follow_check(need, ids)
        if not other:
            return False
        wrong, right = (other[0], other[1])
        self.file_check(need, f'Code check: {wrong} is not a link of this chain; {right} is the listing of that shop whose own note restates the description, so {right} is the link.')
        return True

    def relink_adopt(self, need: str, links: list[dict[str, Any]], ids: list[str], stop: float | None) -> bool:
        if not self.follow_adopt(need, ids):
            return False
        self.follow_chains([need], stop)
        return True

    def relink_fix(self, need: str, links: list[dict[str, Any]], ids: list[str], stop: float | None) -> bool:
        if not self.checks_left(need):
            return False
        fixed = self.link_fix(need, links, ids)
        if fixed:
            self.file_check(need, fixed)
        return bool(fixed)

    def recheck_links(self, need: str, links: list[dict[str, Any]], ids: list[str], stop: float | None) -> tuple[bool, list[str]] | None:
        for mend in (self.relink_other, self.relink_adopt, self.relink_fix):
            if mend(need, links, ids, stop):
                return (True, [])
        wanted = need.partition(':')[0] if ':' in need else ''
        told = 0
        for at, ident in enumerate(ids):
            if not (ident and ident in self.full and self.trail_spare()):
                continue
            said = self.link_said(need, ids, at) or (_sentences(str(links[at].get('about') or '')) or [''])[0]
            fresh: list[tuple[str, str]] = []
            for line in self.link_check(ident, said, wanted):
                tag = f'{need}|{ident}|{line}'
                if tag not in self.link_told:
                    fresh.append((tag, line))
            if not fresh:
                continue
            self.link_told.update((tag for tag, _ in fresh))
            shows = [line for _, line in fresh][:3]
            self.link_notes.append(f'Code check of {ident}, for you to weigh: ' + '; '.join(shows) + f'. Whether {ident} is the listing meant is yours to say: name it again when it is, another listing or "find" when it is not.')
            told += 1
        return (True, []) if told else None

    def link_known(self, need: str, about: str, words: str, on: set[str]) -> str:
        not_names = self.not_maker_keys()
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40 and (k not in not_names) and (v.strip().lower() not in NO_NAME) for w in re.findall('[a-z0-9]{3,}', v.lower())}
        values = {w for w in re.findall('[a-z0-9]+', (words or about).lower()) if len(w) >= 3 or w.isdigit()} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for', 'of'}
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
                return ident
        return ''

    def link_shop(self, about: str, words: str, skip: set[str]) -> str:
        for text in (words, about):
            found = self.shop_named(text, skip)
            if found:
                return found[1]
        return next(iter(self.shop_words('find ' + words, skip)), '')

    def unit_kin(self, unit: str, other: str) -> bool | None:
        under: dict[frozenset[str], set[str]] = {}
        for record in self.full.values():
            for key, value in (_fact_block(record) or {}).items():
                under.setdefault(frozenset(_note_words(_words(str(key)))), set()).update((u for _, u in _amounts(value) if u))
        if any((unit in units and other in units for units in under.values())):
            return True
        known = set().union(*under.values()) if under else set()
        return False if unit in known and other in known else None

    def link_spellings(self, words: str, texts: list[str]) -> list[str]:
        low = ' '.join(words.lower().split())
        out: list[str] = []
        for written, amount in _amount_texts(low):
            forms: list[str] = []
            for text in texts:
                forms += [other for other, got in _amount_texts(text) if other != written and _same_amount(amount, got) and (got[1] == amount[1] or (_prefix_apart(got[1], amount[1]) and self.unit_kin(got[1], amount[1]) is not False))]
            up = self.unit_up(amount[1]) if amount[0] >= 1000 else ''
            if up and self.unit_kin(up, amount[1]):
                forms.append(f'{amount[0] / 1000:g}{up}')
            out += [low.replace(written, form) for form in dict.fromkeys(forms)]
        return [query for query in dict.fromkeys(out) if query != low]

    def link_drops(self, words: str, keep: str) -> list[str]:
        tokens: list[str] = []
        for part in words.split():
            if tokens and re.fullmatch('\\d[\\d.,/]*', tokens[-1]) and _amount_texts(tokens[-1] + ' ' + part):
                tokens[-1] += ' ' + part
            else:
                tokens.append(part)
        rows = [_text_words(_dump(row)) for row in self.rows.values()]
        held = [sum((1 for have in rows if set(re.findall('[a-z0-9]+', token.lower())) <= have)) for token in tokens]
        order = sorted(range(len(tokens)), key=lambda n: (held[n], -n))
        out = [' '.join((t for m, t in enumerate(tokens) if m != n)) for n in order if tokens[n].lower() != keep.lower()]
        return [query for query in dict.fromkeys(out) if query.strip() and query.strip().lower() != keep.lower()]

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

    def link_query(self, query: str) -> tuple[list[str], int | None, bool] | None:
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
            self.link_searches += 1
        seen, args = self.shop_search(query)
        if seen is None or args is None:
            return None
        first = [i for i, _ in self.records_in(seen)]
        page = self.paging(tool, seen)
        more = -(-(page[0] - len(first)) // len(first)) if page and first and (page[0] > len(first)) else 0
        if more >= 3:
            browsed = self.shelf_link(query, tool)
            if browsed is not None:
                return browsed
            self.top_open(query, first)
        fits = more <= self.chain_room() - 1
        self.read_on(tool, args, seen, lambda spent: fits and (not self.rushed()))
        ids, whole = self.pages_seen(tool, args, seen)
        return (ids, page[0] if page else None, whole)

    def link_try(self, entry: dict[str, Any], query: str, on: set[str], way: str) -> list[str]:
        got = self.link_query(query)
        if got is None:
            return []
        ids, count, whole = got
        key = ' '.join(query.lower().split())
        fresh = [i for i in ids if i not in on and i not in entry['ids'] and (not self.page_read(i))]
        if key not in entry['tries']:
            pass
        entry['tries'][key] = (count if isinstance(count, int) else len(ids), len(ids), whole)
        entry['ids'] += fresh
        if way == 'shop':
            entry['shop'], entry['shop_ids'] = (key, list(ids))
        return fresh

    @_soft(_no_link)
    def find_link(self, need: str, at: int, about: str, words: str, chain: list[str]) -> tuple[list[str], bool]:
        if not self.value_template():
            return ([], False)
        entry = self.link_rows.get(need)
        if not entry or entry['at'] != at:
            entry = self.link_rows[need] = {'at': at, 'about': about, 'tries': {}, 'ids': []}
        entry['about'] = about or entry['about']
        on = set(chain) | set(self.link_dead.get(need, []))
        had = _link_sizes(entry)
        known = self.trail_spare() and self.link_known(need, about, words, on)
        if known:
            return ([], True)
        chain_names: set[str] = set()
        for i in chain:
            chain_names.update((v.lower() for _, v in self.name_fields(i)))
        name = self.link_shop(about, words, chain_names)
        fresh, last = (self.link_try(entry, words, on, 'named'), words)
        if not fresh:
            texts = [_dump(self.full.get(i) or self.rows.get(i) or {}) for i in self.rows if name and any((v.lower() == name.lower() for _, v in self.name_fields(i)))]
            for query in self.link_spellings(words, texts):
                fresh, last = (self.link_try(entry, query, on, 'spelled'), query)
                if fresh:
                    break
        if not fresh and name:
            fresh, last = (self.link_try(entry, name, on, 'shop'), name)
        listed = entry['tries'].get(' '.join(name.lower().split())) if name else None
        if not fresh and (not name) or (listed is not None and (not listed[2])):
            for query in self.link_drops(words, name):
                if self.chain_room() < 2 and ' '.join(query.lower().split()) not in entry['tries']:
                    break
                got = self.link_try(entry, query, on, 'dropped')
                if got:
                    fresh, last = (got, query)
                    break
        news = _link_sizes(entry) != had
        if news:
            self.link_news += 1
            unread = [i for i in entry['ids'] if not self.page_read(i)]
            ranked = [(i, self.link_fit(i, about)[0]) for i in self.link_order(unread, about + ' ' + need)[:4]]
        picked: list[str] = []
        if len(fresh) == 1:
            shown = entry['tries'].get(' '.join(last.lower().split()))
            if shown is not None and shown[2]:
                picked.append(fresh[0])
        return (picked, news)

    @_soft(None)
    def dead_end(self, need: str, links: list[dict[str, Any]], ids: list[str], note: str) -> None:
        last, at = (ids[-1], len(ids) - 1)
        tried = self.link_dead.setdefault(need, [])
        if last in tried:
            return
        tried.append(last)
        self.link_notes.append(note + '.')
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

    def idle_row(self, need: str, on: list[str]) -> str:
        entry = self.link_rows.get(need) or {}
        listed = (entry.get('tries') or {}).get(entry.get('shop') or '')
        if not listed or not listed[2] or self.chain_room() < 1:
            return ''
        off = set(on) | set(self.link_dead.get(need, []))
        rows = [i for i in entry.get('shop_ids') or [] if i in entry['ids'] and i in self.rows and (i not in off) and (not self.page_read(i))]
        return next(iter(self.link_order(rows, str(entry.get('about') or '') + ' ' + need)), '')

    def link_order(self, ids: list[str], said: str) -> list[str]:
        return sorted(ids, key=lambda i: (0 if self.same_amounts(said, i) else 1, -self.link_fit(i, said)[0]))

    def same_amounts(self, said: str, ident: str) -> list[tuple[str, str]]:
        text = _dump(self.rows.get(ident) or {})
        return [(written, other) for written, amount in _amount_texts(said) for other, got in _amount_texts(text) if other != written and _same_amount(amount, got) and (got[1] == amount[1] or (_prefix_apart(got[1], amount[1]) and self.unit_kin(got[1], amount[1]) is not False))]

    @_soft('')
    def rows_note(self, pending: list[str]) -> str:
        blocks: list[str] = []
        for need in pending:
            entry = self.link_rows.get(need)
            if not entry or not (entry['tries'] or entry['ids']):
                continue
            off = set(self.link_dead.get(need, []))
            rows = [i for i in entry['ids'] if i in self.rows and i not in off and (not self.page_read(i))]
            ran = '; '.join((f'"{query}": ' + ('no row' if not count else f'{count} rows, ' + ('all read' if whole or read >= count else f'{read} read')) for query, (count, read, whole) in entry['tries'].items()))
            said = entry['about'] + ' ' + need
            lines = []
            for ident in self.link_order(rows, said):
                same = self.same_amounts(said, ident)
                lines.append('ROW ' + _dump(_clip(self.rows[ident], 160))[:600] + (f' [it shows {same[0][1]}: the same amount as the {same[0][0]} described]' if same else ''))
            head = f"{need[:160]} | link {entry['at'] + 1}" + (f" ({entry['about'][:200]})" if entry['about'] else '') + (' | searched ' + ran if ran else ' | rows seen of its shop')
            blocks.append(head + '\n' + ('\n'.join(lines) if lines else '(every row found has its page opened: see the OPENED records)'))
        return TRAIL_ROWS + '\n'.join(blocks) + TRAIL_PICK if blocks else ''

class _Shop:

    def __init__(self) -> None:
        self.next: Any = ''
        self.pages = 0
        self.total: int | None = None
        self.size = 0
        self.blind = False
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
        self.whole: bool | None = None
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

class Follow:

    def _state(self) -> None:
        self.walks: dict[str, _Walk] = {}
        self.follow_spent = 0
        self.shop_key: str | None = None
        self.shop_lists: dict[str, _Shop] = {}
        self.shop_tried: set[str] = set()
        self.shop_ranked = False
        self.fix_tried: set[str] = set()
        self.word_cache: tuple[int, set[str]] = (-1, set())
        self.unit_cache: tuple[int, dict[str, list[float]]] = (-1, {})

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

    def fact_words(self, ident: str) -> set[str]:
        return _note_words(' '.join((str(v) for v in (_fact_block(self.viewed(ident) or {}) or {}).values())))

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
        values = set(self.shop_lists[shop.lower()].live if shop.lower() in self.shop_lists else ())
        for other in dict.fromkeys([ident] + list(ids)):
            values |= self.fact_words(other) or _note_words(self.note_self(self.shop_note(other, shop), shop))
        plain = self.record_words('keys') | _note_words(shop) | self.label_words(ident) | _note_words(NOTE_POINTING)
        given = {w for w in said & values if self.value_word(w)} - plain
        amounts, mine = (_amounts(tail), _amounts(text))
        block = _fact_block(self.viewed(ident) or {}) or {}
        facts = _amounts(' '.join((str(v) for v in block.values())))
        met = [any((_same_amount(a, b) for b in mine)) for a in amounts]
        near = [hit or any((_same_amount(a, b) for b in facts if b[1] or not a[1])) for a, hit in zip(amounts, met)]
        wanted = _note_words(about)
        first = (_sentences(text) or [''])[0]
        rest = ' '.join((part for part in re.split(',|\\band\\b|\\bwith\\b', first) if not (wanted and wanted <= _note_words(part))))
        asked = ' '.join((str(v) for k, v in block.items() if wanted and wanted <= _note_words(str(k).replace('_', ' '))))
        theirs = [b for b in _amounts(rest) if not any((_same_amount(b, c) for c in _amounts(asked)))]
        own = self.fact_words(ident)
        stated = {w for w in (_note_words(rest) & own if own else _note_words(rest)) if self.value_word(w)} - plain - _note_words(asked)
        told = len(stated & said) + sum((1 for b in theirs if any((_same_amount(a, b) for a in amounts))))
        ranks = any((w in NOTE_COUNTS.split() for w in re.findall('[a-z]+', tail.lower())))
        return {'given': given, 'held': given & have, 'amounts': amounts, 'met': met, 'near': near, 'ranks': ranks, 'cover': told / (len(stated) + len(theirs)) if stated or theirs else 1.0}

    def note_fit(self, ident: str, pointer: str, shop: str, ids: list[str], about: str) -> bool:
        got = self.note_match(ident, pointer, shop, ids, about)
        if not got or got['ranks'] or (not (got['given'] or got['amounts'])):
            return False
        return got['held'] == got['given'] and all(got['near']) and (got['cover'] >= NOTE_COVER)

    def note_pick(self, ids: list[str], pointer: str, shop: str, about: str, wide: bool=False) -> tuple[list[str], list[str]]:
        noted = [i for i in ids if self.shop_note(i, shop)]
        if len(noted) <= 1:
            return (list(noted), noted)
        got = {i: self.note_match(i, pointer, shop, ids, about) or {} for i in noted}
        has = {i: set(got[i].get('held') or ()) | {f'#{n}' for n, hit in enumerate(got[i].get('met') or []) if hit} for i in noted}
        counts: dict[str, int] = {}
        for i in noted:
            for word in has[i]:
                counts[word] = counts.get(word, 0) + 1
        score = {i: round(sum((1.0 / counts[w] for w in sorted(has[i]))), 6) for i in noted}
        top = [i for i in noted if score[i] == max(score.values())]
        if len(top) > 1:
            near = {i: sum(got[i].get('near') or []) for i in top}
            top = [i for i in top if near[i] == max(near.values())]
        if wide and len(top) == 1:
            close = [i for i in noted if i != top[0] and score[i] > NOTE_MARGIN * score[top[0]]]
            top = top + close if close or score[top[0]] <= 0 else top
        return (top, noted)

    def note_holds(self, ident: str, shop: str, forms: list[str]) -> bool:
        text = self.note_self(self.shop_note(ident, shop), shop) + ' ' + ' '.join((str(v) for v in (_fact_block(self.viewed(ident) or {}) or {}).values()))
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
        cat_key = self.category_key()
        plain: set[str] = set()
        for row in self.rows.values():
            plain |= set(re.findall('[a-z]+', str(row.get(cat_key) or '').lower())) if cat_key else set()
        for item in self.items:
            plain |= set(re.findall('[a-z]+', (item.name + ' ' + (item.shelf or '')).lower()))
        stop = NOTE_STOP.split()
        found: list[tuple[int, int, str]] = []
        for hit in re.finditer('(?<![A-Za-z0-9])[A-Z][A-Za-z]{3,}(?![A-Za-z0-9])', str(text or '')):
            word = hit.group(0)
            low = word.lower()
            if low in skip or low in plain or low in stop or (low in self.shop_tried):
                continue
            before = text[:hit.start()].rstrip()
            starts = not before or before[-1] in '.!?:'
            last = before.lower().split()[-2:]
            cued = text[hit.end():hit.end() + 2] == "'s" or last[-1:] in (['from'], ['by']) or (len(last) == 2 and last[0] in ('from', 'by') and (last[1] not in stop) and last[1].isalpha())
            if cued or not starts:
                found.append((0 if cued else 1, hit.start(), word))
        return list(dict.fromkeys((w for _, _, w in sorted(found))))

    def shop_ids(self, key: str, value: str) -> list[str]:
        return [i for i in self.seen_order if str((self.rows.get(i) or {}).get(key) or '').strip().lower() == value.lower()]

    def shop_search(self, query: str, page: tuple[str, Any] | None=None) -> tuple[Any, dict[str, Any] | None]:
        plan = self.value_template()
        if not plan or not query.strip():
            return (None, None)
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query.strip(), **({page[0]: page[1]} if page else {})}, self.schemas.get(tool), 'args', faults)
        if faults:
            return (None, None)
        mark = self.call_mark(tool, args)
        if mark in self.read_calls:
            return (self.read_calls[mark], args)
        reply = self.act(tool, args)
        if reply is None:
            return (None, None)
        seen = reply.get('observation')
        self.observe(tool, seen)
        return (seen, args)

    def shop_page(self, name: str, shop: _Shop) -> list[str]:
        plan = self.value_template()
        seen, args = self.shop_search(name, shop.next or None)
        if seen is None or args is None:
            shop.next = None
            return []
        rows = [i for i, _ in self.records_in(seen)]
        page = self.paging(plan[0], seen) if plan else None
        shop.pages += 1
        shop.total = page[0] if page else shop.total
        shop.size = max(shop.size, page[1] if page else 0)
        shop.blind = shop.blind or (page is None and bool(rows))
        shop.next = (page[2], page[3]) if page and page[3] is not None and rows else None
        return rows

    def follow_room(self, spent: int, keep: int=FOLLOW_KEEP) -> int:
        return min(SHOP_STEPS - spent, FOLLOW_STEPS - self.follow_spent, self.left() - self.tail() - keep)

    def side_room(self) -> int:
        side, many = (self.roles.get('compare'), self.compare_target())
        if not side or not many or self.compare_facts() is False:
            return 1
        shown, whole = (self.tool_keys.get(side), self.tool_keys.get(self.roles.get('offer') or self.roles.get('open') or ''))
        if shown and whole and (not whole <= shown):
            return 1
        return max(1, self.compare_room())

    def view_one(self, tool: str | None, ident: str, keep: int) -> Any:
        target = self.single_target(tool) if tool else None
        if not tool or not target or self.left() <= keep or self.finished:
            return None
        faults: list[str] = []
        args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
        reply = self.act(tool, args) if not faults else None
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        self.note_view(tool, seen)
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

    def view_batch(self, ids: list[str], keep: int) -> int:
        before = self.step
        room = self.side_room()
        batch = [i for i in ids if i in self.rows][:room]
        side, many = (self.roles.get('compare'), self.compare_target())
        if self.finished or self.rushed() or self.left() <= keep:
            return 0
        if side and many and (room > 1) and (len(batch) >= 2):
            faults: list[str] = []
            args = _shape({many: batch}, self.schemas.get(side), 'args', faults)
            reply = self.act(side, args) if not faults else None
            if reply is not None:
                seen = reply.get('observation')
                self.observe(side, seen)
                self.note_view(side, seen)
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

    def figure_forms(self, number: str, gap: str, unit: str, stem: str) -> list[str]:
        up = self.unit_up(stem) if unit and float(number) >= 1000 else ''
        if unit and (not gap):
            return [number + unit, number]
        if up:
            return [number, f'{float(number) / 1000:g}{up}']
        return [number, number + unit] if unit else [number]

    def ask_plan(self, pointer: str, name: str, key: str, about: str) -> list[tuple[int, int, list[str]]]:
        tail = self.said_of(pointer, name)
        labels: set[str] = set()
        titles: set[str] = set()
        values: set[str] = set()
        title_key = self.title_key()
        mine = self.shop_ids(key, name)
        for ident in mine:
            labels.update(self.label_words(ident))
            if title_key:
                titles.update(_note_words((self.rows.get(ident) or {}).get(title_key) or ''))
            values.update(self.fact_words(ident))
        keys, units, stop = (self.record_words('keys'), self.record_words('units'), NOTE_STOP.split())
        rows = [_note_words(' '.join((str(v) for v in (self.rows.get(ident) or {}).values() if isinstance(v, str)))) for ident in mine]
        shared = set.intersection(*rows) if len(rows) >= 3 else set()
        plain = labels | shared | _note_words(name) | _note_words(NOTE_POINTING) | _note_words(about)
        ranked: list[tuple[int, int, list[str]]] = []
        at = 0
        for chunk in re.split(',|;|\\(|\\)|:|\\band\\b|\\bwith\\b|\\bin\\b|\\bfor\\b|\\.\\s', tail.lower()):
            words = [w for w in re.findall('[a-z0-9]+', chunk) if not (w == 's' or w in stop)]
            stems: dict[str, str] = {}
            for w in words:
                stems[w] = next(iter(_note_words(w)), w)
            named = any((stems[w] in keys and stems[w] not in plain for w in words))
            after: set[str] = set()
            for hit in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)([ -]?)([a-z]{1,4})?(?![a-z])', chunk):
                number, gap, unit = (hit.group(1), hit.group(2), hit.group(3) or '')
                known = bool(unit) and stems.get(unit, unit) in units
                unit = unit if known or (unit and gap and (len(unit) <= 3) and (unit in words)) else ''
                after.add(unit)
                at += 1
                ranked.append((_figure_rank(len(number.replace('.', '')), bool(unit) and (not gap)), at, self.figure_forms(number, gap, unit, stems.get(unit, unit))))
            for word in words:
                stem = stems[word]
                if stem in plain or stem in keys or stem in units or (word in after) or self.amount_word(word):
                    continue
                at += 1
                ranked.append((_word_rank(word, stem in values, named or stem in titles), at, [word]))
        firsts: dict[str, tuple[int, int, list[str]]] = {}
        for entry in sorted(ranked, key=lambda r: r[:2]):
            firsts.setdefault(entry[2][0], entry)
        return list(firsts.values())

    def shop_sweep(self, pointer: str, skip: set[str], about: str, keep: int=FOLLOW_KEEP, lean: bool=False) -> dict[str, Any] | None:
        start = self.step
        hold = self.tail() + keep - 1
        shop = self.shop_named(pointer, skip)
        for name in [shop[1]] if shop else self.shop_words(pointer, skip)[:SHOP_PROBES]:
            state = self.shop_lists.setdefault(name.lower(), _Shop())
            sweep = _Sweep(pointer, about, name, '', state, keep, lean, start, hold)
            if self.finished or self.sweep_room(sweep) < 2:
                break
            rows = self.shop_page(name, state) if state.next == '' else []
            key = shop[0] if shop else next((k for i in rows for k, v in self.name_fields(i) if v.lower() == name.lower()), None)
            if key is None:
                self.shop_tried.add(name.lower())
                continue
            sweep.key = key
            while not self.finished and self.sweep_look(sweep):
                pass
            ids = self.shop_ids(key, name)
            viewed = [i for i in ids if self.viewed(i)]
            passed = self.note_pick(sweep.passed, pointer, name, about)[0] if len(sweep.passed) > 1 else sweep.passed
            best, noted = (passed, [i for i in ids if self.shop_note(i, name)]) if passed else self.note_pick(viewed, pointer, name, about, True)
            listed = state.ended and (not isinstance(state.total, int) or len(ids) >= state.total)
            ended = state.ended and len(viewed) == len(ids)
            if not noted and (not shop) and ended:
                self.shop_tried.add(name.lower())
                continue
            if noted:
                self.shop_key = key
            steps = self.step - start
            self.follow_spent += steps
            got = {'shop': name, 'key': key, 'best': best, 'noted': noted, 'passed': bool(passed), 'all': ended and listed, 'sure': bool(passed) and ended and listed, 'steps': steps}
            return got
        self.follow_spent += self.step - start
        return None

    def sweep_room(self, sweep: _Sweep) -> int:
        spent = self.step - sweep.start
        return min(self.follow_room(spent, sweep.keep), FIX_STEPS - spent if sweep.lean else SHOP_STEPS)

    def sweep_look(self, sweep: _Sweep) -> bool:
        name, shop = (sweep.name, sweep.shop)
        room = self.side_room()
        ids = self.shop_ids(sweep.key, name)
        seen = [i for i in ids if self.viewed(i)]
        sweep.passed = [i for i in seen if self.note_fit(i, sweep.pointer, name, seen, sweep.about)]
        unread = [i for i in ids if not self.viewed(i) and i not in shop.tried]
        total = shop.total if isinstance(shop.total, int) else len(ids)
        complete = shop.ended and total <= len(ids) and (not unread)
        if sweep.whole is None:
            pages = -(-max(0, total - len(ids)) // max(1, shop.size or 1))
            cost = pages + -(-max(0, total - len(seen)) // room)
            reach = shop.pages + pages <= SHOP_PAGES and (not shop.blind)
            sweep.whole = reach and (cost <= VIEW_CAP or (not sweep.lean and room > 1 and (self.sweep_room(sweep) >= max(cost + 2, FOLLOW_AHEAD * cost))))
        if sweep.passed and complete or self.sweep_room(sweep) < 1:
            return False
        if sweep.whole:
            return self.sweep_whole(sweep, unread, room, complete or (not unread and total <= len(ids)))
        return self.sweep_cheap(sweep, ids, seen, unread, room)

    def sweep_whole(self, sweep: _Sweep, unread: list[str], room: int, complete: bool) -> bool:
        shop = sweep.shop
        more = shop.next is not None and shop.pages < SHOP_PAGES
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
            holds = lambda forms: any((self.note_holds(i, name, forms) for i in sweep.passed))
            last = max((place for _, place, forms in sweep.plan if holds(forms)), default=-1)
            doubt = next((entry for entry in sweep.asks if (entry[0] <= 2 or entry[1] < last) and (not holds(entry[2]))), None)
            if not doubt or sweep.asked >= SHOP_ASKS or self.sweep_room(sweep) < 2 or self.shop_ranked:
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
        if sweep.asks and sweep.asked < SHOP_ASKS and (doubt or sweep.listed is None or sweep.hits > VIEW_CAP * room) and (self.sweep_room(sweep) >= 2):
            self.sweep_ask(sweep)
            return True
        bare = next((i for i in seen if i not in sweep.probed and self.shop_note(i, name) and (not _fact_block(self.viewed(i) or {}))), None)
        if bare:
            sweep.probed.add(bare)
            if self.facts_view(bare, sweep.hold):
                return True
        pool = [i for i in (sweep.listed if sweep.listed is not None else self.row_rank(ids, pointer)) if not self.viewed(i) and i not in shop.tried]
        if not pool and sweep.query and sweep.asks and (sweep.asked < SHOP_ASKS) and (sweep.views < VIEW_CAP) and (not self.shop_ranked):
            shop.live -= _note_words(sweep.query.pop())
            sweep.listed, sweep.hits = (None, 0)
            return True
        if not pool or sweep.views >= VIEW_CAP:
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
        seen, _ = self.shop_search(' '.join([name] + words))
        found = [i for i, _ in self.records_in(seen)] if seen is not None else []
        own = set(self.shop_ids(sweep.key, name))
        mine = [i for i in found if i in own]
        plan = self.value_template()
        page = self.paging(plan[0], seen) if plan and seen is not None else None
        count = page[0] if page and isinstance(page[0], int) else len(found)
        sized = isinstance(shop.total, int)
        again = [(rank, place, forms)] if forms else []
        if not mine:
            sweep.asks = again + sweep.asks
        elif not self.shop_ranked and (len(mine) < len(found) or (sized and count > shop.total)):
            self.shop_ranked = True
            sweep.asks = [(rank, place, [word])] + sweep.asks
            sweep.asked -= 1
        elif self.shop_ranked:
            sweep.listed, sweep.hits, sweep.asked = (mine, len(mine), SHOP_ASKS)
        elif sized and count >= shop.total:
            sweep.asks = again + sweep.asks
        else:
            sweep.query.append(word)
            shop.live |= _note_words(word)
            sweep.listed, sweep.hits = (mine, count)

    def followed(self, need: str, with_open: bool=False) -> list[str]:
        walk = self.walks.get(need)
        return walk.ids + (walk.open if with_open else []) if walk else []

    def walked_names(self, walk: _Walk) -> set[str]:
        return {s.lower() for s in walk.shops} | {v.lower() for ident in walk.ids for _, v in self.name_fields(ident)}

    def walk_hop(self, walk: Any, about: str, stop: float | None) -> str:
        if self.follow_room(0) < 2 or (stop is not None and self.clock() > stop) or self.rushed():
            return 'steps'
        walk.end = ''
        skip = self.walked_names(walk)
        got = self.shop_sweep(walk.pointer, skip, about)
        if got is None:
            return 'steps' if self.follow_room(0) < 2 else 'lost'
        best = got['best']
        if not (len(best) == 1 and (got['passed'] or got['all'])):
            if not got['all'] and self.follow_room(0) < 2:
                return 'steps'
            walk.shops.append(got['shop'])
            if len(best) > 1:
                walk.open = best
                return 'tie'
            walk.open = got['noted']
            return 'none' if got['all'] else 'unread'
        walk.shops.append(got['shop'])
        page = best[0]
        walk.ids.append(page)
        self.page_view(page)
        walk.sure.append(bool(got['sure']))
        walk.said.append(walk.pointer)
        note = self.shop_note(page, got['shop'])
        taken = skip | {got['shop'].lower()} | {v.lower() for _, v in self.name_fields(page)}
        onward = self.next_pointer(note, taken, about)
        if not onward:
            return 'done'
        walk.pointer = onward
        return ''

    @_soft(None)
    def follow_chains(self, pending: list[str], stop: float | None=None) -> None:
        for need in pending:
            walk = self.walks.setdefault(need, _Walk(need))
            room = min(FOLLOW_STEPS - self.follow_spent, self.left() - self.tail() - FOLLOW_KEEP)
            if room < FOLLOW_MIN and (not walk.ids) and (walk.end in ('', 'steps')):
                walk.end = 'steps'
                continue
            about = need.partition(':')[0] if ':' in need else ''
            while walk.end in ('', 'steps') and len(walk.ids) < FOLLOW_HOPS and (not self.finished):
                end = self.walk_hop(walk, about, stop)
                walk.end = end
                if end:
                    break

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
        walk.shops = walk.shops[:len(walk.ids)] + [shop]
        walk.ids.append(ident)
        self.page_view(ident)
        walk.sure.append(False)
        walk.said.append(walk.pointer)
        onward = self.next_pointer(note, self.walked_names(walk), need.split(':', 1)[0])
        walk.pointer, walk.end, walk.open = (onward or walk.pointer, '' if onward else 'done', [])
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
            lines.append(line)
        return lines

    def mend_next(self, hop: Any, ident: str, own: set[str], later: str, name: str | None, note: Any=None) -> str:
        if note is None:
            note = self.shop_note(ident)
            hop.skip |= own | ({name.lower()} if name is not None else set())
            onward = self.next_pointer(note, hop.skip, hop.about) if note else ''
        else:
            hop.skip |= own | {name.lower()}
            onward = self.next_pointer(self.shop_note(ident, name), hop.skip, hop.about)
        hop.pointer = onward or later
        hop.at += 1
        return ''

    def mend_hop(self, hop: Any, ident: str, links: list[dict[str, Any]]) -> str:
        own = {v.lower() for _, v in self.name_fields(ident)}
        after = hop.at + 1
        later = str(links[after].get('about') or '') if after < len(links) else ''
        shop = self.shop_named(hop.pointer, hop.skip) if hop.pointer else None
        if not shop:
            return self.mend_next(hop, ident, own, later, None)
        key, name = shop
        low = name.lower()
        mark = f'{low}|{ident}'
        seen = [i for i in self.shop_ids(key, name) if self.viewed(i)]
        if low not in own:
            past = hop.skip | {low}
            texts = [self.next_pointer(self.shop_note(other, name), past, hop.about) for other in seen]
            for text in texts:
                if text and (self.shop_named(text, past) or ('', ''))[1].lower() in own:
                    hop.skip, hop.pointer = (past, text)
                    return ''
        elif self.shop_note(ident, name):
            passed = [i for i in seen if self.note_fit(i, hop.pointer, name, seen, hop.about)]
            if len(passed) == 1 and ident not in passed and (mark not in self.fix_tried):
                self.fix_tried.add(mark)
                return f"Code check: of {name}'s opened listings {passed[0]} is the one whose own note restates the description ({hop.pointer[:160]}); the note of {ident} states other values. {passed[0]} is that link, and the chain goes on from its page."
            return self.mend_next(hop, ident, own, later, name, True)
        if low in own and self.follow_room(0, FIX_KEEP) >= 1 and self.page_view(ident, self.tail() + FIX_KEEP):
            return ''
        got = None
        if mark not in self.fix_tried and self.follow_room(0, FIX_KEEP) >= 3:
            self.fix_tried.add(mark)
            got = self.shop_sweep(hop.pointer, hop.skip, hop.about, FIX_KEEP, True)
            found = got or {}
        if not got or not got['best'] or ident in got['best']:
            return self.mend_next(hop, ident, own, later, name)
        best = got['best']
        why = f'{ident} carries no note of {name}' if low in own else f'{ident} is no listing of {name}'
        if len(best) == 1 and (got['passed'] or got['all']):
            self.page_view(best[0], self.tail() + 1)
            return f"Code check: {why}, so it is not the listing meant; of {name}'s listings {best[0]} is the one whose own note restates the description ({hop.pointer[:160]}): {best[0]} is that link, and the chain goes on from its page."
        return f"Code check: {why}; {name}'s listings whose own note may fit the description ({hop.pointer[:160]}): {', '.join(best[:4] or got['noted'][:4])} (opened). One of these is that link."

    @_soft('')
    def link_fix(self, need: str, links: list[dict[str, Any]], ids: list[str]) -> str:
        hop = _Mend(need)
        for _ in range(2 * FOLLOW_HOPS):
            if hop.at >= len(ids):
                break
            ident = ids[hop.at]
            if not ident or not self.viewed(ident):
                break
            said = self.mend_hop(hop, ident, links)
            if said:
                return said
        return ''

class Cart:

    def _state(self) -> None:
        self.gate_msgs = 0
        self.duty_said: set[str] = set()
        self.gate_ok: set[tuple[str, str]] = set()
        self.done_log: list[str] = []
        self.done_steps: list[int] = []
        self.cart_touched = False
        self.cart_at = -1
        self.cart_seen_at = -1
        self.cart_view: Any = None
        self.cart_lines: dict[str, int] = {}
        self.checked: set[str] = set()
        self.offer_seen: dict[str, int] = {}
        self.gone: dict[str, int] = {}
        self.note_sold = False
        self.held = 0
        self.id_args: set[tuple[str, str]] = set()
        self.cart_said = ''
        self.refused_at = -1
        self.built: list[str] = []
        self.dropped: set[str] = set()
        self.verdicts: dict[str, bool] = {}
        self.buys = 0
        self.refusals = 0
        self.fit_cached: tuple[Any, dict[str, Any]] | None = None
        self.fit_leads: tuple[tuple[str, ...], tuple[str, ...]] = ((), ())
        self.fit_asked: set[tuple[int, int]] = set()
        self.fit_unanswered: set[tuple[int, int]] = set()
        self.refused: dict[str, dict[str, Any]] = {}
        self.first_checked: str | None = None
        self.line_holds = 0
        self.bound: list[tuple[int, int]] = []
        self.fit_holds = 0
        self.tab_mark: str | None = None
        self.tab_marks: dict[tuple[str, str], str] = {}
        self.tab_tried: dict[tuple[str, str], int] = {}
        self.tab_shown: dict[int, tuple[str, set[str]]] = {}
        self.tab_open: dict[int, list[str]] = {}
        self.tab_unknown: set[int] = set()
        self.tab_pairs: dict[tuple[str, str], bool] = {}
        self.tab_pair_asked: set[tuple[str, str]] = set()
        self.tab_carted: set[str] = set()
        self.tab_secs: list[float] = []
        self.tab_refusals: frozenset[str] = frozenset()
        self.tab_basket: dict[int, str] = {}
        self.tab_tight = False
        self.tab_began = 0.0
        self.tab_end = 0.0
        self.tab_walked: set[int] = set()
        self.tab_shelf: set[str] = set()
        self.tab_sampled: set[int] = set()
        self.tab_searched: set[tuple[int, int]] = set()
        self.tab_swaps: set[str] = set()
        self.tab_rowless: set[int] = set()
        self.tab_runs = 0

    def cart_mark(self) -> str:
        return _dump(sorted(self.cart_lines.items()))

    def gate_due(self, stage: str) -> bool:
        return any((p['when'] == stage for p in self.process)) and (stage, self.cart_mark() + f'#{self.version}') not in self.gate_ok

    def gate(self, stage: str) -> tuple[bool, str]:
        if stage == 'order' and any((p.get('duty') for p in self.process if p['when'] == 'order')):
            return self.duty_gate()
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
            if told or hold:
                self.version += 1
                return (False, ('Before going on, Aura did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.'))
            name = str((call or {}).get('tool') or '')
            shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
            talk = stage == 'order' and any((p['messages'] > 0 for p in steps))
            lines = range(1, len(self.done_log) + 1)
            proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
            unproven = [e for e in shown if e.get('done') is not True or not any(((_count(n) or 0) in proof for n in _items(e.get('lines'))))]
            if not call and unproven and (not said) and (not nudged) and self.roles.get('ask') and (self.msg_used < self.msg_limit) and (self.left() >= 2):
                nudged = True
                self.done_log.append(f'(Aura: no line made since the cart last changed at step {self.cart_at} shows ' + '; '.join((str(e.get('step') or '') for e in unproven))[:200] + f' done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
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
        return (True, 'Before going on, Aura did the steps the request asks for:\n' + '\n'.join(said) if said else '')

    def duty_gate(self) -> tuple[bool, str]:
        kept = self.process
        said = ''
        if any((p['when'] == 'order' and (not p.get('duty')) for p in kept)):
            self.process = [p for p in kept if not p.get('duty')]
            try:
                go, said = self.gate('order')
            finally:
                self.process = kept
            if not go:
                return (go, said)
        go, told = self.duty_tell()
        return (go, '\n'.join((x for x in (said, told) if x)))

    def duty_total(self) -> float | None:
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        if not fresh and self.roles.get('cart_view') and (self.left() >= 3):
            faults: list[str] = []
            view_args = _shape({}, self.schemas.get(self.roles['cart_view']), 'args', faults)
            reply = self.act(self.roles['cart_view'], view_args) if not faults else None
            if reply is not None:
                self.cart_view = reply.get('observation')
                self.cart_seen_at = self.step
                self.observe(self.roles['cart_view'], self.cart_view)
                fresh = True
        lines = self.cart_ids()
        prices = [self.price_of(i) for i in lines]
        summed = sum((p * max(1, self.held_units(i)) for p, i in zip(prices, lines))) if lines and all((p is not None for p in prices)) else None
        shown: list[float] = []
        view = self.cart_view if fresh else None
        for node in [view] + ([v for v in view.values() if isinstance(v, dict)] if isinstance(view, dict) else []):
            if isinstance(node, dict):
                shown += [float(v) for v in node.values() if isinstance(v, (int, float)) and (not isinstance(v, bool))]
        if summed is not None and any((abs(v - summed) < 0.005 for v in shown)):
            return summed
        if shown and max(shown) > 0:
            return max(shown)
        return summed

    def duty_tell(self) -> tuple[bool, str]:
        duty = [p['duty'] for p in self.process if p['when'] == 'order' and p.get('duty')]
        mark = self.cart_mark()
        if not duty or self.finished or (not self.roles.get('ask')) or (mark in self.duty_said):
            return (True, '')
        if self.msg_used >= self.msg_limit or self.left() < 2:
            return (True, '')
        total = self.duty_total()
        if total is None or self.left() < 2:
            return (True, '')
        unit = str(self.brief.get('budget_unit') or '').strip()
        unit = unit if unit and len(unit.split()) <= 3 else 'cents'
        amount = str(int(round(total))) if abs(total - round(total)) < 0.005 else f'{total:.2f}'
        text = f'Your order total is {amount} {unit}.' + (' Do you approve this basket so I can place the order?' if 'okay' in duty else '')
        batch = self.send([(1, '', text)], 1)
        if not batch:
            return (True, '')
        self.gate_msgs += 1
        self.duty_said.add(mark)
        reply = batch[0][2]
        told: list[str] = []
        if 'okay' in duty:
            heard = self.hear([(1, text, reply)], (LIGHT, HEAVY), [1])
            heard.pop('free', None)
            self.take_heard(heard, told)
        if told:
            self.version += 1
            return (False, f'Q: {text}\nA: {reply}\n' + "The shopper's reply changes the task: " + '; '.join(told) + '. Fix the cart for it, then check out again.')
        return (True, f'Before going on, Aura did the step the request asks for:\nQ: {text}\nA: {reply}')

    def cart_text(self) -> str:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        return "lines by Aura's record of the cart calls (listing: units): " + _dump(self.cart_lines)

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
        state = (len(self.seen_order), len(self.full), sum((len(v) for v in self.views.values())), self.fit_leads)
        if self.fit_cached and self.fit_cached[0] == state:
            return self.fit_cached[1]
        marks: dict[str, dict[str, Any]] = {}
        notes: dict[str, set[str]] = {}
        for ident in self.seen_order:
            marks[ident] = _fit_marks(self.fit_text(ident), self.fit_leads)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
        return self.fit_cached[1]

    def fit_text(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        text = ' '.join((str(v) for v in record.values() if isinstance(v, str)))
        return text + ' ' + '. '.join((f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str)))

    @_soft(None)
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
            if not self.judges() or self.model_room() <= CALL_FLOOR:
                return
            pick = lambda ids: sorted(ids, key=lambda i: (i not in self.full, ids.index(i)))[:FIT_SAMPLES]
            shown = {'device': pick(devices), 'part': pick(parts)}
            prompt = FITWORDS + f'\n\nDEVICE RECORDS ({self.items[main - 1].name}):\n' + '\n'.join(('- ' + self.fit_text(i)[:FIT_SAMPLE_CHARS] for i in shown['device']))
            prompt += f'\n\nPART RECORDS ({self.items[part - 1].name}):\n' + '\n'.join(('- ' + self.fit_text(i)[:FIT_SAMPLE_CHARS] for i in shown['part']))
            got = self.ask_json(prompt, [LIGHT], 600, LOOP_NONE)
            if got is None and (part, main) not in self.fit_unanswered:
                self.fit_unanswered.add((part, main))
                continue
            self.fit_asked.add((part, main))
            got = got or {}
            kept: dict[str, str] = {}
            for kind, tail in (('device', '\\s*[:.]?\\s*' + FIT_CODE + '\\b'), ('part', '\\s*:?\\s+[^.;]*?' + FIT_CODE + '\\b')):
                lead = ' '.join(str(got.get(kind) or '').split()).strip(' :.')
                if not lead or len(lead) > FIT_LEAD_CHARS or (not re.search('[A-Za-z]{2}', lead)):
                    continue
                if sum((1 for i in shown[kind] if re.search(_lead_pattern(lead) + tail, self.fit_text(i), re.I))) >= 2:
                    kept[kind] = lead
            if len(kept) == 2:
                self.fit_leads = (self.fit_leads[0] + (kept['device'],), self.fit_leads[1] + (kept['part'],))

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
            good = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and (not self.sold_out(i)) and (i != carried)][:4]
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

    def fit_faults(self) -> list[str]:
        if not self.bound:
            return []
        self.learn_fit_words()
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
            covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and (not any((_code_hit(p, c) for p in barred(i) for c in codes)))
            for line in parts:
                fits = self.fit_set(line, index)
                if fits and (not covers(line)):
                    good = [i for i in self.item_ids(part) if covers(i) and (not self.sold_out(i)) and (i not in cart)][:4]
                    faults.append(f"{line} ({self.items[part - 1].name}) works with {', '.join(sorted(fits)[:4])}, not with {devices[0]} ({', '.join(sorted(codes))})" + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; no seen part of that kind works with it, so look for one or switch the device: ' + self.fit_plan(short=True)))
        return faults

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
                    if system:
                        carried, namer = (line, device) if system[0] == part else (device, line)
                        known = self.link_holds(carried, namer, system[2], index) is not None
                    else:
                        known = bool((marks.get(device) or {}).get('codes')) and bool(self.fit_set(line, index))
                    if not known:
                        unread.append(f'{line} ({self.items[part - 1].name}) with {device} ({self.items[main - 1].name})')
        return unread

    def faulty_cart(self, lines: list[str], missing: list[str]) -> bool:
        return self.verdicts.get(self.check_key(lines)) is False or (not missing and bool(self.fit_faults()))

    def fit_plan(self, short: bool=False) -> str:
        if not self.bound:
            return ''
        self.learn_fit_words()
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
        options = []
        systems = {part: self.link_system(part, main, index) for part in parts}
        shelves = {part: sorted(((self.price_of(i), i, self.fit_set(i, index), index['marks'].get(i, {}).get('bars') or []) for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i)), key=lambda o: (o[0], o[1])) for part in parts}
        for device in self.item_ids(main):
            codes = index['marks'].get(device, {}).get('codes') or []
            price = self.price_of(device)
            if not (codes or index['marks'].get(device, {}).get('named')) or price is None or (not self.buyable(device)):
                continue
            total = price * self.items[main - 1].qty
            picks = [device]
            for part in parts:
                system = systems[part]
                fitting = next((i for _, i, fits, bars in shelves[part] if any((_code_hit(p, c) for p in fits for c in codes)) and (not any((_code_hit(p, c) for p in bars for c in codes))) or (system and system[0] == part and (self.link_holds(i, device, system[2], index) is True))), None)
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

    def unheld_items(self) -> list[int]:
        return self.missing_items() if self.cart_ids() else list(range(1, len(self.items) + 1))

    def stated_fit(self, number: int, taken: Any=()) -> str | None:
        fits = [i for i in self.item_ids(number) if i in self.full and i not in taken and self.buyable(i) and (self.price_of(i) is not None) and self.states_needs(i, number)]
        return min(fits, key=lambda i: self.price_of(i) or 0.0) if fits else None

    def set_cart(self, lines: dict[str, int], keep: int) -> bool:
        cart = self.roles.get('cart') or ''
        calls = self.cart_calls(lines, []) if cart else None
        if not calls or len(calls) + keep > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults or self.act(cart, args) is None:
                return False
            self.note_cart(cart, args)
            if self.finished:
                return False
        return True

    def states_needs(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            cap = self.price_limit(need)
            if cap is not None and (self.price_of(ident) or cap + 1) <= cap:
                continue
            split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
            words = split(value)
            if not words or words & {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}:
                return False
            if not any((_names(_spelled(prop), _spelled(k)) and words <= split(str(v)) for k, v in block.items())):
                return False
        return True

    def fill_short_cart(self) -> bool:
        bound = {n for pair in self.bound for n in pair}
        each = self.brief.get('budget_scope') == 'each'
        self.know_prices()
        for number in self.missing_items():
            item = self.items[number - 1]
            pick = self.stated_fit(number, self.cart_lines) if number not in bound else None
            if pick and isinstance(self.budget, (int, float)):
                held = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in self.cart_ids()))
                cost = (self.price_of(pick) or 0.0) * (1 if each else item.qty)
                if cost + (0.0 if each else held) > self.budget + 1e-09:
                    pick = None
            if not pick or not self.set_cart({**{i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}, pick: item.qty}, 1):
                return False
        return True

    def fill_empty_cart(self) -> bool:
        if not self.roles.get('cart') or self.cart_ids() or self.cart_lines or self.bound or (not self.know_prices()):
            return False
        each = self.brief.get('budget_scope') == 'each'
        capped = isinstance(self.budget, (int, float))
        picks: dict[str, int] = {}
        spend = 0.0
        for number, item in enumerate(self.items, 1):
            pick = self.stated_fit(number, picks)
            if not pick:
                return False
            picks[pick] = item.qty
            cost = (self.price_of(pick) or 0.0) * (1 if each else item.qty)
            if capped and each and (cost > self.budget + 1e-09):
                return False
            spend += cost
        if capped and (not each) and (spend > self.budget + 1e-09) or not self.set_cart(picks, 2):
            return False
        return True

    def fuller_label(self, number: int, label: str) -> str:
        cat_key = self.category_key()
        mine = _roots(self.items[number - 1].name)
        if len(mine) < 2 or mine <= _roots(label) or (not cat_key) or (self.items[number - 1].shelf and _roots(label) == _roots(self.items[number - 1].shelf)):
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
                calls.append({target: ident, count: want})
            elif mode:
                options = [str(o) for o in props[mode]['enum']]
                off = next((o for o in options if re.search('remov|delet|drop|clear|take', o, re.I)), options[1])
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

    def check_points(self, ids: list[str]) -> list[str]:
        points: list[str] = []
        pointed = {need for _, need in self.refs}
        tokens = lambda text: {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+', str(text).lower())}
        for ident in ids:
            number = self.item_number(ident) or (1 if len(self.items) == 1 else 0)
            block = _fact_block(self.full.get(ident) or {})
            if not number or not block:
                continue
            item = self.items[number - 1]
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
        return points[:8]

    def units_mark(self, ids: list[str]) -> str:
        return _dump(sorted(((i, self.held_units(i)) for i in ids)))

    def refused_cart(self) -> dict[str, Any] | None:
        ids = self.cart_ids()
        key = self.check_key(ids)
        held = self.refused.get(key) if ids and self.verdicts.get(key) is False else None
        if not held or held['stands'] or held['units'] not in (None, self.units_mark(ids)):
            return None
        return held

    def refused_lines(self) -> list[str]:
        held = self.refused_cart()
        return list(held['lines']) if held else []

    def refusal_notes(self) -> list[str]:
        mark = f'#{self.version}'
        return [', '.join(held['lines']) + ': ' + '; '.join(held['problems'] or ['no reason given']) for key, held in self.refused.items() if key.endswith(mark) and self.verdicts.get(key) is False]

    def open_points(self, ids: list[str]) -> list[str]:
        if self.verdicts.get(self.check_key(ids)):
            return []
        points = self.check_points(ids)
        return [i for i in ids if any((point.startswith(i + ',') for point in points))]

    def see_cart(self) -> str:
        if not (self.cart_touched and self.cart_seen_at < self.cart_at and self.roles.get('cart_view') and (self.left() > 5) and (not self.rushed())):
            return ''
        faults: list[str] = []
        view_args = _shape({}, self.schemas.get(self.roles['cart_view']), 'args', faults)
        view = self.act(self.roles['cart_view'], view_args) if not faults else None
        if view is None:
            return ''
        self.cart_view = view.get('observation')
        self.cart_seen_at = self.step
        return self.observe(self.roles['cart_view'], self.cart_view)

    def line_hold(self) -> str:
        faults = self.line_faults() if self.line_holds < 2 and self.left() > self.tail() + 2 else []
        if faults and all((' is held at ' in f for f in faults)):
            fixed = self.fix_counts(self.count_fixes())
            faults = self.line_faults() if fixed else faults
            if fixed and (not faults):
                self.line_holds += 1
                return "Not run yet (no step used). Aura set the cart's quantities itself: " + '; '.join(fixed) + '. If the store refused any of these, fix those lines; then check out.\nCart now: ' + self.cart_text()
        if not faults:
            return ''
        self.line_holds += 1
        return 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()

    @_soft('')
    def check_first(self) -> str:
        if self.refused_cart():
            verdict = self.check_cart()
            return 'Not run yet (no step used). ' + verdict + '\nCart now: ' + self.cart_text() if verdict else ''
        lines = self.cart_ids()
        if not lines:
            return ''
        live = {need for _, need in self.needs_now()}
        waits = any((need in live and need not in self.ref_values for _, need in self.refs))
        points = [] if waits or self.check_key(lines) in self.checked or (not self.judges()) else self.check_points(lines)
        faulty = self.line_holds < 2 and self.left() > self.tail() + 2 and bool(self.line_faults())
        if not points and (not faulty):
            return ''
        change = self.see_cart()
        if change:
            self.queued = []
            return 'Not run yet (no step used). Looking at the cart showed a change: ' + change + '\nCart now: ' + self.cart_text() + '\nApply the change, fix the cart if needed, then check out.'
        hold = self.line_hold()
        lines = self.cart_ids()
        if hold or not points or (not self.check_points(lines)):
            return hold
        read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
        self.show_links(lines, self.tail() + 1)
        verdict = self.check_cart()
        key = self.check_key(lines)
        self.first_checked = key if self.verdicts.get(key) else None
        if not verdict:
            return ''
        seen = "Aura read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
        return 'Not run yet. ' + seen + verdict + '\nCart now: ' + self.cart_text()

    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT) -> str:
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        held = None if lead else self.refused_cart()
        if held and held['shown'] >= 2:
            held['stands'] = True
            return ''
        if held:
            held['shown'] += 1
            text = 'The last check of this cart said it is not right, and nothing has changed since: ' + '; '.join(held['problems'] or ['see the requirements'])
            if held['better']:
                text += '. Listings that looked better: ' + ', '.join(held['better'])
            return text + '. Fix the cart. If the records, read again, show that the check was wrong, send the checkout once more and it runs.'
        if key in self.checked or not self.judges(limit) or (not ids):
            return ''
        self.checked.add(key)
        prompt = (CHECK.replace(CHECK_FIT, CHECK_FIT_UNREAD) if self.bound else CHECK) + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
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
            prompt += '\n\nOTHER LISTINGS SEEN (newest first):\n' + self.others(ids, 15)
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and (not lead) and (not self.audited) and (self.brief.get('pick') not in ('cheapest', 'most', 'least')):
            got = self.ask_json(prompt, [LIGHT], 3000)
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and (not self.no_credit):
            got = self.ask_json(prompt, judges, 3000) or got
        if not got:
            self.checked.discard(key)
            return ''
        self.verdicts[key] = got.get('ok') is not False
        if got.get('ok') is not False:
            self.refused.pop(key, None)
            return ''
        self.leads = [i for i in self.leads if i not in ids]
        problems = [str(p) for p in _items(got.get('problems'))][:5]
        better = [str(b) for b in _items(got.get('better')) if str(b) in self.rows and (not self.sold_out(str(b)))][:4]
        self.refused[key] = {'units': None if lead else self.units_mark(ids), 'lines': [i for i in ids if any((i in p for p in problems))] or list(ids), 'problems': problems, 'better': better, 'shown': 0 if lead else 1, 'stands': False}
        text = 'A careful review says this cart is not right yet: ' + '; '.join(problems or ['see the requirements'])
        if better:
            text += '. Listings that look better: ' + ', '.join(better)
        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'

    def code_checks(self, ids: list[str]) -> str:
        lines = []
        if self.bound:
            faults = self.fit_faults() if set(ids) == set(self.cart_ids()) else []
            pairs = '; '.join((f'{self.items[p - 1].name} with {self.items[m - 1].name}' for p, m in self.bound))
            unread = self.fit_unread(ids)
            said = '; '.join(faults) if faults else '' if unread else 'the code finds no line that breaks them'
            if unread:
                said += ('; ' if said else '') + 'the code could not read from these lines what they work with, so judge their fit from the two records: ' + '; '.join(unread[:6])
            lines.append(f'part-series links ({pairs}): ' + said)
        live = {need for _, need in self.needs_now()}
        unread = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if unread:
            lines.append('values still being read from the listings these requirements point at: ' + ' | '.join(unread[:4]))
        return "\n\nAURA'S CODE CHECKS:\n" + '\n'.join(lines) if lines else ''

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')

    def reread_offers(self, spent: int=0) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ''
        since = max(self.step - 2 - spent, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        if not stale or self.left() < len(stale) + 5:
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
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        text = f"[Aura] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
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
        if self.completed or not (self.confirmed or self.lead_items) or (self.confirmed and self.sold_out(self.confirmed)) or (not cart) or (not buy):
            return ''
        self.completed = True
        cheapest = self.brief.get('pick') == 'cheapest'
        price = lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf')
        cat_key = self.category_key()

        def kind(ident: str) -> str:
            return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower() if cat_key else ident
        plan: dict[str, int] = {}
        for number, ids in self.lead_items.items():
            found = re.search('\\d+', str(number))
            index = int(found.group()) if found else 1 if len(self.items) == 1 else None
            live = [i for i in ids if not self.sold_out(i) and i not in self.dropped]
            pick = self.confirmed if self.confirmed in live else min(live, key=price) if live and cheapest else live[0] if live else None
            if pick and index and (1 <= index <= len(self.items)) and (kind(pick) not in {kind(p) for p in plan}):
                plan[pick] = self.items[index - 1].qty
        if self.confirmed and self.confirmed not in plan:
            return ''
        now = self.cart_ids()
        keep = {i: self.cart_lines.get(i, 1) for i in now if i not in plan and (not self.sold_out(i)) and (kind(i) not in {kind(p) for p in plan})}
        drop = [i for i in now if i not in plan and i not in keep]
        if len(plan) + len({kind(i) for i in keep}) < len(self.items):
            return ''
        lines = {**keep, **plan}
        calls = self.cart_calls(lines, drop)
        if calls == [] and len(self.items) > 1 and (set(now) == set(lines)) and (self.left() > 1):
            pass
        elif not calls or len(calls) + 1 > self.left():
            return ''
        self.fill_facts(list(lines), len(calls) + 3)
        self.show_links(list(lines), len(calls) + 3)
        self.check_cart(list(lines), SPEND_HARD)
        if self.confirmed and (not self.verdicts.get(self.check_key(list(lines)))):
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
                if self.confirmed and (not self.verdicts.get(self.check_key(list(lines)))) or self.left() < 1 or self.finished or any((self.sold_out(i) for i in lines)):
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
        why = f'the independent check confirmed {self.confirmed}' if self.confirmed else 'the review named a fit for every item'
        return 'Not run (Aura acted instead): ' + why + ', so Aura set the cart (' + '; '.join(done) + ') and checked out. Store reply: ' + ' | then: '.join(replies)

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
        return {**args, count: min(self.cart_lines[ident], spec[count].get('maximum', self.cart_lines[ident]))} if count and removal and ident and (count not in args) else args

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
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

    def table_mark(self) -> str:
        return _dump([[(n, need, self.ref_values.get(need)) for n, need in self.needs_now()], self.budget, sorted(self.gone)])

    def table_ready(self) -> bool:
        if len(self.items) < 2 or self.finished or (not self.roles.get('cart')) or (not self.roles.get('buy')):
            return False
        if not (self.asked or not self.roles.get('ask') or self.msgs_free() <= 0 or (self.clock() > ASK_BY)):
            return False
        return bool(self.rows) and bool(self.category_key())

    def table_time(self, further: bool=False) -> bool:
        turns, mine = (self.turn_secs[-3:], self.tab_secs[-3:])
        call = sum(mine) / len(mine) if mine else sum(turns) / len(turns) if turns else CALL_FLOOR
        if self.calls + 2 * len(self.unheld_items()) + 2 >= ALL_CALLS:
            return False
        end = self.table_deadline()
        if further:
            end = min(end, self.tab_began + (self.tab_end - self.tab_began) / 2)
        return not self.rushed() and self.clock() + call < end and (self.model_room() > CALL_FLOOR + call)

    def table_deadline(self) -> float:
        turns, mine = (self.turn_secs[-3:], self.tab_secs[-3:])
        pace = sum(turns) / len(turns) if turns else sum(mine) / len(mine) if mine else CALL_FLOOR
        return LAST_TURN - (2 * len(self.unheld_items()) + 2) * pace

    def table_due(self) -> bool:
        if not self.table_ready():
            return False
        return (self.tab_mark != self.table_mark() or any((self.item_ids(n) for n in self.tab_rowless))) and self.table_time()

    def table_needs(self, number: int) -> tuple[list[tuple[str, str]], list[str]]:
        item = self.items[number - 1]
        judged: list[tuple[str, str]] = []
        waiting: list[str] = []
        for need in dict.fromkeys(item.musts + item.told):
            if need in item.dropped or self.price_limit(need) is not None or self.described(number, need):
                continue
            if (number, need) in self.refs and need not in self.ref_values:
                waiting.append(need)
            else:
                judged.append((need, need + (f' (the page it points at gives: {self.ref_values[need]})' if need in self.ref_values else '')))
        return (judged, waiting)

    def table_affords(self, number: int, ident: str) -> bool:
        price = self.price_of(ident)
        if price is None:
            return False
        cap = self.price_cap(number)
        if cap is not None and price > cap + 1e-09:
            return False
        if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)):
            cost = price * (1 if self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty)
            if self.budget + 1e-09 < cost <= 10 * self.budget:
                return False
        return True

    def table_refused(self) -> set[str]:
        mark = f'#{self.version}'
        return {i for key, held in self.refused.items() if key.endswith(mark) and self.verdicts.get(key) is False for i in held['lines'] if any((i in problem for problem in held['problems']))}

    def table_fits(self, number: int, loose: bool=False) -> list[str]:
        judged, _ = self.table_needs(number)
        refused = self.table_refused()
        out: list[tuple[float, int, str]] = []
        for place, ident in enumerate(self.item_ids(number)):
            if ident not in self.full or ident in refused or (not self.buyable(ident)) or (not self.table_affords(number, ident)):
                continue
            marks = [self.tab_marks.get((ident, shown)) for _, shown in judged]
            if all((mark == '+' or (loose and mark == '~') for mark in marks)):
                out.append((self.price_of(ident) or 0.0, place, ident))
        return [ident for _, _, ident in sorted(out)]

    def table_best(self, number: int) -> str | None:
        fits = self.table_fits(number)
        line = self.tab_basket.get(number)
        if line and line in self.table_fits(number, True) and (not fits or any((number in pair for pair in self.table_ties()))):
            return line
        return fits[0] if fits else None

    def table_unopened(self, number: int) -> list[str]:
        tool = self.facts_tool()
        rows = [(self.price_of(i) or 0.0, place, i) for place, i in enumerate(self.item_ids(number)) if i not in self.full and self.buyable(i) and ((tool, i) not in self.factless) and self.table_affords(number, i)]
        return [i for _, _, i in sorted(rows)]

    def table_rows(self, number: int) -> list[str]:
        best = self.table_best(number)
        if best and self.brief.get('pick') != 'cheapest' and (not self.tab_tight):
            return []
        floor = self.price_of(best) if best else None
        return [i for i in self.table_unopened(number) if floor is None or (self.price_of(i) or 0.0) < floor]

    def table_wants(self, number: int) -> tuple[list[str], list[str]]:
        judged, _ = self.table_needs(number)
        sig = _dump([shown for _, shown in judged])
        if self.tab_shown.get(number, ('', set()))[0] != sig:
            self.tab_shown[number] = (sig, set())
            self.tab_open.pop(number, None)
        records = [i for i in self.item_ids(number) if i in self.full and (not self.sold_out(i)) and (self.tab_tried.get((i, sig), 0) < 2) and any(((i, shown) not in self.tab_marks for _, shown in judged))]
        rows = [] if self.table_best(number) else self.table_rows(number)
        fresh = any((i not in self.tab_shown[number][1] for i in rows))
        return (records, rows if fresh else [])

    def table_share(self) -> int:
        if self.finished or self.rushed():
            return 0
        lacking = sum((1 for n in range(1, len(self.items) + 1) if not self.table_fits(n, True)))
        return max(0, (self.left() - self.finish_keep()) // (2 * max(1, lacking)))

    def table_call(self, number: int, records: list[str], rows: list[str], share: int) -> bool:
        item = self.items[number - 1]
        judged, waiting = self.table_needs(number)
        sig = _dump([shown for _, shown in judged])
        seen = self.tab_shown[number][1] if self.tab_shown.get(number, ('', set()))[0] == sig else set()
        rows = [i for i in rows if i not in seen] + [i for i in rows if i in seen]
        records, rows = (records[:AUDIT_RECORDS], sorted(rows[:AUDIT_MORE], key=lambda i: self.price_of(i) or 0.0) if share > 0 else [])
        best = self.table_best(number)
        prompt = TABLE + '\n\nREQUEST:\n' + self.request + f'\n\nPRODUCT: item {number}, {item.name}' + (f' (store label: {item.shelf})' if item.shelf else '') + f', quantity {item.qty}'
        prompt += '\nREQUIREMENTS IN FORCE:\n' + '\n'.join((f'{k}. {shown} [{self.source_of(number, need)}]' for k, (need, shown) in enumerate(judged, 1)))
        if waiting:
            prompt += '\nNot judged here (the value is still being read from the listing it points at): ' + '; '.join(waiting)
        prompt += '\n\nOPENED LISTINGS:\n' + ('\n'.join((f'{i}: ' + self.record_of(i) for i in records)) if records else '(none that is not judged yet)')
        asked = {f'requirement "{need.strip()}"' for need, _ in judged}
        points = [point for i in records for point in self.check_points([i]) if any((mark in point for mark in asked))]
        if points:
            prompt += '\n\nPOINTS TO SETTLE:\n' + TABLE_POINTS + '\n' + '\n'.join(('- ' + point for point in points))
        if rows:
            title = self.title_key()
            listed = self.row_lines(rows, title) if title else [f'{i} | {self.price_of(i):g} | ' + _dump(_clip(self.rows.get(i), 60))[:AUDIT_NAME] for i in rows]
            below = f'; each costs less than {best} ({self.price_of(best):g}), the cheapest opened listing that meets every requirement, so name only rows that could meet them all' if best else ''
            prompt += f'\n\nROWS NOT OPENED (id | price | name, listings of one name and price on one line; name at most {share} under "open"{below}):\n' + '\n'.join(listed)
        else:
            prompt += '\n\nROWS NOT OPENED: none to name'
        began = self.clock()
        got = self.ask_json(prompt, [LIGHT], 3000, LOOP_NONE if self.fast_turns else LOOP_EFFORT)
        self.tab_secs.append(self.clock() - began)
        marks = got.get('marks') if isinstance(got, dict) and isinstance(got.get('marks'), dict) else None
        named = got.get('open') if isinstance(got, dict) and isinstance(got.get('open'), list) else None
        for ident in records:
            self.tab_tried[ident, sig] = self.tab_tried.get((ident, sig), 0) + 1
        if marks is None and (named is None or records):
            self.tab_unknown.add(number)
            if marks is None and named is None:
                return False
        read: dict[str, str] = {}
        for ident in records:
            said = (marks or {}).get(ident)
            text = re.sub('[^+?~-]', '', ''.join(map(str, said)) if isinstance(said, list) else str(said or ''))
            if len(text) != len(judged) or not judged:
                continue
            read[ident] = text
            for (_, shown), mark in zip(judged, text):
                self.tab_marks[ident, shown] = mark
        if self.tab_shown.get(number, ('', set()))[0] != sig:
            self.tab_shown[number] = (sig, set())
        self.tab_shown[number][1].update(rows)
        if rows:
            self.tab_open[number] = [str(i) for i in dict.fromkeys(map(str, named or [])) if str(i) in rows] + [i for i in self.tab_open.get(number, []) if i not in rows]
        return True

    def table_open(self, number: int, read: set[int]) -> bool:
        judged, _ = self.table_needs(number)
        fits = self.table_fits(number, True)
        share = self.table_share()
        cheaper = self.brief.get('pick') == 'cheapest' or self.tab_tight
        if share <= 0 or (fits and (not cheaper)):
            return False
        best = self.table_best(number)
        if best and judged:
            if not self.table_time(True):
                return False
            if number not in self.tab_walked:
                self.tab_walked.add(number)
                self.table_walk(number, best, share)
                share = self.table_share()
            rows = self.table_order(number, self.table_rows(number))
            if number in self.tab_sampled:
                rows = [i for i in rows if i not in self.tab_shelf]
            rows = rows[:min(share, self.table_batch(number))]
            if any((i in self.tab_shelf for i in rows)):
                self.tab_sampled.add(number)
            if not rows:
                return False
            had = set(self.full)
            self.fill_facts(rows, self.left() - len(rows))
            self.tab_open[number] = [i for i in self.tab_open.get(number, []) if i not in rows]
            got = [i for i in rows if i in self.full and i not in had]
            return bool(got)
        rows = self.table_rows(number)
        named = [i for i in self.tab_open.get(number, []) if i in rows] if judged else rows[:1]
        if named:
            had = set(self.full)
            self.fill_facts(named[:share], self.left() - min(share, len(named)))
            self.tab_open[number] = [i for i in self.tab_open.get(number, []) if i not in named[:share]]
            got = [i for i in named if i in self.full and i not in had]
            return bool(got)
        if fits or number in read or number in self.tab_unknown:
            return False
        read.add(number)
        had = len(self.item_ids(number))
        spent = self.unread_pages([number], share, False)
        if spent:
            pass
        return len(self.item_ids(number)) > had

    def table_order(self, number: int, rows: list[str]) -> list[str]:
        named = self.tab_open.get(number, [])
        wanted = self.wanted_words(number)
        held = {i: len(wanted & _text_words(_dump(self.rows.get(i) or {}))) for i in rows}
        return sorted(rows, key=lambda i: (i not in named, i in self.tab_shelf, -held[i], self.price_of(i) or 0.0, rows.index(i)))

    def table_batch(self, number: int) -> int:
        return max(1, 3000 // (TABLE_CELL * max(1, len(self.table_needs(number)[0]))))

    def table_walk(self, number: int, best: str, room: int) -> int:
        cat_key = self.category_key()
        had = len(self.item_ids(number))
        seen = set(self.rows)
        spent = self.list_below([best], max(1, room // 2))
        self.tab_shelf.update((i for i in self.rows if i not in seen))
        label = str((self.rows.get(best) or {}).get(cat_key) or '').strip().lower() if cat_key else ''
        if label:
            self.walked.add(label)
        if spent < room // 2:
            spent += self.unread_pages([number], room // 2 - spent, None)
        return spent

    def table_rounds(self, numbers: list[int]) -> bool:
        active = list(numbers)
        read: set[int] = set()
        while active and (not self.finished):
            for number in active:
                records, rows = self.table_wants(number)
                share = self.table_share()
                if not self.table_needs(number)[0] or not (records or (rows and share > 0)):
                    continue
                if not self.table_time() or not self.judges():
                    return False
                self.table_call(number, records, rows, share)
            active = [number for number in active if self.table_open(number, read)]
        return True

    def table_ties(self) -> dict[tuple[int, int], list[str]]:
        ties: dict[tuple[int, int], list[str]] = {}
        for part, main in self.bound:
            ties.setdefault((min(part, main), max(part, main)), []).append(f'the {self.items[part - 1].name} (item {part}) must work with the {self.items[main - 1].name} (item {main}) that is bought')
        for number, need in self.needs_now():
            other = self.hangs_on(number, need)
            if other:
                ties.setdefault((min(number, other), max(number, other)), []).append(f'a requirement of the {self.items[number - 1].name} (item {number}) that hangs on the {self.items[other - 1].name} (item {other}) bought: {need}')
        return ties

    def fit_read(self, a: int, one: str, b: int, two: str) -> bool | None:
        index = self.fit_index()
        marks = index['marks']
        known: bool | None = True
        for part, main in self.bound:
            if {part, main} != {a, b}:
                continue
            line, device = (one, two) if part == a else (two, one)
            system = self.link_system(part, main, index)
            if system:
                carried, namer = (line, device) if system[0] == part else (device, line)
                got = self.link_holds(carried, namer, system[2], index)
            else:
                codes = set((marks.get(device) or {}).get('codes') or [])
                works = self.fit_set(line, index)
                bars = set((marks.get(line) or {}).get('bars') or [])
                got = None if not codes or not works else any((_code_hit(p, c) for p in works for c in codes)) and (not any((_code_hit(p, c) for p in bars for c in codes)))
            if got is False:
                return False
            known = known if got else None
        return known

    def pair_read(self, a: int, one: str, b: int, two: str) -> bool | None:
        known = self.fit_read(a, one, b, two)
        if known is False:
            return False
        for number, ident, other in ((a, one, b), (b, two, a)):
            if any((self.hangs_on(number, need) == other and self.tab_marks.get((ident, shown)) != '+' for need, shown in self.table_needs(number)[0])):
                known = None
        return known

    def pair_ok(self, a: int, one: str, b: int, two: str) -> bool | None:
        return self.tab_pairs[one, two] if (one, two) in self.tab_pairs else self.pair_read(a, one, b, two)

    def table_options(self, number: int) -> list[str]:
        line = self.table_held().get(number)
        return [line] if line and line not in self.tab_carted else self.table_fits(number, True)

    def table_pairs(self) -> None:
        ties = self.table_ties()
        if ties and self.bound:
            self.learn_fit_words()
        for (a, b), said in ties.items():
            left, right = (self.table_options(a)[:FIT_SAMPLES], self.table_options(b)[:FIT_SAMPLES])
            pairs = [(one, two) for one in left for two in right if (one, two) not in self.tab_pair_asked and (one, two) not in self.tab_pairs and (self.pair_read(a, one, b, two) is None)]
            if not pairs or self.finished:
                continue
            if not self.table_time() or not self.judges():
                return
            self.tab_pair_asked.update(pairs)
            prompt = PAIRS + '\n\nREQUEST:\n' + self.request + '\n\nWHAT TIES THEM:\n' + '\n'.join(('- ' + tie for tie in said))
            for number, ids in ((a, [i for i in left if any((i == one for one, _ in pairs))]), (b, [i for i in right if any((i == two for _, two in pairs))])):
                prompt += f'\n\nLISTINGS OF ITEM {number} ({self.items[number - 1].name}):\n' + '\n'.join((f'{i}: ' + self.record_of(i) for i in ids))
            prompt += '\n\nPAIRS TO JUDGE:\n' + '\n'.join((f'{one} + {two}' for one, two in pairs))
            began = self.clock()
            got = self.ask_json(prompt, [LIGHT], 3000, LOOP_NONE if self.fast_turns else LOOP_EFFORT)
            self.tab_secs.append(self.clock() - began)
            read: dict[str, bool] = {}
            for word, verdict in (('together', True), ('apart', False)):
                for pair in _items((got or {}).get(word)) if isinstance(got, dict) else []:
                    ids = [str(i) for i in pair] if isinstance(pair, list) else []
                    hit = next(((one, two) for one, two in pairs if sorted(ids) == sorted((one, two))), None)
                    if hit and f'{hit[0]} + {hit[1]}' not in read:
                        read[f'{hit[0]} + {hit[1]}'] = verdict
                        self.tab_pairs[hit] = self.tab_pairs[hit[1], hit[0]] = verdict

    def table_held(self) -> dict[int, str]:
        held: dict[int, str] = {}
        for ident in self.cart_ids():
            number = self.item_number(ident)
            if number and (self.held_units(ident) or 0) > 0:
                held.setdefault(number, ident)
        return held

    def table_basket(self) -> tuple[dict[int, str], list[str]]:
        numbers = list(range(1, len(self.items) + 1))
        notes: list[str] = []
        if self.brief.get('pick') in ('most', 'least'):
            return ({}, [f"the pick is the {self.brief.get('pick')} {self.brief.get('pick_measure') or ''} among the fits: compare the fits on that and cart the extreme yourself".replace('  ', ' ')])
        held = self.table_held()
        options = {n: self.table_options(n) for n in numbers}
        ties = self.table_ties()
        group = {n: n for n in numbers}
        for a, b in ties:
            low, high = sorted((group[a], group[b]))
            group = {n: low if g == high else g for n, g in group.items()}
        known: dict[tuple[str, str], bool | None] = {}

        def holds(a: int, one: str, b: int, two: str) -> bool | None:
            if (one, two) not in known:
                known[one, two] = self.pair_ok(a, one, b, two)
            return known[one, two]

        def hangs(n: int, ident: str) -> list[int]:
            if held.get(n) == ident and ident not in self.tab_carted:
                return []
            return [self.hangs_on(n, need) for need, shown in self.table_needs(n)[0] if self.tab_marks.get((ident, shown)) == '~']
        cost = lambda n, i: (self.price_of(i) or 0.0) * self.items[n - 1].qty
        basket: dict[int, str] = {}
        for lead in sorted(set(group.values())):
            members = [n for n in numbers if group[n] == lead and options[n]]
            if not members:
                continue
            best: tuple[float, list[str]] | None = None
            apart: list[str] = []
            order = sorted(members, key=lambda n: (-sum((1 for pair in ties if n in pair)), n))

            def place(at: int, picked: dict[int, str], total: float) -> None:
                nonlocal best
                if best is not None and total >= best[0]:
                    return
                if at == len(order):
                    if not any((other not in picked for n, i in picked.items() for other in hangs(n, i))):
                        best = (total, [picked[n] for n in members])
                    return
                n = order[at]
                for i in options[n][:AUDIT_RECORDS]:
                    verdicts = [(picked[a] if a != n else i, picked[b] if b != n else i, holds(a, picked[a] if a != n else i, b, picked[b] if b != n else i)) for a, b in ties if n in (a, b) and (b if a == n else a) in picked]
                    apart.extend((f'{one} + {two}' for one, two, verdict in verdicts if verdict is False))
                    if all((verdict is True for _, _, verdict in verdicts)):
                        place(at + 1, {**picked, n: i}, total + cost(n, i))
            place(0, {}, 0.0)
            if best:
                basket.update(zip(members, best[1]))
            elif len(members) > 1:
                names = ' and '.join((f'item {n} ({self.items[n - 1].name})' for n in members))
                notes.append(f'{names} must go together, and no combination of their fits is known to' + ('; read as not going together: ' + ', '.join(list(dict.fromkeys(apart))[:CHEAPER_SHOWN]) if apart else '') + ': choose them together from what their records say they go with, or open further listings of either')
            else:
                notes.append(f'item {members[0]} ({self.items[members[0] - 1].name}): its listings meet a requirement only beside a certain listing of another item, and that item has no fit yet')
        if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and (self.brief.get('budget_scope') != 'each'):
            total = sum((cost(n, basket.get(n) or held[n]) for n in numbers if n in basket or n in held))
            if self.budget + 1e-09 < total <= 10 * self.budget:
                self.tab_tight = True
                notes.append(f'the cheapest lines the readings found cost {total:g} together, over the budget of {self.budget:g}, so Aura carted none of them: a cheaper listing that fits is needed for some item')
                return ({}, notes)
        return (basket, notes)

    def table_widen(self, basket: dict[int, str]) -> list[int]:
        moved: set[int] = set()
        if not self.table_time(True):
            return []
        for part, main in self.bound:
            if part in basket and main in basket:
                continue
            for a, b in ((part, main), (main, part)):
                fits = self.table_options(a)[:FIT_SAMPLES]
                share = self.table_share()
                if not fits or share <= 0:
                    continue
                if (a, b) not in self.tab_searched:
                    self.tab_searched.add((a, b))
                    self.tie_search(a, b, fits, max(1, share // 2))
                    share = self.table_share()
                rows = self.table_order(b, [row for row in self.table_unopened(b) if any((self.fit_read(a, one, b, row) is True for one in fits))])[:min(share, FIT_SAMPLES)]
                if not rows:
                    continue
                had = set(self.full)
                self.fill_facts(rows, self.left() - len(rows))
                got = [i for i in rows if i in self.full and i not in had]
                if got:
                    moved.add(b)
        if self.brief.get('pick') == 'cheapest' or self.tab_tight:
            numbers = list(range(1, len(self.items) + 1))
            moved.update((n for n in numbers if self.table_open(n, set(numbers))))
        return sorted(moved)

    def table_settle(self) -> tuple[dict[int, str], list[str]]:
        self.table_pairs()
        basket, notes = self.table_basket()
        self.tab_basket = dict(basket)
        for _ in self.items:
            moved = self.table_widen(basket)
            if not moved or not self.table_rounds(moved):
                break
            self.table_pairs()
            basket, notes = self.table_basket()
            self.tab_basket = dict(basket)
        return (basket, notes)

    def tie_ceiling(self, number: int) -> int | None:
        if not isinstance(self.budget, (int, float)) or isinstance(self.budget, bool) or self.brief.get('budget_scope') == 'each':
            return None
        rest = self.budget
        for n, item in enumerate(self.items, 1):
            options = [self.price_of(i) for i in self.table_options(n)] if n != number else []
            rest -= min((p for p in options if p is not None), default=0.0) * item.qty
        limit = int(rest // self.items[number - 1].qty)
        return limit if limit >= 1 else None

    @_soft(0)
    def tie_search(self, a: int, b: int, fits: list[str], room: int) -> int:
        part, main = next(((p, m) for p, m in self.bound if {p, m} == {a, b}), (0, 0))
        if not part or room <= 0 or self.finished:
            return 0
        index = self.fit_index()
        marks = index['marks']
        system = self.link_system(part, main, index)
        if system:
            stems = {re.sub('\\d+$', '', f) for f in system[2]}
            words = [f for i in fits for f in sorted((marks.get(i) or {}).get('fam' if system[0] == a else 'named') or []) if (f in system[2] if system[0] == a else re.sub('\\d+$', '', f) in stems)]
        elif a == main:
            words = [c for i in fits for c in (marks.get(i) or {}).get('codes') or []]
        else:
            words = [c for i in fits for c in sorted(self.fit_set(i, index))]
        words = [w for w in dict.fromkeys(words) if w.lower() not in self.dead_codes][:LINK_SEARCHES]
        goes = lambda: [row for row in self.table_unopened(b) if any((self.fit_read(a, one, b, row) is True for one in fits))]
        had, spent = (len(goes()), 0)
        asked: list[tuple[str, int]] = []
        plan = self.value_template()
        noun = self.hunt_words(b)[0]
        value = next((v for v, _ in self.value_words(b)), '')
        dead = False
        for word in words if plan else []:
            tool, base, field = plan
            tries = [self.fit_query(tool, field, [word, value, noun], [value, noun]), self.fit_query(tool, field, [word, noun], [noun]), word]
            for query in [q for q in dict.fromkeys(tries) if q]:
                if spent >= room or dead or self.finished:
                    break
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                seen = self.known_page(tool, args)
                if seen is None:
                    reply = self.act(tool, args)
                    spent += 1
                    if reply is None:
                        dead = True
                        break
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                rows = self.records_in(seen)
                asked.append((query, len(rows)))
                if rows:
                    more, alive = self.read_on(tool, args, seen, lambda n: spent + n < room and len(goes()) < had + FIT_SAMPLES)
                    spent += more
                    dead = not alive
                    break
                if query == word and (not _failed(seen)):
                    self.dead_codes.add(word.lower())
                    dead = True
            if dead or len(goes()) >= had + FIT_SAMPLES:
                break
        listed = 0
        cap_plan = self.cap_template() if len(goes()) == had and spent < room and (not self.finished) else None
        cat_key = self.category_key()
        labels = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.item_ids(b)] if cat_key else []
        if cap_plan and labels:
            tool, base, shelf, cap = cap_plan
            limit = self.tie_ceiling(b)
            faults = []
            args = _shape({**base, shelf: max(labels, key=labels.count), **({cap: limit} if limit is not None else {})}, self.schemas.get(tool), 'args', faults)
            seen = self.known_page(tool, args) if not faults else None
            if seen is None and (not faults):
                reply = self.act(tool, args)
                spent += 1
                listed += 1
                seen = reply.get('observation') if reply is not None else None
                if seen is not None:
                    self.observe(tool, seen)
            if seen is not None and self.records_in(seen):
                more, _ = self.read_on(tool, args, seen, lambda n: spent + n < room and len(goes()) < had + FIT_SAMPLES)
                spent += more
                listed += more
        return spent

    def table_cart(self, basket: dict[int, str]) -> list[str]:
        cart = self.roles.get('cart') or ''
        held = self.table_held()
        add = {n: i for n, i in basket.items() if held.get(n) != i and (n not in held or held[n] in self.tab_carted)}
        if not add or not cart or self.finished:
            return []
        units = lambda i: self.held_units(i) or self.cart_lines.get(i, 1)
        drop = [held[n] for n in add if n in held]
        lines = {**{i: units(i) for i in self.cart_ids() if i not in drop and units(i) > 0}, **{i: self.items[n - 1].qty for n, i in add.items()}}
        calls = self.cart_calls(lines, drop)
        if calls is None and drop:
            add = {n: i for n, i in add.items() if n not in held}
            drop = []
            lines = {**{i: units(i) for i in self.cart_ids() if units(i) > 0}, **{i: self.items[n - 1].qty for n, i in add.items()}}
            calls = self.cart_calls(lines, drop) if add else None
        if not calls or len(calls) + self.tail() > self.left():
            return []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished or _failed(reply.get('observation')):
                break
            self.note_cart(cart, args)
            self.cart_said = _dump(reply.get('observation'))
            self.observe(cart, reply.get('observation'))
        now = self.cart_ids()
        got = [i for i in add.values() if i in now]
        self.tab_carted.update(got)
        self.dropped.difference_update(got)
        for ident in drop:
            if ident not in now:
                self.tab_carted.discard(ident)
                self.dropped.add(ident)
        live = [i for i in now if not self.sold_out(i) and i not in self.dropped]
        if len(live) >= len(self.built):
            self.built = live
        return got

    def table_note(self, opened: int, notes: list[str], walked: str) -> str:
        held = self.table_held()
        words = lambda mark: 'says otherwise' if mark == '-' else 'not stated' if mark == '?' else 'hangs on the listing bought for another item' if mark == '~' else 'not read'
        fails = lambda n, i: '; '.join((f'{need}: {words(self.tab_marks.get((i, shown)))}' for need, shown in self.table_needs(n)[0] if self.tab_marks.get((i, shown)) != '+'))
        priced = lambda i: f'{i} at {self.price_of(i):g}' if self.price_of(i) is not None else str(i)
        lines = []
        short: list[int] = []
        faulty: list[int] = []
        for n, item in enumerate(self.items, 1):
            judged, waiting = self.table_needs(n)
            fits = self.table_fits(n)
            beside = [i for i in self.table_fits(n, True) if i not in fits]
            best = self.table_best(n)
            records = [i for i in self.item_ids(n) if i in self.full and (not self.sold_out(i))]
            unread = [i for i in records if any(((i, shown) not in self.tab_marks for _, shown in judged))]
            rows = len([i for i in self.item_ids(n) if i not in self.full and self.buyable(i)])
            text = f'item {n} ({item.name}): '
            if fits:
                text += 'meets every requirement' + (' judged so far (one still takes its value from another listing)' if waiting else '') + ': ' + ', '.join((priced(i) for i in fits[:CHEAPER_SHOWN])) + (f' and {len(fits) - CHEAPER_SHOWN} dearer ones' if len(fits) > CHEAPER_SHOWN else '')
            elif best:
                text += f'meets every requirement beside the line of the item its requirement hangs on (judged for that pair): {priced(best)}'
            elif n in self.tab_unknown or unread:
                text += 'not settled, the reading gave no answer for ' + (', '.join(unread[:CHEAPER_SHOWN]) or 'its listings') + ' (unknown, not a finding that nothing fits): judge these records yourself'
            elif not records:
                text += ('no listing of its kind is opened yet' if rows else 'no row of its kind was seen: search for it by its name and its values') + (f'; {rows} rows of its kind are seen' if rows else '')
            elif beside:
                text += 'no opened listing meets every requirement whatever is bought for the other item; these meet them beside some listing of it only, and no such pair is settled: ' + ', '.join((priced(i) for i in beside[:CHEAPER_SHOWN]))
            else:
                near = sorted(records, key=lambda i: (sum((1 for _, shown in judged if self.tab_marks.get((i, shown)) != '+')), self.price_of(i) or 0.0))[:SET_SHOWN]
                text += f'none of the {len(records)} opened listings meets every requirement; nearest: ' + ' | '.join((f'{priced(i)} ({fails(n, i)})' for i in near))
                text += f'; {rows} rows of its kind are seen and not opened' + (', and the reading named none of them as promising' if rows and (not self.tab_open.get(n)) else '') if rows else '; every row of its kind seen is opened'
            below = len(self.table_rows(n)) if best and (self.brief.get('pick') == 'cheapest' or self.tab_tight) else 0
            if below:
                text += f'; {below} rows of its kind that cost less are seen and not opened (not read: the steps or the time of this reading ran out)'
            line = held.get(n)
            if line:
                text += f'. Cart line: {line}' + (' (carted by Aura)' if line in self.tab_carted else '')
                if line not in self.table_fits(n, True) and line in self.full and fails(n, line) and (not any(((line, shown) not in self.tab_marks for _, shown in judged))):
                    text += f', which the reading takes to fail: {fails(n, line)}'
                    faulty.append(n)
            else:
                short.append(n)
            lines.append('- ' + text)
        text = "[Aura] Aura read each item's opened listings against its requirements in force, one reading per item" + (f', and opened {opened} more listings for it (one step each)' if opened else '') + ':\n' + '\n'.join(lines)
        if notes:
            text += '\n' + '\n'.join(('- ' + note for note in notes))
        if walked:
            text += '\n' + walked
        if not short and faulty:
            text += '\nEvery item has a cart line, but the reading takes the line of ' + ', '.join((f'item {n}' for n in faulty)) + ' to fail: look at its record once more, replace it with a listing named above that meets every requirement unless the record shows the reading to be wrong, then check out.'
        elif not short:
            text += '\nEvery item has a cart line: check out with a call on its own (the last check and the re-reads run then). Change a line only where a record you have read shows it breaks a requirement.'
        else:
            names = ', '.join((f'item {n} ({self.items[n - 1].name})' for n in short))
            text += f'\nStill without a cart line: {names}. Work on these only: search with other words or values, open what may fit, and cart the listing that meets every requirement' + (' (the cheapest such)' if self.brief.get('pick') == 'cheapest' else '') + '. When you send the checkout or the ending call, the listings opened meanwhile are read the same way first.'
        return text + '\nCart now: ' + self.cart_text()

    @_soft('')
    def table_stage(self, why: str) -> str:
        self.tab_mark = self.table_mark()
        self.tab_refusals = frozenset(self.table_refused())
        self.tab_unknown = set()
        self.tab_tight = False
        self.tab_began, self.tab_end = (self.clock(), self.table_deadline())
        self.tab_walked, self.tab_searched, self.tab_sampled = (set(), set(), set())
        self.tab_rowless = {n for n in range(1, len(self.items) + 1) if not self.item_ids(n)}
        if not self.know_prices():
            return ''
        began, step, calls, opened = (self.clock(), self.step, self.calls, set(self.full))
        numbers = list(range(1, len(self.items) + 1))
        whole = self.table_rounds(numbers)
        basket, notes = self.table_settle()
        carted = self.table_cart(basket)
        walked = ''
        self.tab_runs += 1
        return self.table_note(len(set(self.full) - opened), notes, walked)

    def table_news(self) -> bool:
        if self.table_refused() != self.tab_refusals:
            return True
        return any((any(self.table_wants(n)) for n in range(1, len(self.items) + 1) if not self.table_best(n)))

    def table_again(self, buying: bool) -> str:
        if not self.table_ready() or (buying and (not self.unheld_items())):
            return ''
        if self.tab_mark == self.table_mark() and (not self.table_news()) or not self.table_time():
            return ''
        numbers = range(1, len(self.items) + 1)
        before = (dict(self.table_held()), [bool(self.table_fits(n)) for n in numbers])
        text = self.table_stage('ending')
        return text if text and (dict(self.table_held()), [bool(self.table_fits(n)) for n in numbers]) != before else ''

    def table_swap_hold(self, name: str, args: dict[str, Any]) -> str:
        if len(self.items) < 2 or not self.tab_carted or self.finished:
            return ''
        mark = name + _dump(args)
        if mark in self.tab_swaps:
            return ''
        before, state = (dict(self.cart_lines), (self.cart_touched, self.cart_at))
        self.note_cart(name, args)
        after = dict(self.cart_lines)
        self.cart_lines, self.cart_touched, self.cart_at = (before, state[0], state[1])
        gone = [i for i in before if i in self.tab_carted and after.get(i, 0) <= 0]
        if not gone:
            return ''
        fails = lambda n, i: '; '.join((f"{need}: {('says otherwise' if self.tab_marks.get((i, shown)) == '-' else 'not stated')}" for need, shown in self.table_needs(n)[0] if self.tab_marks.get((i, shown)) in ('-', '?')))
        ties = self.table_ties()
        placed = {self.item_number(i): i for i in after if after[i] > 0}
        said = []
        for line in gone:
            n = self.item_number(line)
            new = placed.get(n)
            label = f'item {n} ({self.items[n - 1].name})' if n else 'its item'
            if not new:
                said.append(f'{line} would leave the cart and {label} would have no line')
            elif new not in self.full or any(((new, shown) not in self.tab_marks for _, shown in self.table_needs(n)[0])):
                said.append(f'{new} would replace {line} for {label}: its record was not read against the requirements yet (open it, or check out and the last check reads it)')
            elif new not in self.table_fits(n, True):
                said.append(f"{new} would replace {line} for {label}, and the reading takes it to fail: {fails(n, new) or 'a requirement'}")
            else:
                apart = [placed[x if y == n else y] for x, y in ties if n in (x, y) and (x if y == n else y) in placed and (self.pair_ok(n, new, x if y == n else y, placed[x if y == n else y]) is not True)]
                if apart:
                    said.append(f'{new} would replace {line} for {label}: it is not known to go with ' + ', '.join(apart) + ', which the line it replaces does')
        if not said:
            return ''
        self.tab_swaps.add(mark)
        whole = any((isinstance(v, list) for v in args.values()))
        return 'Not run yet (no step used). Aura carted ' + ', '.join(gone) + " from its reading of each item's listings, and this call would change that: " + '; '.join(said) + '. ' + ('This cart call sets the whole list: name every line the cart is to hold, each with its count. ' if whole else '') + 'If the change is what you mean, send the same call again and it runs as written.\nCart now: ' + self.cart_text()

    def table_settled(self) -> dict[int, list[str]]:
        if len(self.items) < 2 or self.tab_mark is None or self.tab_mark != self.table_mark():
            return {}
        basket, _ = self.table_basket()
        return {n: [i] + [f for f in self.table_fits(n) if f != i] for n, i in sorted(basket.items()) if i in self.table_fits(n, True)}

    def table_whole(self) -> dict[str, list[str]]:
        settled = self.table_settled()
        return {str(n): fits[:1] for n, fits in settled.items()} if len(settled) == len(self.items) else {}

    def table_named(self, named: dict[str, list[str]]) -> dict[str, list[str]]:
        settled = self.table_settled()
        got = {_item_number(key) for key in named}
        if not settled or not named or (not all((n in got or n in settled for n in range(1, len(self.items) + 1)))):
            return named
        return {**named, **{str(n): fits[:1] for n, fits in settled.items() if n not in got}}

    def table_told(self, settled: dict[int, list[str]]) -> str:
        words = lambda mark: 'says otherwise' if mark == '-' else 'not stated' if mark == '?' else 'hangs on another item'
        lines = []
        for n, item in enumerate(self.items, 1):
            judged, _ = self.table_needs(n)
            if n in settled:
                lines.append(f'- item {n} ({item.name}): settled, ' + ', '.join((f'{i} ({self.price_of(i):g})' for i in settled[n][:CHEAPER_SHOWN])) + ' meet every requirement; its listings are not shown below, and it needs no entry under "fits"')
                continue
            read = [i for i in self.item_ids(n) if i in self.full and judged and all(((i, shown) in self.tab_marks for _, shown in judged))]
            if read:
                lines.append(f'- item {n} ({item.name}): no opened listing was read as meeting everything; as read: ' + ' | '.join((f'{i}: ' + '; '.join((f'"{need}" {words(self.tab_marks[i, shown])}' for need, shown in judged if self.tab_marks[i, shown] != '+')) for i in read[:AUDIT_RECORDS])))
        return '\n'.join(lines)

class Ending:

    def _state(self) -> None:
        self.audited = False
        self.audit_mark: str | None = None
        self.late_mark: str | None = None
        self.leads: list[str] = []
        self.refuse_blocks = 0
        self.pushed = False
        self.late_held = False
        self.lead_items: dict[str, list[str]] = {}
        self.confirmed: str | None = None
        self.completed = False

    def audit(self) -> str:
        mark = self.state_mark()
        whole = self.table_whole() if len(self.items) > 1 and self.audit_mark != mark else {}
        if whole:
            self.audited, self.audit_mark = (True, mark)
            self.lead_items = whole
            self.leads = [i for ids in whole.values() for i in ids]
            self.refuse_blocks = 2
            return "Aura's item-by-item reading of the opened listings found one that meets every requirement for each item: " + '; '.join((f"item {k}: {', '.join(v)}" for k, v in whole.items())) + '. Put each in the cart at the requested quantity and check out; end without a purchase only if the record of one of them clearly breaks a requirement, and then say which.'
        if self.audit_mark == mark or not self.judges():
            return ''
        self.audited, self.audit_mark = (True, mark)
        self.lead_items = {}
        got = self.audit_call()
        named = self.audit_fits(got)
        if not named:
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and (not self.sold_out(str(i)))]
            if rows and self.open_rows(rows):
                got = self.audit_call()
                named = self.audit_fits(got)
        elif len(self.items) > 1:
            lacking = set(range(1, len(self.items) + 1)) - {_item_number(k) for k in named}
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and (not self.sold_out(str(i))) and (self.item_number(str(i)) in lacking)]
            if rows and self.fill_facts(list(dict.fromkeys(rows)), self.finish_keep()):
                again = self.audit_call()
                if again:
                    got, named = (again, self.audit_fits(again))
        if not got:
            self.audit_mark = None
        if named and len(self.items) > 1:
            named = self.table_named(named)
        if not named:
            return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        return 'A careful review thinks these listings may fit: ' + '; '.join((f"item {k}: {', '.join(v)}" for k, v in named.items())) + (f" ({got.get('reason')})" if got.get('reason') else '') + '. Open them and buy what truly fits; end without a purchase only if each one fails.'

    @_soft(str)
    def late_review(self) -> str:
        mark = self.state_mark()
        if self.late_mark == mark or self.finished or (not self.judges()):
            return ''
        self.late_mark = mark
        if self.left() < len(self.items) + self.tail() + 1:
            return ''
        whole = self.table_whole() if len(self.items) > 1 else {}
        got = None if whole else self.audit_call()
        fits = whole or (self.table_named(self.audit_fits(got)) if len(self.items) > 1 else self.audit_fits(got))
        named = {k: [i for i in v if i in self.full and i not in self.dropped] for k, v in fits.items()}
        named = {k: v for k, v in named.items() if v}
        if len(named) < len(self.items):
            return ''
        self.leads = [i for ids in named.values() for i in ids]
        self.lead_items = named
        return 'A careful review of listings already opened thinks these fit the request: ' + '; '.join((f"item {k}: {', '.join(v)}" for k, v in named.items())) + (f" ({got.get('reason')})" if (got or {}).get('reason') else '') + f'. {self.left()} steps are left: put the first one of each item in the cart at the requested quantity and check out. End without a purchase only if each named listing clearly breaks what the request asks.'

    def audit_call(self) -> dict[str, Any] | None:
        order = [i for i in sorted(reversed(self.seen_order), key=lambda i: i not in self.full) if not self.sold_out(i)]
        settled = self.table_settled() if len(self.items) > 1 else {}
        if settled:
            order = [i for i in order if self.item_number(i) not in settled]
        title = self.title_key()
        records = []
        for ident in order[:AUDIT_RECORDS]:
            record = self.full.get(ident) if ident in self.full else None
            records.append('OPENED ' + _dump(_clip(record, 200))[:1200] if record else 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500])
        more = self.row_lines(order[AUDIT_RECORDS:AUDIT_RECORDS + AUDIT_MORE], title) if title else []
        if not records:
            return None
        prompt = AUDIT + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger(sources=True)
        refused = self.refusal_notes()
        if refused:
            prompt += "\n\nWHAT THE AGENT'S CART CHECK REFUSED (the check before an order read these listings' records by the same rules and said not ok, for the reasons given; name such a listing as a fit only where its record shows that reason to be wrong):\n" + '\n'.join(('- ' + note for note in refused))
        told = self.table_told(settled) if len(self.items) > 1 and self.tab_mark is not None and (self.tab_mark == self.table_mark()) else ''
        if told:
            prompt += "\n\nWHAT THE AGENT'S ITEM-BY-ITEM READING FOUND (each opened listing was read against its own item's requirements by the same rules; for an item it did not settle, name a listing as a fit only where its record shows that reading to be wrong):\n" + told
        prompt += '\n\nLISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        if more:
            prompt += '\n\nMORE ROWS SEEN, NOT OPENED (id | price | name, listings of one name and price on one line; name one under "open" to have it opened):\n' + '\n'.join(more)
        judges = self.judges()
        got = self.ask_json(prompt, [LIGHT] if judges else [], AUDIT_TOKENS if self.model_room() >= AUDIT_ROOM else 4000, LOOP_NONE if self.fast_turns else LOOP_EFFORT)
        if HEAVY in judges and (not self.no_credit) and (not self.audit_fits(got)):
            got = self.ask_json(prompt, [HEAVY], 4000) or got
        return got

    def row_lines(self, ids: list[str], title: str) -> list[str]:
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) else None
        said = lambda price: str(int(price)) if isinstance(price, float) and price.is_integer() else str(price)
        named: dict[tuple[str, str], list[str]] = {}
        over: list[str] = []
        for ident in ids:
            price = self.price_of(ident)
            if cap is not None and price is not None and (cap < price <= 10 * cap):
                over.append(f'{ident} ({said(price)})')
            else:
                named.setdefault((said(price), str((self.rows.get(ident) or {}).get(title) or '')[:AUDIT_NAME]), []).append(ident)
        lines = [f"{', '.join(same)} | {price} | {name}" for (price, name), same in named.items()]
        return lines + (['priced above the budget, id (price): ' + ', '.join(over)] if over else [])

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and (not self.sold_out(str(i)))][:4] for k, v in fits.items()}
        bad = self.aside_breaks(got)
        return {k: v for k, v in named.items() if v and _item_number(k) not in bad}

    def aside_breaks(self, got: dict[str, Any] | None) -> set[int | None]:
        bad: set[int | None] = set()
        entries = [e for e in _items((got or {}).get('set_aside')) if isinstance(e, dict)]
        for entry in entries:
            said = _bare_need(entry.get('requirement'))
            number = _item_number(entry.get('item'))
            if number is not None and (not 1 <= number <= len(self.items)):
                number = None
            if number is None and len(self.items) == 1:
                number = 1
            numbers = [number] if number is not None else list(range(1, len(self.items) + 1))
            found = False
            for n in numbers:
                item = self.items[n - 1]
                live = [m for m in item.musts + item.told if m not in item.dropped]
                hit = [m for m in live if said and (_bare_need(m) == said or (len(said) >= 6 and (said in _bare_need(m) or _bare_need(m) in said)))]
                found = found or bool(hit)
                if number is not None and (not hit) or any((self.source_of(n, m) != SOURCES[0] for m in hit)):
                    bad.add(n)
            if not found:
                bad.update(numbers)
                bad.add(None)
        if bad:
            pass
        return bad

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
        if not holding and self.buys == 0 and (self.left() >= len(self.items) + 3) and self.fill_empty_cart():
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
                pass
        if self.finished or self.left() <= 0:
            return ''
        refused = self.refused_cart() if holding and self.can_refuse() else None
        if refused:
            pass
        if whole and buy and (not refused) and (holding or (self.cart_touched and (not fresh) and (self.left() >= 2))):
            faults: list[str] = []
            args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if not faults:
                if self.left() >= 2:
                    self.gate('order')
                if self.finished or self.left() <= 0:
                    return ''
                reply = self.act(buy, args)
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
                reply = self.act(refuse, args)
                if reply is not None and (not self.finished):
                    self.observe(refuse, reply.get('observation'))
                    return 'ending without a purchase was refused: ' + self.show(reply.get('observation'))
        return ''

class Aura(Runtime, Request, Catalog, Search, Interview, Chains, Follow, Cart, Ending):

    def _state(self) -> None:
        self.recent: list[str] = []
        self.chat: list[dict[str, Any]] = []
        self.read_cache: dict[str, tuple[int, int, str]] = {}

    def offered(self) -> list[dict[str, Any]]:
        left = self.left()
        ask = self.roles.get('ask')
        keep: set[str] | None = None
        ends = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        if left <= self.tail():
            keep = set(ends)
        elif left <= self.tail() + 3:
            keep = set(ends) | {self.roles.get('cart'), self.roles.get('cart_view')}
        elif left <= len(self.items) + 5 and self.buys == 0 and (not self.chain_waits()):
            keep = set(ends) | {self.roles.get('cart'), self.roles.get('cart_view'), self.roles.get('offer')}
        tools = [t for t in self.tools if t['function']['name'] != ask or self.message_args('x' * 200) is None]
        if keep is not None and ends:
            narrowed = [t for t in tools if t['function']['name'] in keep]
            tools = narrowed or tools
        return tools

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
                out.append((cid, 'Shown in the side-by-side result above: Aura opened these listings together in one step.'))
                continue
            fn = call.get('function') or {}
            name = fn.get('name')
            raw = fn.get('arguments')
            if self.finished:
                out.append((cid, 'Not run: the episode is over.'))
                continue
            if name == self.roles.get('ask') and self.message_args('x' * 200) is not None:
                out.append((cid, "Not run (no step used): Aura's interviewer handles every message to the shopper."))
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
            asked = args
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
            if name == self.roles.get('cart') and len(self.items) > 1:
                kept = self.table_swap_hold(name, args)
                if kept:
                    out.append((cid, kept))
                    continue
            trimmed = self.cut_note(name, asked, args)
            many = self.compare_target() if name == self.roles.get('compare') else None
            if many and isinstance(args.get(many), list) and (len(args[many]) > self.compare_room()) and self.compare_bad:
                room = self.compare_room()
                trimmed = f"\n[Aura] Sent the first {room} listings only: this store shows at most {room} side by side. Not shown yet: {', '.join(map(str, args[many][room:]))}."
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
                trimmed += f'\n[Aura] This is a new search, so Aura asked for its first page ({_dump(asked_for)} was the call you sent).'
            args = self.row_ids(name, args)
            stripped = self.strip_dead(name, args) if name == self.roles.get('search') else None
            if stripped:
                args, trimmed = (stripped[0], trimmed + stripped[1])
            unsaid = self.unsaid_hold(name, args) if name == self.roles.get('search') else ''
            if unsaid:
                out.append((cid, unsaid))
                continue
            if name == self.roles.get('search') and self.codes_dead and self.names_code(args):
                out.append((cid, "Not run (no step used): this store's search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows."))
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
            known = self.known_result(name, args) if name not in plain_jobs and (name == self.roles.get('search') or self.shapes.get(name)) else ''
            if known:
                if name == self.roles.get('search') and self.records_in(self.known_page(name, args)):
                    self.searched = (self.searched + [dict(args)])[-8:]
                out.append((cid, known + trimmed))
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
                    trimmed += f"\n[Aura] Left out {', '.join((str(i) for i in args[many] if i not in keep))}: shown in full already, nothing changed since."
                    args = {**args, many: keep}
                    mark = name + _dump(args)
            if ending and self.left() > 2:
                staged = self.table_again(self.is_buy(name, args)) if len(self.items) > 1 else ''
                if staged:
                    out.append((cid, 'Not run yet. ' + staged))
                    continue
                if self.is_buy(name, args):
                    misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
                    if misfit:
                        self.fit_holds += 1
                        out.append((cid, 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.\nCart now: ' + self.cart_text()))
                        continue
                    began = self.step
                    first = self.check_first()
                    if first:
                        out.append((cid, first))
                        continue
                    early = self.step - began
                    hunted = self.hunt_cheaper()
                    wider = self.wider_hold()
                    if wider:
                        out.append((cid, wider + '\nCart now: ' + self.cart_text()))
                        continue
                    reread = self.reread_offers(early)
                    if self.note_sold:
                        self.find_sold()
                    change = self.see_cart()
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
                        out.append((cid, 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.\nCart now: ' + self.cart_text()))
                        continue
                    unmatched = self.line_hold()
                    if unmatched:
                        out.append((cid, unmatched))
                        continue
                    lines = self.cart_ids()
                    read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
                    self.show_links(lines, self.tail() + 1)
                    below_read = self.cheaper_rows(self.open_points(lines))
                    read += below_read
                    if below_read and self.first_checked == self.check_key(lines):
                        self.checked.discard(self.first_checked)
                    self.first_checked = None
                    verdict = self.check_cart()
                    below = self.below_cart(True)
                    if verdict:
                        seen = "Aura read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
                        out.append((cid, 'Not run yet. ' + chain + seen + verdict + ('\n' + below if below else '') + '\nCart now: ' + self.cart_text()))
                        continue
                    if below:
                        out.append((cid, 'Not run yet. ' + chain + below + '\nCart now: ' + self.cart_text()))
                        continue
                    if reread and self.cost > SPEND_SOFT:
                        out.append((cid, "Not run yet (no step used). Aura re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'))
                        continue
                elif self.left() > 5:
                    pointed = self.refuse_trail()
                    if pointed:
                        out.append((cid, 'Not run yet (no step used). ' + pointed))
                        continue
                    again = self.fit_hunted
                    fitted = len(self.items) > 1 and bool(self.table_whole())
                    if not fitted:
                        self.hunt_fits()
                    if not fitted and (again or not self.fit_hunted) and (not self.leads):
                        self.unread_pages(self.unheld_items() or list(range(1, len(self.items) + 1)), self.read_room(), False)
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
                    more = self.claim_note()
                    if more:
                        out.append((cid, 'Not run yet. ' + more))
                        continue
            late = self.late_review() if self.is_refuse(name, args) and self.left() <= 5 else ''
            if late:
                out.append((cid, 'Not run yet (no step used). ' + late))
                continue
            if self.is_refuse(name, args) and self.left() <= 5 and (not self.late_held):
                lines = [i for i in self.built if not self.sold_out(i)]
                fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
                missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and (not fresh))]
                if len(lines) >= len(self.items) and len(missing) + 1 <= self.left() and (not self.faulty_cart(lines, missing)):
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
                    trimmed = '\n[Aura] ' + said + trimmed
            reply = self.act(name, args)
            if reply is None:
                out.append((cid, 'The call failed (network or server). You may try again.'))
                continue
            observation = reply.get('observation')
            if many and isinstance(args.get(many), list) and (len(args[many]) > 1):
                shown = _dump(observation)
                if not any((str(i) in shown for i in args[many])):
                    self.compare_bad = min(self.compare_bad or 999, len(args[many]))
                    trimmed += f'\n[Aura] The side-by-side view showed nothing for {len(args[many])} listings: send at most {self.compare_room()} per call.'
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
            paged += self.last_page_first(name, args, observation) if fresh and (not ending) else ''
            paged += self.shorter_search(name, args, observation) if name not in plain and (not ending) else ''
            if self.single_target(name) and name not in (self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('ask')):
                listing = self.ident(observation) if isinstance(observation, dict) else None
                if listing:
                    self.note_facts(name, bool(_fact_block(observation)))
                    if name == self.roles.get('open') and self.facts_from.get(name) is False:
                        other = next((t for t in self.schemas if t != name and self.single_target(t) and (self.facts_from.get(t) is not False) and (t not in (self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('ask'), self.roles.get('search'))) and (not self.lists_things(t))), None)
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
            if name == self.roles.get('search') and self.names_code(args):
                self.code_tries.append(bool(self.records_in(observation)))
                self.codes_dead = len(self.code_tries) >= 2 and (not any(self.code_tries))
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
                text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation) + self.shelf_ignored(name, args, observation) + self.unsaid_note(name, args, observation) + self.shelf_browse(name, args, observation) + self.stated_search(name, args, observation)
            base = text
            proof = self.evidence(observation)
            if proof:
                text += '\n' + proof
            if name == self.roles.get('cart') and any((_count(v) == 0 for v in args.values() if not isinstance(v, str))):
                if any((isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values())):
                    text += '\n[Aura] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off.'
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
                    text += "\n[Aura re-read the cart's lines after the refusal]\n" + seen
            self.note_sold = False
            swap = self.swap_hint()
            if swap:
                text += '\n' + swap
            if name == self.roles.get('cart') and self.bound and (not self.finished):
                misfit = self.fit_faults()
                if misfit:
                    text += '\n[Aura] These lines do not work together yet: ' + '; '.join(misfit)
            if name == self.roles.get('cart') and (not self.finished):
                below = self.first_lines()
                if below:
                    text += '\n[Aura] ' + below
            if self.queued:
                text += "\n[notes seen on Aura's own calls] " + ' | '.join(self.queued)
                self.queued = []
            if name in readers:
                self.read_cache[mark] = (self.version, self.step, base)
            if reply.get('finished'):
                text += ' [episode finished]'
            out.append((cid, text))
        return out

    def run(self) -> list[dict[str, Any]]:
        if self.finished:
            return self.trace
        self.read_request()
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
            intro += '\n\nAura has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.\n\n' + self.status()
        else:
            intro += '\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.\n\n' + self.status()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': intro}]
        self.work(LOOP_CALLS, SPEND_HARD)
        if not self.finished:
            turned = self.finish(again=True)
            if turned and (not self.finished) and (not self.broke) and (not self.no_credit) and (self.left() > 1):
                self.chat.append({'role': 'user', 'content': '[Aura] Aura tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 10, SPEND_HARD + 0.01)
            if not self.finished:
                self.finish()
        return self.trace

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
                summary = self.interview()
                if summary:
                    self.chat.append({'role': 'user', 'content': summary + '\n' + self.status()})
                continue
            if self.table_due():
                staged = self.table_stage('first' if self.tab_mark is None else 'changed' if self.tab_mark != self.table_mark() else 'rows')
                if staged:
                    self.chat.append({'role': 'user', 'content': staged + '\n' + self.status()})
                continue
            self.trim()
            self.loop_calls += 1
            began = self.clock()
            message = self.think(self.chat, [LIGHT, SPARE], 3000, self.offered())
            if message is not None:
                self.turn_secs.append(self.clock() - began)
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
            replies = self.run_calls(calls)
            for index, (cid, text) in enumerate(replies):
                if index == len(replies) - 1:
                    text += '\n' + self.status()
                self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text})

def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        episode = Aura(problem_data)
    except Exception as exc:
        return [{'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]}]
    try:
        return list(episode.run())
    except Exception as exc:
        try:
            if not episode.finished:
                episode.finish()
        except Exception as again:
            pass
        return list(episode.trace)
__all__ = ['agent_main']
