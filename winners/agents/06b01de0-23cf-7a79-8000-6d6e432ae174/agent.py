from __future__ import annotations
import json
import re
import time
from typing import Any
from src.agent.proxy_client import ProxyClient

HAIKU, SONNET, LUNA = 'anthropic/claude-haiku-5.5', 'anthropic/claude-sonnet-5.5', 'openai/gpt-6-luna'
_model_client = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_store_client = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
_first_spelling_of_key = {}

MODEL_CALLS_PER_TASK, ASSISTANT_CALLS_PER_TASK, ASSISTANT_RESTARTS = 60, 42, 3
SONNET_SPEND_LIMIT, TASK_SPEND_LIMIT, SONNET_CALL_COST = 0.055, 0.078, 0.02
MODEL_CALL_TIMEOUT, MODEL_CALL_TIMEOUT_MIN, MODEL_CALL_TRIES, MODEL_RETRY_RESERVE, MODEL_RATE_WAIT, MODEL_CALL_MIN_SECONDS, TWO_TRIES_MIN_SECONDS = 50.0, 35.0, 4, 14.0, 2.0, 6.0, 20.0
MODEL_FAIL_PAUSES, MODEL_KEY_STOP = (8.0, 20.0, 40.0), 3
MODEL_KEY_SPENT = ('key limit exceeded', 'insufficient credits', 'requires more credits')

ASSISTANT_REPLY_TOKENS, ORDER_TAKER_TOKENS, ORDER_TAKER_AGAIN_TOKENS, CHECKOUT_MODES_TOKENS, REQUIREMENT_SORTER_TOKENS = 8192, 4096, 4096, 2048, 2048
RESULT_LAYOUT_READER_TOKENS, INTERVIEW_PLANNER_TOKENS, ANSWER_READER_TOKENS, PROCEDURE_CLERK_TOKENS, NOTICE_READER_TOKENS = 4096, 4096, 4096, 4096, 4096
CART_INSPECTOR_TOKENS, LISTING_MATCHER_TOKENS, REFERENCE_TRACER_TOKENS, SUBSTITUTE_FINDER_TOKENS, DECLINE_REVIEWER_TOKENS = 4096, 1024, 8192, 4096, 4096

TASK_SECONDS, TASK_END_MARGIN, LAST_ASSISTANT_TURN_AT, EMPTY_CART_MIN_SECONDS = 300.0, 20.0, 255.0, 12.0
ORDER_READING_RETRY_UNTIL, MODEL_OUTAGE_PAUSE, MODEL_OUTAGE_GIVE_UP_AT = 120.0, 10.0, 150.0
INTERVIEW_START_BY, LATE_QUESTION_BY, LAST_QUESTION_BY, WIND_DOWN_AT = 165.0, 190.0, 210.0, 200.0
EXTRA_SEARCH_BY, EXTRA_SEARCH_GRACE = 200.0, 25.0
STORE_CALL_GAP, FIRST_OPENS_CALL_GAP = 0.25, 0.5

CHECKOUT_SPARE_STEPS, EMPTY_CART_FILL_STEPS, STORE_EVENT_SPARE_STEPS, CART_FREEZE_STEPS_LEFT = 2, 2, 6, 4
LATE_QUESTION_MIN_STEPS, EARLY_CHAIN_MIN_STEPS, SHORTER_SEARCH_SPARE_STEPS = 8, 15, 8
VALUE_SEARCH_MIN_STEPS, VALUE_SEARCH_SPARE_STEPS, VALUE_WALK_STEP_DIVISOR, SHELF_WALK_SPARE_STEPS = 12, 8, 2, 10
CHEAPEST_HUNT_MAX_STEPS, CHEAPEST_HUNT_SPARE_STEPS = 24, 10

FIRST_OPENS_MIN_STEP_LIMIT, FIRST_OPENS_MIN_ITEMS, FIRST_OPENS_STEP_DIVISOR, FIRST_OPENS_ROWS_PER_ITEM, LATER_STEPS_PER_ITEM = 20, 2, 5, 6, 2
NOT_A_PLAIN_VALUE = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\\b'

ASSISTANT_TURNS_BEFORE_INTERVIEW, FEW_MESSAGES, NAME_RECHECK_LISTINGS, SHORT_VALUE_MIN_LISTINGS = 2, 2, 3, 8
ONE_ITEM_LIST_NAMES, SEVERAL_ITEMS_LIST_NAMES, FIRST_QUESTION_NAMES, LATER_LIST_NAMES = 12, 8, 3, 8
NEW_NAMES_BEFORE_UNANSWERED, NEW_NAMES_BEFORE_PAIR_SECOND, LAST_MESSAGE_PRODUCTS, NAMES_PER_PRODUCT_SHARED = 1, 4, 3, 3
KEY_TABLE_ROWS, TOP_KEYS_PER_ITEM, PLANNED_KEY_MIN_CARRIERS, LOOKALIKE_KEYS_HELD, QUIET_REPLY_WORD_MIN = 18, 3, 2, 2, 4
ONE_AT_A_TIME_WORDS = '\\b(?:one|each|single|first|time|many|much|several|list|once|separate\\w*|split|short\\w*|questions?|ask\\w*|turn|lot|too|all)\\b'
NOT_A_PROPERTY = '\\b(?:options?|variants?|models?|sku|ids?|codes?|asin|upc|ean|barcodes?|warrant\\w*|video|url|links?|images?|photos?|condition)\\b'
CATCH_ALL_KEY = '^(?!.*\\b(?:types?|styles?|kinds?|shapes?)\\b).*\\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\\w*|accessor\\w*|extras?|misc\\w*)\\b'
MESSAGE_ARG = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'
NOT_MESSAGE_ARG = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'
BASKET_OKAY_QUESTION = 'Do you approve this basket as it is now, so I can place the order?'

CONDITION_IF = r"\b(?:should|if) the ([^.;]+?)'s ([^.;,]+?) (?:turns? out to be|is|be) ([^.;]+?), (?:then )?I(?:'d| would)? need the ([^.;]+?)'s ([^.;,]+?) to be ([^.;]+?)\s*(?:[.;]|$)"
CONDITION_UNLESS = r"\bthe ([^.;]+?)'s ([^.;,]+?) must be ([^.;]+?), except (?:when|if) the ([^.;]+?)'s ([^.;,]+?) (?:is|are) ([^.;]+?)\s*(?:[.;]|$)"
ELSEWHERE_MARK = r"\bnot (?:taken )?(?:from |to |by )?this\b|\brather than (?:to )?this\b|\binstead of this\b|\bfrom that (?:product|item|listing)\b|\b(?:another|a different) (?:product|listing|item)\b"
ELSEWHERE_FOR = r"(?:for|as for|regarding) (?:its |the |this item's )?([a-z][a-z0-9 /\-]{1,40}?), (?:check|see|look at|look to|refer to|consult|go by|use|take it from|get it from)\b(.*)"
ELSEWHERE_TAKE = r"(?:take|get) (?:its |the )?([a-z][a-z0-9 /\-]{1,40}?) from\b(.*)"
ELSEWHERE_TAKEN = r"(?:its |the |this item's )?(?:whether it is )?([a-z][a-z0-9 /\-]{1,40}?) (?:comes|is to be taken|should be taken|must be taken|is taken|is copied|is borrowed|is drawn) from\b(.*)"
COMPARATOR = r'at (?:most|least)|up to|not? (?:more|less|fewer) than|(?:more|less|fewer) than|maximum|minimum'
UPPER_COMPARATOR = r'at most|up to|not? more than|(?:less|fewer) than|maximum'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\']{1,12}'
AT_LEAST_AMOUNT = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + AMOUNT + ')\\s*$'
NOT_WORD_PROVABLE = r'\d|\b(?:at least|at most|minimum|maximum|under|over|below|above|between|up to|no more|no less|not|unlike|except|without|other than|same as|like the|near)\b'
OUT_OF_STOCK = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
STOCK_WORDS = '\\b(?:in[ _-]?stock|out[ _-]?of[ _-]?stock|stock|availab\\w*|sold[ _-]?out|on[ _-]?hand)\\b'
BOUND_VALUE = '\\b(?:at most|at least|under|over|below|above|up to|no more than|no less than|maximum|minimum)\\s+\\d'
ALLOWED_VALUE_FORM = '\\d+(?:\\.\\d+)?\\s*[a-z"]{0,6}'
CODE_KEPT_RULE = '\\b(?:messages?|steps?)\\b'
STOCK_VALUE = '\\s*(?:(?:must be|be|currently|only)\\s+)?(?:in[ _-]?stock|available|on[ _-]?hand)(?:\\s+(?:now|only|today))?\\s*'
NO_NAME_VALUES = ('none', 'null', 'n/a', 'unknown')

QUERY_ARG = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword|freetext'
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'
LIST_MODE = 'field|filter|facet|brows|categor|list|structured'
PRICE_CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to)(?:_|$)'
NOT_PRICE_CAP_ARG = 'result|row|page|count|size|num|item|step'
PRICE_ARG = 'price|cost|budget|spend|money|amount'
LOWER_BOUND_ARG = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
BATCH_SIZE_SAID = r'\b(?:up to|at most|max(?:imum)?(?: of)?)\s+(\d{1,2})\s+(?:[a-z]+\s+)?[a-z]+s\b'
PRICE_CAP_CHANCE, FULL_PAGING_PAGES, LARGE_RESULT_ROWS, SEARCH_REPLAYS, SEARCHES_REMEMBERED, ORDER_ROWS_SEEN = 0.05, 6, 49, 12, 24, 4
NOUN_SEARCHES, SWEEP_WORDS, SWEEP_OPENS, WIDEN_WORDS, GLUED_UNIT_CHARS = 3, 3, 2, 6, 3
CHEAPEST_HUNT_ROUNDS, CHEAPEST_HUNT_IDLE, HUNT_COMMON_SHARE, HUNT_VALUE_CHARS, HUNT_SPELLINGS = 2, 4, 0.6, 30, 2
FIT_HUNT_WORDS, FIT_HUNT_OPENS, FIT_HUNT_PAGES, VALUE_SEARCH_PAGES, SHELF_WALK_CALLS = 4, 4, 2, 4, 4

CHEAPER_OPENS_PER_LINE, DECLINE_ROW_OPENS, CHAIN_LINK_OPENS = 3, 3, 4
CANDIDATES_SHOWN, CANDIDATE_FAILS_SHOWN, CANDIDATE_TITLE_CHARS, CANDIDATE_REASON_CHARS, BEARING_KEYS = 6, 8, 70, 80, 4
ALLOWED_VALUES_USED = 2
UNREAD_DECLINE_HOLDS, UNREAD_READS_PER_ITEM, UNREAD_SHOWN_PER_ITEM = 2, 6, 4
EARLY_CHAIN_ROUNDS, SERIES_SEARCHES, SERIES_MIN_ROWS, SERIES_MAX_FAMILIES = 3, 3, 3, 12
MODEL_CODE = '[A-Z][A-Za-z]{0,5}[ -]?(?:\\d{3,6}|\\d{1,5}[xX]{1,3})'
PART_CODE = '[A-Z]{1,5}\\d{0,3}-?\\d{3,7}'

CHEAPER_HOLDS, OWN_KEY_HOLDS, EARLY_DECLINE_HOLDS, PROCEDURE_ROUNDS, CHEAPER_SHOWN, CHEAPEST_SETS_SHOWN = 2, 2, 3, 3, 4, 2

ROW_CLIP_CHARS, TEXT_CLIP_CHARS, RESULT_MAX_CHARS, CHAT_MAX_CHARS = 450, 3000, 15000, 150000
TITLE_MAX_CHARS, PAGE_ATTRIBUTE_CHARS, PAGE_OTHER_CHARS, RECORD_KEEP_CHARS, RECORD_STRETCH_CHARS = 200, 700, 300, 80, 400

RECORD_MIN_FIELDS, NOTE_MAX_FIELDS, NAMED_FIELD_SHARE, NAMED_COMMA_FIELD_SHARE = 3, 5, 0.15, 0.7
BLOCK_NAME_CHARS, BLOCK_VALUE_CHARS, TAGGED_TEXT_CHARS = 60, 40, 20000
KEY_VALUE_MARKS = (': ', ' = ', '=', ' -> ', ' - ')
FIELD_SEPARATORS = (' | ', '\n', ' || ', ' ; ', '; ', '\t', ' // ', ' · ', ' • ', '|', ';', ', ')
FIELD_NAME = "[A-Za-z][A-Za-z0-9_ ./&'()-]{0,38}"
LIST_BULLET = '^\\s*(?:[-*•·]|\\d{1,3}[.)])\\s+'
PAIR_NAME_KEY = 'name|key|label|attr|prop|field|spec|title|^k$'
ID_KEY = '(?:^|[_ -])(?:id|idx|sku|pid|ref|asin|ident\\w*)(?:$|[_ -])|^id(?-i:[A-Z0-9])|(?-i:Ident)|(?<![a-z])(?!(?:paid|valid|grid|solid|rigid|fluid|liquid|hybrid|rapid|void|acid|humid|android|said|laid)$)[a-z]*id$'
FAILURE_KEY = 'error|fail|(?<!de)fault|trouble(?!shoot)|denied|refus|invalid'

ASSISTANT = """You are KEN, a careful buyer working for one shopper in an online store. You can act only by calling the store's tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right.

<right_finish>
- A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget.
- When the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.
</right_finish>

<how_the_store_works>
- Every tool call is one step and steps are limited; thinking costs nothing.
- Tool names, argument names and result shapes are particular to this store: read each tool's description and schema and use the exact argument names and allowed values.
- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them.
- Keyword queries work best short and value-first (the wanted value plus the product noun). A store's search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells).
- A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.
- Search rows are summaries. Stores split a listing's record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once KEN knows it.
- Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need.
- Never open a listing again when nothing has changed since you read it.
- Questions to the shopper are handled for you by KEN's interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.
- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them.
- KEN carries out the steps due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store's tools (product questions go through KEN's interviewer).
</how_the_store_works>

<what_counts_as_a_fit>
- The kind of product is decided by the listing's category label: only the label that matches the requested item as a whole counts, never a neighbouring one.
- A requirement on a property is met when the listing's attribute for that property states the value.
- Key spelling does not matter (spaces, underscores, camel case, prefixes), and one element of a comma or slash list is enough.
- A base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value.
- Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value's words counts ("deep teal" meets teal, "extra roomy fit" meets roomy).
- A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green").
- Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.
- An attribute whose key names the requirement's property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say.
- A value under a key that adds the item's own name to the property (a bag's "bag shape") counts even when the bare key ("shape") says something else.
- A key for a different property, even a related one (a handle colour is not the body's colour), decides nothing about the requirement. KEN adds [evidence] lines after opened listings with the keys whose names match a requirement.
- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.
- When the category label itself states a requirement's value (a season or audience in the label), that requirement is met by the category.
- A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.
- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.
- When one requested item must fit another (an accessory for a device), choose the two together from the listings' own words (a list of what it fits, a model or series code that both pages carry).
- When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.
- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.
- Never buy an item that the store shows as sold out.
- The total (price times quantity, summed over every line) may not exceed the budget; equal is fine.
</what_counts_as_a_fit>

<requirements_that_point_at_another_listing>
A requirement can point at another listing instead of giving a value ("the same X as the listing sold by a named shop with a named property", "within N of the X on the page of ..."). Resolve it first:
1. Find that listing (search its category, brand, shop or words).
2. Open its page in full with the single-item or side-by-side tool (a search row is not enough).
3. When that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value.
4. When the requirement asks for what goes with that listing's value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value.
- The order counts only when every page of that chain was opened.
- The details that pick out that other listing (its shop, its kind, its own property values) only identify it: they are not requirements of the item you buy.
- When the wanted value is anything but that other listing's value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.
</requirements_that_point_at_another_listing>

<choosing>
- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among all listings that fit:
  1. Find the whole fitting set (page through it: result rows are often in no price order, and KEN reads the next pages of a short result itself).
  2. Check candidates in ascending price.
  3. Take the first that fully fits.
- When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.
- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.
- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.
- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.
- A request for several different items needs one cart line per item, each at its requested quantity.
</choosing>

<changes_while_you_work>
- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out.
- They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool's result shows it, and the ledger lists the requirements in force.
- The episode goes on after a refusal: apply every change, fix the cart and check out again.
- Price and stock can change silently: KEN re-reads the cart's lines and looks at the cart when you call the checkout, so do not spend a turn on either.
</changes_while_you_work>

<finishing>
- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.
- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have.
- Follow the request's wording for that ending, and when a remark is needed, keep it short and name no listing.
- Every reply must call at least one tool. Keep your text short: what you know, then the next move.
</finishing>"""

ORDER_TAKER = """You prepare a shopping task for an agent. Read the shopper's request in <request>, the store's tools in <tools> and, when there is one, the store's opening note in <store_opening>.

<reading_items>
- "items" has one entry per distinct product the shopper wants bought.
- A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is one item; make separate items only when the request gives each product its own quantity or its own requirements.
- "name" is the kind of product in the request's words.
- "shelf" is the store's category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "".
- "quantity" is the units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1).
</reading_items>

<reading_musts>
- "musts" is a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list.
- Name the property with the request's own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property.
- A must whose value is read from another listing is one must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"). Words that describe that other listing (its shop, its kind, "with" and the properties and values named after it) stay inside that one must and are never musts of this product.
- Never put budget, stock or quantity into musts.
- When the order has several products and the request gives one of them its own price limit, that limit is a must of that product ("price: at most 300"). A limit on the whole order, and the price limit of an order for one product, go only to "budget".
- The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property's value or limit outright.
- Never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name".
- A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") is a must on that property ("occasion: business"), unless the store's category label already names it.
- A particular person's event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context.
</reading_musts>

<reading_process>
- "process" lists the steps the request requires the agent to take besides finding and buying the right items: getting the shopper's approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool.
- Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.
- "okay" is true only when the step is asking the shopper to approve the basket or the order (their yes before checking out), false for telling or showing them something or asking anything else.
</reading_process>

<output_format>
Return ONE JSON object (compact, no indentation, nothing else) with these keys:
- "items": [{"name": "...", "shelf": "...", "quantity": integer, "musts": ["property: constraint", ...]}]
- "budget": the most the shopper will pay in total as a number in the request's own unit, or null.
- "budget_unit": that unit in words (for example "cents"), or null.
- "budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.
- "in_stock_only": true unless the request clearly accepts items that are not available.
- "pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.
- "pick_measure": what is maximised or minimised for "most"/"least", else "".
- "messages": how many messages the shopper allows the agent to send (integer), or null when not stated.
- "steps": how many steps, moves or tool calls the request allows (integer), or null.
- "lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].
- "rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.
- "wishes": a list of things the shopper would merely like.
- "ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).
- "process": [{"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none), "okay": true or false}]; [] when the request asks for no such step.
- "quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.
- "fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit another requested item (the one the agent picks); [] when none.
- "roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing's attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing's current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).
- "search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.
- "buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.
- "refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.
</output_format>"""

CHECKOUT_MODES = """The store tool in <tool> both checks out and ends without a purchase, depending on its arguments. Its schema is in <schema>.

<output_format>
Return ONE JSON object and nothing else, with only the arguments that choose the mode:
{"buy_args": the fixed arguments that check out, "refuse_args": the fixed arguments that end without a purchase}
</output_format>"""

INTERVIEW_PLANNER = """You choose the questions a shopping agent sends to a shopper.

<context>
- Shoppers hold a few firm preferences they did not write down, each about one property of one requested product.
- A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don't mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.
- You get the request in <request>, the items with what the request already settles for each in <items>, and in <attribute_keys> a numbered list of attribute keys seen on opened listings of each item's category, with how many of the read listings carry the key, how many different values it shows among them, and example values.
- An unwritten preference may be on a property that no listed key names.
- A property a shopper keeps to themself is usually one that most of the read listings carry, that takes several different values among them, and that the request does not name.
</context>

<order>
Choose the properties in this order:
1. What the request itself asks you to check with the shopper (listed in <ask_first> when there is any), each named by the property it is about.
2. Hinted properties. The request's story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product's looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them. Name a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item's three most carried keys.
3. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item's listings; once five or more listings were read, avoid keys seen on only one or two of them.
</order>

<skipping>
- Skip a property the request already settles for that item: a requirement names that property. A key whose values only repeat a required value, such as a pattern key showing the required decoration, is not settled.
- Skip a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics.
- Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it.
- Rank every item on its own: its hinted properties first, then its listed keys.
</skipping>

<labels>
- "label" is the property's plain name: for a listed key, all of the key's words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish").
- Only the property's name: no example values, no brackets, no second property.
</labels>

<output_format>
Choose up to COUNT for each item, best first. Return ONE JSON object and nothing else, each item's picks in rank order:
{"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story's words it comes from, or an empty string"}]}
</output_format>"""

ANSWER_READER = """A shopping agent asked a shopper some questions. Read each answer in <questions_and_answers>; the items are in <items>.

<needs>
- "needs" holds every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker").
- Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need.
- Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3").
- The value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").
- Folksy or roundabout wording that names a value still states that value.
- Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write "not X" only when the answer rejects X itself.
- An answer that turns away anything without a value, or anything that does not give a value, wants that value itself: write the value, never "without" or "not" in front of it.
</needs>

<pointing_answers>
- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop's product, that product picked out by a few of its properties): that is one need on the property the answer names, with "points": true.
- Its value is the answer's own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it.
- The properties describing the other product are not needs of this item.
</pointing_answers>

<other_keys>
- "free": the property of each question the shopper said they do not mind about.
- "crowded": the numbers of the questions whose answer asks for the questions or topics to come one at a time, separately, in turn, or only the first one. Never an answer that asks for fewer or simpler words, a shorter or plainer message, or says it missed the meaning, and never an answer that states a value.
</other_keys>

<output_format>
Return ONE JSON object and nothing else:
{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [question numbers], "budget": new total limit as a number or null}
</output_format>"""

ANSWER_READER_NOTE = """<note>
An answer that sends back or skips anything without a value, or anything not giving it, wants that value; write the value itself.
</note>"""

NOTICE_READER = """While a shopping agent works, the store showed the note in <store_note> (it may come from the shopper or the store). The items and requirements in force now are in <ledger>.

<behavior>
- A replaced requirement is a drop of the old one plus an add of the new one.
- Report every change in the note.
- A note that only gives a requirement up adds no requirement.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request's unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted, as the ledger words it; when the note gives up a property the ledger does not list, that property as the note names it"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "freed": [{"item": item number, "words": "the words of that item's name, as the ledger shows it, that state a value of the property this note drops (for example "waterproof" in "waterproof jacket" when water resistance is dropped); never the words naming the kind of product"}] or [] when no such words, "summary": "one short sentence"}
</output_format>"""

RESULT_LAYOUT_READER = """A store tool returned the result in <result> (its first rows only). Name its parts by the exact keys the result and the tool's parameters in <tool> use.

<output_format>
Return ONE JSON object and nothing else:
{"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing's price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}
</output_format>"""

REQUIREMENT_SORTER = """A shopper's request (in <request>) was read into firm requirements on a product (in <product>).

<context>
- Some requirements take their value from another listing the request points at (in <pointing_requirements>).
- The words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought.
</context>

<behavior>
- Using the request's wording, say which of the requirements in <other_requirements> only describe that other listing.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}
</output_format>"""

REFERENCE_TRACER = """A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing's page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain.

<behavior>
1. Follow the chain of each requirement in <pointing_requirements> from the requirement's own description, link by link, through the pages' own words, using the records in <records> (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).
2. A record is a link only when it matches the whole description of that link: the shop or brand, the kind of product and every property value the description gives (for example "a 10 pieces multipack" rules out the same shop's listing with 10 capsules and no multipack).
3. When no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop's name and the description's values, as a few search words.
4. List each chain's links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record is that link, else "", "about": how the requirement or the previous page describes that listing, "find": "for a link not found: search words (its shop and the values the description gives)"}], "done": true when the last link is an OPENED page that states the property's value itself (also when the requirement asks for a value other than or unlike that one: the page's value is what it is measured against), else false, "value": the property's value as stated on that last page; when the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or ""}]}
</output_format>"""

LISTING_MATCHER = """A description (in <description>) picks out one listing of a store; it may also mention the page that names that listing. Decide whether the page in <page> is the listing it picks out.

<behavior>
- The page must show every value the description gives for that listing: its shop or brand, its kind of product and each property value.
- A value counts when the page states it under any attribute, in its title or in its description, in any spelling or spacing.
- The shop, brand and values of a page that names it are not that listing's values.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"match": true or false, "missing": [the values described for that listing the page does not show]}
</output_format>"""

CART_INSPECTOR = """You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.

<reading_rules>
- A base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value.
- A requirement is met when the listing's attribute for that property states the value: any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value's words counts (such as "deep teal" for teal), units converted, limits include the edge, a range must lie wholly inside.
- An attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item's own name to the property (a bag's "bag shape") counts even when the bare key ("shape") says something else.
- A key for a different property, even a related one (a handle colour is not the body's colour), decides nothing.
- When the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures).
- A requirement the category label itself states is met by that category; the category label must match the requested item as a whole.
- A rule of being unlike another listing's value counts as met unless the records show that same value.
</reading_rules>

<cart_rules>
- Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget.
- When <planned_cart> is given instead of <cart>, judge those listings as if they were carted at the requested quantities it shows.
- The newest record of a listing wins.
- The lines in <key_checks> are KEN's comparison of each requirement with the key that names its property; that key decides.
- When the pick rule is cheapest, most or least, also look at the other listings in <other_listings>: if one of them clearly fits every requirement and beats the cart's choice on that rule, the cart is wrong.
</cart_rules>

<behavior>
- Use ok=false only for a problem the records clearly show or a requirement no record addresses.
- When a requirement takes its value from another listing, the details that pick out that other listing (its shop, its kind, its own property values) only identify it: they are not requirements of the item in the cart.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}
</output_format>"""

READING_RULES = """- A base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value.
- The listing's attribute for a property decides when its key names that same property: any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value's words counts (such as "deep teal" for teal), limits include the edge.
- A value under a key that adds the item's own name to the property (a bag's "bag shape") counts even when the bare key ("shape") says something else.
- A key for a different property, even a related one (a handle colour is not the body's colour), decides nothing.
- When no attribute names that property, the wanted value stated under another attribute or in the title or description counts (a bare figure that does not say what it measures counts for nothing).
- A requirement the category label itself states is met by that category; the category label must match the item.
- A rule of being unlike another listing's value counts as met unless the records show that same value.
- Out-of-stock listings and listings that break the budget do not fit."""

DECLINE_REVIEWER = """A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records in <records> against the requirements in <requirements>, with the reading rules below.

<reading_rules>
""" + READING_RULES + """
</reading_rules>

<behavior>
- Records marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"fits": {"item number": [listing ids that appear to meet every requirement, cheapest first, at most 4]}, "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}
</output_format>"""

SUBSTITUTE_FINDER = """A listing in a shopping agent's cart (in <sold_out_line>) has just sold out. Find replacements for that cart line among the other listing records in <other_records>, with the reading rules below.

<reading_rules>
""" + READING_RULES + """
</reading_rules>

<output_format>
Return ONE JSON object and nothing else:
{"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line's item, at most 6], "reason": "one sentence"}
</output_format>"""

PROCEDURE_CLERK = """A shopping agent is about to STAGE. The shopper's request asks for the steps in <steps_due> along the way.

<behavior>
- Decide from the numbered lines in <record>, what the agent has done so far, whether each step due before this STAGE is done for the cart as it is now.
- A step counts as done only when a line of <record> shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product's properties do not do a step.
- When a step is still missing, give the one store call that does it next: a tool from <tools> with its arguments.
- A message to the shopper goes through the messaging tool: one short sentence or question about that step alone, in plain words, naming no product properties or values the step does not need.
- Give no call when every due step is done or when the messages or steps left (in <limits_left>) cannot do the missing one.
</behavior>

<output_format>
Return ONE JSON object and nothing else:
{"steps": [{"step": the step, "done": true or false, "lines": [the numbers of the <record> lines that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}
</output_format>"""


def _codes(text: Any) -> list[str]:
    found = re.findall('\\b' + MODEL_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', c)]

def _code_family(word: str) -> str:
    hit = re.fullmatch('([a-z]{1,6})-?(?:\\d{3,6}|\\d{1,5}x{1,3})', str(word).strip(',.;:()[]\'"').lower())
    return hit.group(1) if hit else ''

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
    for hit in re.finditer('\\bmodel\\s*(?:no\\.?|number|ref\\.?|#)?\\s*[:.]?\\s*(?!(?:no|number)\\b)(' + MODEL_CODE + ')\\b', text, re.I):
        codes += _codes(hit.group(1))
    for hit in re.finditer('\\b(?:also sold as|also known as|sold also as)\\s+([^.;]+)', text, re.I):
        codes += _codes(hit.group(1))
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|compatible with|goes with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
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

def _failed(observation: Any) -> bool:
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any((value and re.search(FAILURE_KEY, str(key), re.I) for key, value in observation.items())):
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
            if found and 0 < len(name.strip()) <= BLOCK_NAME_CHARS and name.strip() not in out:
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
            if len(pairs) >= 2 and all(pairs) and all(('.' not in name and len(value) <= BLOCK_VALUE_CHARS for name, value in pairs)):
                return {name: _plain(value) for name, value in pairs}
    return None

def _record_text(text: str) -> dict[str, Any] | None:
    best: tuple[int, list[tuple[str, str]]] | None = None
    for between in FIELD_SEPARATORS:
        if between not in text:
            continue
        pieces = len([p for p in text.split(between) if p.strip()])
        for mark in KEY_VALUE_MARKS:
            fields, named = _split_fields(text, between, mark)
            if named < RECORD_MIN_FIELDS or named < (NAMED_COMMA_FIELD_SHARE if between == ', ' else NAMED_FIELD_SHARE) * pieces:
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
        record[name] = inner if inner else value.strip() if re.search(ID_KEY, name, re.I) else _plain(value)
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
    if found is None and len(bare) <= TAGGED_TEXT_CHARS and re.search('<[a-zA-Z/][^<>]{0,40}>', bare):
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
        if not re.search(PAIR_NAME_KEY, str(keys[0]), re.I):
            return None
        for row in rows:
            name, value = row[keys[0]], row[keys[1]]
            if not isinstance(name, str) or not 0 < len(name) <= BLOCK_NAME_CHARS or isinstance(value, (dict, list)):
                return None
            out[name.strip()] = value
        return out
    if isinstance(first, (list, tuple)):
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 2 or not isinstance(row[0], str) or isinstance(row[1], (dict, list)) or not 0 < len(row[0]) <= BLOCK_NAME_CHARS:
                return None
            out[row[0].strip()] = row[1]
        return out
    if in_record and all((isinstance(r, str) for r in rows)):
        for row in rows:
            pair = _pair(row.strip(), ': ') or _pair(row.strip(), '=')
            if not pair or len(pair[1]) > BLOCK_VALUE_CHARS or len(pair[0].split()) > 3:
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
    return {k: str(v) if isinstance(v, int) and not isinstance(v, bool) and re.search(ID_KEY, k, re.I) and abs(v) >= 100 else v for k, v in record.items()}

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or not all((isinstance(r, dict) and len(r) >= RECORD_MIN_FIELDS for r in rows)) or not all((re.search('\\d', str(k)) and ' ' not in str(k) for k in node)):
        return None
    if len(set(rows[0]).intersection(*rows[1:])) < RECORD_MIN_FIELDS:
        return None
    return [r if any((re.search(ID_KEY, str(x), re.I) for x in r)) else {'id': str(k), **r} for k, r in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    return any((re.search(ID_KEY, str(k), re.I) for k in node))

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
    if isinstance(value, str) and isinstance(found, dict) and len(found) < NOTE_MAX_FIELDS and not _holds_id(found) and not any((_id_like(v) for v in found.values())):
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
        carded = len(node) >= RECORD_MIN_FIELDS or _holds_id(node)
        keyed = {k: _keyed_rows(v) if isinstance(v, dict) else None for k, v in node.items()}
        node = {k: keyed[k] or v for k, v in node.items()}
        listing = _holds_id(node) or any((_id_like(v) for v in node.values()))
        out = {k: _restore_field(v, depth, carded, page) if not isinstance(v, str) or len(node) <= 2 else (_block_text(v) if listing else v) for k, v in node.items()}
        if depth <= 3:
            out = {k: _flat_block(v) if isinstance(v, dict) and any((isinstance(x, dict) for x in v.values())) and not any((isinstance(x, list) for x in v.values())) and isinstance(next(iter(v.values()), None), (dict, str, int, float)) and len(node) >= RECORD_MIN_FIELDS and not _holds_id(v) else v for k, v in out.items()}
        if len(out) == 1:
            only = next(iter(out.values()))
            if isinstance(only, dict) and len(only) >= RECORD_MIN_FIELDS and isinstance(next(iter(value.values())), str):
                return only
        return out
    return value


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
    _first_spelling_of_key[joined] = _first_spelling_of_key.get(held, held)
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
    out = [number + unit] if ' ' in low and unit.isalpha() and len(unit) <= GLUED_UNIT_CHARS and unit != 'in' else []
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
        elif isinstance(out[first], str) and isinstance(value, str) and not re.search(ID_KEY, name, re.I):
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

def _about_stock(need: str) -> bool:
    key, _, value = str(need).partition(':')
    return bool(re.search(STOCK_WORDS, key, re.I)) and (not value.strip() or bool(re.fullmatch(STOCK_VALUE + '|\\s*(?:yes|true|required)\\s*', value, re.I)) or bool(re.search(STOCK_WORDS, value, re.I))) or bool(re.fullmatch(STOCK_VALUE, value or key, re.I))

def _fit_dump(record: Any, limit: int) -> str:
    text = _dump(record)
    if len(text) <= limit or not isinstance(record, dict):
        return text[:limit]
    texts = [k for k, v in record.items() if isinstance(v, str) and len(v) > RECORD_KEEP_CHARS]
    if texts:
        key = max(texts, key=lambda k: len(record[k]))
        value = record[key]
        text = _dump({**record, key: value[:max(RECORD_KEEP_CHARS, len(value) - (len(text) - limit) - 3)] + '...'})
    return text[:limit + RECORD_STRETCH_CHARS]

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

def _same_prop(a: str, b: str) -> bool:
    sa, sb = _spelled(a), _spelled(b)
    return bool(sa) and (sa == sb or (min(len(sa), len(sb)) >= 2 and (sa <= sb or sb <= sa)))

def _near_word(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum((x != y for x, y in zip(a, b))) == 1
    short, wide = sorted((a, b), key=len)
    return any((wide[:i] + wide[i + 1:] == short for i in range(len(wide))))

def _value_words(text: str) -> set[str]:
    out = set()
    for w in re.findall('[a-z0-9]+', str(text).lower()):
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= 2 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _states(want: set[str], have: set[str]) -> bool:
    return bool(want) and all((any((_near_word(w, h) for h in have)) for w in want))

def _key_rank(prop: str, key: str) -> int:
    p, k = (_spelled(prop), _spelled(key))
    if not p or not k:
        return 0
    if p == k:
        return 2
    head = _spelled(_words(prop).split()[0])
    return 1 if p < k or (k < p and head <= k) else 0

def _span(text: str) -> tuple[float, float, str, bool, bool] | None:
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
    value = ' '.join(need.partition(':')[2].lower().split())
    neg = re.match('(?:not|without|no)\\s+(.+)$', value)
    if not neg:
        return False
    tokens = re.findall('[a-z]+|\\d+(?:\\.\\d+)?|[^\\sa-z\\d]', neg.group(1))
    shape = '\\s*'.join((re.escape(t) for t in tokens))
    return bool(tokens) and any((re.search("\\banything\\b[^.;:!?]{0,40}?(?:\\bwithout|n't|\\bnot)\\b(?:\\s+\\w+){0,3}?\\s+" + shape + '(?![a-z0-9])', ' '.join(r.lower().split())) for r in replies))

def _figure_words(text: str) -> set[str]:
    out = set()
    for w in re.findall('[a-z]+|\\d+(?:\\.\\d+)?', str(text).lower()):
        w = w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _bound_said(value: str, replies: list[str]) -> str:
    low = ' '.join(value.lower().split())
    own = re.match('(' + COMPARATOR + ')\\s+(.+)$', low)
    core = own.group(2) if own else low
    tokens = re.findall('[a-z]+|\\d+(?:\\.\\d+)?|[^\\sa-z\\d]', core)
    if not tokens:
        return value
    shape = '\\s*'.join((re.escape(t) for t in tokens))
    for reply in replies:
        said = re.search('(?<![a-z])(' + COMPARATOR + ')\\s+' + shape + '(?![a-z0-9])', ' '.join(reply.lower().split()))
        if said:
            if own and bool(re.fullmatch(UPPER_COMPARATOR, own.group(1))) == bool(re.fullmatch(UPPER_COMPARATOR, said.group(1))):
                return value
            return said.group(1) + ' ' + core
    if own and (not re.search('\\d', core)) and any((re.search('(?<![a-z0-9])' + shape + '(?![a-z0-9])', ' '.join(r.lower().split())) for r in replies)):
        return core
    return value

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

def _word_cut(text: str, limit: int) -> str:
    cut = text[:limit]
    if limit < len(text) and cut[-1:].isalnum() and text[limit].isalnum() and ' ' in cut.strip():
        cut = cut.rstrip()
        cut = cut[:cut.rfind(' ')]
    return cut.rstrip() or text[:limit]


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
        named = bool(re.search(ID_KEY, str(key), re.I))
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

def _sendable(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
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


def _reply_cost(usage: Any) -> float:
    if not isinstance(usage, dict):
        return 0.0
    def dollars(value: Any) -> float:
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0 else 0.0
    details = usage.get('cost_details') if isinstance(usage.get('cost_details'), dict) else {}
    return max(dollars(usage.get('cost')), dollars(details.get('upstream_inference_cost')) if usage.get('is_byok') is True else 0.0)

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
        self.musts = [m for m in musts if not _about_stock(m)]
        self.told: list[str] = []
        self.dropped: list[str] = []
        self.free: list[str] = []

class ShoppingAssistant:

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
        self.failed = 0
        self.calm_at = 0.0
        self.refused: set[int] = set()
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
        self.shape_misses: dict[str, int] = {}
        self.price_key: str | None = None
        self.stock_key: str | None = None
        self.cheaper_marks: set[str] = set()
        self.wider_held = False
        self.paged_obs: list[Any] = []
        self.gathered_views: set[str] = set()
        self.table_shown = ''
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
        self.env_gap = STORE_CALL_GAP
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
        self.engine_votes = [0, 0]
        self.order_votes = [0, 0]
        self.per_page = 0
        self.page_style = ''
        self.window: int | None = None
        self.swept: set[tuple[int, str]] = set()
        self.pair_held: dict[int, str] = {}

    def left(self) -> int:
        return self.max_steps - self.step

    def clock(self) -> float:
        return time.monotonic() - self.started

    def model_room(self) -> float:
        return TASK_SECONDS - TASK_END_MARGIN - self.clock()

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

    def judges(self, limit: float=SONNET_SPEND_LIMIT) -> list[str]:
        if self.cost <= limit and self.cost + SONNET_CALL_COST <= TASK_SPEND_LIMIT:
            return [SONNET, HAIKU]
        return [HAIKU] if self.cost <= TASK_SPEND_LIMIT else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= MODEL_CALLS_PER_TASK or self.no_credit:
                return None
            rest = max(0.0, self.calm_at - time.monotonic())
            if self.model_room() - rest < MODEL_CALL_MIN_SECONDS:
                self.trace.append({'kind': 'late_call_skipped', 'at': round(self.clock(), 1), 'pause': round(rest, 1)})
                return None
            if rest:
                time.sleep(rest)
            self.calls += 1
            message = self.call_model(model, messages, max_tokens, tools)
            if message is not None:
                return message
        return None

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> dict[str, Any] | None:
        sent = _sendable(messages)
        if model.startswith('anthropic/') and messages is self.chat and len(messages) > 1:
            for index in (0, len(sent) - 1):
                content = sent[index].get('content')
                if isinstance(content, str) and content:
                    sent[index]['content'] = [{'type': 'text', 'text': content, 'cache_control': {'type': 'ephemeral'}}]
        body: dict[str, Any] = {'model': model, 'messages': sent, 'max_tokens': max_tokens, 'temperature': 0}
        if tools:
            body['tools'] = tools
            body['tool_choice'] = 'auto'
        mark = hash(_dump(body))
        if mark in self.refused:
            self.trace.append({'kind': 'llm_skip', 'model': model, 'why': 'refused before'})
            return None
        room = self.model_room()
        spare = room - MODEL_RETRY_RESERVE
        tries = max(1, min(MODEL_CALL_TRIES, int(spare // MODEL_CALL_TIMEOUT_MIN)))
        timeout = min(MODEL_CALL_TIMEOUT, spare / tries if tries > 1 else room)
        if tries < 2 and spare >= 2 * TWO_TRIES_MIN_SECONDS:
            timeout, tries = spare / 2, 2
        _model_client.timeout, _model_client.max_retries, _model_client.rate_limit_retry_delay = max(1.0, timeout), tries, MODEL_RATE_WAIT
        result = _model_client.post_verbose('/inference/chat/completions', body)
        data = result.data
        if isinstance(data, dict) and data.get('choices'):
            self.failed = 0
            self.cost += _reply_cost(data.get('usage'))
            message = data['choices'][0].get('message') or {}
            if message.get('content') or message.get('tool_calls'):
                return message
            self.trace.append({'kind': 'llm_fail', 'model': model, 'status': 0})
            return None
        error = result.error or {}
        status, text = error.get('status'), str(error.get('body') or '')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status, text = _count(data['error'].get('code')), str(data['error'].get('message') or '')
        self.trace.append({'kind': 'llm_fail', 'model': model, 'status': status, 'tries': tries, 'body': text[:200]})
        if status == 401 or (status in (402, 403) and (any((words in text.lower() for words in MODEL_KEY_SPENT)) or self.failed + 1 >= MODEL_KEY_STOP)):
            self.no_credit = True
        elif isinstance(status, int) and 400 <= status < 500 and status not in (402, 403, 408, 409, 425, 429):
            self.refused.add(mark)
        elif data is None:
            self.failed += 1
            self.calm_at = time.monotonic() + MODEL_FAIL_PAUSES[min(self.failed, len(MODEL_FAIL_PAUSES)) - 1]
        return None

    def ask_json(self, seat: str, given: str, models: list[str], max_tokens: int) -> dict[str, Any] | None:
        messages = [{'role': 'system', 'content': seat}, {'role': 'user', 'content': given}]
        for model in models:
            message = self.think(messages, [model], max_tokens)
            got = _json_obj((message or {}).get('content'))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= MODEL_CALLS_PER_TASK:
                return None
        return None

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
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
            result = _store_client.post_verbose('/environment/call', payload)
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
            if len(extra) < RECORD_MIN_FIELDS:
                return record
            self.gathered_views.add(name)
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
        given = '<tools>\n' + '\n'.join(lines) + '\n</tools>\n\n<request>\n' + self.request + '\n</request>'
        if self.view.get('opening') is not None:
            given += '\n\n<store_opening>\n' + _dump(_clip(self.view.get('opening'), 1500)) + '\n</store_opening>'
        brief = self.ask_json(ORDER_TAKER, given, [HAIKU], ORDER_TAKER_TOKENS) or {}
        if not self.no_credit and (not _items(brief.get('items')) or not isinstance(brief.get('roles'), dict) or (not brief['roles'].get('buy'))):
            brief = self.ask_json(ORDER_TAKER, given, [SONNET, HAIKU], ORDER_TAKER_AGAIN_TOKENS) or brief
        elif not self.no_credit and self.shared_shelf(brief):
            again = self.ask_json(ORDER_TAKER, given, [SONNET], ORDER_TAKER_AGAIN_TOKENS) or {}
            if _items(again.get('items')) and isinstance(again.get('roles'), dict) and again['roles'].get('buy'):
                brief = again
        while not brief and not self.no_credit and self.calls < MODEL_CALLS_PER_TASK and self.clock() < ORDER_READING_RETRY_UNTIL:
            time.sleep(MODEL_OUTAGE_PAUSE)
            brief = self.ask_json(ORDER_TAKER, given, [HAIKU, SONNET], ORDER_TAKER_AGAIN_TOKENS) or {}
        self.brief = brief
        roles = brief.get('roles') if isinstance(brief.get('roles'), dict) else {}
        self.roles = {k: v for k, v in roles.items() if isinstance(v, str) and v in self.schemas}
        for key in ('buy_args', 'refuse_args'):
            if not isinstance(brief.get(key), dict):
                brief[key] = {}
        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        if buy and buy == refuse and (not brief['buy_args'] or not brief['refuse_args'] or brief['buy_args'] == brief['refuse_args']):
            given = f'<tool>\n{buy}\n</tool>\n\n<schema>\n' + _dump(self.schemas.get(buy)) + '\n</schema>'
            fixed = self.ask_json(CHECKOUT_MODES, given, [HAIKU, SONNET], CHECKOUT_MODES_TOKENS) or {}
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
        for entry in _items(brief.get('process')):
            if isinstance(entry, dict) and str(entry.get('step') or '').strip():
                when = str(entry.get('when') or '').strip().lower()
                self.process.append({'step': str(entry['step']).strip(), 'when': when if when in ('choose', 'order', 'end') else 'order', 'messages': max(0, _count(entry.get('messages')) or 0), 'okay': entry.get('okay') is True})
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['when'] in ('order', 'end') and p['messages']]
            self.reserve = min(max(talk), self.msg_limit) if talk and self.msg_limit > FEW_MESSAGES else 0

    def quoted_count(self, item: Item) -> int:
        if item.qty <= 1:
            return item.qty
        bare = lambda text: re.sub('[^a-z0-9 ]', ' ', text.lower())
        own = {w for w in _roots(bare(item.name + ' ' + (item.shelf or ''))) if len(w) >= 3}
        names = [{w for w in _roots(bare(o.name + ' ' + (o.shelf or ''))) if len(w) >= 3} for o in self.items if o is not item]
        names = [own] + [n for n in names if n != own]
        mine = 0
        text = ' '.join(self.request.lower().split())
        for found in re.finditer('(?<![\\d.,])(\\d+)\\s*(?:x|\u00d7)?\\s+(?=([a-z][^.;:!?]{0,80}))', text):
            seq = re.findall('[a-z]+', found.group(2))[:8]
            seq = seq[2:] if seq[1:2] == ['of'] else seq
            seq = [w for w in seq if w not in ('of', 'the')][:6]
            lead = _roots(' '.join([w for w in seq if len(w) >= 3][:1]))
            said = _roots(' '.join(seq))
            if not lead & names[mine] or not 1 <= int(found.group(1)) <= 99:
                continue
            whose = max(range(len(names)), key=lambda n: (len(said & names[n]) / max(1, len(names[n])), len(said & names[n])))
            if whose == mine:
                return int(found.group(1))
        self.trace.append({'kind': 'count_unwritten', 'item': item.name, 'was': item.qty})
        return 1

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
            given = '<request>\n' + self.request + f'\n</request>\n\n<product>\n{item.name}\n</product>\n\n<pointing_requirements>\n' + '\n'.join(pointers) + '\n</pointing_requirements>\n\n<other_requirements>\n' + '\n'.join(rest) + '\n</other_requirements>'
            got = self.ask_json(REQUIREMENT_SORTER, given, [SONNET, HAIKU], REQUIREMENT_SORTER_TOKENS) or {}
            moved = [m for m in rest if m in [str(x).strip() for x in _items(got.get('describe_other'))]]
            if not moved:
                continue
            item.musts = [m for m in item.musts if m not in moved]
            joined = pointers[0] + ' (that listing: ' + '; '.join(moved) + ')'
            item.musts = [joined if m == pointers[0] else m for m in item.musts]
            self.refs = [(n, joined if (n, need) == (number, pointers[0]) else need) for n, need in self.refs]
            self.trace.append({'kind': 'unmix', 'item': number, 'moved': moved})

    def likeness_musts(self) -> None:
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
        if need in [m for _, m in self.refs] or need in [str(x) for x in _items(self.brief.get('lookups'))]:
            return False
        prop, _, value = need.partition(':')
        short = len(re.findall('[a-z0-9]+', value.lower())) < 4
        if not prop.strip() or (short and (re.search('\\d', value) or not _value_words(value) or len(self.item_ids(number)) < SHORT_VALUE_MIN_LISTINGS)):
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
        for wish in _items(brief.get('wishes')):
            parts.append(f'wish (tie-breaker only): {wish}')
        for rule in _items(brief.get('rules')):
            if not re.search(STOCK_WORDS + '|' + CODE_KEPT_RULE, str(rule), re.I):
                parts.append(f'rule from the request: {rule}')
        engine = self.engine_text()
        if engine:
            parts.append(engine)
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

    def status(self) -> str:
        left = self.left()
        text = f'[KEN] step {self.step} of {self.max_steps} used, {left} left.'
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (left <= len(self.items) + STORE_EVENT_SPARE_STEPS and self.buys == 0):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and (not self.cart_touched) and (self.step >= self.max_steps // 2):
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        if self.clock() >= WIND_DOWN_AT and left > self.tail() + 1:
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
        table = self.candidate_table()
        if table and table != self.table_shown:
            self.table_shown = table
            text += '\n' + table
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
                slot['plain'][ident] = _first_spelling_of_key.get(str(value).strip(), text).strip().lower()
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
            for name, slot in kept[:KEY_TABLE_ROWS]:
                table.append((label, name, slot['n'], [v[:40] for v in slot['values'][:4]]))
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
        if isinstance(value, str) and re.search(OUT_OF_STOCK, value.strip(), re.I):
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
        sample = {k: v[:3] if k in lists else v for k, v in observation.items()}
        given = '<tool>\n' + name + ' | parameters: ' + _dump(self.schemas.get(name) or {}) + '\n</tool>\n\n<result>\n' + _dump(_clip(sample, 120))[:4000] + '\n</result>'
        got = self.ask_json(RESULT_LAYOUT_READER, given, [HAIKU, SONNET], RESULT_LAYOUT_READER_TOKENS) or {}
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
        shape = {'rows': rows, 'count': named(got.get('count'), observation), 'next': named(got.get('next'), observation), 'next_arg': named(got.get('next_arg'), props), 'price': named(got.get('price'), first), 'stock': named(got.get('stock'), first)}
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        self.trace.append({'kind': 'shape', 'tool': name, 'shape': shape})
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
        return (count, len(rows), shape['next_arg'], value)

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))

    @_soft(None)
    def learn_engine(self, name: str, args: dict[str, Any], seen: Any) -> None:
        plan = self.value_template() if name == self.roles.get('search') else None
        if not plan or plan[0] != name or not isinstance(seen, dict):
            return
        ids = [i for i, _ in self.records_in(seen)]
        if len(ids) >= ORDER_ROWS_SEEN and not self.price_sorted(seen):
            self.order_votes[0 if ids == sorted(ids) else 1] += 1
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
        plan = self.value_template() if name == self.roles.get('search') else None
        if not plan or plan[0] != name or not isinstance(seen, (dict, list)) or _failed(seen):
            return
        text = args.get(plan[2])
        ids = [ident for ident, _ in self.records_in(seen)]
        if isinstance(text, str) and text.strip() and not ids and isinstance(seen, dict) and not seen.get('error'):
            self.frame_cut(text)
        if isinstance(text, str) and text.strip() and ids:
            self.hit_log = (self.hit_log + [(_value_words(text), ids)])[-SEARCHES_REMEMBERED:]
        if isinstance(text, str) and not (isinstance(seen, dict) and seen.get('error')):
            for family in {_code_family(w) for w in text.split()} - {''}:
                self.code_seen[family] = self.code_seen.get(family, False) or bool(ids)

    def code_free(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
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
        mine = word.lower().strip(',.;:()')
        if not mine or mine in {w for item in self.items for w in _words(item.name + ' ' + (item.shelf or '')).split()}:
            return False
        values = [m.partition(':')[2] for item in self.items for m in item.musts + item.told]
        return any((mine in {w.lower().strip(',.;:()') for w in value.split()} for value in values if any((self.code_seen.get(_code_family(w)) is False for w in value.split()))))

    def unread_hits(self, number: int) -> list[str]:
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
        if self.unread_holds >= UNREAD_DECLINE_HOLDS or not self.category_key():
            return ''
        lacking = [n for n in range(1, len(self.items) + 1) if not self.candidates(n)]
        picks = {n: self.unread_hits(n)[:UNREAD_READS_PER_ITEM] for n in lacking}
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
        return f"[KEN] Before ending, KEN read {len(self.full) - before} listing(s) that your searches for the required values had shown but nobody had opened. These meet every requirement in force on their own attributes: {listed}. Put the best of each in the cart at the requested quantity (respect the pick rule) and check out; end without a purchase only if each of them clearly breaks a requirement (say which)."

    def unread_line(self) -> str:
        if self.buys or self.left() <= self.tail() + 2:
            return ''
        held = {self.item_of(i) for i in self.cart_ids()}
        parts = []
        for n in range(1, len(self.items) + 1):
            ids = self.unread_hits(n)[:UNREAD_SHOWN_PER_ITEM] if n not in held else []
            if ids:
                parts.append(f'item {n} ({self.items[n - 1].name}): ' + ', '.join(ids))
        return '[rows your searches for the required values showed, not read yet: read these before searching again] ' + ' | '.join(parts) if parts else ''

    def query_words(self, text: Any) -> frozenset[str]:
        return frozenset(re.findall('[a-z0-9]+', str(text or '').lower()))

    def id_order(self) -> bool | None:
        ids, other = self.order_votes
        return True if ids > other else False if other > ids else None

    def one_word(self) -> bool:
        return self.engine_or() is True and self.id_order() is not False

    def engine_or(self) -> bool | None:
        more, fewer = self.engine_votes
        return True if more > fewer else False if fewer > more else None

    def flooded(self, count: Any) -> bool:
        if isinstance(count, bool) or not isinstance(count, int):
            return False
        return (self.window is not None and count > self.window) or (self.engine_or() is True and self.per_page > 0 and count > self.per_page * FULL_PAGING_PAGES)

    def walk_room(self) -> int:
        spare = (self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS - self.msgs_free()) // VALUE_WALK_STEP_DIVISOR
        return max(0, min(spare, self.max_steps // 3 - self.pages_read))

    def walk_on(self, tool: str, args: dict[str, Any], seen: Any, room: int) -> list[Any]:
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
        known = sorted(((n, w) for w in self.sweep_words(number) for n in [self.word_counts.get(frozenset([w]))] if isinstance(n, int) and not isinstance(n, bool) and n > 0))
        return known[0][1] if known else ''

    def query_item(self, query: str, observation: Any) -> int:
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
        enough = self.window or self.per_page * FULL_PAGING_PAGES
        for word in words:
            if frozenset([word]) in self.word_counts:
                continue
            known = [n for w in words for n in [self.word_counts.get(frozenset([w]))] if isinstance(n, int) and not isinstance(n, bool) and n > 0]
            if known and min(known) <= enough:
                break
            if spent >= SWEEP_WORDS or spent >= room - 1 or self.finished or self.engine_or() is False:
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
                        return f"\n[KEN searched {word!r} alone and {joint!r}: more words gave fewer rows, so this store needs every word of a search; add a fitting value word to narrow a search, never search single words] {joint!r}: " + lines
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
        opened = self.fill_facts([i for i in good if i not in self.full][:opens], self.tail() + VALUE_SEARCH_SPARE_STEPS) if pick == 'cheapest' and opens > 0 else []
        self.trace.append({'kind': 'sweep_read', 'item': number, 'read': [best, len(pages), len(found), len(opened)]})
        counted = ', '.join((f'{w!r} {n}' for w, n in counts.items()))
        more = f'; {last[2]}={_dump(last[3])} reads on' if last and last[3] is not None else ' (the store pages no further)' if counts[best] > len(found) else ''
        text = f"\n[KEN searched single required words, one step each ({counted} matches), and read {best!r}, the narrowest, one step a page: {len(found)} rows{more}] " + lines
        if opened:
            text += '\nread in full: ' + ' | '.join(opened)[:2400]
        return text

    @_soft('')
    def flood_sweep(self, name: str, args: dict[str, Any], observation: Any) -> str:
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
        room = min(SWEEP_WORDS + 1 + -(-(self.window or 0) // max(1, self.per_page)), self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS - self.msgs_free())
        return self.narrow_sweep(number, room, query) if number else ''

    def engine_text(self) -> str:
        reach = f'a search reaches only its first {self.window} rows ({self.per_page} a page)' if self.window and self.per_page else ''
        if self.engine_or() is True and self.id_order() is False:
            return 'search: the store returns listings holding ANY of the words, those matching more of them first' + (f', and {reach}' if reach else '') + ": search the required or revealed values together with the store's label word for the product, and read the next page or two"
        if self.engine_or() is True:
            return 'search: the store returns listings holding ANY of the words (more words gave more matches)' + (f' and {reach}' if reach else '') + ': search ONE word, the rarest word a fitting listing must carry (a required or revealed value, a shop or brand), and page it to its end; never add the product name or a second word'
        return f'search: {reach}' if reach else ''

    def hunting(self, name: str, args: dict[str, Any], observation: Any) -> bool:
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
                return f"\n[KEN] This search matched {count} listings and showed {shown}, in no price order" + (f'; a search here reaches only its first {self.window} rows' if self.window else '') + ("; its words are ORed and ranked by how many each listing holds: search the requirement's values together with the store's label word and read the next page." if self.engine_or() is True and self.id_order() is False else '; its words are ORed, so each added word adds listings: search one rare word a fitting listing must carry and page it to its end.' if self.engine_or() is True else '.')
        elif pages > 2 and count <= shown * FULL_PAGING_PAGES and self.pages_read + 2 <= FULL_PAGING_PAGES and (self.left() - self.tail() - 2 >= 12):
            pages = 2
        if not (complete or narrow) and (pages > 2 or self.pages_read + pages > FULL_PAGING_PAGES or self.left() - self.tail() - pages < 12):
            return f"\n[KEN] This search matched {count} listings and showed {shown}, in no price order. The pick counts every fitting listing: search with narrower words (the requirement's value) or page on with {param}={_dump(value)}."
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
        rest = f"\n[KEN] {count} listings matched and KEN has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None and texts else ''
        return '\n[KEN read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest if texts else ''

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
        return f'\n[KEN] This search did not apply {caps[0]}={cap:g}: {len(over)} of its rows cost more{hint}.'

    def cap_reading(self, name: str, args: dict[str, Any]) -> str:
        if not self.price_key:
            return ''
        held = {key for (key, _), ok in self.cap_modes(name).items() if ok}
        out = ''
        for key, value in args.items():
            if key not in held or (name, key) in self.cap_said or isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            self.cap_said.add((name, key))
            self.trace.append({'kind': 'cap_reading', 'key': key, 'value': value})
            out += f'\n[KEN] {key} is a price ceiling in this store: each row it returned costs at most {value:g}. It does not set how many rows come back; leave it out unless you want only listings priced at or below a figure (for the cheapest pick: the price of your current best fit).'
        return out

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ''
        return '\n[KEN] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' for p, i in sorted(rows)[:6]))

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
        return bool(re.search(SHELF_ARG, _snake(target), re.I) or re.search(QUERY_ARG, _snake(target), re.I)) or tool in self.shapes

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
                    pick = next((a[key] for a in reversed(self.searched) if shelves[0] in a and key in a and not any(k != shelves[0] and not (isinstance(props.get(k), dict) and 'enum' in props[k]) and isinstance(v, str) and v.strip() and re.search(QUERY_ARG, _snake(k), re.I) for k, v in a.items())), None)
                    named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
                    worded = {a[key] for a in self.searched if key in a and any(isinstance(v, str) and v.strip() and re.search(QUERY_ARG, _snake(k), re.I) for k, v in a.items())}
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
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(NOT_PRICE_CAP_ARG, k, re.I) and not re.search(LOWER_BOUND_ARG, _snake(k), re.I)]
        return numbers if len(numbers) == 1 and tool == self.roles.get('search') else []

    def cap_keys(self, tool: str) -> list[str]:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(NOT_PRICE_CAP_ARG, k, re.I) and not re.search(LOWER_BOUND_ARG, _snake(k), re.I)]
        held = {key for (key, _), ok in self.cap_modes(tool).items() if ok}
        named = [k for k in numbers if re.search(PRICE_CAP_ARG, _snake(k), re.I)]
        priced = [k for k in numbers if re.search(PRICE_ARG, _snake(k), re.I)]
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
                elif out.get((key, mode)) is not False and pool and (sum((p <= value for p in pool)) / len(pool)) ** len(rows) < PRICE_CAP_CHANCE:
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
            for _ in range(SHELF_WALK_CALLS):
                if self.left() <= self.tail() + (SHELF_WALK_SPARE_STEPS if tried else 7) or self.finished or self.rushed():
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
                if page[0] <= VALUE_SEARCH_PAGES * page[1] or len(tried) > 2:
                    self.read_on(tool, args, page, self.tail() + 7)
                    break
                limit = limit // 2

    def read_on(self, tool: str, args: dict[str, Any], page: tuple[int, int, str, Any], keep: int) -> list[Any]:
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
        return self.fill_facts(picks[:room * len(cart) if room else min(6, CHEAPER_OPENS_PER_LINE * max(1, len(cart)))], self.tail() + 6)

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
                if key != cat_key and isinstance(value, str) and len(value) <= TITLE_MAX_CHARS:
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
        ceiling = max(2, int(len(names) * HUNT_COMMON_SHARE))
        words = [w for w, n in counts.items() if 2 <= n <= ceiling and w != noun and _roots(w) and not _roots(w) & own]
        words.sort(key=lambda w: (-counts[w], w))
        return (noun, words)

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

    @_soft('')
    def hunt_cheaper(self) -> str:
        mark = _dump([self.needs_now(), self.budget, sorted(self.gone)])
        if self.brief.get('pick') != 'cheapest' or self.hunts >= CHEAPEST_HUNT_ROUNDS or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > EXTRA_SEARCH_BY:
            return ''
        tool, base, field = plan
        room = min(CHEAPEST_HUNT_MAX_STEPS, self.left() - self.tail() - CHEAPEST_HUNT_SPARE_STEPS - 2 * len(self.items))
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
        return f'KEN ran {spent} more searches for the lowest price, one step each, and they showed {fresh_total} more rows.' if spent else ''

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
            while not self.finished and self.clock() <= EXTRA_SEARCH_BY + EXTRA_SEARCH_GRACE:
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
                if not page or page[3] is None or (new * 2 < len(rows) and page[0] > LARGE_RESULT_ROWS and self.engine_or() is not True):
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
        for query in [' '.join(values[:i] + [form] + values[i + 1:] + tail) for i, value in enumerate(values) for form in forms.get(value, [])][:HUNT_SPELLINGS] if self.engine_or() is not True else []:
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
        while spent < room and (idle < CHEAPEST_HUNT_IDLE or flooded) and not refused and not self.finished and self.clock() <= EXTRA_SEARCH_BY + EXTRA_SEARCH_GRACE and self.engine_or() is not True:
            _, words = self.hunt_words(number)
            alone = self.engine_or() is True
            words = [w for w in words if (w if alone else f'{w} {stem}'.strip()).lower() not in tried and w not in stem.lower().split()]
            if not words:
                break
            run(words[0] if alone else f'{words[0]} {stem}'.strip())
        return (spent, gained)

    @_soft(list)
    def hunt_fits(self) -> list[str]:
        if self.fit_hunted or self.clock() > EXTRA_SEARCH_BY:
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
        paged = self.unread_pages(tool, wanted, min(FIT_HUNT_PAGES, spare // 2))
        room = min(CHEAPEST_HUNT_MAX_STEPS, self.left() - self.tail() - CHEAPEST_HUNT_SPARE_STEPS)
        spent = 0
        for number in numbers if room >= 3 else []:
            item = self.items[number - 1]
            pairs = self.value_words(number)
            noun, words = self.hunt_words(number)
            caps = [m.group(1).strip() for n, need in self.needs_now() if n == number and need in item.told for m in [re.search('\\b(?:at most|no (?:more|greater|larger|higher) than|max(?:imum)?|up to)\\s+(' + AMOUNT + ')\\s*$', need.partition(':')[2].strip(), re.I)] if m]
            tries = [re.sub('\\b(\\w+)(?: \\1\\b)+', '\\1', f"{cap} {(pairs[0][0] if pairs else '')} {noun}".strip()) for cap in caps]
            tries += [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in ([v for v, _ in pairs][:1] or [''])]
            tries += [f'{value} {noun}'.strip() for value, _ in pairs] + [value for value, _ in pairs if noun] + [f'{word} {noun}'.strip() for word in words[:FIT_HUNT_WORDS]] + ([noun] if noun else [])
            share = max(2, room // max(1, len(numbers)))
            used = 0
            for query in dict.fromkeys((re.sub('\\b(\\w+)(?: \\1\\b)+', '\\1', t) for t in tries)):
                if spent >= room or used >= share or self.finished or self.clock() > EXTRA_SEARCH_BY + EXTRA_SEARCH_GRACE:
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
            picks += pool[:FIT_HUNT_OPENS]
        read: list[str] = []
        for start in range(0, len(picks), FIT_HUNT_OPENS):
            if self.clock() > EXTRA_SEARCH_BY + EXTRA_SEARCH_GRACE:
                break
            read += self.fill_facts(picks[start:start + FIT_HUNT_OPENS], keep)
        self.trace.append({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return read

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
        return f'\n[KEN] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen)

    @_soft(False)
    def dead_word(self, args: dict[str, Any]) -> str:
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
        plan = self.value_template()
        if not plan or plan[0] != name or self.left() <= self.tail() + SHORTER_SEARCH_SPARE_STEPS or self.finished or not isinstance(observation, dict):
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
        paged = self.more_pages(name, call, seen) if isinstance(seen, dict) else ''
        self.paged_obs = [seen] + self.paged_obs if paged else self.paged_obs
        return f'\n[KEN] Nothing has all those words; the same search with {short!r} shows:\n' + self.show(seen) + paged

    @_soft('')
    def first_moves(self) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < FIRST_OPENS_MIN_STEP_LIMIT or len(self.items) < FIRST_OPENS_MIN_ITEMS:
            return ''
        tool, base, field = plan
        self.env_gap = FIRST_OPENS_CALL_GAP
        shown: list[str] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - LATER_STEPS_PER_ITEM * len(self.items) - CHEAPEST_HUNT_SPARE_STEPS // 2
        for number, item in enumerate(self.items, 1):
            wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
            wanted = [w for w in wanted if w and len(w.split()) <= 3 and not re.search(NOT_A_PLAIN_VALUE, w, re.I)]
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
                    page = self.paging(tool, seen)
                    swept = self.narrow_sweep(number, min(SWEEP_WORDS, max(0, stop_at - self.step) // max(1, len(self.items) - number + 1)), query, 0) if page and self.flooded(page[0]) else ''
                    if swept:
                        shown.append(swept.strip())
                        break
                    shown += self.more_rows_for_keys(tool, args, seen, stop_at, number)
                    if self.rows_of_item(number) >= FIRST_OPENS_ROWS_PER_ITEM:
                        break
                else:
                    shown.append(f"{query}: {'the store refused the call: ' + self.show(seen) if _failed(seen) else 'no rows'}")
        if self.rows and self.roles.get('ask') and self.msgs_free() > 0:
            start = self.step
            found = [n for n in range(1, len(self.items) + 1) if self.rows_of_item(n)]
            while self.step - start < self.max_steps // FIRST_OPENS_STEP_DIVISOR and self.step < stop_at and not self.finished:
                if min((self.records_of_item(n) for n in found), default=FIRST_OPENS_ROWS_PER_ITEM) >= FIRST_OPENS_ROWS_PER_ITEM:
                    break
                had = len(self.full)
                self.widen()
                if len(self.full) == had:
                    break
        self.env_gap = STORE_CALL_GAP
        self.trace.append({'kind': 'first_moves', 'rows': len(self.rows), 'opened': len(self.full)})
        return '\n'.join(shown)

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        rest = {k: v for k, v in record.items() if v is not block and not isinstance(v, (dict, list))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTRIBUTE_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_OTHER_CHARS]

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        page = self.paging(tool, seen)
        if not page or page[3] is None or self.rows_of_item(number) >= FIRST_OPENS_ROWS_PER_ITEM or self.finished or self.step >= stop_at:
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
        each = WIDEN_WORDS if len(self.items) <= 2 else 4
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
        if self.asked or not self.roles.get('ask') or self.msgs_free() <= 0:
            return False
        if self.left() <= 8 or self.clock() > INTERVIEW_START_BY:
            return False
        opened = len(self.full)
        if self.loop_calls < ASSISTANT_TURNS_BEFORE_INTERVIEW and not all((self.records_of_item(n) for n in range(1, len(self.items) + 1))):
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
            args[max(pool, key=lambda k: (not re.search(NOT_MESSAGE_ARG, _snake(k), re.I), bool(re.search(MESSAGE_ARG, _snake(k), re.I)), props[k].get('maxLength') or 10 ** 6))] = text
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
        self.name_needs()
        count = self.msg_limit - self.msg_used
        self.lanes = self.plan_lanes(max(count, self.list_cap()) if self.listing else count)
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}
        self.follow_up = []
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        groups: list[list[int]] = []
        while self.msgs_free() > 0 and (not self.finished) and (self.left() > 6) and (self.clock() < LAST_QUESTION_BY) and (not self.spare_due()):
            batch = []
            while groups and self.listing and not batch:
                batch = self.ask_group(groups.pop(0), told)
            fresh = [n for n in self.lanes if self.lanes.get(n) and not self.lane_spent.get(n, 0)]
            if not batch and self.listing and self.msgs_free() == 1 and len(fresh) >= 2:
                order = [n for n in self.plan_order if n in fresh] + [n for n in fresh if n not in self.plan_order]
                batch = self.ask_group(order[:LAST_MESSAGE_PRODUCTS], told)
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
        if self.msg_limit > FEW_MESSAGES and any((p['when'] == 'order' and p['messages'] > 0 for p in self.process)):
            return ''
        if self.left() < LATE_QUESTION_MIN_STEPS or self.clock() > LATE_QUESTION_BY or not self.judges():
            return ''
        self.late_asked = True
        if not self.lanes:
            self.lanes = self.plan_lanes(self.list_cap() if self.listing else 1)
            self.lane_found = {n: 0 for n in self.lanes}
            self.lane_spent = {n: 0 for n in self.lanes}
            self.lane_used = {n: set() for n in self.lanes}
        told: list[str] = []
        budget = self.budget
        batch = self.ask_next(told, LATE_QUESTION_MIN_STEPS - 2)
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
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        named = [k for k in texts if re.search(QUERY_ARG, _snake(k), re.I)]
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
                    reads = [o for o in options if isinstance(o, str) and re.search(QUERY_ARG, o, re.I)] if isinstance(options, list) else []
                    if len(reads) == 1 and isinstance(keep[k], str) and re.search('categor|browse|department|shelf|aisle', keep[k], re.I):
                        keep[k] = reads[0]
                return (tool, keep, field)
        return None

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
        told = self.items[number - 1].told
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            if re.search(BOUND_VALUE, need.split(':', 1)[1], re.I):
                out += [(v, need in told) for v in self.allowed_values(number, need) if v not in [w for w, _ in out]]
            if need in [m for _, m in self.refs]:
                resolved = self.ref_need(need) or ''
                value = resolved.partition(':')[2].strip()
                if value and not value.startswith('as stated on') and len(value.split()) <= 4:
                    out.append((value, False))
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(AT_LEAST_AMOUNT, value, re.I)
            if edge:
                if need in told:
                    out.append((edge.group(1).strip(), True))
                continue
            if not value or re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I) or re.search('\\bno(?:thing|ne)\\b', value, re.I):
                continue
            out.append((value, need in told))
        return out

    def allowed_values(self, number: int, need: str) -> list[str]:
        prop = need.partition(':')[0].strip()
        counts: dict[str, int] = {}
        for ident in self.full:
            if (self.item_of(ident) or (1 if len(self.items) == 1 else 0)) != number or self.key_verdict(ident, need)[0] is not True:
                continue
            block = _fact_block(self.full.get(ident) or {}) or {}
            ranks = {k: _key_rank(prop, k) for k in block if str(block[k]).strip()}
            top = max(ranks.values(), default=0)
            for k, r in ranks.items():
                value = ' '.join(str(block[k]).lower().split())
                if top and r == top and re.fullmatch(ALLOWED_VALUE_FORM, value):
                    value = re.sub('(\\d)\\s+([a-z])', '\\1\\2', value) if self.one_word() else value
                    counts[value] = counts.get(value, 0) + 1
        return sorted(counts, key=lambda v: float(re.match('[\\d.]+', v).group(0)))[:ALLOWED_VALUES_USED]

    def value_forms(self, number: int) -> dict[str, list[str]]:
        floors = set()
        for n, need in self.needs_now():
            edge = re.search(AT_LEAST_AMOUNT, need.split(':', 1)[1].strip(), re.I) if n == number and ':' in need else None
            if edge:
                floors.add(edge.group(1).strip())
        return {value: _value_forms(value, value in floors) for value, _ in self.value_words(number)}

    def floor_values(self, number: int) -> set[str]:
        return {edge.group(1).strip() for n, need in self.needs_now() if n == number and ':' in need for edge in [re.search(AT_LEAST_AMOUNT, need.split(':', 1)[1].strip(), re.I)] if edge}

    def repick_after_drop(self, numbers: list[int]) -> str:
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
            words = (self.narrow_best(number) if self.one_word() else '') or ' '.join(values[:2] + [self.noun_of(number)]).strip()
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
        named = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(QUERY_ARG, _snake(k), re.I)]
        last = self.searched[-1] if self.searched else {}
        enums = {k: v['enum'] for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2}
        modes = []
        for key, options in enums.items():
            reads = [o for o in options if isinstance(o, str) and re.search(QUERY_ARG, o, re.I)]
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
        if not plan or self.left() < self.tail() + VALUE_SEARCH_MIN_STEPS:
            return ''
        tool, base, field = plan
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS)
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
                swept = self.narrow_sweep(number, max(budget, min(SWEEP_WORDS + 1 + -(-(self.window or 0) // max(1, self.per_page)), self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS)))
                if swept:
                    seen.append(swept.strip())
                    budget = min(budget, self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS)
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
                swept = self.narrow_sweep(number, max(budget, min(SWEEP_WORDS + 1 + -(-(self.window or 0) // max(1, self.per_page)), self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS)), ' '.join(words)) if flood and self.flooded(flood[0]) else ''
                if swept:
                    seen.append(swept.strip())
                    budget = min(budget, self.left() - self.tail() - VALUE_SEARCH_SPARE_STEPS)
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
                    opened = self.fill_facts([i for i in rows if i not in self.full][:min(3, budget)], self.tail() + VALUE_SEARCH_SPARE_STEPS)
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
        return "[KEN searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def frame_retry(self, number: int, value: str, others: list[str], plan: tuple[str, dict[str, Any], str]) -> str:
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
        return f"\n[KEN] No row: the store may write {found.group(0)!r} as {other!r}. Try {again!r}."

    def range_words(self, number: int) -> tuple[list[str], bool]:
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
            bound = re.search('\\b(?:' + COMPARATOR + ')\\b', value, re.I)
            if not value or re.search(AT_LEAST_AMOUNT, value, re.I) or not (bound or (span and span[0] != span[1])):
                continue
            if ' '.join(value.lower().split()) in written or (span and span[0] != span[1] and not bound):
                out.append(value)
            else:
                bounded = True
        return (out, bounded)

    def value_seen(self, number: int, value: str) -> bool:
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
            if not more or more[0] <= VALUE_SEARCH_PAGES * more[1] or limit < 4 or self.left() <= self.tail() + 8 or self.finished:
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
        if more and more[3] is not None and more[0] <= VALUE_SEARCH_PAGES * more[1]:
            texts += [self.show(page) for page in self.read_on(tool, call, more, self.tail() + 6)]
        self.trace.append({'kind': 'long_list', 'count': count, 'limit': f'{label} <= {limit}'})
        why = 'the store lets a search page through' if reach is not None and count > reach else 'the steps left can read'
        return f"\n[KEN] That search matched {count} listings in no price order, more than {why}, so it cannot show the cheapest fit. KEN listed the item's category priced at or below {limit:g} instead (one step a page); open the rows here that may meet the requirements:\n" + '\n'.join(texts)

    def value_pages(self, tool: str, args: dict[str, Any], observation: Any, room: int) -> list[Any]:
        plan = self.paging(tool, observation)
        if not plan or room < 1:
            return []
        count, shown, param, value = plan
        whole = self.window is not None and (count <= self.window or self.engine_or() is True)
        reach = min(count, self.window) if whole and self.window is not None else count
        if self.window is not None and count > self.window and not whole:
            whole, reach = (True, self.window)
        pages = -(-(reach - shown) // max(1, shown))
        if value is None or reach <= shown or pages > (room if whole else min(room, VALUE_SEARCH_PAGES)):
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

    def ask_group(self, group: list[int], told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        share = self.list_now() if len(group) == 1 else NAMES_PER_PRODUCT_SHARED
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
        heard = self.hear([(0, text, batch[0][2])], (HAIKU, SONNET), sum((len(labels) for _, labels in parts)), tuple((l for _, ls in parts for l in ls)))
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
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (HAIKU, SONNET), len(labels), tuple(labels))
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
        if self.reserve <= 0 or self.msgs_free() > 1 or not any((p.get('okay') for p in self.process)):
            return False
        return all((self.lane_found.get(n, 0) > 0 for n in range(1, len(self.items) + 1)))

    def okay_stands(self) -> bool:
        if not self.okayed or self.msg_used < self.msg_limit:
            return False
        return self.cart_mark() in self.okay_seen and not any((self.sold_out(i) for i in self.cart_ids())) and not self.over_lines()

    def okay_kept(self, name: str, args: dict[str, Any]) -> bool:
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
        saved = (dict(self.cart_lines), self.cart_touched, self.cart_at)
        before = self.cart_mark()
        self.note_cart(name, args)
        after = self.cart_mark()
        self.cart_lines, self.cart_touched, self.cart_at = saved
        return after != before

    def kind_carrier(self, ident: str, prop: str) -> str | None:
        number = self.item_of(ident)
        mark = (_words(prop), number, len(self.full))
        if mark not in self.carried_seen:
            self.carried_seen[mark] = [i for i in self.item_ids(number) if any((_key_rank(prop, k) for k in _fact_block(self.full.get(i) or {}) or {}))][:2] if number else []
        return next((i for i in self.carried_seen[mark] if i != ident), None)

    def list_cap(self) -> int:
        return ONE_ITEM_LIST_NAMES if len(self.items) == 1 else SEVERAL_ITEMS_LIST_NAMES

    def list_now(self, number: int=0) -> int:
        if not self.listing:
            return 1
        if number and not self.lane_spent.get(number, 0) and self.msgs_free() >= 2:
            return FIRST_QUESTION_NAMES
        if self.list_asks == 0 and self.msgs_free() >= 2 and sum((1 for n in self.lanes if self.lanes.get(n))) == 1:
            return FIRST_QUESTION_NAMES
        return LATER_LIST_NAMES

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        scarce = self.msg_limit <= FEW_MESSAGES and (not self.listing)
        order = lambda n: first.get(n, len(first) + n)
        for number in sorted(lanes, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0) if len(lanes) > 1 or not scarce else 0, -order(n) if spent.get(n, 0) else order(n))):
            left = [label for label in lanes[number] if _words(label) not in used[number] and (not self.told_about(number, label)) and not self.names_other(number, label)]
            if left:
                return (number, left[:self.list_now(number) if self.listing else 1])
        return (0, [])

    def names_other(self, number: int, label: str) -> bool:
        mine = _words(label)
        return bool(mine) and any((mine == _words(other.name) or mine in _words(other.name).split() or mine == _words(other.shelf or '-') for k, other in enumerate(self.items, 1) if k != number))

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
                near = {w for w in plain for x in name.split() if w != x and min(len(w), len(x)) >= 4 and (x.startswith(w) or w.startswith(x))}
                common = seen.get(mine, set()) & values
                if shared or near or common:
                    scored.append((-(3 * len(shared) + 2 * len(near) + min(len(common), 3)), order, name))
        return [name for _, _, name in sorted(scored)[:LOOKALIKE_KEYS_HELD]]

    def wider_key(self, label: str, key: str) -> bool:
        mine, theirs = (_words(label).split(), _words(key).split())
        near = lambda w, x: w == x or (min(len(w), len(x)) >= 4 and (x.startswith(w) or w.startswith(x)))
        return bool(mine) and len(theirs) > len(mine) and all((any((near(w, x) for x in theirs)) for w in mine))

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
        for _ in range(ONE_ITEM_LIST_NAMES):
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
                self.lists_refused()
            if new or not crowded:
                return
            if self.msg_limit <= FEW_MESSAGES and any((self.lanes.get(n) and not self.lane_spent.get(n, 0) for n in self.lanes if n != number)):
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
            unasked = self.msg_limit <= FEW_MESSAGES and any((self.lanes.get(n) and not self.lane_spent.get(n, 0) for n in self.lanes if n != number))
            if lead and not unasked:
                self.follow_up.insert(0, (number, lead[:1], False))
            return
        self.heard_lists.append((number, list(labels)))
        said = new or [need for n, need in self.restated if n == number]
        hit = self.answered_label(labels, said) if said else -1
        if said and hit < 0:
            hit = self.twin_label(number, labels, said)
        ahead = labels[hit + 1:] if hit >= 0 else labels[1:ONE_ITEM_LIST_NAMES // 2][::-1] + labels[ONE_ITEM_LIST_NAMES // 2:]
        back = self.pair_held.get(number)
        if hit >= 0 and back in ahead:
            ahead = [back] + [label for label in ahead if label != back]
            self.pair_held.pop(number, None)
        used.update((_words(label) for label in labels[:max(hit, 0) + 1]))
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        if hit < 0 and len(labels) == 2:
            self.lanes[number] = rest[:NEW_NAMES_BEFORE_PAIR_SECOND] + ahead + rest[NEW_NAMES_BEFORE_PAIR_SECOND:]
            self.pair_held[number] = labels[1]
        elif hit < 0 and self.list_asks == 1 and 2 < len(labels) <= FIRST_QUESTION_NAMES:
            self.lanes[number] = rest[:NEW_NAMES_BEFORE_UNANSWERED] + labels[1:][::-1] + rest[NEW_NAMES_BEFORE_UNANSWERED:]
        else:
            self.lanes[number] = ahead + rest
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})

    def lists_refused(self) -> None:
        settled = [label for number, labels in self.heard_lists for label in labels]
        for number, labels in self.heard_lists:
            self.lane_used.setdefault(number, set()).update((_words(label) for label in labels))
        if settled:
            self.trace.append({'kind': 'lists_refused', 'settled': settled[:16]})
        self.heard_lists = []

    def answered_label(self, labels: list[str], new: list[str]) -> int:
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
        item = self.items[number - 1]
        settled = [_stem(m.split(':', 1)[0]) for m in item.musts]
        rows = [(label, key, carried, len(values)) for label, key, carried, values in table if self.owner_of(label) == number]
        measured = {key: sum((1 for v in values if re.match('^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$', v))) * 2 > len(values) for _, key, _, values in table}
        if len(self.items) == 1 and (not rows):
            rows = [(label, key, carried, len(values)) for label, key, carried, values in table]
        rows.sort(key=lambda r: (-r[2], measured.get(r[1], False), -r[3]))
        every = [key for _, key, _, _ in rows if not any((_names(prop, _stem(key)) for prop in settled))]
        keys = [key for key in every if not re.search(NOT_A_PROPERTY, key) or re.search('\\w[ _]models?\\b', key)]
        return [key for key in keys if not re.search(CATCH_ALL_KEY, key)] + [key for key in keys if re.search(CATCH_ALL_KEY, key)] + [key for key in every if key not in keys]

    def adopt_labels(self) -> None:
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
            total, kinds = getattr(self, 'key_spread', {}).get((label, name), (carried, len(values)))
            listing.append(f'  {index}. {name} (carried by {carried} of {total} read listings; {kinds} different value' + ('s' if kinds != 1 else '') + '): ' + ' | '.join(values) + self.not_stated(label, name, values) + (' [several features in one: ask last]' if re.search(CATCH_ALL_KEY, name) else ''))
        given = '<request>\n' + self.request + '\n</request>\n\n<items>\n' + '\n'.join(settled) + '\n</items>'
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            given += '\n\n<ask_first>\n' + '\n'.join(first) + '\n</ask_first>'
        given += '\n\n<attribute_keys>\n' + ('\n'.join(listing) or '(no full listing records yet)') + '\n</attribute_keys>'
        plan = self.ask_json(INTERVIEW_PLANNER.replace('COUNT', str(max(1, count))), given, [SONNET, HAIKU], INTERVIEW_PLANNER_TOKENS) or {}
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
            for key in [k for k in keys if not re.search(CATCH_ALL_KEY, k)][:TOP_KEYS_PER_ITEM]:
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
            lanes[number] = [x for x in lanes[number] if not re.search(CATCH_ALL_KEY, _words(x))] + [x for x in lanes[number] if re.search(CATCH_ALL_KEY, _words(x))]
            lanes[number] = self.unstated_first(number, lanes[number])
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes

    def key_carriers(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> tuple[dict[str, int], int]:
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
        counts, read = self.key_carriers(number, table)
        if not counts or read < 2:
            return lane
        floor = PLANNED_KEY_MIN_CARRIERS if read >= 5 else 1
        asked = _stem(' '.join((str(x) for x in _items(self.brief.get('ask_first')))))
        first = [x for x in lane if _stem(x) and _stem(x) <= asked]
        keyed = [x for x in lane if x not in first and max((c for k, c in counts.items() if _words(k) == _words(x) or _names(_stem(x), _stem(k)) or (len(_words(x).split()) == 2 and _words(x).split()[0] == _words(k))), default=0) >= floor]
        lead = [x for x in keyed if _words(x) in hinted]
        out = first + lead + [x for x in keyed if x not in lead] + [x for x in lane if x not in keyed and x not in first]
        if out != lane:
            self.trace.append({'kind': 'keys_first', 'item': number, 'was': lane[:6], 'now': out[:6]})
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
            return self.store_name(number) or item.name
        if number not in self.one_product:
            return re.sub('\\band\\b', 'or', item.name, flags=re.I)
        cat_key = self.category_key()
        rows = [row for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        named = [_roots(' '.join((str(v) for k, v in row.items() if k != cat_key and isinstance(v, str)))) for row in rows]
        hits = {p: sum((1 for words in named if _roots(p.split()[-1]) & words)) for p in parts}
        return max(parts, key=lambda p: (hits[p], -parts.index(p)))

    def store_name(self, number: int) -> str:
        label = self.home_label(number)
        bare = lambda text: ' '.join((re.sub('(?<=[a-z]{3})s$', '', w) for w in _words(text).replace('&', 'and').split()))
        return label if label and label != _words(self.items[number - 1].name) and bare(label) == bare(self.items[number - 1].name) else ''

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
        many = len(self.items) > 1
        self.restated = []
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            need = str(entry['need']).strip()
            if need not in self.items[number - 1].told and not _about_stock(need):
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

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(SONNET, HAIKU), named: int=1, asked: tuple[str, ...]=()) -> dict[str, Any]:
        if named < 2 and self.quiet_reply(sent):
            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.hear_reads += 1
        given = '<items>\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1))) + '\n</items>'
        given += '\n\n<questions_and_answers>\n' + '\n'.join((f"{i}. ({f'about item {n}' if n else 'about several items'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1))) + '\n</questions_and_answers>'
        got = self.ask_json(ANSWER_READER, given, list(models), ANSWER_READER_TOKENS) or {}
        replies = [a for _, _, a in sent]
        flipped = [e for e in _items(got.get('needs')) if isinstance(e, dict) and _absent_wanted(str(e.get('need') or ''), replies)]
        if flipped and len(models) > 1:
            again = self.ask_json(ANSWER_READER + '\n\n' + ANSWER_READER_NOTE, given, list(models)[1:] + list(models)[:1], ANSWER_READER_TOKENS)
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
        keyed = [e for e in needs if self.heard_key(str(e.get('need') or '').partition(':')[0].strip(), asked)]
        if len(keyed) < len(needs):
            self.trace.append({'kind': 'unkeyed_need', 'dropped': [str(e.get('need'))[:80] for e in needs if e not in keyed], 'asked': list(asked)[:6]})
            got['needs'] = keyed
        return got

    def reply_key(self, entry: dict[str, Any], reply: str, asked: tuple[str, ...]) -> None:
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
        prop, _, value = str(entry.get('need') or '').partition(':')
        want = _value_words(value)
        named = any((_key_rank(prop.strip(), label) or _same_prop(prop.strip(), label) for label in asked if label))
        return bool(want) and want <= _value_words(sent[2]) and named

    def heard_key(self, prop: str, asked: tuple[str, ...]) -> bool:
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
        tokens = value.split()
        low = value.lower()
        if len(tokens) < 2 or re.match('(?:' + COMPARATOR + ')\\b', low) or re.match('(?:not|no|without)\\b', low) or _span(value):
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
        cuts = [cut for cut in (1, 2) if not re.search('\\d', ' '.join(tokens[:cut]))]
        item = self.items[number - 1] if 0 < number <= len(self.items) else None
        own = _roots(((item.name + ' ' + (item.shelf or '')) if item else '') + ' ' + prop)
        cuts = [cut for cut in cuts if not _roots(' '.join(tokens[cut:])) <= own]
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
        if not re.search('\\d', last) and plain(rest) in stated and not set(plain(last).split()) & said and not _roots(rest) <= own:
            return rest
        return ''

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
                known |= {w for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(value)))) if len(w) >= QUIET_REPLY_WORD_MIN}
        for _, question, answer in sent:
            asked = re.sub('\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b', ' ', question, flags=re.I)
            mine = known | _spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
            said = _spelled(' '.join(re.findall('[A-Za-z0-9]+', answer)))
            if re.search('\\d', answer) or said & mine or re.search(ONE_AT_A_TIME_WORDS, answer, re.I):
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
        if stage == 'order' and any((p.get('okay') for p in steps)) and self.roles.get('ask') and self.cart_ids() and self.cart_mark() not in self.okay_seen and self.msg_used < self.msg_limit and self.left() >= 2:
            batch = self.send([(1, '', BASKET_OKAY_QUESTION)], 1)
            if batch:
                self.gate_msgs += 1
                self.okay_mark = self.cart_mark()
                self.okayed = (self.okay_mark, dict(self.cart_lines))
                self.okay_seen.add(self.okay_mark)
                said.append(f'Q: {BASKET_OKAY_QUESTION}\nA: {batch[0][2]}')
                self.trace.append({'kind': 'okay_asked', 'cart': self.okay_mark, 'a': batch[0][2][:120]})
        for _ in range(PROCEDURE_ROUNDS):
            given = '<request>\n' + self.request + '\n</request>\n\n<steps_due>\n' + '\n'.join((f"- {p['step']}" for p in steps)) + '\n</steps_due>\n\n<ledger>\n' + self.ledger() + '\n</ledger>\n\n<cart>\n' + self.cart_text() + '\n</cart>'
            given += '\n\n<record>\n' + ('\n'.join((f'{i}. {line}' for i, line in enumerate(self.done_log, 1))) or '(nothing yet)') + '\n</record>'
            given += '\n\n<store_notes>\n' + '\n'.join(self.notes[-4:]) + '\n</store_notes>' if self.notes else ''
            given += f"\n\n<limits_left>\nmessages left: {max(0, self.msg_limit - self.msg_used)}, steps left: {self.left()} (the {('order' if stage == 'order' else 'ending')} itself takes one)\n</limits_left>" + '\n\n<tools>\n' + '\n'.join(tools) + '\n</tools>'
            got = self.ask_json(PROCEDURE_CLERK.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase'), given, [SONNET, HAIKU] if nudged else [HAIKU, SONNET], PROCEDURE_CLERK_TOKENS)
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
                return (False, ('Before going on, KEN did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.'))
            name = str((call or {}).get('tool') or '')
            shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
            talk = stage == 'order' and any((p['messages'] > 0 for p in steps))
            lines = range(1, len(self.done_log) + 1)
            proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
            unproven = [e for e in shown if e.get('done') is not True or not any(((_count(n) or 0) in proof for n in _items(e.get('lines'))))]
            if not call and unproven and (not said) and (not nudged) and self.roles.get('ask') and (self.msg_used < self.msg_limit) and (self.left() >= 2):
                nudged = True
                self.trace.append({'kind': 'gate_unproven', 'steps': _clip(unproven, 120)})
                self.done_log.append(f'(KEN: no line made since the cart last changed at step {self.cart_at} shows ' + '; '.join((str(e.get('step') or '') for e in unproven))[:200] + f' done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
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
        return (True, 'Before going on, KEN did the steps the request asks for:\n' + '\n'.join(said) if said else '')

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
        given = '<ledger>\n' + self.ledger() + '\n</ledger>\n\n<store_note>\n' + '\n'.join(lines) + '\n</store_note>'
        got = self.ask_json(NOTICE_READER, given, [HAIKU, LUNA], NOTICE_READER_TOKENS) or {}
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
            if need not in item.musts + item.told and not _about_stock(need):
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
        self.refresh_told()
        self.rekey_musts()
        for number, item in enumerate(self.items, 1):
            have = self.records_of_item(number)
            if have < 2 or (number in self.named_items and have < self.named_at.get(number, 0) + NAME_RECHECK_LISTINGS):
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
        mine = re.findall('(\\d[\\d.,]*)\\s*([a-z]+)', missing.lower())
        if len(mine) != 1:
            return False
        figure, unit = mine[0]
        digits = re.sub('[.,]', '', figure).strip('0')
        return bool(digits) and any((word != unit and other != figure and re.sub('[.,]', '', other).strip('0') == digits for other, word in re.findall('(\\d[\\d.,]*)\\s*([a-z]+)', page.lower())))

    def drop_folded(self, number: int, prop: str, named: str='') -> str:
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
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped and not _about_stock(need):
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
        return "lines by KEN's record of the cart calls (listing: units): " + _dump(self.cart_lines)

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
            if len(tagged) < SERIES_MIN_ROWS or 2 * len(tagged) < len(rows) or len(families) > SERIES_MAX_FAMILIES:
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
        return (held + [f for f in sorted(counts, key=lambda f: (-counts[f], f)) if f not in held])[:SERIES_SEARCHES]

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
        return faults

    def fit_plan(self, short: bool=False) -> str:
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
        return 'lowest whole sets seen, requirements not yet checked: ' + '; '.join((f"{' + '.join(p)} = {t:g}" for t, p in options[:CHEAPEST_SETS_SHOWN]))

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
        self.trace.append({'kind': 'count_fix', 'calls': done})
        return done

    def check_key(self, ids: list[str]) -> str:
        return '|'.join(sorted(ids)) + f'#{self.version}'

    def check_cart(self, ids: list[str] | None=None, limit: float=SONNET_SPEND_LIMIT) -> str:
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not self.judges(limit) or (not ids):
            return ''
        self.checked.add(key)
        self.rekey_musts()
        given = '<request>\n' + self.request + '\n</request>\n\n<requirements>\n' + self.ledger() + '\n</requirements>'
        if lead:
            quantity = '; '.join((f'item {n}: quantity {it.qty}' for n, it in enumerate(self.items, 1)))
            given += '\n\n<planned_cart>\n' + quantity + '\n' + ', '.join(ids) + '\n</planned_cart>'
        else:
            given += '\n\n<cart>\n' + self.cart_text() + '\n</cart>'
        given += '\n\n<cart_records>\n' + '\n'.join((f'{i}: ' + ('SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else '') + self.record_of(i) for i in ids)) + '\n</cart_records>'
        noted = self.key_notes(ids)
        if noted:
            given += '\n\n<key_checks>\n' + '\n'.join(noted) + '\n</key_checks>'
        if self.brief.get('pick') in ('cheapest', 'most', 'least'):
            given += '\n\n<other_listings>\n' + self.others(ids, 15) + '\n</other_listings>'
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and not lead and not self.audited and self.brief.get('pick') not in ('cheapest', 'most', 'least'):
            got = self.ask_json(CART_INSPECTOR, given, [HAIKU], CART_INSPECTOR_TOKENS)
            if got:
                judges = [SONNET] if got.get('ok') is False and SONNET in self.judges(limit) else []
        if judges and not self.no_credit:
            got = self.ask_json(CART_INSPECTOR, given, judges, CART_INSPECTOR_TOKENS) or got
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
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or self.left() < EARLY_CHAIN_MIN_STEPS or self.clock() > EXTRA_SEARCH_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        self.refuse_trailed = True
        text, _ = self.trail(EXTRA_SEARCH_BY)
        return text + 'Search for those values now and buy what fits; end without a purchase only if nothing does.' if text else ''

    def early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.left() < EARLY_CHAIN_MIN_STEPS or self.clock() > EXTRA_SEARCH_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, EARLY_CHAIN_ROUNDS
        try:
            text, _ = self.trail(EXTRA_SEARCH_BY)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
        self.trace.append({'kind': 'early_trail', 'left': self.left(), 'values': list(self.ref_values.values())[:3]})
        return text

    def chain_catchup(self) -> None:
        live = {need for _, need in self.needs_now()}
        if not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return
        if len(self.opened) <= self.chain_mark or self.left() < 3 or self.clock() > EXTRA_SEARCH_BY + EXTRA_SEARCH_GRACE or self.finished:
            return
        self.chain_mark = len(self.opened)
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, 1
        try:
            self.trail(EXTRA_SEARCH_BY + EXTRA_SEARCH_GRACE)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
        self.trace.append({'kind': 'chain_catchup', 'values': list(self.ref_values.values())[:3]})

    def link_mismatch(self, ident: str, about: str, chain: tuple[str, ...]=()) -> bool:
        if not about.strip() or not ident:
            return False
        mark = f'{ident}|{about}'
        if mark not in self.link_checks:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            got = self.ask_json(LISTING_MATCHER, '<description>\n' + about + '\n</description>\n\n<page>\n' + _dump(_clip(record, 300))[:3500] + '\n</page>', [HAIKU, SONNET], LISTING_MATCHER_TOKENS)
            self.link_checks[mark] = [str(m).strip().lower() for m in _items(got.get('missing')) if str(m).strip()] if isinstance(got, dict) and got.get('match') is False else []
        not_names = self.not_maker_keys()
        others = {str(v).strip().lower() for i in chain if i and i != ident for k, v in (self.rows.get(i) or {}).items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME_VALUES}
        page = _dump(self.full.get(ident) or self.rows.get(ident) or {})
        return any((m not in others and (not any((re.search('(?<![a-z0-9])' + re.escape(o) + '(?![a-z0-9])', m) for o in others))) and not self.scaled_same(m, page) for m in self.link_checks[mark]))

    def names_property(self, ident: str, need: str) -> bool:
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
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if pending:
            self.learn_offer()
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        while pending and self.trails < min(6 if self.left() > 15 else 4, self.trail_room or 6) and (self.cost < TASK_SPEND_LIMIT) and (stop is None or self.clock() <= stop):
            self.trails += 1
            records = []
            for ident in reversed(self.seen_order):
                record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
                if record and len(records) < 45:
                    records.append('OPENED ' + _fit_dump(_clip(record, 300), 1400))
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
            given = '<pointing_requirements>\n' + '\n'.join(pending) + '\n</pointing_requirements>'
            given += '\n\n<records>\n' + '\n'.join(records) + '\n</records>'
            got = self.ask_json(REFERENCE_TRACER, given, [HAIKU] + ([SONNET] if self.cost + SONNET_CALL_COST <= TASK_SPEND_LIMIT else []), REFERENCE_TRACER_TOKENS) or {}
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
            for ident in reach[:max(0, min(CHAIN_LINK_OPENS, 6 - len(seen)))]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults or self.rushed():
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
                facts = self.facts_tool()
                if facts and facts != tool and self.single_target(facts) and (tool in self.gathered_views or self.facts_from.get(tool) is False) and self.left() > len(reach) + 4 and not self.rushed():
                    call = _shape({self.single_target(facts): ident}, self.schemas.get(facts), 'args', faults)
                    more = None if faults else self.act(facts, call)
                    if more is None or self.finished:
                        break
                    self.observe(facts, more.get('observation'))
                    seen[-1] += f' | attributes ({facts}): ' + self.show(more.get('observation'))[:1000]
        text = ''
        if seen:
            text += '[KEN opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((f'{k} -> {v}' for k, v in self.ref_values.items())) + '\n'
        hold = bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and (self.left() > 5)
        if hold:
            self.trail_blocks += 1
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

    def not_maker_keys(self) -> tuple[Any, ...]:
        return (self.id_key, self.category_key(), self.title_key())

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in ids:
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME_VALUES]
            if ident not in self.opened and any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def opened_shop(self, about: str) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in sorted(self.opened):
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME_VALUES]
            if any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def unkeyed(self, words: str) -> str:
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
        not_names = self.not_maker_keys()
        known: list[str] = []
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME_VALUES for w in re.findall('[a-z0-9]{3,}', v.lower())}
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
            return [i for i in ids if not kind or kind & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))]
        rows = of_kind(known) or of_kind(self.shop_rows(about, list(reversed(self.seen_order))))
        said = lambda i: sum((1 for v in values if re.search('(?<![a-z0-9])' + re.escape(v) + ('(?![0-9.])' if v.isdigit() else '(?![a-z0-9])'), _dump(self.rows.get(i) or {}).lower())))
        return sorted(rows, key=lambda i: -said(i))[:CHAIN_LINK_OPENS]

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

    def same_search(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        mark = name + _dump(args)
        kept = self.search_kept.get(mark)
        if not kept or kept[1] != self.world_mark or self.search_reused.get(mark, 0) >= 2:
            return None
        if sum(self.search_reused.values()) >= SEARCH_REPLAYS:
            return None
        self.search_reused[mark] = self.search_reused.get(mark, 0) + 1
        self.trace.append({'kind': 'search_reused', 'args': _clip(args, 60)})
        return {**kept[2], 'step': self.step}

    def quiet_say(self, seen: Any) -> bool:
        if isinstance(seen, str):
            return True
        if not isinstance(seen, dict) or len(seen) != 1:
            return False
        value = next(iter(seen.values()))
        return isinstance(value, str)

    def keep_search(self, name: str, args: dict[str, Any], data: dict[str, Any]) -> None:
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
            page = self.roles.get('open')
            if _fact_block(seen) and page and page != tool and self.single_target(page) and (self.facts_from.get(page) is not True or page in self.gathered_views):
                self.note_facts(tool, True)
                self.roles['open'], self.roles['offer'] = tool, page
            else:
                self.roles['offer'] = tool
                self.offer_seen[pick] = self.step
            self.opened.add(pick)
            self.views.setdefault(pick, set()).add(tool)
            self.observe(tool, seen)
            self.note_view(tool, seen)
        self.trace.append({'kind': 'offer_learned' if self.roles.get('offer') == tool else 'offer_tried', 'tool': tool, 'id': pick})

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')

    def reread_offers(self) -> str:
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
                m = re.match(ELSEWHERE_FOR, sentence, re.I) or re.match(ELSEWHERE_TAKE, sentence, re.I)
                if not m and re.search(ELSEWHERE_MARK, sentence, re.I):
                    m = re.match(ELSEWHERE_TAKEN, sentence, re.I)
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
        return '[KEN] ' + '; '.join(lines[:3]) + '. Find that listing (search its maker, seller or kind), open its page, and keep the cart line only if that value meets the requirement; otherwise replace the line with a listing whose own attributes meet it, then check out.'

    def price_cap(self, ident: str, need: str) -> bool | None:
        prop, _, value = need.partition(':')
        figure = re.search('\\d[\\d,]*(?:\\.\\d+)?', value)
        if not figure or not re.search('\\b(?:' + PRICE_ARG + ')\\b', prop.lower()) or re.search(AT_LEAST_AMOUNT, value.strip(), re.I) or self.price_of(ident) is None:
            return None
        return (self.price_of(ident) or 0.0) <= float(figure.group().replace(',', '')) + 1e-09

    def shows_need(self, ident: str, need: str) -> str:
        priced = self.price_cap(ident, need)
        if priced is not None:
            return f'price {self.price_of(ident):g}' if priced else ''
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        if any((_same_prop(prop, p) for p, _ in self.overrides(ident))):
            return ''
        record = self.full.get(ident) or {}
        if not prop or not value or re.search(NOT_WORD_PROVABLE, value.lower()) or any((need == n for _, n in self.refs)):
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
        found = re.fullmatch('(' + COMPARATOR + ')\\s+(\\d+(?:\\.\\d+)?)\\s*([a-z"]+)?', value)
        if not found or not found.group(3):
            return (None, '')
        side, limit, unit = (found.group(1), float(found.group(2)), found.group(3).rstrip('s'))
        block = _fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _key_rank(prop, k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        figures = [float(n) for k, r in ranks.items() if top and r == top for n, u in re.findall('(\\d+(?:\\.\\d+)?)\\s*([a-z"]+)?', str(block[k]).lower().replace(',', '')) if (u or '').rstrip('s') == unit]
        if not figures:
            return (None, '')
        upper = bool(re.fullmatch(UPPER_COMPARATOR, side))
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

    def key_verdict(self, ident: str, need: str) -> tuple[bool | None, str]:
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
        if re.search('\\b(?:' + COMPARATOR + ')\\b', value):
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
        if not wants or not all(wants) or any((re.search(NOT_A_PLAIN_VALUE, o) or re.search('\\b(?:but|except\\w*|any\\w*)\\b', o) for o in options)):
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
        text = _value_words(' '.join([str(v) for k, v in record.items() if isinstance(v, str) and k != cat_key] + [str(v) for k, v in block.items() if re.search(NOT_A_PROPERTY, _words(k))]))
        if any((_states(w, text) for w in wants)):
            return (True, '')
        if any((_states(w, _value_words(str(v))) for k, v in block.items() for w in wants)):
            return (None, '')
        carrier = self.kind_carrier(ident, prop)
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
        return self.own_label([i for _, _, i in sorted(out)], number)

    @_soft('')
    def candidate_table(self) -> str:
        if not self.full or not self.items:
            return ''
        title_key = self.title_key()
        many = len(self.items) > 1
        blocks = []
        for number, item in enumerate(self.items, 1):
            needs = [need for n, need in self.needs_now() if n == number]
            fits, texts, unshown, fails, sold = [], [], [], [], []
            for ident in self.full:
                if (self.item_of(ident) or (0 if many else 1)) != number:
                    continue
                if not self.buyable(ident):
                    sold.append(ident)
                    continue
                row = {**(self.rows.get(ident) or {}), **(self.full.get(ident) or {})}
                price = self.price_of(ident)
                head = ident + (f' at {price:g}' if price is not None else '') + (f' "{str(row.get(title_key))[:CANDIDATE_TITLE_CHARS]}"' if title_key and row.get(title_key) else '')
                bad, unknown, worded = [], [], []
                for need in needs:
                    read = f"{need.partition(':')[0].strip()}: {self.ref_values[need]}" if need in self.ref_values else need
                    ok, why = self.key_verdict(ident, read)
                    if ok is False:
                        bad.append(f"{need.partition(':')[0].strip()}: {why or 'not met'}")
                    elif ok is None:
                        unknown.append(need)
                    elif not self.keyed(ident, read, row):
                        worded.append(need)
                if not self.price_fits(ident, number):
                    bad.append('over the budget')
                rank = price if price is not None else float('inf')
                if bad:
                    fails.append(f'{ident} ({bad[0][:CANDIDATE_REASON_CHARS]})')
                elif unknown:
                    unshown.append((len(unknown), rank, head + ' - no key shows: ' + '; '.join((u.partition(':')[0].strip() for u in unknown)) + self.bearing(ident, unknown)))
                elif worded:
                    texts.append((len(worded), rank, head + ' - only its title or description says: ' + '; '.join((u.partition(':')[0].strip() for u in worded))))
                else:
                    fits.append((rank, head))
            if not (fits or texts or unshown or fails or sold):
                continue
            lines = [f'item {number} ({item.name}):' if many else f'item ({item.name}):']
            if fits:
                lines.append('- meets every requirement: ' + '; '.join((h for _, h in sorted(fits)[:CANDIDATES_SHOWN])))
            if texts:
                lines.append('- shown only in words, no key states it (weak proof): ' + '; '.join((h for _, _, h in sorted(texts)[:CANDIDATES_SHOWN])))
            if unshown:
                lines.append('- not shown by a key, read the page or ask: ' + '; '.join((h for _, _, h in sorted(unshown)[:CANDIDATES_SHOWN])))
            if fails:
                lines.append('- fails: ' + '; '.join(fails[:CANDIDATE_FAILS_SHOWN]))
            if sold:
                lines.append('- sold out, cannot be carted: ' + ', '.join(sold[:CANDIDATE_FAILS_SHOWN]))
            blocks.append('\n'.join(lines))
        if not blocks:
            return ''
        return "[listings KEN has read, checked by code against each requirement on the listing's own keys]\n" + '\n'.join(blocks)

    def keyed(self, ident: str, need: str, record: dict[str, Any]) -> bool:
        prop = need.partition(':')[0].strip()
        if self.price_cap(ident, need) is not None or self.code_fit(record, need) is not None:
            return True
        block = _fact_block(self.full.get(ident) or {}) or {}
        return any((_key_rank(prop, k) > 0 for k, v in block.items() if str(v).strip()))

    def bearing(self, ident: str, needs: list[str]) -> str:
        block = _fact_block(self.full.get(ident) or {}) or {}
        props = [_value_words(n.partition(':')[0]) for n in needs]
        hits = [f'{k}={str(v)[:40]}' for k, v in block.items() if any((p & _value_words(_words(k)) for p in props if p))]
        return ' (attributes: ' + ', '.join(hits[:BEARING_KEYS]) + ')' if hits else ''

    def names_elsewhere(self, query: str, number: int) -> bool:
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
        norm = lambda v: ''.join(re.findall('[a-z0-9]+', str(v).lower()))
        blocks = [_fact_block(self.full.get(i) or {}) or {} for i in self.item_ids(number)]
        carriers: dict[str, set[str]] = {}
        for block in blocks:
            for k, v in block.items():
                carriers.setdefault(norm(v), set()).add(_words(k))

        def values(name: str) -> set[str]:
            return {norm(v) for block in blocks for k, v in block.items() if _key_rank(name, k) and norm(v) and len(carriers[norm(v)]) < 3}

        def holders(name: str) -> set[int]:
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
        text = ' '.join(str(value).lower().split())
        return {text} | {' '.join(p.split()) for p in re.split('[,/;|]', text) if p.strip()}

    def frame_cut(self, text: str) -> None:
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
                head, rest = (_value_words(tokens[0]), ' '.join(tokens[1:]))
                if not head or head & seen or not _value_words(rest) or not _value_words(rest) <= seen or _roots(rest) <= own:
                    continue
                item.told[place] = f'{prop.strip()}: {rest}'
                self.version += 1
                self.queued.append(f'(store) no listing carries the word "{tokens[0]}" of the told value "{value.strip()}": the requirement is {prop.strip()}: {rest}; search with that value')
                self.trace.append({'kind': 'frame_cut', 'was': need[:80], 'now': item.told[place][:80]})

    def refresh_told(self) -> None:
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
        lines = self.cart_ids()
        if self.left() > CART_FREEZE_STEPS_LEFT or not lines or self.short_items() or self.over_lines():
            return False
        frozen = all((self.item_of(i) and self.proven(i, self.item_of(i)) and not self.unfit(i) for i in lines))
        if frozen:
            self.trace.append({'kind': 'cart_frozen', 'left': self.left()})
        return frozen

    def own_label(self, ids: list[str], number: int) -> list[str]:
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
        price = self.price_of(ident)
        if not isinstance(self.budget, (int, float)) or price is None:
            return True
        number = number or self.item_of(ident)
        each = self.brief.get('budget_scope') == 'each'
        units = 1 if each else (self.items[number - 1].qty if 1 <= number <= len(self.items) else self.held_units(ident) or 1)
        cost = price * units + (0.0 if each else sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in rest or [] if i != ident)))
        return not self.budget + 1e-09 < cost <= 10 * self.budget

    def over_lines(self) -> list[str]:
        lines = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not lines or not isinstance(self.budget, (int, float)) or any((self.price_of(i) is None for i in lines)):
            return []
        dear = sorted(lines, key=lambda i: (-(self.price_of(i) or 0.0), i))
        if self.brief.get('budget_scope') == 'each':
            return [i for i in dear if self.budget + 1e-09 < (self.price_of(i) or 0.0) <= 10 * self.budget]
        total = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in lines))
        return dear if self.budget + 1e-09 < total <= 10 * self.budget else []

    def price_swap(self, spare: int=2) -> str:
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
        return f'[KEN] {line} now costs {self.price_of(line):g}, over the budget of {self.budget:g}, so KEN swapped it for {pick} ({self.price_of(pick):g}), the cheapest opened listing of item {number} ({self.items[number - 1].name}) that fits at its current price.'

    def ref_need(self, need: str) -> str | None:
        if not any((need == n for _, n in self.refs)):
            return None
        value = self.ref_values.get(need)
        return f"{need.partition(':')[0].strip()}: {value}" if value else ''

    def proof_text(self, ident: str) -> str:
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
        needs = [self.ref_need(need) if self.ref_need(need) is not None else need for n, need in self.needs_now() if n == number and not self.said_only(n, need)]
        return all((need and self.key_verdict(ident, need)[0] is True for need in needs))

    def unfit(self, ident: str, number: int=0) -> bool:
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
        mark = (number, need, len(self.full), len(self.rows), self.version)
        if mark not in self.said_cache:
            self.said_cache[mark] = self.described(number, need)
        return self.said_cache[mark]

    def figure_conflict(self, ident: str, need: str) -> bool:
        prop, _, value = need.partition(':')
        figures = set(re.findall('\\d+(?:\\.\\d+)?', value))
        if not figures or re.search('\\b(?:' + COMPARATOR + ')\\b', value.lower()) or re.search('\\bor\\b|,|/', value):
            return False
        block = _fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _key_rank(prop.strip(), k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        stated = [set(re.findall('\\d+(?:\\.\\d+)?', str(block[k]))) for k, r in ranks.items() if top and r == top]
        return bool(stated) and all((s and not figures <= s for s in stated))

    def code_fit(self, record: dict[str, Any], need: str) -> tuple[bool | None, str] | None:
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
        return f'\n[KEN opened {ident} with {page} too (one step): a page a requirement points at counts only when opened in full, and only that view shows its notes]\n' + self.show(seen)

    def noun_of(self, number: int) -> str:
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
        if self.engine_or() is True:
            return ''
        plan = self.search_template() if name == self.roles.get('search') else None
        cat_key = self.category_key()
        if not plan or not cat_key or self.noun_tries >= NOUN_SEARCHES or self.left() <= self.tail() + 8 or self.finished:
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
        return f"\n[KEN] Most rows were other kinds of listing, so KEN searched {again.get(field)!r} once more (one step):\n" + self.show(seen)

    def open_promising(self, number: int) -> int:
        needs = [self.ref_need(need) or need for n, need in self.needs_now() if n == number]
        coded = next((need for need in needs if self.code_fit({}, need) is not None), None)
        hits = {ident: k for k, ident in enumerate(self.unread_hits(number))}

        def score(ident: str) -> int:
            row = self.rows.get(ident) or {}
            fit = self.code_fit(row, coded) if coded else None
            if fit and fit[0] is False:
                return -1
            words = _value_words(' '.join((str(v) for v in row.values() if isinstance(v, str))))
            return (2 if fit and fit[0] else 0) + sum((1 for need in needs if _value_words(need.partition(':')[2]) and _states(_value_words(need.partition(':')[2]), words))) + (1 if ident in hits else 0)
        pool = sorted(((-score(i), hits.get(i, len(hits)), i) for i in self.item_ids(number) if i not in self.full and self.buyable(i)), key=lambda s: s)
        picks = [i for s, _, i in pool if s < 0][:DECLINE_ROW_OPENS]
        if not picks and coded and self.left() > self.tail() + DECLINE_ROW_OPENS + 2:
            self.fit_search(number, coded)
            pool = sorted(((-score(i), hits.get(i, len(hits)), i) for i in self.item_ids(number) if i not in self.full and self.buyable(i)), key=lambda s: s)
            picks = [i for s, _, i in pool if s < -1][:DECLINE_ROW_OPENS]
        if not picks or self.left() <= self.tail() + len(picks) + 1:
            return 0
        before = len(self.full)
        self.fill_facts(picks, self.tail() + 1)
        self.trace.append({'kind': 'open_promising', 'item': number, 'rows': picks, 'opened': len(self.full) - before})
        return len(self.full) - before

    def fit_search(self, number: int, coded: str) -> None:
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
        plan = self.search_template() or self.value_template()
        values = []
        for n, need in self.needs_now():
            pointed = self.ref_need(need) if n == number else ''
            value = (pointed or need).partition(':')[2].strip() if n == number and pointed != '' else ''
            if value and len(value.split()) <= 4 and not re.search('\\b(?:not|no|other than|unlike|listing|page|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                values.append(value)
        query = (self.narrow_best(number) if self.one_word() else '') or self.value_query(number) or ' '.join(dict.fromkeys(' '.join(values + [self.noun_of(number)]).split()))
        mark = (number, query.lower())
        if not plan or not values or mark in self.need_searched or self.left() <= self.tail() + DECLINE_ROW_OPENS + 2:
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
        if self.decline_holds >= 2 or self.left() < 3 or not self.category_key():
            return ''
        self.chain_catchup()
        self.name_needs()
        found = {n: self.candidates(n) for n in range(1, len(self.items) + 1)}
        for n in [n for n, ids in found.items() if not ids]:
            if self.open_promising(n):
                found[n] = self.candidates(n)
            if not found[n] and self.need_search(n) and self.open_promising(n):
                found[n] = self.candidates(n)
        if not all(found.values()):
            self.trace.append({'kind': 'decline_ok', 'no_candidate': [n for n, ids in found.items() if not ids]})
            return ''
        self.decline_holds += 1
        self.trace.append({'kind': 'decline_held', 'round': self.decline_holds, 'candidates': {n: ids[:3] for n, ids in found.items()}})
        if self.decline_holds == 1:
            listed = '; '.join((f'item {n} ({self.items[n - 1].name}): ' + ', '.join(ids[:3]) for n, ids in found.items()))
            return f"[KEN] Ending without a purchase earns nothing while the store has a fitting listing, and no requirement in force fails on these opened listings' own attributes: {listed}. Put the best of each item in the cart at the requested quantity (respect the pick rule and any fit between the items) and check out; end without a purchase only if each candidate of some item clearly breaks a requirement (say which)."
        lines = self.cart_ids()
        if lines and not self.short_items() and all((self.item_of(i) and self.proven(i, self.item_of(i)) for i in lines)) and not self.fit_faults():
            ordered = self.direct_order()
            if ordered:
                self.trace.append({'kind': 'decline_ordered', 'cart': lines})
                return '[KEN] Every line of the cart states every requirement in force on its own record. ' + ordered
        over = self.over_lines()[:1]
        over += [i for i in self.cart_ids() if self.sold_out(i) and i not in over]
        missing = sorted(set(self.short_items()) | {self.item_of(i) for i in over if self.item_of(i)})
        cart = self.roles.get('cart')
        kept = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids() if i not in over}
        found = {n: [i for i in ids if i not in over and self.price_fits(i, n, list(kept))] for n, ids in found.items()}
        plan = {next((i for i in found[n] if self.proven(i, n))): self.items[n - 1].qty for n in missing if any((self.proven(i, n) for i in found[n]))}
        if len(plan) < len(missing):
            self.trace.append({'kind': 'decline_ok', 'unproven': [n for n in missing if not any((self.proven(i, n) for i in found[n]))]})
            return ''
        calls = self.cart_calls({**kept, **plan}, over) if cart and plan else None
        if not calls or len(calls) + 2 > self.left():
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
        return f"[KEN] KEN carted {', '.join((f'{i} x{q}' for i, q in plan.items()))}: opened listings that no requirement in force fails on their own attributes. Check out now; end without a purchase only if a line clearly breaks a requirement (say which)."

    def breaks_need(self, ident: str) -> bool:
        number = self.item_of(ident)
        return bool(number) and any((self.key_verdict(ident, need)[0] is False for n, need in self.needs_now() if n == number))

    def key_notes(self, ids: list[str]) -> list[str]:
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
        mine = _words(phrase)
        for number, item in enumerate(self.items, 1):
            if mine in (_words(item.name), _words(item.shelf or '-')):
                return number
        roots = _roots(phrase)
        scored = sorted(((len(roots & _roots(item.name + ' ' + (item.shelf or ''))), -n, n) for n, item in enumerate(self.items, 1)), reverse=True)
        return scored[0][2] if scored and scored[0][0] > 0 and (len(scored) < 2 or scored[1][0] < scored[0][0]) else 0

    def fact_said(self, ident: str, prop: str) -> tuple[str, str] | None:
        record = self.full.get(ident) or {}
        block = dict(_fact_block(record) or {})
        for home in self.fact_homes:
            inner = record.get(home)
            if isinstance(inner, dict):
                block.update({k: v for k, v in inner.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)})
        ranks = sorted(((_key_rank(prop, k), k) for k in block if str(block[k]).strip()), reverse=True)
        return (ranks[0][1], str(block[ranks[0][1]])) if ranks and ranks[0][0] > 0 else None

    def read_conditions(self) -> None:
        found = []
        for frame, mode in ((CONDITION_IF, 'if'), (CONDITION_UNLESS, 'unless')):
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
        if self.key_holds >= OWN_KEY_HOLDS or self.left() <= self.tail() + 3:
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
            return f"[KEN] {line} does not meet '{bad[0][0]}': {bad[0][1]}. The key that names a property decides, whatever the title or another key says. Opened listings of item {number} ({self.items[number - 1].name}) whose own keys state it: {', '.join(alts[:3])}. Take {line} out and add {alts[0]} at {units} unit(s) (the cart tool's own way), then check out; keep {line} only if its value means exactly what the requirement asks."
        return ''

    def cap_cart(self, spare: int=2) -> str:
        self.chain_catchup()
        self.name_needs()
        self.cap_seen = len(self.full)
        cart = self.roles.get('cart')
        short = self.short_items()
        if not cart or not short or self.bound or self.finished:
            return ''
        kept = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids()}
        plan: dict[str, int] = {}
        for number, item in [(n, self.items[n - 1]) for n in short]:
            needs = [need for n, need in self.needs_now() if n == number]
            fits = [i for i in self.item_ids(number) if i in self.full and self.buyable(i) and self.price_of(i) is not None and not (i in self.model_removed and i in self.code_carted) and all((self.key_verdict(i, need)[0] is True for need in needs))]
            if not fits:
                self.trace.append({'kind': 'cap_cart', 'none_for': number})
                return ''
            plan[min(fits, key=lambda i: (self.price_of(i) or 0.0, i))] = item.qty
        each = self.brief.get('budget_scope') == 'each'
        costs = [(self.price_of(i) or 0.0) * (1 if each else n) for i, n in {**kept, **plan}.items()]
        if isinstance(self.budget, (int, float)) and (max(costs) if each else sum(costs)) > self.budget + 1e-09:
            return ''
        calls = self.cart_calls({**kept, **plan}, [])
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
        self.trace.append({'kind': 'cap_cart', 'lines': plan})
        return f"[KEN] Time or steps are running out and the cart had no line for {len(short)} item(s), so KEN carted {', '.join((f'{i} x{n}' for i, n in plan.items()))}: opened listings whose own attributes state every requirement in force. Check out now; ending without a purchase earns nothing while a fitting listing exists."

    def direct_order(self) -> str:
        buy = self.roles.get('buy')
        if not buy or self.direct_tried or self.finished or self.left() < 2 or not self.category_key() or not self.cart_ids():
            return ''
        if self.over_lines() and not self.price_swap():
            return ''
        if self.short_items() or self.line_faults() or any((self.unfit(i) for i in self.cart_ids())):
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
            return 'The cart held a line for every item that no requirement in force fails, so KEN checked it out: ' + self.show(seen)
        return 'The cart held a line for every item that no requirement in force fails, so KEN sent the checkout; the store refused it: ' + self.show(seen) + '\nApply the change (fix the cart if a line no longer fits) and check out again.'

    def short_items(self) -> list[int]:
        have = {self.item_of(i) for i in self.cart_ids()}
        return [n for n in range(1, len(self.items) + 1) if n not in have]

    def foreign(self, words: str, item: Item) -> bool:
        if self.label_words is None:
            self.label_words = {_words(x) for x in self.labels()}
        shelf = _words(item.shelf or '')
        return bool(shelf) and shelf != words and shelf in self.label_words and words in self.label_words

    def cheap_swap(self) -> str:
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
            return f"[KEN] The pick rule is the cheapest: {pick} at {self.price_of(pick):g} (opened; its own attributes or its own words state every requirement in force) is cheaper than {line} at {price:g} in the same category, so KEN put {pick} in the cart instead of {line}: no key of it contradicts a requirement and its own words state the rest, which is how a listing without that key is read. Keep it; checking out."
        return ''

    def cheaper_fit_hint(self) -> str:
        if self.brief.get('pick') != 'cheapest' or self.cheap_holds >= CHEAPER_HOLDS or self.left() <= self.tail() + 2:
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
        return '[KEN] The pick rule is the cheapest. ' + '. '.join(parts) + f'. Unless its record breaks a requirement in force, {swaps} (the cart tool\'s own way), then check out.'

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        text = f"[KEN] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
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
        given = '<request>\n' + self.request + '\n</request>\n\n<requirements>\n' + self.ledger() + '\n</requirements>'
        given += '\n\n<sold_out_line>\n' + '\n'.join((f'{i}: {self.record_of(i)}' for i in lost)) + '\n</sold_out_line>\n\n<cart>\n' + self.cart_text() + '\n</cart>'
        given += '\n\n<other_records>\n' + '\n'.join(records) + '\n</other_records>'
        got = self.ask_json(SUBSTITUTE_FINDER, given, self.judges()[::-1], SUBSTITUTE_FINDER_TOKENS)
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
        for ident in sorted(reversed(self.seen_order), key=lambda i: i not in self.full):
            if self.sold_out(ident) or (ident in self.full and self.unfit(ident)):
                continue
            record = self.full.get(ident) if ident in self.full else None
            records.append('OPENED ' + _dump(_clip(record, 200))[:1200] if record else 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500])
            if len(records) >= 30:
                break
        if not records:
            return None
        given = '<request>\n' + self.request + '\n</request>\n\n<requirements>\n' + self.ledger() + '\n</requirements>'
        given += '\n\n<records>\n' + '\n'.join(records) + '\n</records>'
        judges = self.judges()
        got = self.ask_json(DECLINE_REVIEWER, given, [HAIKU] if judges else [], DECLINE_REVIEWER_TOKENS)
        if SONNET in judges and not self.no_credit and not self.audit_fits(got):
            got = self.ask_json(DECLINE_REVIEWER, given, [SONNET], DECLINE_REVIEWER_TOKENS) or got
        self.trace.append({'kind': 'audit', 'got': got})
        return got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and (not self.sold_out(str(i))) and not (str(i) in self.full and self.unfit(str(i)))][:4] for k, v in fits.items()}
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
        self.check_cart(list(lines), TASK_SPEND_LIMIT)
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
                self.check_cart(list(lines), TASK_SPEND_LIMIT)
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
        return 'Not run (KEN acted instead): the independent check confirmed ' + self.confirmed + ', so KEN set the cart (' + '; '.join(done) + ') and checked out. Store reply: ' + ' | then: '.join(replies)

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

    def lean(self, node: Any, depth: int=0) -> Any:
        if depth > 6:
            return node
        if isinstance(node, list):
            return [self.lean(value, depth + 1) for value in node if not (isinstance(value, dict) and self.ident(value, True) and self.says_out(value))]
        if isinstance(node, dict):
            ident = self.ident(node, depth > 0, depth)
            drop = self.stock_key if ident and self.stock_key and not self.says_out(node) else None
            return {k: self.lean(v, depth + 1) for k, v in node.items() if k != drop and v is not None and v != '' and v != []}
        return node

    def says_out(self, record: dict[str, Any]) -> bool:
        if not self.stock_key or self.stock_key not in record:
            return False
        value = record[self.stock_key]
        if isinstance(value, str):
            return bool(re.search(OUT_OF_STOCK, value.strip(), re.I))
        return value is False or (isinstance(value, (int, float)) and (not isinstance(value, bool)) and value <= 0)

    def show(self, observation: Any) -> str:
        rows = self.records_in(observation)
        try:
            seen = self.lean(observation) if rows else observation
        except (TypeError, ValueError, KeyError, AttributeError, RecursionError):
            seen = observation
        text = _dump(_clip(seen, ROW_CLIP_CHARS if rows else TEXT_CLIP_CHARS))
        if len(text) > RESULT_MAX_CHARS:
            text = text[:RESULT_MAX_CHARS] + '...(cut)'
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
        bounds = [spec['maxItems']] if isinstance(spec.get('maxItems'), int) and spec['maxItems'] >= 1 else []
        said = self.room_said()
        if said:
            bounds.append(said)
        if self.compare_bad:
            bounds.append(max(2, min(self.compare_bad - 1, max(self.compare_ok, 1) + 1)))
        return min(bounds) if bounds else max(4, self.compare_ok)

    def room_said(self) -> int:
        name = self.roles.get('compare') or ''
        text = ' '.join((str(t['function'].get('description') or '') for t in self.tools if t['function']['name'] == name))
        found = re.search(BATCH_SIZE_SAID, text, re.I) if name else None
        return int(found.group(1)) if found and int(found.group(1)) >= 2 else 0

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
                out.append((cid, 'Shown in the side-by-side result above: KEN opened these listings together in one step.'))
                continue
            fn = call.get('function') or {}
            name = fn.get('name')
            raw = fn.get('arguments')
            if self.finished:
                out.append((cid, 'Not run: the episode is over.'))
                continue
            if name == self.roles.get('ask') and self.message_args('x' * 200) is not None:
                out.append((cid, "Not run (no step used): KEN's interviewer handles every message to the shopper."))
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
                    out.append((cid, 'Not run: only two steps were left, so KEN checked out first (a refused checkout still has one more try). ' + ordered))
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
                trimmed = f"\n[KEN] Sent the first {room} listings only: this store shows at most {room} side by side. Not shown yet: {', '.join(map(str, args[many][room:]))}."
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
                trimmed += f"\n[KEN] This is a new search, so KEN asked for its first page ({_dump(asked_for)} was the call you sent)."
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
                out.append((cid, f'Not run (no step used): that search matched {long[1]} listings in no price order, more than can be read, so its next pages cannot show the cheapest fit. KEN has listed the category below the best price you have: open the rows of that list that may meet the requirements instead. Send this call again only if you still need its next page.'))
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
                    trimmed += f"\n[KEN] Left out {', '.join((str(i) for i in args[many] if i not in keep))}: shown in full already, nothing changed since."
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
            if self.is_refuse(name, args) and (not self.late_held) and self.left() > 5 and self.clock() >= WIND_DOWN_AT:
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
                            out.append((cid, "Not run yet (no step used). KEN set the cart's quantities itself: " + '; '.join(fixed) + '. If the store refused any of these, fix those lines; then check out.\nCart now: ' + self.cart_text()))
                            continue
                    if faults:
                        self.line_holds += 1
                        self.trace.append({'kind': 'line_hold', 'faults': faults[:6]})
                        out.append((cid, 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()))
                        continue
                    lines = self.cart_ids()
                    read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
                    self.name_needs()
                    keyed = self.key_hold()
                    if keyed:
                        seen = "KEN read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + keyed + '\nCart now: ' + self.cart_text()))
                        continue
                    moved = self.override_hint()
                    if moved:
                        seen = "KEN read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + moved + '\nCart now: ' + self.cart_text()))
                        continue
                    better = self.proven_swap_hint()
                    if better:
                        seen = "KEN read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + better + '\nCart now: ' + self.cart_text()))
                        continue
                    self.show_links(lines, self.tail() + 1)
                    read += self.cheaper_rows()
                    verdict = self.check_cart()
                    if verdict:
                        seen = "KEN read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
                        out.append((cid, 'Not run yet. ' + chain + seen + verdict + '\nCart now: ' + self.cart_text()))
                        continue
                    swapped = self.cheap_swap()
                    if swapped:
                        trimmed = '\n[KEN changed the cart before this checkout ran] ' + swapped + trimmed
                    cheap = '' if swapped else self.cheaper_fit_hint()
                    if cheap:
                        out.append((cid, 'Not run yet (no step used). ' + cheap + '\nCart now: ' + self.cart_text()))
                        continue
                    if reread and self.cost > SONNET_SPEND_LIMIT and (not swapped):
                        out.append((cid, "Not run yet (no step used). KEN re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'))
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
                        self.check_cart([first], TASK_SPEND_LIMIT)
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
            if self.is_refuse(name, args) and (not self.leads) and (not self.pushed or (self.pushes < EARLY_DECLINE_HOLDS and self.left() > self.max_steps // 2)) and (self.left() > self.max_steps // 3):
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
                    trimmed = '\n[KEN] ' + said + trimmed
            if ending and self.is_buy(name, args) and self.left() == 1 and self.roles.get('cart') and not self.cart_ids() and self.can_refuse() and not any((isinstance(v, str) and v in self.rows for v in args.values())):
                name = self.roles['refuse']
                args = _shape(self.quiet(name, dict(self.brief.get('refuse_args') or {})), self.schemas.get(name), 'args', [])
                trimmed = '\n[KEN] The cart was empty on the last step: the task ended without a purchase.' + trimmed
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
                    trimmed += f'\n[KEN] The side-by-side view showed nothing for {len(args[many])} listings: send at most {self.compare_room()} per call.'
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
                    if self.facts_from.get(name) is False and name != self.roles.get('open') and (not self.roles.get('offer') or self.facts_from.get(self.roles['offer']) is True):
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
                text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation) + self.cap_reading(name, args)
            base = text
            proof = self.evidence(observation)
            if proof:
                text += '\n' + proof
            if name == self.roles.get('cart') and any((_count(v) == 0 for v in args.values() if not isinstance(v, str))):
                if any((isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values())):
                    text += '\n[KEN] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off.'
            self.note_sold = False
            lines = self.loose_lines(observation)
            if lines:
                meaning = self.take_note(lines)
                if meaning:
                    text += '\n[note read] ' + meaning + '. Apply this change to your picks before checking out.'
            if ending and not reply.get('finished') and not self.finished:
                text += '\n[KEN] The store refused this ' + ('checkout' if self.is_buy(name, args) else 'ending without a purchase') + ' and reported a change: an event, not a verdict. Apply the change (a dropped requirement widens what fits, a new budget moves the limit, a price or stock note concerns the line it names), keep or put back every line that still fits under the pick rule, and check out' + (' again.' if self.is_buy(name, args) else '.')
            refused = self.is_buy(name, args) and (not reply.get('finished'))
            again = refused and any((line in self.spoken(observation) for line in self.sold_lines))
            loose = self.note_sold and (refused or (not self.note_named and (not self.is_buy(name, args))))
            if (loose or again) and self.cart_ids() and (not self.finished):
                seen = self.find_sold()
                if seen:
                    text += "\n[KEN re-read the cart's lines after the refusal]\n" + seen
            self.note_sold = False
            swap = self.swap_hint()
            if swap:
                text += '\n' + swap
            if name == self.roles.get('cart') and self.bound and not self.finished:
                misfit = self.fit_faults()
                if misfit:
                    text += '\n[KEN] These lines do not work together yet: ' + '; '.join(misfit)
            if self.queued:
                text += "\n[notes seen on KEN's own calls] " + ' | '.join(self.queued)
                self.queued = []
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
        bad = [i for i in self.cart_ids() if self.unfit(i)] if whole and holding and self.can_refuse() else []
        if bad:
            whole = False
            self.trace.append({'kind': 'unfit_end', 'lines': bad[:4]})
        if whole and holding and self.over_lines() and (not self.price_swap(1) or self.over_lines()):
            whole = False
            self.trace.append({'kind': 'over_budget_end', 'lines': self.cart_ids()})
        if self.finished or self.left() <= 0:
            return ''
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
        if size <= CHAT_MAX_CHARS:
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
        self.trace.append({'kind': 'brief', 'brief': self.brief})
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = self.first_moves() if not self.finished else ''
        self.env_gap = STORE_CALL_GAP
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if opening is not None:
            intro += '\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening)
        if moved:
            intro += '\n\nKEN has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.\n\n' + self.status()
        else:
            intro += '\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.\n\n' + self.status()
        self.chat = [{'role': 'system', 'content': ASSISTANT}, {'role': 'user', 'content': intro}]
        self.work(ASSISTANT_CALLS_PER_TASK, TASK_SPEND_LIMIT)
        if not self.finished:
            turned = self.finish(again=True)
            if turned and (not self.finished) and (not self.broke) and (not self.no_credit) and (self.left() > 1):
                self.chat.append({'role': 'user', 'content': '[KEN] KEN tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 10, TASK_SPEND_LIMIT + 0.01)
            if not self.finished:
                self.finish()
        self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def work(self, loop_cap: int, spend_cap: float) -> None:
        for _ in range(ASSISTANT_RESTARTS):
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
        while not self.finished and (not self.broke) and (self.left() > 0) and (self.loop_calls < loop_cap) and (self.cost < spend_cap) and (self.clock() < LAST_ASSISTANT_TURN_AT or (not self.cart_ids() and self.model_room() > EMPTY_CART_MIN_SECONDS)):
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
                    self.chat.append({'role': 'user', 'content': '[KEN searched again after the drop] ' + again + '\n' + self.status()})
            if self.buys == 0 and (self.left() <= len(self.items) + self.tail() + EMPTY_CART_FILL_STEPS + CHECKOUT_SPARE_STEPS or self.clock() >= WIND_DOWN_AT) and len(self.full) > self.cap_seen and self.short_items():
                carted = self.cap_cart()
                if carted:
                    self.chat.append({'role': 'user', 'content': carted + '\n' + self.status()})
            self.trim()
            self.loop_calls += 1
            message = self.think(self.chat, [HAIKU, LUNA], ASSISTANT_REPLY_TOKENS, self.offered())
            if message is None:
                self.misses += 1
                if self.no_credit or self.calls >= MODEL_CALLS_PER_TASK:
                    break
                if self.misses > 2:
                    if self.clock() >= MODEL_OUTAGE_GIVE_UP_AT:
                        break
                    time.sleep(MODEL_OUTAGE_PAUSE)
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
            if not self.asked and self.roles.get('ask') and (self.msgs_free() > 0) and any((c['function']['name'] in committing for c in calls)) and (self.left() > 8) and (self.clock() <= INTERVIEW_START_BY):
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
        episode = ShoppingAssistant(problem_data)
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
