"""Kyo: buys for one shopper inside an ORO store world.

A light model walks the store with the world's own tools. Code keeps the
ledger (items, needs, budget, listings seen), plans the questions to the
shopper, and stops wasted steps. A heavy model reads the request once and
checks the cart before an order and the evidence before a decline.
"""
from __future__ import annotations

import json
import math
import random
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

LIGHT = "anthropic/claude-haiku-5.5"
HEAVY = "anthropic/claude-sonnet-5.5"
SPARE = "openai/gpt-6-luna"

LOOP_CALLS = 42             # model turns of the tool loop at least; a longer step cap allows more (Kyo.loop_cap)
ALL_CALLS = 60              # model calls at least; a longer step cap allows more (Kyo.call_cap)
SPEND_SOFT = 0.055
SPEND_HARD = 0.070
SPEND_STOP = 0.078          # no model call goes out above this spend: the code finishes alone (one run key pays for every task)
SPEND_LIGHT = 0.035         # above this spend the late checks (cart check, decline review, swaps) try the light model first
# each task has 300 s in all on the network: Kyo keeps its own clock from the start of agent_main
DEADLINE = 265.0            # seconds Kyo plans to use, leaving room for one slow call and the finish
CLOSING = 70.0              # with less time than this left, the tool loop stops and the episode heads for its finish (each model call's
                            # wait is also capped by the time left, so a slow reply cannot run into the finish)
LAST_CALL = 28.0            # with less time than this left, no model call starts: the code finishes alone
VALUE_ROOM = 7              # steps a value search after the questions needs beyond the finish: two searches, three reads, a cart change
ROOMY_CAP = 8000            # output allowance for a call resent after the model's reasoning used all of the first one
LIST_SIZE = 3              # properties one message names (of one item): a longer list is refused ("one at a time") more often
# message sizes. One item: lists of ONE_SIZES properties by message, the third ONE_TOLD_THIRD when the first answer told
# a need, the last size after that; one message allowed - one property. The kind of store is unknown until a list is
# turned away: where lists are answered, the first property the shopper holds a view on decides; where they are turned
# away, a list naming two of its views (two needs, or a need and another property it holds a view on) is refused. Short
# lists are told in both. (Offline replay of the one-product tasks of races 20-27 under both measured shopper rules,
# every need told, three messages: refusal rule 58.5-62.4% -> 70.4-73.0%, list rule 77.0-78.7% -> 73.7-75.7%, against a
# first list of four and ranked rotations of eight and nine; two messages, against four then twelve: 50.1-55.1% ->
# 59.8-62.4%, 67.5-70.3% -> 67.2-68.8%.) Several items: one item per message, never several items in one message (where
# lists are turned away such a message is refused most of the time even when it names nothing the shopper holds a view
# on; where they are answered, only its first item's answer counts). Two messages allowed: each names BASKET_TWO
# properties of its item; three or more: the first names BASKET_SIZES[0], every later one BASKET_SIZES[1]; one message:
# up to SCARCE_LIST. Basket items hold many properties the shopper has a view on, so a long list mostly answers with one
# of those or is turned away. (Offline replay of the basket tasks of races 20-27 under both measured shopper rules, with
# decoys calibrated on the real first basket messages, every need told, against first lists of twelve and messages
# naming one property of each of several items: mean of the two kinds of store, two messages +0.8 to +1.5 points, three
# +3.5 to +9.4; refusal rule +1.8 to +25.0, list rule -6.3 to +2.4.) Only a message the shopper turns away for asking too
# much at once makes every later message a single (a reply that names nothing, or says it did not follow, keeps the
# lists going)
R5_LAST = 12
ONE_SIZES = (2, 2, 3)
ONE_TOLD_THIRD = 2
BASKET_TWO = 5
BASKET_SIZES = (4, 6)
LIST_MIXED = 8              # plan picks for each item of several
SCARCE_LIST = 3
# after a list about one item answered with no need named, every property it named is used up: a reply of no preference
# never says which property it was about, and where lists are turned away it means the list held no need (offline
# replay above: re-asking the rest cost 5-7 points under the refusal rule and up to 8 under the list rule). A list about one
# of several items: its first property is used up and the others lead that item's next list in reverse order
# a key's values: share of links or per-listing codes before the key names listings, not a property; share of values
# packing three or more features before the key is a bundle
SHAPE_CODED = 0.6
SHAPE_PACKED = 0.5
# a key whose values join several choices in one (a mark between parts, as a version picker writes "<one> / <other>"),
# on at least SHAPE_JOINED of its values, nearly all of them different (race 24, every agent's episodes before the first
# question: with PICKER_KEY below, every option key and no hidden-need key; at 0.3 size and connectivity keys too)
SHAPE_JOINED = 0.5
JOIN_MARK = r"\s[/|]\s|\s/|/\s|:\s"   # (not "+": a part list such as two drives of one computer is one property)
# the key names a store gives a listing's version picker, which the value marks above miss when the versions are single
# words ("pink", "32g"); such a key is treated as joined (race-24 baskets replayed: no hidden need on one, and with the
# picker asked after the item's other keys none of the planner's first three picks for an item was one)
PICKER_KEY = r"\b(?:options?|variants?)\b"
# the plan's coverage guard: among an item's first three picks, a pick the story does not back gives way to one of the
# item's GUARD_TOP most carried keys when that key is carried by a share of the item's read listings at least GUARD_GAP
# larger; once FLOOR_READS listings are read, a pick fewer than KEY_FLOOR of them carry does not lead
GUARD_TOP = 3
GUARD_GAP = 0.3
KEY_FLOOR = 2
FLOOR_READS = 5
# how reliably an answer covers a property by its place in the list (1st, 2nd, 3rd, 4th, 5th, later): a property
# named only further down a list may still be open, so later messages lead with those properties
LIST_REACH = (1.0, 0.68, 0.64, 0.39, 0.33, 0.2)
# weight of a category's most carried key, second most carried, ... when choosing what to ask (0.01 each beyond)
KEY_PRIOR = (0.28, 0.2, 0.12, 0.12, 0.1, 0.08, 0.03, 0.03)
READ_TARGET = 8             # listings of an item read before its first question: off two or three, key counts are mostly ties (races 15-18: the hidden key is among the item's top three keys for 42% of needs after 6 listings, 50% after 8)
QUESTION_TIME = 45.0        # the interviewer asks only while more time than CLOSING plus this is left
# waits before resending a failed model call; an episode has 300 s in all, so at most 45 s go to waiting
WAITS = (4, 10, 20, 35)
WAIT_TOTAL = 45
SHOW_CHARS = 450
OBS_LIMIT = 15000
HISTORY_LIMIT = 150000
GATE_ROUNDS = 3             # store calls the process gate may make before one checkout or ending
AUTO_PAGES = 6              # further search pages Kyo reads itself for a cheapest, most or least pick
# a store whose keyword search takes ANY of a query's words (a longer query matches more listings): Kyo reads up to
# ANY_PAGES further pages of a one-word search itself, ANY_TOTAL in a task (race 25: 4 rows a page in no useful order;
# a result page showed a passing listing for 12% of one-word searches, 7% of two-word and 2-3% of longer ones, and the
# passing agents paged one value word to the fifth page or later)
ANY_PAGES = 8
ANY_TOTAL = 14
LONE_SPAN = 20              # ... only when its matches fill at most this many pages (race 25 value words: 39-74 matches, 4 a page)
QUERY_WORDS = 6             # words a narrowing query holds at most when the counts show no shorter depth (races 22-26: a seventh word changed no count in 11,583 queries)
NARROW_TRIES = 3            # keyword searches one item's narrowing may spend before its pages are read
SHORT_VALUE = 60            # an attribute value up to this long is a value, not running text
FIT_PAGES = 30              # further pages of one search Kyo reads itself to find the rows naming a fit code
CAP_CHANCE = 0.05           # how rarely rows drawn at random from their categories would all sit under a value, for that value to count as a limit held
CHEAPER_OPENS = 3           # cheaper rows of a cart line's kind whose attributes Kyo reads before a cheapest checkout
CHEAPER_EACH = 2            # the same for each line of a several-item cart (race 24 baskets: the cheaper fitting listing of a
CHEAPER_MOST = 6            # line was in the search rows but never read 10 times), up to CHEAPER_MOST listings in all
CHEAP_SWAPS = 2             # cart lines a cheapest checkout may swap for a cheaper opened listing whose attributes state every requirement
HUNT_EACH = 2               # keyword searches of a cart line's required values Kyo runs before a cheapest checkout
HUNT_MOST = 4               # the same for the whole cart
# a required value with a limit, a negation or a pointer to another listing: not a value code can match word for word
VALUE_OPEN = r"\b(?:not|no|other than|unlike|listing|page|shown|at most|under|below|less|between|within|up to|or (?:smaller|lower|fewer|earlier|shorter|lighter|cheaper|thinner|narrower|younger))\b"
VALUE_FLOOR = r"^(?:at least|no less than|no fewer than|min(?:imum)?)\s+(.+)$|^(.+?)\s+(?:and up|or more|and above|or (?:larger|bigger|higher|greater|later|longer|heavier|thicker|wider|older|newer|above|over))$"

# one attempt per call (think() resends): a stuck call costs 50 s, not minutes, inside the 300 s
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_env = ProxyClient(timeout=50, max_retries=3, retry_delay=1)


GUIDE = """You are Kyo, a careful buyer working for one shopper in an online store. You can act only by calling the store's tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.

HOW THE STORE WORKS
- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool's description and schema and use the exact argument names and allowed values.
- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun). A store's search can match a listing's attributes even when its row does not show them, so two required values as the first words can narrow a category to a few rows worth opening. Hit counts show what was read: when adding a word leaves the count unchanged, the store did not read that word, so put it first. A keyword search that returns no rows usually means one of its words is not on the listings: drop words (keep the product noun) or browse the item's category instead; no rows never shows that the store lacks the item. The search matches words as the listings write them, and listings can write a value differently from the request (another regional spelling, joined, split or hyphenated, singular or plural): when the request's wording shows no fitting row, search the value again as the category's rows and pages write it. When a keyword search matches every word and returns too many rows to see, put all the item's required values in one query to narrow it. A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.
- Some details (what other products an item suits, codes it carries) may appear only in a listing's description, which a keyword search may not read: browse the item's category, sliced by brand or a price ceiling when the store allows, and read the rows' descriptions.
- Search rows are summaries. Stores split a listing's record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Kyo knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.
- Questions to the shopper are handled for you by Kyo's interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.
- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Kyo carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store's tools (product questions go through Kyo's interviewer).

WHAT COUNTS AS A FIT
- The kind of product is decided by the listing's category label: only the label that matches the requested item as a whole counts, never a neighbouring one.
- A requirement on a property is met when the listing's attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and spelling variants of the same word are fine, and a value that contains all of the required value's words counts (a value "<A> <B>" meets a requirement "<B>"). A value with a different word does not count, even a word that means nearly the same: no synonyms and no near kinds (an abbreviation or code is not the word it stands for, and sharing one word is not enough). Counts are numbers: "<n> <unit word>" states the same count as "<n> <other unit word>" when both words name single units of the product, not packs or sets of several. One exception: a requirement marked [from the shopper's answer] can put the store's value in other words, so a value that names the same thing in other words (another everyday name or wording of that same thing) meets it when no listing that meets every other requirement states the answer's own words (prefer one that does); a different value of the property never does, however close. Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit; a required range of two figures ("<low>-<high> <unit>") is met by any value from the low figure to the high one in that unit, both ends included, as well as by that same range.
- An attribute whose key names the requirement's property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A key for a different property, even a related one (a key about one part of the product says nothing about another part), decides nothing about the requirement. Kyo adds [evidence] lines after opened listings with the keys whose names match a requirement.
- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list attribute that includes it) or in the title or description counts, but that is weaker evidence than an attribute: when other listings of the category carry an attribute for the property, choose among the listings whose attribute states the value, and take one shown only by another attribute, the title or the description only when none of those fits everything else. A number of another kind does not (a figure that measures one quantity is not a figure of another quantity), nor a bare figure whose text does not say what it measures.
- When the category label itself states a requirement's value, that requirement is met by the category.
- A requirement can point at another listing instead of giving a value (the same value as, a value unlike, or a value near the one on another listing that the request describes). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value. The listing meant shows EVERY value the description names (its shop, its kind and each value); a listing of that shop whose page says a version with one of those values is sold elsewhere is a near twin, and its notes are never followed. When the shop's name with a value finds nothing, search the shop's name alone and read its rows page by page (a title can write a value differently). Only a note about the property asked sends you on, and the value is what the last page states for that property: a page line about the models or devices a listing fits is not that value. Open every page of that chain before checking out. A chain that cannot be resolved (its listing not found, or no page along it stating the property), or a value from it that no listing meets together with the other requirements, blocks nothing: buy a listing that meets the other requirements, and never end without a purchase because of that requirement. When the wanted value is anything but that other listing's value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone. When the request ties the value to a rule the store states, the value that rule gives decides: apply the rule exactly as the page states it.
- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.
- When one requested item must fit another (an accessory for a device), choose the two together from the listings' own words (a list of what it fits, a model or series code that both pages carry). A device's page can write several codes (its own model number and a family or series it belongs to): the code that links is the one the accessories' listings carry (in their titles, their lists of what they work with, or notes naming other parts), so match on that one. Search the linking code itself (alone, then with the accessory's required value) to find the accessories that carry it, and keep every line of the set on that same code. When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried. When the items must all work with one device the order does not include (the shopper's own), every line must name that same device or code; when the request does not say which device, choose the code that fitting listings of every item share.
- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.
- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.

CHOOSING
- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Kyo reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.
- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.
- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.
- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.
- A request for several different items needs one cart line per item, each at its requested quantity.

CHANGES WHILE YOU WORK
- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool's result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.
- Re-read a chosen listing's record shortly before checking out, because price and stock can change silently.

FINISHING
- Put exactly the chosen lines in the cart (remove anything else), look at the cart once, then check out with a call on its own.
- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request's wording for that ending, and when a remark is needed, keep it short and name no listing.
- Every reply must call at least one tool. Keep your text short: what you know, then the next move."""


BRIEF = """You prepare a shopping task for an agent. Read the shopper's request and the store's tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:

"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request's words, "shelf": the store's category label for it when a tool lists labels (copy it exactly), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request's own word for it (a request that gives "<value>" as the "<property>" gives "<property>: <value>"); do not swap it for a neighbouring property. A must whose value is read from another listing is ONE must holding the whole description of that listing, with the relation in the request's own words ("<property>: <relation> the <property> of the <kind> <shop> sells with <feature>", where <relation> is the request's own wording for how the two values relate, copied exactly): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property's value or limit outright; and never turn words that are part of what the product is called into musts: those belong to "name". A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements.
"main_item": when the request says the other products must work with, fit or suit one of them, that product's position in "items" (1 for the first), else null.
"story_item": when a sentence of the request that states no requirement tells a concrete detail about one of the products (how, where or by whom it will be used, what it must fit or fill, what went wrong with an earlier one), that product's position in "items", else null.
"budget": the most the shopper will pay in total as a number in the request's own unit, or null.
"budget_unit": that unit in the request's own words, or null.
"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.
"price_caps": a list of {"item": item number, "most": the number} for each requested product the request gives a price limit of its own, apart from any limit on the whole order ("I will not pay over 65 cents for the bulb" gives the bulb's item and 65), in the request's own unit; [] when none.
"in_stock_only": true unless the request clearly accepts items that are not available.
"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.
"pick_measure": what is maximised or minimised for "most"/"least", else "".
"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.
"steps": how many steps, moves or tool calls the request allows (integer), or null.
"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else []. A requirement that one requested item must suit or fit another item of this same order is not a lookup: keep it as a must of that item in the request's own words ("<property>: <relation> the <other item> in this order") and leave it out of lookups.
"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.
"wishes": a list of things the shopper would merely like.
"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).
"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper's approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none)}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.
"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.
"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing's attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing's current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).
"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.
"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.
"""


PLAN_ALL = """Reply with the JSON object at once, without deliberating. You choose what a shopping agent asks a shopper, for every requested item at once. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that property by the attribute key the store's listings use for it; a property no key names reveals nothing.

You get the request, each item with what the request settles for it, and for each item the attribute keys seen on opened listings of its category, with how many of those listings carry each key, how many different values it shows and example values.

For EVERY item listed, rank up to COUNT properties of its own (COUNT for each item, not COUNT in all), best first, each one a listed key of that item:
0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), named by the property it is about.
1. The property the request's story points at. A sentence of the request that states no requirement but tells a concrete detail (what the shopper will touch, see up close, measure or fit it against, or read on the label; whom it is for; where, how or for what it is used; what went wrong with an earlier one) points at one property of that item without giving its value: a space or a body part it must fit points at that size or dimension, how it looks beside something at its colour, pattern or style, someone else it is for at whom it is made for, how it feels at its material, the part most exposed in use at that part's material or type. Put that item's listed key for that property first and copy the story's words into "hint". Weather, a schedule or a place where the item is not used are background, not a detail of the item.
2. Then the item's other listed keys that the request does not settle, in the order given.
The keys come best first: keys with short values that differ among the listings come first, most carried first; keys whose value is the same on every listing, reads as running text or lists several things at once come last. A preference tells listings apart, so a key with more different values beats an equally carried one with fewer; once five or more listings were read, a key seen on only one or two of them is a poor pick.
Skip a property the request settles, a second name for a property already chosen, a key whose values list several purchase options at once, a key whose value differs on every listing (an identifier or code), and keys about selling terms rather than the product itself. Never name a property that no listed key of that item names.
Each label is the property's plain name: for a listed key, all of the key's words in plain spelling ("<word one> <word two>" for wordOneWordTwo or word_one_word_two; never shortened to one of its words); only the property's name, no example values, no brackets, no second property.
Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "the request's words the property comes from (at most 12), or an empty string"}]}, each item's picks in rank order, and every item listed under ITEMS with picks of its own."""


HINT_READ = """You read a shopper's request for story details that point at a preference the shopper did not write down. For each requested item, look for a sentence that states no requirement but tells a concrete detail about THAT item: who will use or wear it, where, how or with what it is used, what it must fit, match or sit beside, what went wrong with an earlier one, or what the shopper will touch, read on it, see up close or measure. Background about the shopper's own life (their day, family, home, pastimes, weather) and figures of speech about it are not details of the item; delivery, price, stock and the limits on messages or steps never are.
For such a detail, name the ONE listed key of that item it concerns, and how plainly: "strong" when the detail clearly concerns that one property and no other listed key of the item just as well, else "weak". Never name a property the request already settles for the item.
Return ONE JSON object and nothing else: {"hints": [{"item": item number, "property": a listed key of that item copied exactly, "quote": the request's own words for the detail (at most 25 words, copied exactly), "strength": "strong" or "weak"}]}; an item without such a detail gets no entry."""

HEAR = """A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:
{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer complains that the message asked about too many things or wants a single question; not answers that only say they did not follow it], "budget": new total limit as a number or null}
- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least <number> <unit>", "<value>", "not <value>"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least <number> <noun>", not "at least <number>"); words that only tie the value to the property or stress how firmly the shopper holds it are not part of the value, and when an answer rules out everything short of a value given in words, the need is that value itself ("<property>: <value>").
- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop's product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer's own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.
- "free": the property of each question the shopper said they do not mind about (when a question names several properties, only the first one it names).
- Folksy or roundabout wording that names a value still states that value."""


NOTE = """While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:
{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request's unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}
A replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note."""


CHECK = """You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.
Reading rules: a requirement is met when the listing's attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and spelling variants of the same word count, a value containing all of the required value's words counts, a different word does not count even when it means nearly the same, except that for a requirement marked [from the shopper's answer] a value naming the same thing in other words counts when no listing meeting every other requirement states the answer's own words (a different value never does), units converted, limits include the edge, a range must lie wholly inside, a required range of two figures ("<low>-<high> <unit>") is met by any value from the low figure to the high one in that unit, both ends included, as well as by that same range); a requirement the request ties to a rule the store states is met by the value that rule gives; an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails; a key for a different property, even a related one (a key about one part of the product says nothing about another part), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts only when no listing in the records that meets every other requirement states the value in an attribute for that property (a number of another kind does not; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole; a rule of being unlike another listing's value counts as met unless the records show that same value; a value read from another listing that is unresolved, or that no listing in the records meets together with the other requirements, is no problem by itself; a count with another word for single units is the same count. Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.
Category: when the CATEGORIES section shows a store category whose name carries the item's own words while a cart line's category does not, that line comes from a neighbouring category and is wrong. Pairs: when the request or a requirement says one item must work with, fit or suit another requested item (or a model the shopper names), the two listings' own words must connect them (a code or name that both records carry, a series written with x for the varying digits that covers the code, or a statement on one record that covers the other); a pair whose records show no such link is wrong.
When the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart's choice on that rule, the cart is wrong.
Return ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses."""


READING = """the listing's attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, case, plural, spelling variants and unit conversions count, a value containing all of the required value's words counts, a different word does not count even when it means nearly the same, except that for a requirement marked [from the shopper's answer] a value naming the same thing in other words counts when no listing meeting every other requirement states the answer's own words (a different value never does), limits include the edge, a required range of two figures ("<low>-<high> <unit>") is met by any value from the low figure to the high one in that unit, both ends included, as well as by that same range); a requirement the request ties to a rule the store states is met by the value that rule gives; a key for a different property, even a related one (a key about one part of the product says nothing about another part), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts only when no listing in the records that meets every other requirement states the value in an attribute for that property (a bare figure that does not say what it measures counts for nothing); a requirement the category label itself states is met by that category; the category label must match the item; a rule of being unlike another listing's value counts as met unless the records show that same value; a value read from another listing that the records leave unresolved (no such listing, or no page along the chain stating the property) or that no listing in the records meets together with the other requirements rules out nothing; a count with another word for single units ("<n> <unit word>") is the same count; out-of-stock listings and listings that break the budget do not fit."""

AUDIT = """A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: """ + READING + """
Records marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.
Return ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement, cheapest first, at most 4]}, "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}"""

CAP_READ = """A shopping agent wants to list one category of a store's listings below a price, to find a cheaper fit. From the search tool's schema (and its calls so far), name the argument that limits the results to one category, the numeric argument that sets the highest price, and the values that the tool's option arguments need for those two limits to apply. Return ONE JSON object and nothing else: {"category_arg": the argument name or null, "price_arg": the argument name or null, "mode": {option argument: value} (empty when none is needed)}"""

UNMIX = """A shopper's request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request's wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}"""

TRAIL = """A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing's page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement's chain from the requirement's own description, link by link, through the pages' own words, using the records below (OPENED: the agent has opened that page; ROW: seen only as a search result row, its page not read).
Return ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing}], "done": true when the last link is an OPENED page that states the property's value itself, else false, "value": the property's own value as stated on that last page, or "", "rule_value": when that page states a rule that gives a value for this requirement, the value the rule gives, else ""}]}
A page whose own words send the reader to another listing for this property (its value has to come from that other listing) does not state the value: the chain goes on to that listing, and the value is only what the last page states for the property.
List each chain's links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown."""

GATE = """A shopping agent is about to STAGE. The shopper's request asks for the steps below along the way. Decide from the numbered RECORD of what the agent has done whether each step due before this STAGE is done for the cart as it is now. A step counts as done only when a RECORD line shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product's properties do not do a step.
When a step is still missing, give the one store call that does it next: a tool from TOOLS with its arguments. A message to the shopper goes through the messaging tool: one short sentence or question about that step alone, in plain words, naming no product properties or values the step does not need. Give no call when every due step is done or when the messages or steps left cannot do the missing one.
Return ONE JSON object and nothing else: {"steps": [{"step": the step, "done": true or false, "lines": [the RECORD line numbers that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}"""

SWAP = """A listing in a shopping agent's cart has just sold out. Find replacements for that cart line among the other listing records shown, with these reading rules: """ + READING + """
Return ONE JSON object and nothing else: {"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line's item, at most 6], "reason": "one sentence"}"""

GROUNDS = """Below are a shopper's request and the requirements an assistant wrote down for the products it asks for. A requirement about price, budget, stock or availability, quantity or delivery is never kept, whatever the request says about it. For each numbered requirement, decide whether the request really asks it of that product: the request has to say it about that very product, or about all of its products alike (said of another product only, it does not count), and it has to be a property of the product itself, not its price, budget, stock, quantity or delivery. The same meaning in other words counts. Reply with ONE JSON object and nothing else: {"keep": [numbers of the requirements the request asks of that product]}"""
FIT_CODES = """Reply with ONE compact JSON object at once, without deliberating. Below is a shopper's request. List each code - a model, part or series number written with letters and digits - that the request says a product it asks for must fit, suit or be compatible with: {"fits": [{"product": that product as the request names it, "code": the code copied exactly as the request writes it}]}. Give {"fits": []} when the request names no such code. A quantity, price, size, year, budget or other measurement is not a code, and neither is a value the product itself must have."""
SHAPE = """A store tool returned the result below. Name its parts by the exact keys the result and the tool's parameters use. Return ONE JSON object and nothing else: {"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing's price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}"""


def _dump(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return str(value)


def _clip(value: Any, limit: int, depth: int = 0) -> Any:
    if depth > 7:
        return "..."
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + "..."
    if isinstance(value, dict):
        return {k: _clip(v, limit, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [_clip(v, limit, depth + 1) for v in value]
    return value


def _json_obj(text: Any) -> dict[str, Any] | None:
    if not isinstance(text, str):
        return None
    text = text.strip()
    fence = re.match(r"^```[A-Za-z]*\s*(.*?)\s*```$", text, re.S)
    if fence:
        text = fence.group(1)
    try:
        got = json.loads(text)
        return got if isinstance(got, dict) else None
    except ValueError:
        pass
    left, right = text.find("{"), text.rfind("}")
    if 0 <= left < right:
        try:
            got = json.loads(text[left:right + 1])
            return got if isinstance(got, dict) else None
        except ValueError:
            return None
    return None


def _fit_pattern(code: str) -> Any:
    """A code as a pattern: its letter and digit runs in order, any spacing or dashes between, not inside a longer code."""
    parts = re.findall(r"[a-z0-9]+", code.lower())
    return re.compile(r"(?<![a-z0-9])" + r"[\s\-_./]*".join(re.escape(x) for x in parts) + r"(?![a-z0-9])", re.I)


def _fit_hit(code: str, text: str) -> bool:
    """The text says it fits the code: it writes the code itself, or a series of it written with x for each varying digit
    (a series "<letters><digits>xx" covers every code of those letters and length whose digits start the same)."""
    if _fit_pattern(code).search(text):
        return True
    flat = re.sub(r"[^a-z0-9]", "", code.lower())
    if not re.fullmatch(r"[a-z]+\d+", flat):
        return False
    for found in re.findall(r"(?<![a-z0-9])([a-z]+[\s\-_./]*\d*x+)(?![a-z0-9])", text.lower()):
        token = re.sub(r"[^a-z0-9]", "", found)
        if len(token) != len(flat) or not re.search(r"\d", token):
            continue
        if all(t == c or (t == "x" and c.isdigit()) for t, c in zip(token, flat)):
            return True
    return False


RANGE_VALUE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*([a-z%]*)\s*$", re.I)
FIGURE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([a-z%]*)\s*$", re.I)


def _range_fit(value: str, stated: Any) -> bool | None:
    """A required range of two figures ("<low>-<high> <unit>") against one attribute value: True when the value is that
    same range or a figure from low to high (in the range's unit, or with no unit), False when it is such a figure
    outside the range, None when the value is no plain figure or names another unit."""
    m = RANGE_VALUE.match(value)
    if not m:
        return None
    low, high, unit = float(m.group(1)), float(m.group(2)), m.group(3).lower()
    text = " ".join(str(stated).lower().split())
    same = RANGE_VALUE.match(text)
    if same:
        return (float(same.group(1)), float(same.group(2))) == (low, high) and (same.group(3).lower() or unit) == unit or None
    fig = FIGURE.match(text)
    if not fig:
        return None
    if fig.group(2) and unit and fig.group(2).lower() != unit:
        return None
    return low <= float(fig.group(1)) <= high


EMPHASIS = re.compile(r"^(?:only|just)\s+|\s+(?:only|just)$", re.I)
ALTERNATIVES = re.compile(r"\s*,\s+|\s+/\s+|(?<=[a-z])/(?=[a-z])|\s+or\s+", re.I)


def _search_value(value: str, writes: Any) -> str:
    """A required value as a search holds it: emphasis words ('only', 'just') off its ends, and a value naming
    alternatives ('<a> or <b>', '<a>, <b> or <c>') as ONE of them - the first that a read listing writes (`writes`),
    else the first (a store needing every word finds no listing holding both and the word 'or')."""
    value = EMPHASIS.sub("", value.strip()).strip()
    alts = [a.strip() for a in ALTERNATIVES.split(value) if a.strip()]
    if len(alts) < 2:
        return value
    return next((a for a in alts if writes(a)), alts[0])


def _words(key: str) -> str:
    key = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(key))
    return re.sub(r"[\s_.\-]+", " ", key).strip().lower()


def _read_words(text: str) -> list[str]:
    """The words a store's keyword search counts in a query: split at spaces and marks, words of two letters or more,
    each once."""
    out: list[str] = []
    for w in re.findall(r"[^\W_]+", str(text).lower()):
        if len(w) >= 2 and w not in out:
            out.append(w)
    return out


def _stem(text: str) -> frozenset[str]:
    # words split at any punctuation as well as spaces ("a/b", "x, y & z")
    return frozenset(w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[^\W_]+", _words(text)))


def _names(prop: frozenset[str], key: frozenset[str]) -> bool:
    if not prop or not key:
        return False
    return prop == key or prop <= key or (len(key) >= 2 and key <= prop)


def _kinds(schema: dict[str, Any]) -> list[str]:
    kind = schema.get("type")
    if isinstance(kind, str):
        return [kind]
    return [k for k in kind or [] if isinstance(k, str)]


def _fits_kind(value: Any, kind: str) -> bool:
    if kind == "string":
        return isinstance(value, str)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "array":
        return isinstance(value, list)
    if kind == "object":
        return isinstance(value, dict)
    if kind == "null":
        return value is None
    return True


def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    """Bend a value toward its JSON schema; list what cannot be fixed."""
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    if kinds and not any(_fits_kind(value, k) for k in kinds):
        for kind in kinds:
            if kind == "integer" and isinstance(value, float) and value.is_integer():
                value = int(value)
                break
            if kind in ("integer", "number") and isinstance(value, str) and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", value):
                number = float(value)
                value = int(number) if kind == "integer" or number.is_integer() else number
                break
            if kind == "string" and isinstance(value, (int, float)) and not isinstance(value, bool):
                value = str(value)
                break
            if kind == "boolean" and isinstance(value, str) and value.strip().lower() in ("true", "false"):
                value = value.strip().lower() == "true"
                break
            if kind == "array" and not isinstance(value, list) and value is not None:
                value = [value]
                break
        if not any(_fits_kind(value, k) for k in kinds):
            faults.append(f"{where} should be {'/'.join(kinds)}")
            return value
    options = schema.get("enum")
    if isinstance(options, list) and value not in options:
        if isinstance(value, str):
            low = value.strip().lower()
            match = [o for o in options if isinstance(o, str) and o.lower() == low]
            if match:
                value = match[0]
        if value not in options:
            faults.append(f"{where}: allowed values are {options}")
    if isinstance(value, str) and isinstance(schema.get("maxLength"), int) and len(value) > schema["maxLength"]:
        cap = schema["maxLength"]
        cut = value[:cap]
        # a cut inside a word leaves a fragment that no word search matches (race 28: the search took 24 characters, and
        # a query ending in part of a word found nothing a third of the time): end at the last whole word when one is left
        if value[cap:cap + 1].isalnum() and cut[-1:].isalnum():
            cut = re.sub(r"\W*\w+$", "", cut) or cut
        value = cut.rstrip()
    if isinstance(value, str) and isinstance(schema.get("minLength"), int) and len(value) < schema["minLength"]:
        faults.append(f"{where} is too short")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(schema.get("minimum"), (int, float)) and value < schema["minimum"]:
            faults.append(f"{where} is below {schema['minimum']}")
        if isinstance(schema.get("maximum"), (int, float)) and value > schema["maximum"]:
            faults.append(f"{where} is above {schema['maximum']}")
    if isinstance(value, list):
        if isinstance(schema.get("maxItems"), int) and len(value) > schema["maxItems"]:
            faults.append(f"{where} allows at most {schema['maxItems']} entries")
        if isinstance(schema.get("minItems"), int) and len(value) < schema["minItems"]:
            faults.append(f"{where} needs at least {schema['minItems']} entries")
        if isinstance(schema.get("items"), dict):
            value = [_shape(v, schema["items"], f"{where}[{i}]", faults) for i, v in enumerate(value)]
    if isinstance(value, dict):
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        if schema.get("additionalProperties") is False:
            for name in [n for n in value if n not in props]:
                faults.append(f"{where}.{name} is not an allowed argument")
        for name in schema.get("required") or []:
            if name not in value:
                faults.append(f"{where}.{name} is required")
        value = {k: _shape(v, props.get(k), f"{where}.{k}", faults) if k in props else v for k, v in value.items()}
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
    if isinstance(value, str) and re.fullmatch(r"\s*\d+(\.0+)?\s*", value):
        return int(float(value))
    return None


def _id_like(value: Any, named: bool = False) -> bool:
    if not isinstance(value, str) or not 3 <= len(value.strip()) <= 64 or " " in value.strip():
        return False
    return named or bool(re.search(r"\d", value))


def _learn_id(rows: list[dict[str, Any]]) -> str | None:
    """The key that identifies rows: string values with a digit and no spaces, unique per row, longest on average."""
    best = None
    for key in rows[0]:
        values = [row.get(key) for row in rows]
        if not all(_id_like(v, "id" in str(key).lower()) for v in values):
            continue
        values = [v.strip() for v in values]
        if len(rows) > 1 and len(set(values)) < len(values):
            continue
        score = ("id" in str(key).lower(), sum(len(v) for v in values) / len(values))
        if best is None or score > best[0]:
            best = (score, key)
    return best[1] if best else None


def _in_rows(node: Any, ident: str, depth: int = 0) -> bool:
    """Whether a list in the result holds a record carrying this id (a cart listing still showing the line)."""
    if depth > 5:
        return False
    if isinstance(node, list):
        return any(isinstance(v, dict) and ident in [str(x).strip() for x in v.values() if isinstance(x, str)] for v in node) or any(_in_rows(v, ident, depth + 1) for v in node)
    if isinstance(node, dict):
        return any(_in_rows(v, ident, depth + 1) for v in node.values())
    return False


# The learned hidden-need key order (races 20-27, 847 hidden needs, fitted and checked leave-one-race-out): one ranking
# call per order (RANK_PLAN) and statistics of every key over the item's listings read in full, combined by one linear
# score. Held-out races: the need first 46% (one item) / 39% (baskets), among the first three 77% / 78%, against 38% /
# 27% and 72% / 65% for PLAN_ALL's own order on the same records.
RANK_PLAN = """You help a shopping assistant choose what to ask a shopper. The shopper wrote a request for the products listed below. Besides what the request states, the shopper may hold one or two firm preferences they did not write down, each about ONE property of ONE product; some requests hold none. The assistant can ask about only a few properties, and the shopper answers the first property asked that they care about, so the order matters.
For every product, rank the listed attribute keys by how likely the shopper holds an unwritten preference on that property:
1. First, a key that a concrete detail in the request's story points at: a sentence about this product that states no requirement but tells how, where or with what it will be used, kept or carried, what it must fit, match or sit beside, what the shopper (or the person it is for) will check, read, touch or look at on it, what went wrong with an earlier one, or who decides about it. Pick the listed key whose values that detail would decide.
2. Then the keys buyers of this kind of product choose by: carried by most of the read listings, with values that differ from listing to listing.
Never rank a property the request already fixes for that product, a key that names listings or codes rather than a property, or a key whose values each bundle several options together.
Use the keys exactly as written in the tables. Answer with ONE JSON object and nothing else:
{"products": [{"product": 1, "ranked": [{"key": "<key as listed>", "story": "<the request's words that point at it, at most ten, or empty>"}]}]}
Rank at most 8 keys per product, most likely first."""
HN_NAMES = ('cov_cat', 'cov_task', 'ndv_cat', 'ent_cat', 'ent_task', 'top_cat', 'num', 'vlen', 'bundle', 'kwords', 'named_req', 'value_in_req', 'family', 'cov_cat_r1', 'cov_cat_top3', 'cov_cat_lrank', 'cov_task_r1', 'cov_task_top3', 'cov_task_lrank', 'ent_task_r1', 'ent_task_top3', 'ent_task_lrank', 'cov_task_sq', 'cov_x_ent', 'single_value', 'llm_r1', 'llm_top3', 'llm_in', 'llm_lrank', 'llm_hint', 'llm_hint_r1')
HN_W = (0.379324, 0.379324, -0.052475, 0.021319, 0.021319, -0.159862, -0.297029, -0.1112, -0.415406, 0.042786, 0.007219, -0.112493, 0.196271, -0.041647, -0.078282, -0.062536, -0.041647, -0.078282, -0.062536, -0.000969, -0.034352, 0.059258, 0.236877, 0.077407, -0.246376, -0.048152, 0.088499, 0.383323, -0.457895, 0.017015, 0.093976)
HN_MU = (0.396438, 0.396438, 1.089532, 0.578326, 0.578326, 0.7087, 0.267169, 2.302865, 0.15815, 1.660591, 0.108963, 0.069254, 0.424787, 0.041362, 0.124086, 2.3419, 0.041362, 0.124086, 2.3419, 0.041362, 0.124086, 2.3419, 0.240871, 0.374063, 0.470305, 0.041012, 0.122484, 0.316875, 2.165213, 0.092038, 0.027992)
HN_SD = (0.289323, 0.289323, 0.442042, 0.629741, 0.629741, 0.303447, 0.424383, 5.387031, 0.326646, 0.704996, 0.311593, 0.253885, 0.494311, 0.199126, 0.32968, 0.869123, 0.199126, 0.32968, 0.869123, 0.199126, 0.32968, 0.869123, 0.294933, 0.507875, 0.499117, 0.198317, 0.327844, 0.465258, 0.693831, 0.28908, 0.16495)
HN_STOP = frozenset(("of", "the", "a", "an", "and", "or", "for", "to", "in", "on", "with", "&", "by", "per"))
HN_NUM = re.compile(r"^\s*[<>~]?\s*\d[\d.,]*\s*[a-z%\"']{0,6}\s*$", re.I)


def _hn_key(key: Any) -> str:
    """A key's spelling for the learned order: lower case, camelCase and _ . - / split, spaces collapsed."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(key))
    return re.sub(r"[\s_.\-/]+", " ", text.lower()).strip()


def _hn_wst(text: Any) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+", str(text).lower()):
        if w not in HN_STOP:
            out.add(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def _hn_wmatch(a: str, b: str) -> bool:
    return a == b or (len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)))


def _hn_names(key: str, label: str) -> bool:
    """A label names a key: every word of one has a matching word in the other (plural and prefix tolerant)."""
    kw, pw = _hn_wst(key), _hn_wst(label)
    if not kw or not pw:
        return False
    return all(any(_hn_wmatch(a, b) for b in kw) for a in pw) or all(any(_hn_wmatch(a, b) for b in pw) for a in kw)


def _hn_entropy(values: list[str]) -> float:
    counts: dict[str, int] = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    n = len(values)
    return -sum(c / n * math.log(c / n) for c in counts.values()) if n else 0.0


def _hn_order(keys: list[str], vals: dict[str, list[str]], reads: int, request: str, picks: list[str], storied: set[str]) -> list[str]:
    """Every key of one item's read listings, most likely hidden need first: the learned score of each key's
    statistics over the `reads` listings and of its place in the ranking call's list (`picks`, `storied` = picks the
    request's story backed)."""
    keys = sorted(keys)
    tw, low = _hn_wst(request), request.lower()
    stems = {k: _hn_wst(k) for k in keys}
    rows: dict[str, dict[str, float]] = {}
    for key in keys:
        cv = vals.get(key, [])
        words = [len(v.split()) for v in cv] or [0]
        counts: dict[str, int] = {}
        for v in cv:
            counts[v] = counts.get(v, 0) + 1
        kw = stems[key]
        longv = [v for v in set(cv) if len(v) >= 4 and not HN_NUM.match(v)]
        ent = _hn_entropy(cv)
        rows[key] = {"cov_cat": len(cv) / max(1, reads), "cov_task": len(cv) / max(1, reads), "ndv_cat": math.log1p(len(set(cv))),
                     "ent_cat": ent, "ent_task": ent, "top_cat": (max(counts.values()) / len(cv)) if cv else 1.0,
                     "num": sum(1 for v in cv if HN_NUM.match(v)) / max(1, len(cv)), "vlen": sum(words) / len(words),
                     "bundle": sum(1 for v in cv if re.search(r"[/;|]|,\s", v) or len(v.split()) >= 4) / max(1, len(cv)),
                     "kwords": float(len(kw)), "named_req": float(bool(kw) and kw <= tw),
                     "value_in_req": float(any(re.search(r"\b" + re.escape(v) + r"\b", low) for v in sorted(longv)[:200])),
                     "family": float(any(o != key and (stems[o] < kw or kw < stems[o]) for o in keys))}
    for f in ("cov_cat", "cov_task", "ent_task"):
        order = sorted(range(len(keys)), key=lambda i: (-rows[keys[i]][f], i))
        for rank, i in enumerate(order):
            rows[keys[i]][f + "_r1"] = float(rank == 0)
            rows[keys[i]][f + "_top3"] = float(rank < 3)
            rows[keys[i]][f + "_lrank"] = math.log1p(rank)
    pos: dict[str, int] = {}
    hint: set[str] = set()
    for i, p in enumerate(picks):
        k = _hn_key(p)
        targets = [k] if k in rows else [x for x in keys if _hn_names(x, p)]
        for t in targets[:2]:
            if t not in pos:
                pos[t] = i
                if p in storied:
                    hint.add(t)
    for key, r in rows.items():
        p = pos.get(key, -1)
        r["cov_task_sq"] = r["cov_task"] ** 2
        r["cov_x_ent"] = r["cov_task"] * r["ent_task"]
        r["single_value"] = float(r["ent_task"] < 0.05)
        r["llm_r1"] = float(p == 0)
        r["llm_top3"] = float(0 <= p < 3)
        r["llm_in"] = float(p >= 0)
        r["llm_lrank"] = math.log1p(p) if p >= 0 else math.log1p(12)
        r["llm_hint"] = float(key in hint)
        r["llm_hint_r1"] = r["llm_hint"] * r["llm_r1"]
    score = {key: sum(w * (r[n] - mu) / sd for n, w, mu, sd in zip(HN_NAMES, HN_W, HN_MU, HN_SD)) for key, r in rows.items()}
    return sorted(keys, key=lambda k: (-score[k], keys.index(k)))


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


def _scalar(text: str) -> Any:
    """A text value as the value it spells: a whole or decimal number, a truth value, an empty value, else the text."""
    word = text.strip()
    if re.fullmatch(r"-?(?:0|[1-9]\d*)", word):
        return int(word)
    if re.fullmatch(r"-?\d+\.\d+", word):
        return float(word)
    if word in ("True", "true", "False", "false"):
        return word.lower() == "true"
    if word in ("None", "null"):
        return None
    return word


def _named_parts(text: str, mark: str, least: int, plain: bool = True) -> list[tuple[str, str]] | None:
    """Split `text` into (name, value) pairs written name<mark>value and joined by one separator the text itself shows:
    the character whose split opens the most parts with a name and the mark. A true separator leaves the first value
    whole and alone (one found inside a value, or inside the first value itself, leaves further fields in that value),
    so that comes first; on a tie, names that are single tokens, as field names are and words inside a description are
    not. A part that does not open with a pair is the rest of the value before it (a title holding the separator).
    `plain` names are short plain names (a record's fields); otherwise any text from a letter up to the mark (the keys
    of a fact map). None when fewer than `least` pairs read, when pairs are under a third of the parts, or when the text
    does not open with a pair."""
    if mark.strip() not in text:
        return None
    sign = re.escape(mark.strip())
    name = r"[^\W\d_][\w '&/()+#-]{0,40}?" if plain else r"[^\W\d_][^" + sign + r"]{0,60}?"
    head = re.compile(r"\s*(" + name + r")\s*" + sign + (r"\s" if mark.endswith(" ") else ""))

    def assemble(sep: str) -> list[list[str]] | None:
        pairs: list[list[str]] = []
        for part in text.split(sep):
            found = head.match(part)
            if found and len(found.group(1).split()) <= 5:
                pairs.append([found.group(1).strip(), part[found.end():]])
            elif pairs:
                pairs[-1][1] += sep + part
            elif part.strip():
                return None
        return pairs

    best: tuple[tuple[bool, int, int], list[list[str]]] | None = None
    for sep in sorted({ch for ch in text if not ch.isalnum() and ch not in " _" and ch not in mark}):
        pairs = assemble(sep)
        full = sum(1 for p in text.split(sep) if p.strip())
        if not pairs or len(pairs) < least or len(pairs) * 3 < full:
            continue
        score = (mark.strip() not in pairs[0][1], len(pairs), sum(1 for key, _ in pairs if " " not in key))
        if best is None or score > best[0]:
            best = (score, pairs)
    return [(key, value.strip()) for key, value in best[1]] if best else None


def _fact_map(value: str, mark: str) -> dict[str, Any] | None:
    """A field value that lists facts as key<mark>value (several, or one short pair making the whole value)."""
    inner = _named_parts(value, mark, 2, False)
    if not inner:
        sign = re.escape(mark.strip())
        one = re.fullmatch(r"([^\W\d_][^" + sign + r"]{0,40}?)\s*" + sign + r"\s*([^" + sign + r"]{1,60})", value)
        if one and len(one.group(1).split()) <= 3 and len(one.group(2).split()) <= 6:
            inner = [(one.group(1).strip(), one.group(2).strip())]
    return {k: _scalar(v) for k, v in inner} if inner else None


def _text_record(text: str) -> dict[str, Any] | None:
    """A listing or cart line sent as one line of text ("name: value | name: value", facts as "key=value; key=value", or
    the two marks the other way round) as the record it spells; None for a sentence, a note or any text that is not such
    a line. It counts as a record when three or more fields read and one value is an id-like token."""
    readings = [(mark, _named_parts(text, mark, 3)) for mark in (": ", "=")]
    readings = [(mark, pairs) for mark, pairs in readings if pairs and any(_id_like(value) for _, value in pairs)]
    if not readings:
        return None
    mark, pairs = max(readings, key=lambda r: len(r[1]))
    facts = "=" if mark == ": " else ": "
    record: dict[str, Any] = {}
    for key, value in pairs:
        if key not in record:
            inner = _fact_map(value, facts)
            record[key] = inner if inner else _scalar(value)
    return record


def _unflatten(node: Any, depth: int = 0, loose: bool = True) -> Any:
    """A tool result with every text line that spells a record turned into that record, so the rest of Kyo reads rows,
    pages and cart lines the same way whether the store sends them as objects or as text. Only a text standing alone,
    in a list or in a wrapper of one or two fields is read so; the text fields of a wider object (a record's own title or
    description) stay text."""
    if depth > 6:
        return node
    if isinstance(node, str):
        if loose and node.strip()[:1] in ("{", "[") and node.strip()[-1:] in ("}", "]"):
            try:
                decoded = json.loads(node)
            except ValueError:
                decoded = None
            if isinstance(decoded, (dict, list)):
                return _unflatten(decoded, depth + 1)
        return (_text_record(node) if loose else None) or node
    if isinstance(node, list):
        return [_unflatten(v, depth + 1) for v in node]
    if isinstance(node, dict):
        return {k: _unflatten(v, depth + 1, len(node) <= 2) for k, v in node.items()}
    return node


class Item:
    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        self.name = name
        self.shelf = shelf
        self.qty = qty
        self.musts = musts
        self.cap: float | None = None  # the most one unit may cost, when the request limits this product alone
        self.told: list[str] = []
        self.dropped: list[str] = []
        self.free: list[str] = []


class Kyo:
    def __init__(self, problem: dict[str, Any]):
        environment = problem["environment"]
        self.binding = dict(environment["binding"])
        self.view = environment["policy_view"]
        self.request = str(self.view.get("query") or "")
        self.tools = [t for t in self.view.get("tools") or [] if isinstance(t, dict) and isinstance(t.get("function"), dict) and isinstance(t["function"].get("name"), str)]
        self.schemas = {t["function"]["name"]: t["function"].get("parameters") if isinstance(t["function"].get("parameters"), dict) else {"type": "object", "properties": {}} for t in self.tools}
        steps = _count(self.view.get("max_steps"))
        if steps is None and isinstance(self.view.get("max_steps"), float):
            steps = int(self.view["max_steps"])
        self.max_steps = steps if steps and steps > 0 else 30
        self.t0 = time.monotonic()
        self.loop_cap = LOOP_CALLS
        self.call_cap = ALL_CALLS
        self.join_failed = False
        self.out_of_time = False
        self.cart_shows_lines = False
        self.count_key: str | None = None
        self.msg_refused = False
        self.topup: set[str] = set()
        self.ref_rules: dict[str, str] = {}
        self.asked_labels: list[tuple[int, str]] = []
        self.list_named: dict[int, list[str]] = {}
        self.list_places: dict[tuple[int, frozenset[str]], list[int]] = {}
        self.last_reply: dict[int, str] = {}     # item number -> "need" | "free" (no preference) | "none" (nothing answered)
        self.key_values: dict[tuple[str, str], set[str]] = {}   # (category, key) -> every value the read listings show
        self.focus: int | None = None
        self.main_item: int | None = None
        self.story_item: int | None = None   # the product the request's story is about (asked first)
        self.query_log: dict[str, list[tuple[list[str], int]]] = {}
        self.read_votes: dict[int, int] = {}
        self.probed = False
        self.last_query: tuple[str, dict[str, Any], str] | None = None
        self.last_words: list[str] = []
        self.key_distinct: dict[tuple[str, str], int] = {}
        self.step = 0
        self.finished = bool(self.view.get("finished"))
        self.broke = False
        self.no_credit = False
        self.waited = 0
        self.misses = 0
        self.cost = 0.0
        self.calls = 0
        self.loop_calls = 0
        self.trace: list[dict[str, Any]] = []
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
        self.cart_said = ""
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
        self.id_key: str | None = None
        self.facts_from: dict[str, bool] = {}
        self.queued: list[str] = []
        self.buys = 0
        self.refusals = 0
        self.recent: list[str] = []
        self.chat: list[dict[str, Any]] = []
        self.opened: set[str] = set()
        self.refs: list[tuple[int, str]] = []
        self.ref_values: dict[str, str] = {}
        self.trails = 0
        self.trail_blocks = 0
        self.compare_ok = 0
        self.compare_bad = 0
        self.tool_keys: dict[str, set[str]] = {}
        self.view_keys: dict[str, tuple[int, set[str]]] = {}
        self.read_cache: dict[str, tuple[int, int, str]] = {}
        self.pages_read = 0
        self.mode_votes: dict[str, int] = {}     # "any" / "all": what a query's added words did to its hit count
        self.mode_pair: dict[str, tuple[str, int, str, int]] = {}   # vote -> (shorter query, its hits, longer query, its hits)
        self.fit_list: list[str] | None = None
        self.fit_done: set[str] = set()
        self.fit_for: list[tuple[str, str]] = []
        self.fit_held: set[str] = set()
        self.shapes: dict[str, dict[str, Any] | None] = {}
        self.price_key: str | None = None
        self.stock_key: str | None = None
        self.cheaper_marks: set[str] = set()
        self.wider_held = False
        self.paged_obs: list[Any] = []

    # ---------- plumbing ----------
    def left(self) -> int:
        return self.max_steps - self.step

    def time_left(self) -> float:
        """Seconds of Kyo's own budget still left (the network stops a task at 300 s, finished or not)."""
        return DEADLINE - (time.monotonic() - self.t0)

    def checker(self) -> list[str]:
        """Models for a late check (cart check, decline review, sold-out swap, requirement unmixing): the heavy model
        first, the light one first once this task's spend passes SPEND_LIGHT (one run key pays for every task)."""
        return [HEAVY, LIGHT] if self.cost < SPEND_LIGHT else [LIGHT, HEAVY]

    def set_caps(self) -> None:
        """Model turns and calls grow with the task's step cap (long orders have more steps); the clock and the spend
        stop still bound them."""
        self.loop_cap = max(LOOP_CALLS, min(110, self.max_steps))
        self.call_cap = max(ALL_CALLS, self.loop_cap + 25)

    def rearm(self) -> None:
        """A change (new budget, requirement added or dropped, a refused finish) re-opens the one-shot checks: the
        decline review, the search-more push, the late hold and the cheapest widening run again on the new task."""
        self.audited = False
        self.pushed = False
        self.refuse_blocks = 0
        self.late_held = False
        self.wider_held = False

    def msgs_free(self) -> int:
        """Messages the interviewer may send: the ones the request's steps at the order or the ending take stay back."""
        return self.msg_limit - self.msg_used - max(0, self.reserve - self.gate_msgs)

    def cart_mark(self) -> str:
        return _dump(sorted(self.cart_lines.items()))

    def page_tools(self) -> set[str]:
        """Tools that show a listing's page: the offer view when the store has one apart from the attributes view
        (an attributes list alone is not the page), else the single-listing view; and the side-by-side view."""
        page = self.roles.get("offer") or self.roles.get("open")
        return {t for t in (page, self.roles.get("compare")) if t}

    def facts_tool(self) -> str | None:
        """The single-listing tool that shows attributes: one that has shown them, else the brief's attributes view, else
        (that view showed none) another single-listing tool not yet seen to show none."""
        known = next((t for t, ok in self.facts_from.items() if ok and self.single_target(t)), None)
        if known:
            return known
        tool = self.roles.get("open")
        if tool and self.facts_from.get(tool) is not False and self.single_target(tool):
            return tool
        busy = {self.roles.get(job) for job in ("search", "cart", "cart_view", "buy", "refuse", "ask", "compare")}
        return next((t for t in self.schemas if t != tool and t not in busy and self.single_target(t) and self.facts_from.get(t) is not False), None)

    def view_facts(self, tool: str, ident: str, seen: Any) -> None:
        """A single-listing view whose reply is not a record the reader knows (a page written as text): it shows
        attributes when the listing now has a record with an attribute block; two pages that named their listing and
        showed none mark the view as one without attributes (facts_tool then moves on)."""
        if self.facts_from.get(tool) is True or str(ident) not in _dump(seen):
            return
        if _fact_block(self.full.get(ident) or {}):
            self.facts_from[tool] = True
            return
        misses = self.__dict__.setdefault("view_misses", {})
        misses[tool] = misses.get(tool, 0) + 1
        if misses[tool] >= 2:
            self.facts_from[tool] = False
            self.trace.append({"kind": "view_without_facts", "tool": tool, "next": self.facts_tool()})

    def compare_facts(self) -> bool | None:
        """Whether the side-by-side view shows attributes: True or False once seen, None before."""
        return self.facts_from.get(self.roles.get("compare") or "")

    def compare_bare(self) -> bool:
        """The side-by-side view is no way to read attributes: it showed none, or, not tried yet, the store has a separate
        attributes view (one that showed them, or one apart from the offer view)."""
        seen = self.compare_facts()
        return seen is False or (seen is None and (self.facts_from.get(self.facts_tool() or "") is True or bool(self.roles.get("offer"))))

    def gate_due(self, stage: str) -> bool:
        # steps due at this stage that the gate has not passed for the cart as it is now
        return any(p["when"] == stage for p in self.process) and (stage, self.cart_mark() + f"#{self.version}") not in self.gate_ok

    def tail(self) -> int:
        """Steps kept for the finish: the checkout, and one more while a step due at the order needs a message."""
        talk = any(p["when"] == "order" and p["messages"] > 0 for p in self.process)
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due("order") else 1

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= self.call_cap or self.cost >= SPEND_STOP:
                return None
            if self.time_left() < LAST_CALL:
                self.out_of_time = True
                return None
            self.calls += 1
            tries = 0
            while True:
                message, status = self.call_model(model, messages, max_tokens, tools)
                if message is not None:
                    return message
                # no credit, rate limits, timeouts and server errors pass: wait and send the same call again
                passing = status is None or status in (402, 408, 425, 429) or (isinstance(status, int) and status >= 500)
                # a timeout already took the client's 50 s: it is sent once more at most
                if not passing or tries >= (1 if status in (None, 408) else len(WAITS)) or self.waited + WAITS[tries] > WAIT_TOTAL:
                    break
                if self.time_left() - WAITS[tries] < LAST_CALL:
                    self.out_of_time = True
                    break
                pause = WAITS[tries] * (0.8 + 0.4 * random.random())
                self.waited += WAITS[tries]
                tries += 1
                time.sleep(pause)
            if status == 402:
                self.no_credit = True
                return None
        return None

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None,
                   resent: bool = False) -> tuple[dict[str, Any] | None, Any]:
        """One inference call: the reply message, or None and the failure's status (0 for a reply without content)."""
        sent = messages
        if model.startswith("anthropic/") and len(messages) > 1:
            sent = [dict(m) for m in messages]
            marks = [0] + ([len(sent) - 1] if len(sent) > 1 else [])
            for index in marks:
                content = sent[index].get("content")
                if isinstance(content, str) and content:
                    sent[index]["content"] = [{"type": "text", "text": content, "cache_control": {"type": "ephemeral"}}]
        body: dict[str, Any] = {"model": model, "messages": sent, "max_tokens": max_tokens, "temperature": 0}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        try:
            # a call never waits past the point where the finish still has room (a slow reply late in the task cost the episode)
            _llm.timeout = max(8.0, min(50.0, self.time_left() - LAST_CALL + 15.0))
        except Exception:
            pass
        result = _llm.post_verbose("/inference/chat/completions", body)
        data = result.data
        if isinstance(data, dict) and data.get("choices"):
            usage = data.get("usage") or {}
            if isinstance(usage.get("cost"), (int, float)):
                self.cost += float(usage["cost"])
            message = data["choices"][0].get("message") or {}
            if message.get("content") or message.get("tool_calls"):
                return message, 200
            # the model's own reasoning can use the whole output allowance and leave no answer: the same call goes once
            # more with room for both (only the tokens generated are billed)
            used = usage.get("completion_tokens")
            cut = data["choices"][0].get("finish_reason") == "length" or (isinstance(used, (int, float)) and used >= max_tokens)
            self.trace.append({"kind": "llm_fail", "model": model, "status": 0, "cut": bool(cut)})
            if cut and not resent and max_tokens < ROOMY_CAP and self.time_left() > LAST_CALL + 25 and self.cost < SPEND_STOP:
                return self.call_model(model, messages, min(ROOMY_CAP, max(2 * max_tokens, 6000)), tools, True)
            return None, 0
        error = result.error or {}
        status = error.get("status")
        if isinstance(data, dict) and isinstance(data.get("error"), dict):
            # an error carried inside a 200 reply, with the provider's own code
            status = _count(data["error"].get("code"))
            error = {"body": data["error"].get("message")}
        self.trace.append({"kind": "llm_fail", "model": model, "status": status, "body": str(error.get("body") or "")[:200]})
        return None, status

    def ask_json(self, prompt: str, models: list[str], max_tokens: int = 1800) -> dict[str, Any] | None:
        for model in models:
            message = self.think([{"role": "user", "content": prompt}], [model], max_tokens)
            got = _json_obj((message or {}).get("content"))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= self.call_cap or self.out_of_time or self.cost >= SPEND_STOP:
                return None
        return None

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        payload = dict(self.binding)
        payload["step"] = self.step + 1
        payload["action"] = {"name": name, "args": args}
        for _ in range(4):
            result = _env.post_verbose("/environment/call", payload)
            if isinstance(result.data, dict):
                data = result.data
                self.step = data["step"] if isinstance(data.get("step"), int) else self.step + 1
                if data.get("finished"):
                    self.finished = True
                if "observation" in data:
                    data = dict(data, observation=_unflatten(data["observation"]))
                seen = data.get("observation")
                try:
                    self.learn_search(name, args, seen)
                except Exception as exc:
                    self.trace.append({"kind": "learn_search_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
                if name in self.page_tools() and not (isinstance(seen, dict) and seen.get("error")):
                    # listings whose full page the agent has opened (a search row is not that)
                    for value in args.values():
                        self.opened.update(v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str))
                return data
            error = result.error or {}
            status = error.get("status")
            body = str(error.get("body") or "")
            self.trace.append({"kind": "env_fail", "status": status, "body": body[:200]})
            if status == 409:
                low = body.lower()
                if "finish" in low or "quarantin" in low or "finaliz" in low:
                    self.finished = True
                    return None
                found = re.search(r"expected (\d+)", body)
                if found:
                    self.step = int(found.group(1)) - 1
                    payload["step"] = self.step + 1
                    continue
                if "reuse" in low or "different action" in low:
                    self.step += 1
                    payload["step"] = self.step + 1
                    continue
                return None
            if status in (400, 401, 402, 403, 404, 422):
                if status == 402:
                    self.broke = True
                return None
        return None

    # ---------- reading the request ----------
    def read_request(self) -> None:
        lines = []
        for tool in self.tools:
            fn = tool["function"]
            lines.append(f"- {fn['name']}: {fn.get('description', '')} | parameters: {_dump(fn.get('parameters') or {})}")
        prompt = BRIEF + "\nTOOLS:\n" + "\n".join(lines) + "\n\nREQUEST:\n" + self.request
        if self.view.get("opening") is not None:
            prompt += "\n\nOPENING NOTE FROM THE STORE:\n" + _dump(_clip(self.view.get("opening"), 1500))
        # the light model reads the request; the heavy one only when that reading names no item or no tool for a job
        # room for the light model's thinking: a reply cut at its limit sent a tenth of race 6's briefs to the heavy one
        brief = self.ask_json(prompt, [LIGHT], 4000) or {}
        if not self.no_credit and (not _items(brief.get("items")) or not isinstance(brief.get("roles"), dict) or not brief["roles"].get("buy")):
            brief = self.ask_json(prompt, [HEAVY, LIGHT], 2500) or brief
        self.brief = brief
        roles = brief.get("roles") if isinstance(brief.get("roles"), dict) else {}
        self.roles = {k: v for k, v in roles.items() if isinstance(v, str) and v in self.schemas}
        for key in ("buy_args", "refuse_args"):
            if not isinstance(brief.get(key), dict):
                brief[key] = {}
        buy, refuse = self.roles.get("buy"), self.roles.get("refuse")
        if buy and buy == refuse and (not brief["buy_args"] or not brief["refuse_args"] or brief["buy_args"] == brief["refuse_args"]):
            ask = (f"The store tool {buy} both checks out and ends without a purchase, depending on its arguments. Its schema: "
                   + _dump(self.schemas.get(buy)) + "\nReturn ONE JSON object and nothing else: {\"buy_args\": the fixed arguments that check out, \"refuse_args\": the fixed arguments that end without a purchase} (only the arguments that choose the mode).")
            fixed = self.ask_json(ask, [LIGHT, HEAVY], 600) or {}
            if isinstance(fixed.get("buy_args"), dict) and isinstance(fixed.get("refuse_args"), dict) and fixed["buy_args"] != fixed["refuse_args"]:
                brief["buy_args"], brief["refuse_args"] = fixed["buy_args"], fixed["refuse_args"]
        for entry in _items(brief.get("items")):
            if not isinstance(entry, dict):
                continue
            quantity = _count(entry.get("quantity"))
            count = quantity if quantity and quantity > 0 else 1
            musts = [str(m) for m in _items(entry.get("musts")) if m]
            self.items.append(Item(str(entry.get("name") or "the product"), str(entry.get("shelf") or ""), count, musts))
        if not self.items:
            self.items = [Item("the requested product", "", 1, [])]
        for entry in _items(brief.get("price_caps")):
            number = _count(entry.get("item")) if isinstance(entry, dict) else None
            most = entry.get("most") if isinstance(entry, dict) else None
            if isinstance(most, str) and re.fullmatch(r"\s*\d+(\.\d+)?\s*", most):
                most = float(most)
            if number and 1 <= number <= len(self.items) and isinstance(most, (int, float)) and not isinstance(most, bool) and most > 0:
                self.items[number - 1].cap = most
        for lookup in _items(brief.get("lookups")):
            text = str(lookup).strip()
            if not any(text in item.musts for item in self.items):
                # the lookup copied loosely: the must on the same property stands for it
                key = _words(text.split(":")[0])
                text = next((m for item in self.items for m in item.musts if _words(m.split(":")[0]) == key), text)
            number = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 1)
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))
        self.unmix()
        self.ground_musts()
        main = _count(brief.get("main_item"))
        self.main_item = main if len(self.items) > 1 and main and 1 <= main <= len(self.items) else None
        told = _count(brief.get("story_item"))
        self.story_item = told if len(self.items) > 1 and told and 1 <= told <= len(self.items) else None
        budget = brief.get("budget")
        if isinstance(budget, str) and re.fullmatch(r"\s*\d+(\.\d+)?\s*", budget):
            budget = float(budget)
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0:
            self.budget = budget
        limit = _count(brief.get("messages"))
        if limit is not None and limit >= 0:
            self.msg_limit = limit
        elif self.roles.get("ask"):
            self.msg_limit = 3
        steps = _count(brief.get("steps"))
        if steps is not None and 10 <= steps < self.max_steps:
            self.max_steps = steps
        for entry in _items(brief.get("process")):
            if isinstance(entry, dict) and str(entry.get("step") or "").strip():
                when = str(entry.get("when") or "").strip().lower()
                self.process.append({"step": str(entry["step"]).strip(), "when": when if when in ("choose", "order", "end") else "order",
                                     "messages": max(0, _count(entry.get("messages")) or 0)})
        if self.roles.get("ask"):
            # the messages the steps at the order and the ending take, one at least for each of the two that needs any
            talk = [p["messages"] for p in self.process if p["when"] in ("order", "end") and p["messages"]]
            self.reserve = min(max(talk), self.msg_limit) if talk else 0

    def ground_musts(self) -> None:
        """Each must of the reading is held against the request: its value words (three letters or more, or with a digit)
        should mostly stand in the request's sentences that name its item (with one item, or an item no sentence names, in
        the whole request). Musts that fail go to one model call (GROUNDS); the ones it does not keep are dropped. Musts
        that point at another listing stay as read. (Race 17 reader runs gave one item a fit line the request gives four
        other items, and wrote stock as a must; a must like that fails every right listing of the item.)"""
        pointing = {need for _, need in self.refs}
        plain = lambda text: " " + " ".join(re.findall(r"[a-z0-9]+", text.lower())) + " "  # noqa: E731
        whole = plain(self.request)
        doubtful: list[tuple[int, str]] = []
        for number, item in enumerate(self.items, 1):
            home = (self.item_lines(item) if len(self.items) > 1 else "") or whole
            for must in item.musts:
                if must in pointing:
                    continue
                words = [w for w in re.findall(r"[a-z0-9]+", must.split(":", 1)[-1].lower()) if len(w) >= 3 or re.search(r"\d", w)]
                if not words:
                    continue
                held = sum(1 for w in words if f" {w} " in home or f" {w.rstrip('s')} " in home or f" {w}s " in home)
                if held * 2 < len(words):
                    doubtful.append((number, must))
        if not doubtful:
            return
        doubtful = doubtful[:10]
        lines = "\n".join(f"{k}. {self.items[n - 1].name}: {must}" for k, (n, must) in enumerate(doubtful, 1))
        got = self.ask_json(GROUNDS + "\n\nREQUEST:\n" + self.request + "\n\nREQUIREMENTS:\n" + lines, [HEAVY, LIGHT], 400)
        kept = got.get("keep") if isinstance(got, dict) else None
        if not isinstance(kept, list):
            self.trace.append({"kind": "ground_musts", "doubtful": doubtful, "dropped": None})
            return
        keep = {_count(x) for x in kept}
        dropped = [(n, must) for k, (n, must) in enumerate(doubtful, 1) if k not in keep]
        for n, must in dropped:
            self.items[n - 1].musts.remove(must)
        self.trace.append({"kind": "ground_musts", "doubtful": doubtful, "dropped": dropped})

    def unmix(self) -> None:
        """Musts that only describe the listing a lookup points at (read as musts of the product) move into that lookup."""
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            rest = [m for m in item.musts if m not in pointers]
            if not pointers or not rest:
                continue
            prompt = (UNMIX + "\n\nREQUEST:\n" + self.request + f"\n\nPRODUCT: {item.name}\nREQUIREMENTS POINTING AT ANOTHER LISTING:\n"
                      + "\n".join(pointers) + "\nOTHER REQUIREMENTS:\n" + "\n".join(rest))
            got = self.ask_json(prompt, self.checker(), 500) or {}
            moved = [m for m in rest if m in [str(x).strip() for x in _items(got.get("describe_other"))]]
            if not moved:
                continue
            item.musts = [m for m in item.musts if m not in moved]
            joined = pointers[0] + " (that listing: " + "; ".join(moved) + ")"
            item.musts = [joined if m == pointers[0] else m for m in item.musts]
            self.refs = [(n, joined if (n, need) == (number, pointers[0]) else need) for n, need in self.refs]
            self.trace.append({"kind": "unmix", "item": number, "moved": moved})

    def ledger(self) -> str:
        parts = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            needs = [m + (f" (value on the page it points at: {self.ref_values[m]}" + (f"; a rule stated on that page gives: {self.ref_rules[m]}" if m in self.ref_rules else "") + ")" if m in self.ref_values else "")
                     + (" [from the shopper's answer]" if m in item.told and m not in item.musts else "") for m in item.musts + item.told if m not in item.dropped]
            head = f"item {number}: {item.name}" if many else f"item: {item.name}"
            if item.shelf:
                head += f" (store label: {item.shelf})"
            head += f", quantity {item.qty}"
            if item.cap is not None:
                head += f", each unit priced at most {item.cap:g} {self.brief.get('budget_unit') or ''}".rstrip()
            text = head + "; requirements: " + ("; ".join(needs) if needs else "none beyond the kind of product")
            if item.free:
                text += "; shopper does not mind: " + ", ".join(item.free)
            parts.append(text)
        brief = self.brief
        if self.budget is not None:
            scope = "for each item" if brief.get("budget_scope") == "each" else "in total"
            parts.append(f"budget: at most {self.budget} {brief.get('budget_unit') or ''} {scope}".replace("  ", " "))
        pick = brief.get("pick")
        if pick == "cheapest":
            parts.append("pick: the cheapest listing that fits (lowest price)")
        elif pick in ("most", "least"):
            parts.append(f"pick: the {pick} {brief.get('pick_measure') or ''} among fitting listings".replace("  ", " "))
        else:
            parts.append("pick: any listing that fits everything")
        if brief.get("in_stock_only", True) is not False:
            parts.append("in stock only")
        for wish in _items(brief.get("wishes")):
            parts.append(f"wish (tie-breaker only): {wish}")
        for rule in _items(brief.get("rules")):
            parts.append(f"rule from the request: {rule}")
        if brief.get("quiet_decline") is True:
            parts.append("if nothing fits: end without naming or suggesting any listing")
        for entry in self.process:
            when = {"choose": "before choosing", "order": "at the order (Kyo does it when you check out)", "end": "at an ending without a purchase (Kyo does it then)"}[entry["when"]]
            parts.append(f"step the request asks for, {when}: {entry['step']}")
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.roles.get("offer")):
            bare = sorted(t for t in self.page_tools() | {self.roles.get("offer") or ""} if t and self.facts_from.get(t) is False)
            pages = sorted(t for t in self.page_tools() if t != facts)
            parts.append(f"listing attributes come from {facts}" + (f"; {', '.join(bare)} show none" if bare else "")
                         + (f"; a listing's page (what a chain of pages or a page check means) is shown by {' or '.join(pages)}" if pages else ""))
        return "\n".join("- " + p for p in parts)

    def learn_search(self, name: str, args: dict[str, Any], seen: Any) -> None:
        """How many leading words of a query this store reads, from its own hit counts: two queries with the same other
        arguments that share their first words, differ later and report the same count show the later words went unread."""
        if not isinstance(seen, dict) or not isinstance(args, dict):
            return
        if name != self.roles.get("search"):
            # another tool that lists listings by free words (a store with one tool for a category and another for
            # words): its words field becomes the template the value searches copy, nothing else is learned from it
            others = {self.roles.get(r) for r in ("open", "offer", "compare", "cart", "cart_view", "buy", "refuse", "ask")}
            if name in others or len(self.records_in(seen)) < 2:
                return
            shape = self.read_shape(name, seen)
            # (its rows' order and page size too: the narrowing after the questions searches with this tool; race 22's
            # word search was such a tool, its reach unknown without it)
            self.learn_order(name, args, seen, shape)
            paging = shape.get("next_arg") if shape else None
            key = self.query_key(name, args, paging, seen)
            if key and not args.get(paging):
                required = set((self.schemas.get(name) or {}).get("required") or [])
                self.word_search = (name, {k: v for k, v in args.items() if k in required and k not in (key, paging)}, key)
            return
        self.__dict__.setdefault("search_log", []).append((dict(args), seen))
        shape = self.read_shape(name, seen)
        self.learn_order(name, args, seen, shape)
        count = seen.get(shape["count"]) if shape and shape.get("count") else None
        if isinstance(count, bool) or not isinstance(count, int) or count < 3:
            return
        paging = shape.get("next_arg")
        key = self.query_key(name, args, paging, seen)
        if not key:
            return
        words = _words(args[key]).split()
        self.last_words = words
        if len(args[key].split()) >= 3 and not args.get(paging):
            self.last_query = (name, dict(args), key)
        required = set((self.schemas.get(name) or {}).get("required") or [])
        if not args.get(paging):
            # the keyword search a value search copies: its required arguments and its words field (race 19-21 logs: a search
            # of the told values right after the questions first showed a fifth to a third of the lines bought)
            self.word_search = (name, {k: v for k, v in args.items() if k in required and k not in (key, paging)}, key)
        rest = _dump({k: v for k, v in args.items() if k not in (key, paging)})
        log = self.query_log.setdefault(rest, [])
        shown_rows = self.__dict__.setdefault("query_rows", {})
        rows_now = [i for i, _ in self.records_in(seen)]
        top = max([h for entries in self.query_log.values() for _, h in entries] + [count])
        for other, hits in log:
            shared = 0
            while shared < min(len(words), len(other)) and words[shared] == other[shared]:
                shared += 1
            pair = (shared, frozenset((tuple(words), tuple(other))))
            voted = self.__dict__.setdefault("depth_pairs", set())
            if other != words and shared >= 1 and hits == count and max(len(words), len(other)) > shared and pair not in voted \
                    and self.unread_shown(words, other, shared, count, top, rows_now + shown_rows.get((rest, tuple(other)), [])):
                # (each pair of queries once: a repeated search is no second sign)
                voted.add(pair)
                self.read_votes[shared] = self.read_votes.get(shared, 0) + 1
            # one query's words all inside another's: more matches for the longer one = the search takes any word,
            # fewer = it needs every word
            mine, theirs = set(words), set(other)
            if mine != theirs and (mine < theirs or theirs < mine) and hits != count:
                wider = (len(mine) > len(theirs)) == (count > hits)
                vote = "any" if wider else "all"
                self.mode_votes[vote] = self.mode_votes.get(vote, 0) + 1
                short, long_ = ((words, count), (other, hits)) if len(mine) < len(theirs) else ((other, hits), (words, count))
                self.mode_pair[vote] = (" ".join(short[0]), short[1], " ".join(long_[0]), long_[1])
        log.append((words, count))
        shown_rows[(rest, tuple(words))] = rows_now

    def unread_shown(self, a: list[str], b: list[str], shared: int, count: int, top: int, rows: list[str]) -> bool:
        """Whether two queries alike in their first `shared` words that report one count show the store left the later
        words unread. Only when those words would have changed the count had it read them: the count is below the
        largest any search reported (a store's cap repeats), the later words are no plural or stem of the words before
        them ('device' / 'devices'), and some shown row lacks a later word (a word every match holds changes no count).
        (Races 22-26 stores read six words, yet the old test claimed two or three in 26 of 164 simulated episodes, and
        the status then told the model to write two-word queries: 38% passed vs 46-51%.)"""
        if count >= 100 and count % 100 == 0:
            # a round count is what a store's cap looks like (races 22-26: 200, 500, 1000): two queries reporting it say
            # nothing of unread words
            return False
        if count >= top and (self.word_mode() == "any"
                             or len({w[0] for entries in self.query_log.values() for w, h in entries if h == count and w} | {a[0], b[0]}) >= 2):
            # the largest count, in a store taking any word or reported for queries of different first words too: the
            # store's cap (race 25: 500), not a reading depth
            return False
        short = a if len(a) <= len(b) else b
        later = [w for w in a[shared:] + b[shared:] if not (w in a[shared:] and w in b[shared:])]
        if not later or _stem(" ".join(later)) <= _stem(" ".join(short)):
            return False
        # a shared word and a later word of one required value go together on every listing holding it ('healthier' and
        # 'healthier choice' match the same listings): no sign of a word left unread
        first, rest = _stem(" ".join(a[:shared])), _stem(" ".join(later))
        for item in self.items:
            for need in item.musts + item.told:
                held = _stem(need.split(":", 1)[-1])
                if held & first and held & rest:
                    return False
        texts = [" " + re.sub(r"[^a-z0-9]+", " ", _dump(self.rows.get(i) or {}).lower()) + " " for i in rows]
        stems = [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in later]
        if texts and all(all(re.search(r" " + re.escape(s), t) for s in stems) for t in texts):
            return False
        return True

    def value_word(self, value: str, item: Item) -> str:
        """A required value's most distinctive word for a store that takes any word: its longest word that is neither a
        word of the item's name nor shorter than three letters (the value itself when none is left)."""
        own = set(_words(item.name).split())
        words = [w for w in _words(value).split() if len(w) >= 3 and w not in own]
        return max(words, key=len) if words else value

    def learn_order(self, name: str, args: dict[str, Any], seen: Any, shape: dict[str, Any] | None) -> None:
        """How this store orders a search's matches and how many rows a page holds: a result of three or more rows in
        listing-id order votes 'id', any other order 'other'; the most rows one reply showed is the page size, and the
        next-page value a first page gave tells page numbers from row offsets."""
        ids = [i for i, _ in self.records_in(seen)]
        if len(ids) >= 3:
            votes = self.__dict__.setdefault("order_votes", {})
            vote = "id" if all(a < b for a, b in zip(ids, ids[1:])) else "other"
            votes[vote] = votes.get(vote, 0) + 1
        sizes = self.__dict__.setdefault("page_rows", {})
        sizes[name] = max(sizes.get(name, 0), len(ids))
        param = shape.get("next_arg") if shape else None
        value = seen.get(shape["next"]) if shape and shape.get("next") and isinstance(seen, dict) else None
        if param and args.get(param) in (None, "", 0, 1) and isinstance(value, int) and not isinstance(value, bool):
            self.__dict__.setdefault("first_next", {})[name] = value
        # a later page that offers no next page while the reported matches go on shows how far the pages reach
        off = args.get(param) if param else None
        first = (self.__dict__.get("first_next") or {}).get(name)
        if isinstance(off, int) and not isinstance(off, bool) and off > 1 and value is None and ids and isinstance(first, int):
            n = self.count_in(name, seen)
            size = sizes.get(name) or len(ids)
            seen_reach = off + len(ids) if first == size else off * size if first == 2 else None
            if isinstance(n, int) and seen_reach and n > seen_reach:
                self.__dict__.setdefault("reach_seen", {})[name] = seen_reach

    def id_sorted(self) -> bool | None:
        """True when the store lists every search's matches in listing-id order (two results of three rows or more, none
        in another order), False when results came in another order, None until the searches show it."""
        votes = self.__dict__.get("order_votes") or {}
        ids, other = votes.get("id", 0), votes.get("other", 0)
        if other >= 2 or (other and ids <= 2):
            return False
        return True if ids >= 2 and not other else None

    def reach(self, name: str) -> int | None:
        """How many of a search's matches its pages can show: rows a page times the pages its paging parameter's maximum
        allows (a page number, or a row offset when the first page's next value was its row count); None when unknown."""
        shape = self.shapes.get(name) or {}
        param = shape.get("next_arg")
        size = (self.__dict__.get("page_rows") or {}).get(name) or 0
        spec = ((self.schemas.get(name) or {}).get("properties") or {}).get(param) if param else None
        top = spec.get("maximum") if isinstance(spec, dict) else None
        if size < 1 or isinstance(top, bool) or not isinstance(top, (int, float)):
            return (self.__dict__.get("reach_seen") or {}).get(name)
        low = spec.get("minimum")
        low = int(low) if isinstance(low, (int, float)) and not isinstance(low, bool) else 0
        first = (self.__dict__.get("first_next") or {}).get(name)
        if isinstance(first, int) and size > 1 and first == low + size:
            return ((int(top) - low) // size + 1) * size
        if isinstance(first, int) and first == max(low, 1) + 1:
            return (int(top) - max(low, 1) + 1) * size
        return None

    def count_in(self, name: str, observation: Any) -> int | None:
        """The match count a search result reports, by the tool's named result shape."""
        shape = self.shapes.get(name) or {}
        n = observation.get(shape["count"]) if isinstance(observation, dict) and shape.get("count") else None
        return n if isinstance(n, int) and not isinstance(n, bool) else None

    def listing_spelling(self, value: str, item: Item) -> str:
        """A required value as this store's listings write it: an attribute value of a read listing of the item's kind
        that equals it letter for letter once spaces and marks are dropped ('100-240v' as '100-240 v', '12 v' as '12v');
        the value itself otherwise (a word the store splits differently matches nothing)."""
        flat = re.sub(r"[^a-z0-9]", "", value.lower())
        if not flat:
            return value
        cat_key = self.category_key()
        other = None
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record or (cat_key and self.label_fit(str(record.get(cat_key) or (self.rows.get(ident) or {}).get(cat_key) or ""), item) < 2):
                continue
            for v in (_fact_block(record) or {}).values():
                if not isinstance(v, str):
                    continue
                if v.strip().lower() == value.strip().lower():
                    # a listing writes it just so: the value's own spelling is one of the store's (one listing's '12 V'
                    # beside the others' '12v' made a query of '12' that matched none of them)
                    return value
                if other is None and re.sub(r"[^a-z0-9]", "", v.lower()) == flat:
                    other = v.strip()
        return other or value

    def listing_writes(self, value: str, item: Item) -> bool:
        """A read listing of the item's kind holds this value as one of its attribute values, word for word."""
        flat = re.sub(r"[^a-z0-9]", "", value.lower())
        if not flat:
            return False
        cat_key = self.category_key()
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record or (cat_key and self.label_fit(str(record.get(cat_key) or (self.rows.get(ident) or {}).get(cat_key) or ""), item) < 2):
                continue
            if any(isinstance(v, str) and re.sub(r"[^a-z0-9]", "", v.lower()) == flat for v in (_fact_block(record) or {}).values()):
                return True
        return False

    def kind_label(self, item: Item) -> str:
        """The item's kind as the store's rows name it: the category label of the read rows that fits the item best (its
        last part when the label is a path), else the item's shelf or name."""
        cat_key = self.category_key()
        best, label = 1, ""
        if cat_key:
            for ident in self.seen_order:
                text = str((self.rows.get(ident) or {}).get(cat_key) or "")
                fit = self.label_fit(text, item) if text else 0
                if fit > best:
                    best, label = fit, text
        if label:
            return re.split(r"\s*(?:>|/|\|)\s*", label)[-1]
        return item.shelf or item.name

    def narrow_search(self, name: str, base: dict[str, Any], key: str, item: Item, told: list[str], stated: list[str],
                      budget: int) -> tuple[list[Any], int, str, int | None]:
        """A store whose keyword search needs every word: one query of the told values, then the stated ones, then the
        words of the item's kind, each as the store's listings write it, within the words the store reads (a value that
        does not fit is left out whole: half a value matches other listings). A query with no match drops its last value,
        then the kind (a word the wanted listing may lack); once the count fits the rows the pages reach, every page is
        read. (Races 22 and 26: matches come in listing-id order and the pages reach the first 12 or 21, so a broad query
        never shows a later listing; failed episodes spent 19 searches on average, 60% of them broader than the reach.)
        Returns (observations, steps used, the last query, its count)."""
        depth = self.read_words() or QUERY_WORDS
        own = list(told + stated)
        groups = [self.listing_spelling(v, item) for v in own]
        respelled = groups != own
        kind = self.kind_label(item)
        seen: list[Any] = []
        used, query, count, tries = 0, "", None, 0
        while groups and tries < NARROW_TRIES and used < budget and not self.finished:
            words: list[str] = []
            for part in groups + ([kind] if kind else []):
                # ('or' / 'and' joining the parts of a kind's name are no word a listing holds)
                more = [w for w in _read_words(part) if w not in words and not (part == kind and w in ("or", "and"))]
                if words and len(words) + len(more) > depth:
                    continue
                words += more[:depth]
            if not words:
                break
            query = " ".join(words)
            pages, spent = self.read_search(name, base, key, query, budget - used, every=True)
            used += spent
            tries += 1
            seen += pages
            count = self.count_in(name, pages[0]) if pages else None
            # no match: a value's spelling is the likelier fault than the kind's words (dropping the kind left queries
            # such as '12' or '500 999' with hundreds of matches): the request's own spellings first, then the last value
            if count == 0 and respelled:
                groups, respelled = own[:len(groups)], False
                continue
            if count == 0 and len(groups) > 1:
                groups = groups[:-1]
                own = own[:len(groups)]
                continue
            break
        return seen, used, query, count

    def order_note(self) -> str:
        """The status line on the store's match order: matches in listing-id order with pages reaching only the first N."""
        name = self.roles.get("search")
        if not name or self.id_sorted() is not True:
            return ""
        reach = self.reach(name)
        size = (self.__dict__.get("page_rows") or {}).get(name)
        if not reach or not size:
            return ""
        if self.word_mode() == "any":
            return (f"\n[search] Matches come in listing-id order and the pages reach only the first {reach} ({size} a page): a later match "
                    "never shows, so the fewer matches a search has the better.")
        return (f"\n[search] Matches come in listing-id order and the pages reach only the first {reach} ({size} a page): in a search with "
                f"more matches the rest never show. Add required values (as the listings write them) until its count is at most {reach}, "
                "then read every page; a search with no match holds a word the wanted listing lacks.")

    def word_counts(self) -> dict[str, int]:
        """Hit counts of the one-word keyword searches run so far."""
        out: dict[str, int] = {}
        for log in self.query_log.values():
            for words, hits in log:
                if len(words) == 1:
                    out[words[0]] = hits
        return out

    def value_marks(self, ident: str, marks: list[str]) -> int:
        """How many of the required values' distinctive words a row's own text shows (a word's stem as a word start)."""
        text = " " + re.sub(r"[^a-z0-9]+", " ", _dump(self.rows.get(ident) or {}).lower()) + " "
        return sum(1 for w in dict.fromkeys(marks) if w and re.search(r" " + re.escape(w[:max(4, len(w) - 2)]), text))

    def read_search(self, name: str, base: dict[str, Any], key: str, query: str, budget: int, every: bool = False) -> tuple[list[Any], int]:
        """One keyword search and, in a store that takes any word, the further pages of a one-word query (when its matches
        fill at most LONE_SPAN pages); with `every`, the further pages of any query whose matches fit what the pages reach;
        all within `budget` steps. Returns the observations and the steps used."""
        faults: list[str] = []
        args = _shape({**base, key: query}, self.schemas.get(name), "args", faults)
        if faults or self.finished or budget < 1:
            return [], 0
        reply = self.act(name, args)
        if reply is None:
            return [], 0
        seen = [reply.get("observation")]
        self.observe(name, seen[0])
        used = 1
        plan = self.paging(name, seen[0])
        lone = bool(plan) and self.word_mode() == "any" and len(_words(query).split()) == 1 and plan[0] <= LONE_SPAN * plan[1]
        whole = bool(plan) and every and plan[0] <= (self.reach(name) or 3 * plan[1])
        if plan and (lone or whole):
            param, value = plan[2], plan[3]
            while value is not None and used < budget and self.pages_read < ANY_TOTAL and not self.finished:
                call = _shape({**args, param: value}, self.schemas.get(name), "args", faults)
                if faults:
                    break
                reply = self.act(name, call)
                if reply is None:
                    break
                used += 1
                self.pages_read += 1
                page = reply.get("observation")
                self.observe(name, page)
                seen.append(page)
                after = self.paging(name, page)
                value = after[3] if after else None
        return seen, used

    def query_words(self, name: str, args: dict[str, Any]) -> list[str]:
        """The free words of a search call (its words field), [] when it has none."""
        shape = self.__dict__.get("shapes", {}).get(name)
        key = self.query_key(name, args, shape.get("next_arg") if shape else None)
        return _words(args[key]).split() if key and isinstance(args.get(key), str) else []

    def word_mode(self) -> str | None:
        """"any" when the store's keyword search takes any of a query's words (adding a word widened a result), "all" when
        it needs every word (adding one narrowed it), None until two related queries show it."""
        votes = self.__dict__.get("mode_votes") or {}
        wide, narrow = votes.get("any", 0), votes.get("all", 0)
        return "any" if wide > narrow else "all" if narrow > wide else None

    def query_key(self, name: str, args: dict[str, Any], paging: Any, seen: Any = None) -> str | None:
        """The argument of a search call that carries free words: its longest text argument that is no option, no paging
        token and no category label (a label the store lists, one seen on result rows, an item's shelf, or a value most
        of this call's own result rows carry in one field: a filter the rows answer to). A call that names only a
        category has none. (Race 24: a category argument taken for the words cut a category name holding '&' to its first word and the '&' in
        the depth probe, and the value searches after the questions sent the told values as a category, 0 rows each.)"""
        props = (self.schemas.get(name) or {}).get("properties") or {}
        cat_key = self.category_key()
        labels = {_words(x) for x in self.labels()}
        labels |= {_words(str(row.get(cat_key) or "")) for row in self.rows.values()} if cat_key else set()
        labels |= {_words(item.shelf) for item in self.items if item.shelf}
        records = [rec for _, rec in self.records_in(seen)] if seen is not None else []
        if len(records) >= 2:
            counts: dict[str, int] = {}
            for rec in records:
                for value in {_words(v) for v in rec.values() if isinstance(v, str) and 0 < len(v) <= 60}:
                    counts[value] = counts.get(value, 0) + 1
            labels |= {v for v, n in counts.items() if n * 2 >= len(records)}
        texts = [k for k, v in args.items() if isinstance(v, str) and v.strip() and k != paging and "enum" not in (props.get(k) or {})
                 and _words(v) not in labels and v.strip() not in self.rows and v.strip() not in self.full]
        return max(texts, key=lambda k: len(args[k])) if texts else None

    def probe_search(self) -> None:
        """Once an errand, after a keyword search of three or more words: the same search with its first two words (one step,
        no model call). Its hit count shows whether the store read the rest, and its rows are rows like any others."""
        if self.probed or not self.last_query or self.finished or self.left() <= 12 or self.read_words():
            return
        self.probed = True
        name, args, key = self.last_query
        reply = self.act(name, dict(args, **{key: " ".join(args[key].split()[:2])}))
        if reply is not None:
            self.observe(name, reply.get("observation"))
        self.trace.append({"kind": "probe", "query": args[key], "depth": self.read_words()})

    def read_words(self) -> int | None:
        """The leading words this store reads, once its hit counts show it (a single vote does not make it read only one word)."""
        # (two pairs of queries at least, whatever the depth: one pair misled the old test in a sixth of the episodes)
        shown = [n for n, votes in self.read_votes.items() if votes >= 2]
        return min(shown) if shown else None

    def status(self) -> str:
        left = self.left()
        text = f"[Kyo] step {self.step} of {self.max_steps} used, {left} left."
        if left <= self.tail() + 1:
            text += " FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that)."
        elif left <= 6 or (left <= len(self.items) + 5 and self.buys == 0):
            text += " Few steps left: set the cart to the chosen lines and check out now."
        elif self.buys == 0 and left <= 12:
            text += " Steps are running low: settle on your picks, fill the cart and check out within the next few steps."
        elif self.buys == 0 and not self.cart_touched and self.step >= self.max_steps // 2:
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        secs = self.time_left()
        if secs < CLOSING + 20:
            # (a time warning read as a reason to give up made the model end kits without a purchase with most steps left)
            text += (f" Time is short: about {max(0, int(secs))} seconds are left for this task. Check out the cart you have when it holds a fitting"
                     " line for each item; running short of time is never a reason to end without a purchase.")
        depth = self.read_words()
        if depth:
            text += (f"\n[search] This store reads only the first {depth} words of a query: write the {depth} rarest required values first, value "
                     "words before the product noun, and open the rows of a narrow result before searching again.")
            if len(self.last_words) > depth:
                text += (f" Your last query read '{' '.join(self.last_words[:depth])}' and ignored '{' '.join(self.last_words[depth:])}'; to use an "
                         f"ignored word, lead with it, as in '{self.last_words[depth]} {self.last_words[0]}'.")
        elif self.word_mode() in self.__dict__.get("mode_pair", {}):
            short, few, long_, many = self.mode_pair[self.word_mode()]
            if self.word_mode() == "any" and self.id_sorted() is False:
                text += (f"\n[search] This store's keyword search takes ANY of a query's words ('{short}' matched {few} listings, '{long_}' {many}) "
                         "and lists first the listings holding the most of them: search an item's required values together, as listings "
                         "write them, and read the first rows.")
            elif self.word_mode() == "any":
                text += (f"\n[search] This store's keyword search takes ANY of a query's words: '{short}' matched {few} listings, '{long_}' {many}, "
                         "so every added word widens the result and buries the listings you want among the rest. To find the listings "
                         "carrying a required value, search that value's one most distinctive word alone (as listings write it, not the "
                         "product noun) and read every page of that search; Kyo reads the further pages of a one-word search itself.")
            else:
                text += (f"\n[search] This store's keyword search needs EVERY word of a query: '{short}' matched {few} listings, '{long_}' {many}, "
                         "so an added word narrows the result: search a required value together with the item kind.")
        try:
            text += self.order_note()
        except Exception as exc:
            self.trace.append({"kind": "order_note_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
        live = {need for _, need in self.needs_now()}
        lookups = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if lookups and self.buys == 0:
            text += "\n[resolve first: open the listing each of these points at, and every listing its page refers to; the last page gives the value] " + " | ".join(lookups[:3])
        if self.leads:
            text += "\n[review candidates] " + ", ".join(self.leads)
        if self.notes:
            text += "\n[changes so far] " + " | ".join(self.notes[-4:])
        text += "\n[ledger]\n" + self.ledger()
        return text

    # ---------- listings ----------
    def ident(self, node: Any, in_list: bool = False, depth: int = 0) -> str | None:
        """A listing's id, read with the id key learned from result rows; None for anything else."""
        if not isinstance(node, dict) or len(node) < 3:
            return None
        if self.id_key and _id_like(node.get(self.id_key), True):
            return node[self.id_key].strip()
        nested = any(isinstance(v, dict) for v in node.values())
        if not (in_list or depth == 0 or nested):
            return None
        found = _learn_id([node])
        if found and ("id" in str(found).lower() or node[found].strip() in self.rows):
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
        def walk(node: Any, depth: int, in_list: bool = False) -> None:
            if depth > 6:
                return
            if isinstance(node, dict):
                ident = self.ident(node, in_list, depth)
                if ident:
                    if ident not in self.rows:
                        self.seen_order.append(ident)
                        self.rows[ident] = {}
                    # a flag of the listing's own record turning from true to false is read as "can no longer be bought"
                    old = self.rows[ident]
                    if any(old.get(k) is True and v is False for k, v in node.items()):
                        self.unavailable.add(ident)
                    elif any(old.get(k) is False and v is True for k, v in node.items()):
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
            for option in schema.get("enum") or []:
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
                if isinstance(value, str) and 0 < len(value) <= 40 and not re.search(r"\d{3}", value):
                    counts.setdefault(key, set()).add(value)
                    present[key] = present.get(key, 0) + 1
        total = max(1, len(self.rows))
        known = self.labels()
        best = None
        for key, values in counts.items():
            if present[key] < 0.8 * total or len(values) > 40 or (len(values) < 2 and len(self.items) > 1):
                continue
            listed = sum(1 for v in values if v.strip().lower() in known) / len(values)
            mean = sum(len(v) for v in values) / len(values)
            score = (-listed, len(values), -present[key], -mean)
            if best is None or score < best[0]:
                best = (score, key)
        return best[1] if best else None

    def label_fit(self, label: str, item: Item) -> int:
        """How well a store category label fits a requested item: 3 the label is the item's shelf or name, 2 every
        word of the label is among the item's words (a short label such as an abbreviation), 1 they share a word of
        four letters or more, 0 not at all."""
        mine = _stem(item.shelf or "") | _stem(item.name)
        theirs = _stem(label)
        if not theirs:
            return 0
        if _words(label) in (_words(item.shelf or ""), _words(item.name)):
            return 3
        if theirs <= mine:
            return 2
        if {w for w in theirs if len(w) >= 4} & {w for w in mine if len(w) >= 4}:
            return 1
        return 0

    def category_rank(self, label: str, item: Item) -> tuple[int, bool, int]:
        """How a store category label ranks for a requested item: its word fit (label_fit); whether its last word is the
        last word of the item's name or shelf (the noun naming the thing: a label that only shares a describing word, as
        a label for the item's accessories does, ends in another noun); how many words of four letters or more they share."""
        fit = self.label_fit(label, item)
        if fit <= 0:
            return (0, False, 0)

        def last(text: str) -> str:
            found = re.findall(r"[^\W_]+", _words(text))
            w = found[-1] if found else ""
            return w[:-1] if len(w) > 3 and w.endswith("s") else w
        head = last(label)
        same = bool(head) and head in {last(item.name), last(item.shelf or "")}
        mine = _stem(item.shelf or "") | _stem(item.name)
        shared = len({w for w in _stem(label) if len(w) >= 4} & {w for w in mine if len(w) >= 4})
        return (fit, same, shared)

    def item_category(self, item: Item) -> str | None:
        """The store category of a requested item, chosen among every category the seen rows show (read in full or not):
        the best category_rank, then the most rows. None when the rows carry no category or no label fits the item.
        (Race 28: a request pointing at another category's listing had only that category read before the questions,
        and the item's questions came from that other category's keys.)"""
        cat_key = self.category_key()
        if not cat_key:
            return None
        count: dict[str, int] = {}
        for ident in self.seen_order:
            label = str((self.rows.get(ident) or {}).get(cat_key) or "")
            if label:
                count[label] = count.get(label, 0) + 1
        best = None
        for label, n in count.items():
            rank = self.category_rank(label, item)
            if rank[0] > 0 and (best is None or (rank, n) > best[0]):
                best = ((rank, n), label)
        return best[1] if best else None

    def weak_category(self, item: Item) -> bool:
        """The item's category is only a label sharing a describing word with it (no word fit beyond that, last words
        differ): the rows seen so far likely show another product's category."""
        label = self.item_category(item)
        if label is None:
            return True
        rank = self.category_rank(label, item)
        return rank[0] <= 1 and not rank[1]

    def key_table(self) -> list[tuple[str, str, int, list[str]]]:
        """(category, key name, listings carrying it, sample values), most carried first per category."""
        cat_key = self.category_key()
        groups: dict[str, dict[str, Any]] = {}
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record:
                continue
            block = _fact_block(record) or {}
            label = str(record.get(cat_key) or "listings") if cat_key else "listings"
            group = groups.setdefault(label, {"n": 0, "keys": {}})
            group["n"] += 1
            done: set[str] = set()
            for key, value in block.items():
                name = _words(key)
                text = str(value).strip().lower()
                # an empty value does not make a listing carry the key (it tells no listing apart and holds no need)
                if not name or name in done or not text:
                    continue
                done.add(name)
                slot = group["keys"].setdefault(name, {"n": 0, "values": [], "per": {}})
                slot["n"] += 1
                slot["per"][ident] = text
                if text not in slot["values"]:
                    slot["values"].append(text)
        matched = {label for label in groups if any(self.label_fit(label, item) for item in self.items)}
        if matched:
            groups = {label: group for label, group in groups.items() if label in matched}
        # listings of each category read in full: the planner sees how many of them carry each key
        self.label_reads = {label: group["n"] for label, group in groups.items()}
        table = []
        for label, group in sorted(groups.items(), key=lambda kv: -kv[1]["n"]):
            group["keys"] = self.merge_keys(group["keys"])
            kept: list[tuple[str, dict[str, Any]]] = []

            def weak(slot: dict[str, Any]) -> bool:
                # a key that cannot tell the listings apart (one value on every listing carrying it), or whose values read
                # as running text or name several things at once: such keys hold an unwritten preference less often
                texts = list(slot["per"].values())
                if not texts:
                    return False
                mean = sum(len(v) for v in texts) / len(texts)
                listed = sum(1 for v in texts if re.search(r"[,;|]| / ", v)) / len(texts)
                # (one value counts as "the same everywhere" only over five listings or more: off three, a shared value is
                # often chance)
                return (len(texts) >= 5 and len(set(texts)) <= 1) or mean > 20 or listed >= 0.3
            # plain keys first; then most carried first; among equally carried keys, the one whose values differ most (a
            # need tells listings apart)
            for name, slot in sorted(group["keys"].items(), key=lambda kv: (weak(kv[1]), -kv[1]["n"], -len(set(kv[1]["per"].values())))):
                values = list(slot["per"].values())
                if not values:
                    continue
                mean = sum(len(v) for v in values) / len(values)
                if mean > 40 or sum(1 for v in values if " / " in v) * 2 >= len(values):
                    continue
                # values that differ on every listing and share no words read as identifiers or titles; ones that share words
                # (a maker or series word with a different model on each) are a property like any other
                recur = sum(1 for v in values if set(re.findall(r"[a-z]{3,}", v)) & set(re.findall(r"[a-z]{3,}", " ".join(o for o in values if o is not v))))
                if len(values) >= 4 and len(set(values)) == len(values) and mean > 12 and recur * 2 < len(values):
                    continue
                twin = any(name.startswith(other + " ") and slot["per"] == spec["per"] for other, spec in kept)
                if twin:
                    continue
                kept.append((name, slot))
            for name, slot in kept[:14]:
                table.append((label, name, slot["n"], [v[:40] for v in slot["values"][:4]]))
                self.key_distinct[(label, name)] = len(set(slot["per"].values()))
                self.key_values[(label, name)] = set(slot["per"].values())
        return table

    def merge_keys(self, keys: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Stores spell one property several ways across listings (a shorter or longer key, a run-together word).
        Two keys are one property when one key's words are all in the other's and their values agree on a listing
        both carry or share a value, or when they share a word and agree on every one of at least three listings
        both carry. The merged key counts every listing carrying either and is named by its longest spelling (the
        one a question can name without also naming a neighbour)."""
        def flat(text: str) -> str:
            return re.sub(r"[^a-z0-9]+", "", text)

        names = sorted(keys, key=lambda n: (-len(n.split()), -keys[n]["n"], n))
        merged: dict[str, dict[str, Any]] = {}
        for name in names:
            slot = keys[name]
            mine = _stem(name)
            target = None
            for big, spec in merged.items():
                theirs = _stem(big)
                both = [i for i in slot["per"] if i in spec["per"]]
                agree = sum(1 for i in both if flat(slot["per"][i]) == flat(spec["per"][i]))
                share = bool({flat(v) for v in slot["values"]} & {flat(v) for v in spec["values"]})
                if (mine <= theirs or theirs <= mine) and (agree or share) and agree == len(both):
                    target = big
                    break
                if mine & theirs and len(both) >= 3 and agree == len(both):
                    target = big
                    break
            if target is None:
                merged[name] = {"n": slot["n"], "values": list(slot["values"]), "per": dict(slot["per"])}
                continue
            spec = merged[target]
            for ident, text in slot["per"].items():
                spec["per"].setdefault(ident, text)
            for value in slot["values"]:
                if value not in spec["values"]:
                    spec["values"].append(value)
            spec["n"] = len(spec["per"])
        return merged

    def item_groups(self) -> list[list[str]]:
        """Listing ids per category: each requested item's own category (item_category), in the items' order; when no item
        has one, the categories that match a requested item (largest first)."""
        cat_key = self.category_key()
        groups: dict[str, list[str]] = {}
        for ident in self.seen_order:
            label = str(self.rows[ident].get(cat_key) or "") if cat_key else ""
            groups.setdefault(label, []).append(ident)
        own: list[list[str]] = []
        for item in self.items:
            label = self.item_category(item)
            if label is not None and label in groups and groups[label] not in own:
                own.append(groups[label])
        if own:
            return own
        matched = [ids for label, ids in groups.items() if any(self.label_fit(label, item) for item in self.items)]
        pool = matched or list(groups.values())
        return sorted(pool, key=lambda ids: -len(ids))[: max(1, len(self.items))]

    def single_target(self, tool: str | None) -> str | None:
        schema = self.schemas.get(tool or "") or {}
        props = schema.get("properties") or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and "string" in _kinds(v) and "enum" not in v]
        target = next((k for k in schema.get("required") or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        if not tool or not target or any(k != target for k in schema.get("required") or []):
            return None
        return target

    def price_of(self, ident: str) -> float | None:
        """The listing's price as its newest record shows it, under the price key the model named for result rows."""
        value = (self.rows.get(ident) or {}).get(self.price_key) if self.price_key else None
        if isinstance(value, dict):
            value = next((v for v in value.values() if isinstance(v, (int, float)) and not isinstance(v, bool)), None)
        if isinstance(value, str) and re.fullmatch(r"\s*\d+(\.\d+)?\s*", value):
            value = float(value)
        return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

    def buyable(self, ident: str) -> bool:
        """Not sold out by any record: no note or refusal named it, and its stock flag (the key the model named) is not no."""
        if self.sold_out(ident):
            return False
        value = (self.rows.get(ident) or {}).get(self.stock_key) if self.stock_key else None
        return not (value is False or (isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0))

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
        """The listing records a result carries: the result itself, a record one field down (a page sent under one key,
        or beside the notes of a store change), or the rows of its lists (two levels deep)."""
        if isinstance(observation, dict):
            ident = self.ident(observation)
            if ident:
                return [(ident, observation)]
            found: list[tuple[str, dict[str, Any]]] = []
            for value in observation.values():
                if isinstance(value, list):
                    found += [(i, r) for r in value if isinstance(r, dict) for i in [self.ident(r, True)] if i]
                elif isinstance(value, dict):
                    inner = self.ident(value, True)
                    if inner:
                        found.append((inner, value))
                        continue
                    found += [(i, r) for v in value.values() if isinstance(v, list) for r in v if isinstance(r, dict) for i in [self.ident(r, True)] if i]
            return found
        if isinstance(observation, list):
            return [(i, r) for r in observation if isinstance(r, dict) for i in [self.ident(r, True)] if i]
        return []

    def note_view(self, name: str, observation: Any) -> None:
        """Which fields each viewing tool shows, and which a listing has shown since the last change: a view whose
        fields were all shown already is not run again."""
        for ident, record in self.records_in(observation):
            keys = set(record)
            self.tool_keys.setdefault(name, set()).update(keys)
            version, have = self.view_keys.get(ident, (-1, set()))
            self.view_keys[ident] = (self.version, (have if version == self.version else set()) | keys)

    def shown_already(self, name: str, ident: str) -> bool:
        version, have = self.view_keys.get(ident, (-1, set()))
        keys = self.tool_keys.get(name)
        return bool(keys) and version == self.version and keys <= have and ident not in self.gone

    # ---------- result pages ----------
    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        """Which keys of a tool's row-list result hold the rows, the match count, the next-page value (and the parameter
        taking it), a row's price and the flag saying it can be bought: named once per tool by the light model, checked against the result."""
        if name in self.shapes:
            return self.shapes[name]
        if not isinstance(observation, dict):
            return None
        lists = [k for k, v in observation.items() if isinstance(v, list) and len(v) >= 2 and all(isinstance(r, dict) for r in v)]
        if not lists:
            return None
        self.shapes[name] = None
        sample = {k: (v[:3] if k in lists else v) for k, v in observation.items()}
        prompt = (SHAPE + "\n\nTOOL: " + name + " | parameters: " + _dump(self.schemas.get(name) or {})
                  + "\n\nRESULT (first rows only):\n" + _dump(_clip(sample, 120))[:4000])
        got = self.ask_json(prompt, [LIGHT, HEAVY], 1500) or {}
        rows = got.get("rows") if got.get("rows") in lists else None
        if not rows:
            return None
        first = observation[rows][0]
        props = (self.schemas.get(name) or {}).get("properties") or {}

        def named(key: Any, where: dict[str, Any]) -> str | None:
            return key if isinstance(key, str) and key in where else None

        shape = {"rows": rows, "count": named(got.get("count"), observation), "next": named(got.get("next"), observation),
                 "next_arg": named(got.get("next_arg"), props), "price": named(got.get("price"), first), "stock": named(got.get("stock"), first)}
        if shape["count"] and (isinstance(observation[shape["count"]], bool) or not isinstance(observation[shape["count"]], int)):
            shape["count"] = None
        self.shapes[name] = shape
        self.price_key = self.price_key or shape["price"]
        self.stock_key = self.stock_key or shape["stock"]
        self.trace.append({"kind": "shape", "tool": name, "shape": shape})
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        """(matches reported, rows shown, the parameter that asks for the next page, its value or None on the last page)
        by the tool's named result shape; None when the result has no such parts."""
        shape = self.read_shape(name, observation)
        if not shape or not shape["count"] or not shape["next"] or not shape["next_arg"] or not isinstance(observation, dict):
            return None
        rows, count, value = observation.get(shape["rows"]), observation.get(shape["count"]), observation.get(shape["next"])
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or not isinstance(count, int):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return count, len(rows), shape["next_arg"], value

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all(a <= b for a, b in zip(prices, prices[1:]))

    def fit_codes(self) -> list[str]:
        """Codes the request says its products must fit (a car model, a unit's series): named by the light model, kept only
        when the request writes them; listings state their fit in text the search does not read."""
        if self.fit_list is not None:
            return self.fit_list
        self.fit_list = []
        if not re.search(r"\d", self.request):
            return self.fit_list
        got = self.ask_json(FIT_CODES + "\n\nREQUEST:\n" + self.request, [LIGHT], 700) or {}
        for entry in _items(got.get("fits")):
            code = str((entry or {}).get("code") or "").strip() if isinstance(entry, dict) else ""
            parts = re.findall(r"[a-z0-9]+", code.lower())
            if parts and re.search(r"\d", code) and len("".join(parts)) >= 4 and _fit_pattern(code).search(self.request):
                if code not in self.fit_list:
                    self.fit_list.append(code)
                self.fit_for.append((str(entry.get("product") or ""), code))
        self.trace.append({"kind": "fit_codes", "answer": got.get("fits"), "kept": self.fit_list})
        return self.fit_list

    def fit_hold(self) -> str:
        """Once per cart: a cart line of a product the request ties to a fit code whose text never names that code."""
        if not self.fit_for:
            return ""
        mark = self.cart_mark() + f"#{self.version}"
        if mark in self.fit_held:
            return ""
        self.fit_held.add(mark)
        cat_key = self.category_key()
        bad = []
        for ident in self.cart_ids():
            label = str((self.rows.get(ident) or {}).get(cat_key) or "") if cat_key else ""
            need = [(prod, code) for prod, code in self.fit_for if label and self.label_fit(label, Item(prod, prod, 1, [])) >= 2]
            if not need:
                continue
            text = _dump(self.rows.get(ident) or {}) + _dump(self.full.get(ident) or {})
            if any(_fit_hit(code, text) for _, code in need):
                continue
            prod, code = need[0]
            others = sorted((i for i in self.seen_order if i not in self.cart_ids() and self.buyable(i)
                             and str((self.rows.get(i) or {}).get(cat_key) or "") == label and _fit_hit(code, _dump(self.rows.get(i) or {}))),
                            key=lambda i: self.price_of(i) if self.price_of(i) is not None else float("inf"))
            bad.append(f"{ident} (the {prod}) never names {code} or a series covering it, the code the request ties it to"
                       + (f"; rows seen that name it: {', '.join(f'{i} ({self.price_of(i)})' for i in others[:5])}" if others else "; no row seen names it yet"))
        if not bad:
            return ""
        self.trace.append({"kind": "fit_hold", "lines": bad})
        return ("Not run yet (no step used). " + " | ".join(bad) + ". Replace each such line with a listing whose text names the code (or a series covering it) and that"
                " meets its other requirements, then check out; if none can be found, decide whether the request can still be met.")

    def fit_pages(self, name: str, args: dict[str, Any], observation: Any) -> str | None:
        """Under a fit code: Kyo reads the rest of a search itself (a step a page, no model turn) and names the rows whose text
        carries the code; None when this search is no case for it."""
        codes = self.fit_list or []
        plan = self.paging(name, observation) if codes else None
        if not plan:
            return None
        count, shown, param, value = plan
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or "").strip())
        mark = name + _dump({k: v for k, v in sorted(args.items()) if k != param})
        if value is None or later or count <= shown or mark in self.fit_done:
            return None
        self.fit_done.add(mark)
        pages = -(-(count - shown) // shown)
        allowed = min(FIT_PAGES, (self.left() - self.tail() - 4 - 4 * len(self.items)) // 2)
        if pages > allowed or len(self.fit_done) > len(self.items) + 2 or self.time_left() < CLOSING + 40:
            return (f"\n[Kyo] This search matched {count} listings, {pages} more pages: too many to read for the fit code. Listings state "
                    f"their fit ({', '.join(codes)}) in text the search does not read: search fewer listings with words every fitting "
                    "listing of the item would carry (its type or a stated value), and Kyo reads that search's pages for the code.")
        seen_all = [observation]
        read = 0
        for _ in range(pages):
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), "args", faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None or self.finished:
                break
            read += 1
            self.pages_read += 1
            seen = reply.get("observation")
            self.observe(name, seen)
            seen_all.append(seen)
            after = self.paging(name, seen)
            value = after[3] if after else None
            if value is None:
                break
        cat_key = self.category_key()
        named: dict[str, list[str]] = {}
        total: set[str] = set()
        for seen in seen_all:
            for ident, row in self.records_in(seen):
                total.add(ident)
                text = _dump(row)
                hits = [c for c in codes if _fit_hit(c, text)]
                if hits:
                    named[ident] = hits
        buy = sorted((i for i in named if self.buyable(i)), key=lambda i: self.price_of(i) if self.price_of(i) is not None else float("inf"))
        gone = [i for i in named if not self.buyable(i)]

        def line(ident: str) -> str:
            row = self.rows.get(ident) or {}
            title = next((str(v) for k, v in row.items() if isinstance(v, str) and re.search(r"title|name|head", str(k).lower())), "")
            label = str(row.get(cat_key) or "") if cat_key else ""
            price = self.price_of(ident)
            return f"{ident} {price if price is not None else '?'} [{label}] '{title[:90]}' names {'/'.join(named[ident])}"
        self.trace.append({"kind": "fit_pages", "tool": name, "read": read, "named": buy[:15], "sold_out": gone[:6], "rows": len(total)})
        self.paged_obs = []
        if not buy:
            return (f"\n[Kyo read the other {read} pages of this search itself, one step a page] No buyable row of its {len(total)} names "
                    f"{', '.join(codes)}" + (f" (sold out: {', '.join(gone[:6])})" if gone else "") + ". Search the item under other words.")
        return (f"\n[Kyo read the other {read} pages of this search itself, one step a page] Of its {len(total)} rows, these buyable ones "
                f"name the fit code, cheapest first: " + "; ".join(line(i) for i in buy[:15])
                + (f". Sold out: {', '.join(gone[:6])}" if gone else "")
                + ". Only these rows say they fit; read the cheapest of the item's kind for its other requirements and choose among them.")

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """A search that matched more listings than it showed, under a cheapest, most or least pick: Kyo reads a short
        rest itself (a step a page, no model turn); a long rest is named so the agent can narrow the search."""
        self.paged_obs = []
        try:
            fit = self.fit_pages(name, args, observation)
        except Exception as exc:
            fit = None
            self.trace.append({"kind": "fit_pages_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
        if fit is not None:
            return fit
        pick = self.brief.get("pick")
        by_price = pick in ("cheapest", "most", "least")
        lone = self.word_mode() == "any" and len(self.query_words(name, args)) == 1 and (self.asked or by_price)
        plan = self.paging(name, observation) if by_price or lone else None
        if not plan:
            return ""
        count, shown, param, value = plan
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or "").strip())
        if value is None or later or count <= shown:
            # the last page, or the agent is paging itself
            return ""
        if pick == "cheapest" and self.price_sorted(observation) and not lone:
            return ""
        pages = -(-(count - shown) // shown)
        mode = self.word_mode()
        how = ("search the requirement's value by its one most distinctive word alone (an added word widens this store's search)" if mode == "any"
               else "search with narrower words (the requirement's value with the item kind)" if mode == "all"
               else "search the requirement's value (its most distinctive word alone, or with the item kind when an added word narrows this store's search)")
        if lone and count > LONE_SPAN * shown:
            # a common word (the product noun, a unit) matches much of the store: no reading on, the agent narrows
            lone = False
            if not by_price:
                return (f"\n[Kyo] This one-word search matched {count} listings, too many to read: search a required value's own distinctive "
                        "word instead, and Kyo reads its further pages.")
        if lone:
            # a one-word search in a store that takes any word: its matches are the listings carrying that word, read on
            room = min(pages, ANY_PAGES, ANY_TOTAL - self.pages_read, self.left() - self.tail() - 12)
            if room < 1:
                return (f"\n[Kyo] This search matched {count} listings and showed {shown}: the listings carrying this word may be on its further pages "
                        f"(page on with {param}={_dump(value)} as steps allow).")
            pages = room
        elif pages > 2 or self.pages_read + pages > AUTO_PAGES or self.left() - self.tail() - pages < 12:
            return (f"\n[Kyo] This search matched {count} listings and showed {shown}, in no price order. The pick counts every fitting listing: "
                    f"{how} or page on with {param}={_dump(value)}.")
        texts = []
        for _ in range(pages):
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), "args", faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None or self.finished:
                break
            self.pages_read += 1
            seen = reply.get("observation")
            self.observe(name, seen)
            self.paged_obs.append(seen)
            shown_text = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
            texts.append(f"{param}={_dump(value)}: {shown_text}")
            after = self.paging(name, seen)
            value = after[3] if after else None
            if value is None:
                break
        self.trace.append({"kind": "pages", "tool": name, "read": len(texts)})
        return ("\n[Kyo read the rest of this search itself, one step a page]\n" + "\n".join(texts)) if texts else ""

    def cheapest_here(self, observations: list[Any]) -> str:
        """Under a cheapest pick: the buyable rows of a search result (and the pages Kyo read on) in price order, since
        stores list them in no such order."""
        if self.brief.get("pick") != "cheapest" or not self.price_key:
            return ""
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ""
        return "\n[Kyo] buyable rows here, cheapest first: " + ", ".join(f"{i} ({p:g})" for p, i in sorted(rows)[:6])

    def wider_hold(self) -> str:
        """Once, before a cheapest checkout with many steps left: a store's keyword search reads titles, so fitting
        listings whose titles use other words are missed by searches for a requirement's value."""
        if self.wider_held or self.brief.get("pick") != "cheapest" or self.left() < 14 + 2 * len(self.items):
            return ""
        self.wider_held = True
        lines = [f"{i} at {self.price_of(i):g}" for i in self.cart_ids() if self.price_of(i) is not None]
        if self.word_mode() == "any":
            # (an added word widens this store's search: a product noun or a long query buries the fitting rows)
            return (f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. This store's search takes any word,"
                    " so the listings carrying a required value are the matches of that value's own distinctive word searched alone, in no price"
                    " order across several pages. Before checking out, search each item's required values that way (one word a search; Kyo reads"
                    " the further pages) and look only at buyable rows of the item's kind priced below the cart's line"
                    + (f" ({'; '.join(lines)})" if lines else "") + "; read the attributes of the cheapest such rows, swap in any that fits, then check out.")
        return (f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. Searches match a listing's title,"
                " so a requirement's value (often only in the attributes) finds few of the fitting listings, and rows come in no price order."
                " Before checking out, run a few more searches for each item under other names for the product (its plain one-word name,"
                " synonyms, words from fitting titles you have seen) and look only at buyable rows priced below the cart's line"
                + (f" ({'; '.join(lines)})" if lines else "") + "; read the attributes of the cheapest such rows, swap in any that fits, then check out.")

    def open_pages(self, ids: list[str], keep: int) -> None:
        """Open the pages of listings whose page was never opened (a search row showing attributes is not the page), with the
        page tool that page_tools names."""
        tool = self.roles.get("offer") or self.roles.get("open")
        target = self.single_target(tool)
        if not tool or not target:
            return
        for ident in ids:
            if self.left() <= keep or self.finished:
                break
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), "args", faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get("observation")
            self.observe(tool, seen)
            self.note_view(tool, seen)
        self.trace.append({"kind": "open_pages", "ids": ids})

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        """Read the attributes of listings about to be judged that no view has shown yet, keeping `keep` steps."""
        texts = []
        for ident in [i for i in ids if i in self.rows and i not in self.full and not self.sold_out(i)]:
            # (the attributes view is chosen again for each listing: a view that showed none gives way to another)
            tool = self.facts_tool()
            target = self.single_target(tool)
            if not tool or not target or self.left() <= keep or self.finished:
                break
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), "args", faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get("observation")
            self.observe(tool, seen)
            self.note_view(tool, seen)
            if isinstance(seen, dict) and self.ident(seen):
                self.facts_from[tool] = self.facts_from.get(tool, False) or bool(_fact_block(seen))
            else:
                self.view_facts(tool, ident, seen)
            texts.append(f"{ident}: " + self.show(seen)[:1500])
        if texts:
            self.trace.append({"kind": "fill_facts", "n": len(texts)})
        return texts

    def cap_seen(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
        """What this errand's searches show of each numeric argument as a price limit, per mode (the call's option arguments):
        False once a call's rows held one priced above its value; True when every row sat at or below it and rows drawn at
        random from the known rows of their categories would rarely have (CAP_CHANCE), so the limit, not the words, kept
        dearer rows out."""
        props = (self.schemas.get(tool) or {}).get("properties") or {}
        cat_key = self.category_key()
        shape = self.shapes.get(tool) or {}
        paging = shape.get("next_arg")
        prices: dict[str, list[float]] = {}
        for ident, row in self.rows.items():
            price = self.price_of(ident)
            if price is not None:
                prices.setdefault(str(row.get(cat_key) or "").strip().lower() if cat_key else "", []).append(price)
        out: dict[tuple[str, tuple[tuple[str, Any], ...]], bool] = {}
        for args, seen in self.__dict__.get("search_log", []):
            rows = [i for i, _ in self.records_in(seen)]
            shown = [self.price_of(i) for i in rows]
            if not rows or None in shown:
                continue
            mode = tuple(sorted((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get("enum"), list)
                                and isinstance(v, (str, int, float))))
            labels = {str((self.rows.get(i) or {}).get(cat_key) or "").strip().lower() for i in rows} if cat_key else {""}
            pool = [p for label in labels for p in prices.get(label, [])]
            for key, value in args.items():
                if key == paging or key not in props or isinstance(value, bool) or not isinstance(value, (int, float)):
                    continue
                if max(shown) > value:
                    out[(key, mode)] = False
                elif out.get((key, mode)) is not False and pool and (sum(p <= value for p in pool) / len(pool)) ** len(rows) < CAP_CHANCE:
                    out[(key, mode)] = True
        return out

    def cap_plan(self) -> tuple[str, dict[str, Any], str, str] | None:
        """(tool, mode arguments, category argument, price-limit argument) for listing one category below a price: the
        light model names them once from the search tool's schema and its calls so far; a mode this errand's searches
        showed ignoring the limit is never used. None when the schema offers no such search."""
        tool = self.roles.get("search")
        schema = self.schemas.get(tool or "") or {}
        props = schema.get("properties") or {}
        if not tool or not props:
            return None
        if "cap_plan" not in self.__dict__:
            calls = [{k: v for k, v in args.items()} for args, _ in self.__dict__.get("search_log", [])][-6:]
            prompt = (CAP_READ + "\n\nSEARCH TOOL " + tool + " SCHEMA:\n" + _dump(schema)[:3000]
                      + "\n\nCALLS SO FAR (arguments):\n" + "\n".join(_dump(c)[:300] for c in calls))
            got = self.ask_json(prompt, [LIGHT], 1200) or {}
            cat_arg, cap_arg = got.get("category_arg"), got.get("price_arg")
            mode = got.get("mode") if isinstance(got.get("mode"), dict) else {}
            ok = (isinstance(cat_arg, str) and cat_arg in props and isinstance(cap_arg, str) and cap_arg in props
                  and {"integer", "number"} & set(_kinds(props[cap_arg])) and "string" in _kinds(props[cat_arg])
                  and all(k in props and isinstance(props[k].get("enum"), list) and v in props[k]["enum"] for k, v in mode.items()))
            self.cap_plan_answer = got
            self.__dict__["cap_plan"] = (tool, dict(mode), cat_arg, cap_arg) if ok else None
        plan = self.__dict__.get("cap_plan")
        if not plan:
            return None
        mode_key = tuple(sorted(plan[1].items()))
        if self.cap_seen(tool).get((plan[3], mode_key)) is False:
            return None
        return plan

    def list_below(self) -> list[str]:
        """Before a cheapest checkout: each cart line's own category listed below the line's price (one search a line, the
        store's own limit), and its cheapest unread buyable rows read, so the last check can weigh them against the cart.
        A search whose rows break the limit or leave the category shows the plan was wrong: no further such search."""
        if self.brief.get("pick") != "cheapest" or self.finished or self.left() < self.tail() + 6 or self.time_left() < CLOSING + 30:
            return []
        mark = self.cart_mark() + f"#{self.version}"
        if mark in self.__dict__.setdefault("below_marks", set()):
            return []
        self.below_marks.add(mark)
        plan = self.cap_plan()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return []
        tool, mode, cat_arg, cap_arg = plan
        picks: list[str] = []
        for line in self.cart_ids():
            price = self.price_of(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or "").strip()
            if price is None or not label or self.left() < self.tail() + 5:
                continue
            limit = price - (1 if float(price).is_integer() else 0.01)
            if limit <= 0:
                continue
            faults: list[str] = []
            args = _shape({**mode, cat_arg: label, cap_arg: limit}, self.schemas.get(tool), "args", faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get("observation")
            self.observe(tool, seen)
            rows = [i for i, _ in self.records_in(seen)]
            off = [i for i in rows if (self.price_of(i) or 0) > limit or str((self.rows.get(i) or {}).get(cat_key) or "").strip().lower() != label.lower()]
            self.trace.append({"kind": "list_below", "line": line, "args": args, "rows": rows[:7], "off_plan": off[:3]})
            if off:
                self.__dict__["cap_plan"] = None
                break
            pool = sorted((i for i in rows if i not in self.cart_ids() and i not in self.full and self.buyable(i)),
                          key=lambda i: (-self.row_states(line, i), self.price_of(i) or 0.0))
            picks += [i for i in pool[:CHEAPER_EACH] if i not in picks]
        return self.fill_facts(picks[:self.cheaper_room()], self.tail() + 4)

    def item_values(self, number: int) -> list[str]:
        """An item's required values as search words, told ones first: a value with a lower limit gives its figure, a
        value with any other limit, a negation or a pointer gives none."""
        item = self.items[number - 1]
        out: list[str] = []
        for need in item.told + item.musts:
            if ":" not in need or need in item.dropped:
                continue
            value = need.split(":", 1)[1].strip()
            edge = re.match(VALUE_FLOOR, value, re.I)
            if edge:
                value = (edge.group(1) or edge.group(2) or "").strip()
            elif re.search(VALUE_OPEN, value, re.I):
                continue
            if value and value.lower() not in [v.lower() for v in out]:
                out.append(value)
        return out

    def cheap_hunt(self) -> list[str]:
        """Before a cheapest checkout, once per cart: for each cart line's item, a keyword search of its required values
        (value words first, through the store's own words field), then the same with the item's name when the first
        showed no cheaper row of the line's category; the rows found join those the cheaper-row reading weighs (steps,
        no model turn). Steps for the category listing, the reads and the checkout stay free. (Race 24: the cheaper
        passing listing of 9 cheapest-pick lines never reached agent2; a search of two or three required values showed
        it to the top agents.) Returns what each search showed."""
        plan = self.__dict__.get("word_search")
        if self.brief.get("pick") != "cheapest" or not plan or self.finished or self.time_left() < CLOSING + 30:
            return []
        mark = self.cart_mark() + f"#{self.version}"
        if mark in self.__dict__.setdefault("hunt_marks", set()):
            return []
        self.hunt_marks.add(mark)
        name, base, key = plan
        cart = self.cart_ids()
        cat_key = self.category_key()
        most = ANY_PAGES if self.word_mode() == "any" else HUNT_MOST   # (pages of one-word searches count as steps)
        spare = min(most, self.left() - self.tail() - 4 - len(cart) - 2 * self.cheaper_room())
        tried = self.__dict__.setdefault("hunt_tried", set())
        done: list[str] = []
        for line in cart:
            number, price = self.line_item(line), self.price_of(line)
            if number is None or price is None or not cat_key:
                continue
            values = self.item_values(number)
            label = str((self.rows.get(line) or {}).get(cat_key) or "").strip().lower()
            if not values or not label:
                continue
            item = self.items[number - 1]
            if self.word_mode() == "any":
                # a store that takes any word: each value's own distinctive word alone, read through its pages
                plans = [[w] for w in dict.fromkeys(self.value_word(v, item) for v in values)][:HUNT_EACH]
            else:
                plans = [values[:3], values[:2] + [item.name]][:HUNT_EACH]
            for words in plans:
                query = " ".join(words)
                if spare <= 0 or self.finished or query.lower() in tried:
                    continue
                tried.add(query.lower())
                pages, used = self.read_search(name, base, key, query, spare)
                spare -= used
                if not pages:
                    return done
                rows = list(dict.fromkeys(i for observation in pages for i, rec in self.records_in(observation) if i not in cart and self.buyable(i)
                        and str(rec.get(cat_key) or (self.rows.get(i) or {}).get(cat_key) or "").strip().lower() == label
                        and (self.price_of(i) if self.price_of(i) is not None else float("inf")) < price))
                done.append(f"{query!r}" + (f" ({len(pages)} pages)" if len(pages) > 1 else "") + f": {len(rows)} cheaper row(s) of {line}'s category")
                if rows:
                    break
        if done:
            self.trace.append({"kind": "cheap_hunt", "searches": done})
        return done

    def cheaper_room(self) -> int:
        """How many cheaper rows a cheapest checkout reads: CHEAPER_OPENS for one line, CHEAPER_EACH a line in a bigger
        cart, at most CHEAPER_MOST."""
        return min(CHEAPER_MOST, max(CHEAPER_OPENS, CHEAPER_EACH * len(self.cart_ids())))

    def line_item(self, line: str) -> int | None:
        """The requested item (number) a cart line's category belongs to: the one item, else the item whose shelf or
        name fits the line's category label best, when only one fits that well."""
        if len(self.items) == 1:
            return 1
        cat_key = self.category_key()
        label = str((self.rows.get(line) or {}).get(cat_key) or "") if cat_key else ""
        scores = [(self.label_fit(label, item), n) for n, item in enumerate(self.items, 1)]
        best = max(scores, default=(0, None))
        return best[1] if best[0] > 0 and [s for s, _ in scores].count(best[0]) == 1 else None

    def row_states(self, line: str, ident: str) -> int:
        """How many of the required values of a cart line's item a search row's own text already shows (each value's
        words all present): a cheaper row that shows them is the likelier fit and is read first."""
        number = self.line_item(line)
        if number is None:
            return 0
        text = _stem(_dump(self.rows.get(ident) or {}))
        count = 0
        for n, need in self.needs_now():
            value = need.partition(":")[2].strip()
            if n == number and value and not re.search(VALUE_OPEN, value, re.I) and _stem(value) and _stem(value) <= text:
                count += 1
        return count

    def cheaper_rows(self) -> list[str]:
        """Before a cheapest checkout: buyable rows of a cart line's own kind priced below it, whose attributes were
        never read, get read (a few, cheapest first) so the last check can weigh them against the cart's choice."""
        if self.brief.get("pick") != "cheapest":
            return []
        mark = self.cart_mark() + f"#{self.version}"
        cat_key = self.category_key()
        if mark in self.cheaper_marks or not cat_key:
            return []
        self.cheaper_marks.add(mark)
        cart = self.cart_ids()
        picks: list[str] = []
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or "").strip().lower()
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i)
                    and str((self.rows.get(i) or {}).get(cat_key) or "").strip().lower() == kind
                    and (self.price_of(i) if self.price_of(i) is not None else float("inf")) < price]
            # rows whose own text shows more of the item's required values first, then the cheapest
            pool.sort(key=lambda i: (-self.row_states(line, i), self.price_of(i) or 0.0))
            picks += [i for i in pool[:CHEAPER_EACH] if i not in picks]
        return self.fill_facts(picks[:self.cheaper_room()], self.tail() + 4)

    def observe(self, name: str, observation: Any) -> str:
        """Absorb a result of Kyo's own call and read any note in it; returns what the note changed."""
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ""
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f"(seen on {name}) {meaning}")
        return meaning

    def widen(self) -> None:
        """Open more listings side by side (one step a call) so the key counts are not read off two or three listings, where
        they are mostly ties: more calls while a requested item has fewer than READ_TARGET listings read and steps are
        plentiful."""
        for _ in range(1 + min(3, len(self.items))):
            if not self.widen_once() or self.left() <= 24 or self.finished:
                return
            if not any(sum(1 for i in ids if i in self.full) < READ_TARGET and any(i not in self.full for i in ids)
                       for ids in self.item_groups()):
                return

    def widen_once(self) -> bool:
        """One side-by-side call over the items still short of READ_TARGET read listings; True when it showed attributes."""
        tool = self.roles.get("compare")
        schema = self.schemas.get(tool or "") or {}
        props = schema.get("properties") or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and "array" in _kinds(v)), None)
        # a side-by-side view without attributes shows the planner no keys: the attributes view one by one instead
        if not tool or not target or any(k != target for k in schema.get("required") or []) or self.compare_bare():
            self.widen_singly()
            return False
        if self.left() <= 12:
            return False
        cap = self.compare_room()
        if cap < 2:
            self.widen_singly()
            return False
        ranked = self.item_groups()
        short = [ids for ids in ranked if sum(1 for i in ids if i in self.full) < READ_TARGET] or ranked
        share = max(1, cap // max(1, len(short)))
        picks: list[str] = []
        for ids in short:
            picks += [i for i in ids if i not in self.full][:share]
        if len(picks) < cap:
            # room left in the call: more of the short items' listings, in turns
            rest = [[i for i in ids if i not in self.full and i not in picks] for ids in short]
            picks += [lane[k] for k in range(cap) for lane in rest if k < len(lane)][: cap - len(picks)]
        picks = picks[:cap]
        if len(picks) < 2:
            return False
        faults: list[str] = []
        args = _shape({target: picks}, schema, "args", faults)
        if faults:
            return False
        before = len(self.full)
        reply = self.act(tool, args)
        if reply is None:
            return False
        if reply is not None:
            seen = reply.get("observation")
            self.observe(tool, seen)
            self.note_view(tool, seen)
            rows = self.records_in(seen)
            if rows:
                self.facts_from[tool] = self.facts_from.get(tool, False) or any(_fact_block(r) for _, r in rows)
            self.trace.append({"kind": "widen", "ids": picks, "opened": len(self.full) - before})
            if not any(str(i) in _dump(seen) for i in picks):
                self.compare_bad = min(self.compare_bad or 999, len(picks))
            else:
                self.compare_ok = max(self.compare_ok, len(picks))
            if rows and self.facts_from.get(tool) is False:
                # the side-by-side view shows no attributes here: read them singly instead
                self.widen_singly()
                return False
            if len(self.full) == before and len(picks) > 2 and self.left() > 12:
                faults = []
                args = _shape({target: picks[:2]}, schema, "args", faults)
                shown = False
                if not faults:
                    reply = self.act(tool, args)
                    if reply is not None:
                        seen = reply.get("observation")
                        self.observe(tool, seen)
                        self.note_view(tool, seen)
                        if any(str(i) in _dump(seen) for i in picks[:2]):
                            self.compare_ok = max(self.compare_ok, 2)
                        rows = self.records_in(seen)
                        if rows:
                            self.facts_from[tool] = self.facts_from.get(tool, False) or any(_fact_block(r) for _, r in rows)
                        shown = len(self.full) > before
                if not shown:
                    # the side-by-side view showed no attributes even for two listings: read them singly instead
                    self.widen_singly()
                return False
        return len(self.full) > before

    def cover_items(self) -> None:
        """Before the plan, each requested item's own category has listings read (two items: 3, or 4 with steps to spare; more
        items: 2, or 3), in turns between the items, so every item's question comes from its own keys. With a cheapest pick the cheapest buyable first."""
        cat_key = self.category_key()
        if not cat_key:
            return
        # (two items: five listings each, READ_TARGET with steps to spare; three or more items: three, five with steps to spare)
        target = (READ_TARGET if self.max_steps >= 60 else 5) if len(self.items) <= 2 else (5 if self.max_steps >= 60 else 3)
        lanes: list[list[str]] = []
        for item in self.items:
            own = self.item_category(item)
            if own is None:
                continue
            ids = [i for i in self.seen_order if str(self.rows[i].get(cat_key) or "") == own]
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if self.brief.get("pick") == "cheapest":
                pool.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float("inf"))
            lanes.append(pool[: max(0, target - sum(1 for i in ids if i in self.full))])
        queue = [lane[k] for k in range(target) for lane in lanes if k < len(lane)]
        self.fill_facts(queue, 22)

    def foreign_key(self, number: int, label: str, table: list[tuple[str, str, int, list[str]]]) -> bool:
        """A property named by a key of another category and by no key of this item's own category."""
        item = self.items[number - 1]
        words = _stem(label)
        hits = [name for name, key, _, _ in table if _names(words, _stem(key))]
        own = self.item_category(item)
        if own is not None:
            return bool(hits) and all(name != own for name in hits)
        fits = {name: self.label_fit(name, item) for name, _, _, _ in table}
        best = max(fits.values(), default=0)
        if best <= 0:
            return False
        return bool(hits) and all(fits[name] < best for name in hits)

    def widen_singly(self) -> None:
        """No side-by-side view that shows attributes: read a few more listings' attributes singly."""
        if len(self.items) > 1:
            self.cover_items()
            return
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return
        # turns between the item groups, up to two each; with a cheapest pick the cheapest buyable rows first
        lanes: list[list[str]] = []
        for ids in self.item_groups():
            opened = sum(1 for i in ids if i in self.full)
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if self.brief.get("pick") == "cheapest":
                pool.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float("inf"))
            # a single item gets more of its listings read: key counts from three or four cards are mostly ties
            lanes.append(pool[: max(0, min(READ_TARGET if len(self.items) == 1 else 2, READ_TARGET - opened))])
        queue = [lane[k] for k in range(READ_TARGET) for lane in lanes if k < len(lane)]
        # while steps are plentiful: 22 stay for the rest of the episode
        self.fill_facts(queue[: READ_TARGET if len(lanes) == 1 else min(8, max(4, 2 * len(lanes)))], 22)

    def ask_waiting(self) -> bool:
        """An interview that found nothing to ask runs again only once more listings have been read."""
        retry_at = self.__dict__.get("ask_retry_at")
        return retry_at is not None and len(self.full) <= retry_at

    def ready_to_ask(self) -> bool:
        if self.asked or not self.roles.get("ask") or self.msgs_free() <= 0 or self.ask_waiting():
            return False
        if self.left() <= 8:
            return False
        opened = len(self.full)
        if opened >= 3 * len(self.items) + 1:
            return True
        return self.step >= max(8, self.max_steps // 4)

    def message_args(self, text: str) -> dict[str, Any] | None:
        name = self.roles.get("ask")
        schema = self.schemas.get(name or "") or {}
        props = schema.get("properties") or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and "string" in _kinds(v) and "enum" not in v]
        target = next((k for k in schema.get("required") or [] if k in texts), None) or (texts[0] if texts else None)
        if not target:
            return None
        args: dict[str, Any] = {target: text}
        for key in schema.get("required") or []:
            if key not in args:
                spec = props.get(key) or {}
                if isinstance(spec.get("enum"), list) and spec["enum"]:
                    args[key] = spec["enum"][0]
                else:
                    return None
        faults: list[str] = []
        args = _shape(args, schema, "args", faults)
        return None if faults else args

    def own_rows(self) -> None:
        """Before the questions every requested item has rows of its own category: an item that no seen row fits (the
        searches so far served another listing the request points at) gets one keyword search for its name."""
        plan = self.__dict__.get("word_search")
        cat_key = self.category_key()
        if not plan or not cat_key:
            return
        name, base, key = plan
        for item in self.items:
            if not self.weak_category(item):
                continue
            faults: list[str] = []
            args = _shape({**base, key: item.name}, self.schemas.get(name), "args", faults)
            if faults or self.finished or self.left() <= 12:
                return
            reply = self.act(name, args)
            if reply is None:
                return
            self.observe(name, reply.get("observation"))
            self.trace.append({"kind": "own_rows", "item": item.name})

    def read_hints(self) -> dict[int, str]:
        """One reading of the request's story: for each item, the listed key a story detail plainly points at. Kept only
        when the key is one of the item's own listed keys, the request does not settle it, and the quoted words are the
        request's own."""
        table = self.key_table()
        own: dict[int, dict[str, str]] = {}
        blocks: list[str] = []
        for number, item in enumerate(self.items, 1):
            if self.item_category(item) is not None:
                rows = [(name, carried) for _, name, carried, _ in self.own_keys(number, table)]
            else:
                fits = {label: self.label_fit(label, item) for label, _, _, _ in table}
                best = max(fits.values(), default=0)
                rows = [(name, carried) for label, name, carried, _ in table if best > 0 and fits[label] == best]
            own[number] = {_words(name): name for name, _ in rows}
            settled = "; ".join(m for m in item.musts if m not in item.dropped) or "nothing"
            blocks.append(f"item {number}: {item.name}\n  settled by the request: {settled}\n  listed keys: "
                          + (" | ".join(f"{name} (on {carried})" for name, carried in rows[:24]) or "(none read yet)"))
        if not any(own.values()):
            return {}
        got = self.ask_json(HINT_READ + "\n\nREQUEST:\n" + self.request + "\n\nITEMS:\n" + "\n".join(blocks), [HEAVY, LIGHT], 900) or {}
        plain = " " + " ".join(re.findall(r"[a-z0-9]+", self.request.lower())) + " "
        strong: dict[int, str] = {}
        story: dict[int, str] = {}
        for entry in _items(got.get("hints")):
            if not isinstance(entry, dict):
                continue
            plainly = str(entry.get("strength") or "").strip().lower() == "strong"
            number = _count(entry.get("item")) or 1
            if not 1 <= number <= len(self.items) or (plainly and number in strong):
                continue
            prop = own[number].get(_words(str(entry.get("property") or "")))
            quote = " ".join(re.findall(r"[a-z0-9]+", str(entry.get("quote") or "").lower()))
            if not prop or len(quote.split()) < 3 or f" {quote} " not in plain:
                continue
            if any(_stem(prop) == _stem(m.split(":")[0]) for m in self.items[number - 1].musts):
                continue
            story.setdefault(number, prop)
            if plainly:
                strong[number] = prop
        # every item's first story reading, plain or not: asked next when the item's first question found nothing
        self.story_any = story
        self.trace.append({"kind": "hints", "got": _items(got.get("hints"))[:6], "strong": strong})
        return strong

    def interview(self) -> str:
        """Ask the shopper one message at a time, reading each answer before choosing the next. The plan follows how many
        messages are free and how many items the order has:
        - an item the request's story plainly points at (read_hints): it goes first, and that property leads its first
          question (alone when the order has several items);
        - message sizes (list_now): one item - lists of ONE_SIZES by message, the third ONE_TOLD_THIRD when the first
          answer told a need (one property when one message is allowed); several items - BASKET_TWO each with two
          messages, BASKET_SIZES with more;
        - several items: one item per message; an item whose need is still unfound gets a turn before any gets a second
          (fewer messages first), so with fewer messages than items the last items in turn order go unasked;
        - a list answered: its properties up to the one answered are used, the rest lead that item's next list; a list
          answered with no need named: every property it named is used for one item, only its first for one of
          several (settle_list);
        - a message the shopper turned away for naming too many things: its properties go out again one at a time, in
          the order named, before anything new, and every later message names one property; an item whose answer
          revealed a need leaves the rotation.
        Each message's properties are chosen when it is sent (plan_message) from the keys of the item's opened listings.
        Every message goes to a question (the request's own steps keep theirs)."""
        self.asked = True
        count = self.msgs_free()
        if count <= 0 or self.time_left() <= CLOSING + QUESTION_TIME or not self.roles.get("ask"):
            return ""
        self.own_rows()
        self.widen()
        first = [str(x) for x in _items(self.brief.get("ask_first")) if str(x).strip()]
        order = list(range(1, len(self.items) + 1))
        if len(order) > 1:
            # a basket: the items whose listings read in full carry the most attribute keys go first (ties keep the
            # request's order). With fewer messages than items the thin items are the ones left out, and an item with many
            # keys often holds its need further down its list, so it needs the earlier turn (offline replay of the list
            # races' baskets with the shopper's measured rules: every need told 61% -> 74% of tasks, none lost)
            try:
                rich = {n: self.item_richness(n) for n in order}
                order.sort(key=lambda n: -rich[n])
                self.trace.append({"kind": "item_order", "order": order, "keys": {str(n): rich[n] for n in order}})
            except Exception as exc:
                self.trace.append({"kind": "item_order_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
        for lead in (self.main_item, self.story_item):
            if lead in order:
                order.remove(lead)
                order.insert(0, lead)
        try:
            hint = self.read_hints()
        except Exception as exc:
            hint = {}
            self.trace.append({"kind": "hints_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
        # one plan for every item, made at this interview's first message (plan_message); the story reader's plain
        # pointers back their picks in a basket (guard_lane)
        self.lanes = None
        self.strong_hint = dict(hint)
        order.sort(key=lambda n: n not in hint)
        several = len(self.items) > 1
        lists_off = False
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        found: set[int] = set()
        turns: dict[int, int] = {}
        redo: list[tuple[int, str]] = []
        self.lane_ahead = {}
        self.first_told = False
        asks = 0
        while self.msgs_free() > 0 and not self.finished and self.time_left() > CLOSING + QUESTION_TIME:
            number, names = None, []
            if redo:
                number, label = redo.pop(0)
                names = [label]
            else:
                table = self.key_table()
                unfound = [n for n in order if n not in found] or order
                pool = unfound
                turns_now = sorted(pool, key=lambda n: (turns.get(n, 0), order.index(n))) + [n for n in order if n not in pool]
                for turn in turns_now:
                    if turn in hint and not turns.get(turn) and not (first and not sent) \
                            and all(_stem(hint[turn]) != _stem(lab) for n, lab in self.asked_labels if n == turn):
                        number, names = turn, [hint[turn]]
                        size = 1 if lists_off or several else self.list_now(asks, count)
                        if size > 1:
                            # one item: the story's property leads the message's list
                            labels = [hint[turn]] + [x for x in self.plan_message(turn, table, first, sent) if _stem(x) != _stem(hint[turn])]
                            names = self.list_names(turn, labels, size)[:size]
                        break
                    size = 1 if lists_off else self.list_now(asks, count)
                    alt = (self.__dict__.get("story_any") or {}).get(turn)
                    if alt and turns.get(turn) == 1 and turn not in found and not (first and not sent) \
                            and all(_stem(alt) != _stem(lab) for n, lab in self.asked_labels if n == turn) \
                            and all(_stem(alt) != _stem(name) for n, name in self.list_places if n == turn):
                        # the item's first question found nothing: the story's reading leads its next message
                        labels = [alt] + [x for x in self.plan_message(turn, table, first, sent) if _stem(x) != _stem(alt)]
                        names = labels[:1] if size == 1 else self.list_names(turn, labels, size)[:size]
                        number = turn
                        self.trace.append({"kind": "story_next", "item": turn, "label": alt})
                        break
                    if first and not sent:
                        size = 1    # (a request's own question goes out alone)
                    labels = self.plan_message(turn, table, first, sent)
                    names = labels[:1] if size == 1 else self.list_names(turn, labels, size)[:size]
                    if names:
                        number = turn
                        break
            if not names:
                break
            label = names[0]
            text = self.list_question(number, names) if len(names) > 1 else self.question(number, label)
            batch = self.send([(number, label, text)])
            if not batch:
                break
            if self.msg_refused:
                # the store refused the message (its real limit is lower than the one read): no more questions
                self.msg_used -= 1
                self.msg_limit = self.msg_used
                break
            sent += batch
            asks += 1
            turns[number] = turns.get(number, 0) + 1
            # one answer: the light model reads it (the heavy one when the light one fails); an answer that wants a
            # single question to a one-property question is the shopper's way of not minding it: move on
            heard = self.hear(batch, (LIGHT, HEAVY))
            said_free = bool(_items(heard.get("free")))
            if len(names) > 1 and _items(heard.get("crowded")):
                # turned away for naming too many things: at least two of these properties are ones the shopper holds
                # a view on. One item: each goes out again alone next, in the order named. Several items: the first one
                # next, and the others stay in this item's plan for its next turn, after every other item whose need is
                # unfound has had one
                again = names if not several else names[:1]
                redo = [(number, name) for name in again] + [r for r in redo if r[0] != number or r[1] not in names]
                lists_off = True
                self.take_heard(dict(heard, free=[], needs=[]), told)
                self.last_reply[number] = "none"
                self.trace.append({"kind": "list_refused", "names": names})
                continue
            for place, name in enumerate(names):
                self.list_places.setdefault((number, _stem(name)), []).append(place)
            if len(names) > 1:
                named = self.list_named.setdefault(number, [])
                named.extend(n for n in names if n not in named)
                first_words = _stem(label)
                heard = dict(heard, free=[e for e in _items(heard.get("free")) if isinstance(e, dict) and _stem(str(e.get("property") or "")) <= first_words])
            before = len(told)
            had = len(self.items[number - 1].told)
            self.take_heard(heard, told)
            if len(told) > before:
                found.add(number)
            self.settle_list(number, names, self.items[number - 1].told[had:])
            self.last_reply[number] = "need" if len(told) > before else "free" if said_free else "none"
            if asks == 1:
                self.first_told = len(told) > before
        if not sent:
            # nothing was asked (no item had keys of its own to ask about yet): the interview may run once more, after more
            # listings have been read
            if "ask_retry_at" not in self.__dict__ and self.msgs_free() > 0:
                self.asked = False
                self.ask_retry_at = len(self.full)
                self.trace.append({"kind": "interview_empty", "full": len(self.full)})
            return ""
        if told:
            self.version += 1
        try:
            # the items whose answers gave a need first, then (a store needing every word) the others with stated values:
            # a cheapest pick needs every fitting listing in view (race 26: most 'not the best option' failures never
            # saw the cheaper fit)
            rest = [n for n in range(1, len(self.items) + 1) if n not in found and self.items[n - 1].musts] if self.word_mode() != "any" else []
            searched = self.value_search(sorted(found) + rest) if (found or rest) else ""
        except Exception as exc:
            searched = ""
            self.trace.append({"kind": "value_search_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
        lines = [f"Q: {q}\nA: {a}" for _, q, a in sent]
        summary = "Kyo's interviewer asked the shopper (each question used one step):\n" + "\n".join(lines)
        summary += "\nNew firm requirements from these answers: " + ("; ".join(told) if told else "none")
        summary += ". Apply them to every pick (search again with the new values where needed)."
        pointed = [need for _, need in self.refs if any(need in t for t in told)]
        if pointed:
            summary += (" These take their value from another listing: " + " | ".join(pointed) + ". Find that listing, open its page in full,"
                        " and open every listing its page refers to; the last page gives the value, and the order counts only after all of them are opened.")
        if searched:
            summary += "\n" + searched
        if self.queued:
            summary += "\n[notes seen meanwhile] " + " | ".join(self.queued)
            self.queued = []
        return summary

    def list_now(self, asks: int, count: int) -> int:
        """Properties the next message about one item names (lists not turned away): one message allowed - one for one
        item, up to SCARCE_LIST for several; one item - ONE_SIZES by how many messages were sent (asks), the third
        ONE_TOLD_THIRD when the first answer told a need, the last size after that; several items - BASKET_TWO with two
        messages allowed, else BASKET_SIZES by message (the last size after that)."""
        several = len(self.items) > 1
        if count <= 1:
            return SCARCE_LIST if several else 1
        if not several:
            if asks == 2 and self.__dict__.get("first_told"):
                return ONE_TOLD_THIRD
            return ONE_SIZES[min(asks, len(ONE_SIZES) - 1)]
        if count == 2:
            return BASKET_TWO
        return BASKET_SIZES[min(asks, len(BASKET_SIZES) - 1)]

    def settle_list(self, number: int, names: list[str], new: list[str]) -> None:
        """What a message about one item used up. A single: its property. A list answered with a need: its properties up
        to the one answered, and the rest lead the item's next list (a need whose place is not found: the first is used
        and the rest lead in order). A list answered with no need named: the order's only item - every property it
        named (a reply of no preference never says which property it was about; where lists are turned away it means
        the list held no need); one of several items - its first property only, the others lead the item's next list in
        reverse order, the last first (the shopper answers the first property of a list it holds a view on, so a decoy
        named before a need hides it, and that decoy can sit anywhere in the list)."""
        if len(names) <= 1:
            self.asked_labels.extend((number, name) for name in names)
            return
        hit = self.answered_place(names, new) if new else -1
        if hit >= 0:
            used, ahead = names[:hit + 1], names[hit + 1:]
        elif new:
            used, ahead = names[:1], names[1:]
        elif len(self.items) == 1:
            used, ahead = list(names), []
        else:
            used, ahead = names[:1], names[1:][::-1]
        self.asked_labels.extend((number, name) for name in used)
        self.lane_ahead[number] = ahead
        self.trace.append({"kind": "list_settled", "item": number, "used": used, "next": ahead[:4]})

    def answered_place(self, names: list[str], new: list[str]) -> int:
        """The place in a list of the property a new need is about: by the words the need's property shares with a name,
        else by the words its value shares with the values listings show under that name; the earliest such place."""
        shown: dict[str, set[str]] = {}
        for (_, key), seen in self.key_values.items():
            shown.setdefault(_words(key), set()).update(w for v in seen for w in re.findall(r"[a-z0-9]+", str(v)))
        hits = []
        for need in new:
            prop, _, value = need.partition(":")
            scores = [len(_stem(name) & _stem(prop)) for name in names]
            if max(scores, default=0) == 0:
                words = set(re.findall(r"[a-z0-9]+", value.lower()))
                scores = [len(shown.get(_words(name), set()) & words) for name in names]
            if max(scores, default=0) > 0:
                hits.append(scores.index(max(scores)))
        return min(hits) if hits else -1

    def value_search(self, numbers: list[int]) -> str:
        """Right after the questions: for each item whose answers gave a new need, one keyword search with its required
        values together (the newly told first; a lower limit gives its number and unit), again with the told values and
        the item's name when that shows no row of the item's kind; then the first in-budget rows of the item's kind are
        opened. No model turn: the model reads what was found with the interview's summary."""
        plan = self.__dict__.get("word_search")
        if not plan or self.finished or self.left() < self.tail() + VALUE_ROOM or self.time_left() < CLOSING + 30:
            return ""
        name, base, key = plan
        skip = re.compile(VALUE_OPEN, re.I)
        floor = re.compile(VALUE_FLOOR, re.I)
        budget = min(12, self.left() - self.tail() - 4)
        seen: list[str] = []
        limits: set[str] = set()
        pointing = [need for _, need in self.refs]
        for number in numbers:
            item = self.items[number - 1]
            def words_of(needs: list[str]) -> list[str]:
                out = []
                for need in needs:
                    if ":" not in need or need in item.dropped:
                        continue
                    value = need.split(":", 1)[1].strip()
                    # a requirement whose value is on another listing's page: its value once read, else nothing to search
                    # (its own words 'identical to the ... of' matched no listing)
                    ref = next((p for p in pointing if p == need or p in need or need in p), None)
                    if ref is not None:
                        value = str(self.ref_values.get(ref) or "").strip()
                        if not value:
                            continue
                    written = self.listing_writes(value, item)
                    if len(_read_words(value)) >= 4 and not written:
                        # four words or more that no read listing writes: a description, not a value a listing holds
                        continue
                    edge = floor.match(value)
                    if edge and not written:
                        value = (edge.group(1) or edge.group(2) or "").strip()
                        limits.add(value)
                    elif skip.search(value) and not written:
                        # (a value a read listing of the kind writes word for word is a label of the store's own, such
                        # as 'under 1 mbps' or '100-249 mbps': it is searched as it is; race 26 passers searched it so)
                        continue
                    # a word of the property's own name inside the value is no word the listing's value holds ('single
                    # pack' for a pack type: listings write 'single'; the search reads attribute values, not names, and
                    # a query holding 'pack' matched no listing), kept when nothing of three letters would be left
                    value = _search_value(value, lambda alt: self.listing_writes(alt, item))
                    own = set(_read_words(need.split(":", 1)[0]))
                    kept = [w for w in value.split() if w.lower() not in own]
                    if len(kept) < len(value.split()) and any(len(w) >= 3 for w in _read_words(" ".join(kept))):
                        value = " ".join(kept)
                    if value and value not in out:
                        out.append(value)
                return out
            told = words_of(item.told)
            stated = [v for v in words_of(item.musts) if v not in told]
            narrow = self.word_mode() != "any"
            # a lower limit's number is no word of the listings that pass it (at least 25 kg: a 30 kg listing never writes
            # '25'): a store needing every word narrows by exact values only
            exact_told = [v for v in told if v not in limits]
            exact_stated = [v for v in stated if v not in limits]
            if budget <= 2 or not (told or (narrow and exact_stated)):
                continue
            marks = [self.value_word(v, item) for v in told + stated]
            if self.word_mode() == "any" and self.id_sorted() is not False:
                # a store that takes any word: one required value's own distinctive word alone, every page of it; the word
                # with the fewest matches the earlier searches showed first (its pages hold every listing carrying it)
                known = self.word_counts()
                plans = [[w] for w in sorted(dict.fromkeys(marks), key=lambda w: (known.get(w, 10 ** 9), marks.index(w)))][:2]
            elif self.word_mode() == "any":
                # takes any word and lists first the rows holding the most of a query's words (not in listing-id order,
                # race 24): the values together put the listing carrying all of them first
                plans = [told + stated, told + [item.name]] if stated else [told + [item.name], told]
            else:
                plans = [[]]
            for words in plans:
                if self.finished or budget <= 1:
                    break
                if narrow:
                    if not exact_told and not exact_stated:
                        break
                    pages, used, query, count = self.narrow_search(name, base, key, item, exact_told, exact_stated, max(1, budget - 3))
                    words = query.split()
                    self.trace.append({"kind": "narrow", "item": number, "query": query, "count": count, "pages": len(pages),
                                       "reach": self.reach(name), "order": self.id_sorted()})
                else:
                    pages, used = self.read_search(name, base, key, " ".join(words), max(1, budget - 3))
                budget -= used
                if not pages:
                    break
                cat_key = self.category_key()
                caps = [c for c in (self.budget, item.cap) if isinstance(c, (int, float)) and not isinstance(c, bool)]
                cap = min(caps) if caps else None
                rows = [i for observation in pages for i, rec in self.records_in(observation) if self.buyable(i)
                        and (not cat_key or self.label_fit(str(rec.get(cat_key) or (self.rows.get(i) or {}).get(cat_key) or ""), item) >= 2)
                        and (cap is None or (self.price_of(i) or 0) <= cap)]
                rows = list(dict.fromkeys(rows))
                # rows whose own text shows more of the OTHER required values first (the searched word is on nearly every
                # row), then the lower price under a cheapest pick
                cheapest = self.brief.get("pick") == "cheapest"
                rest = [m for m in marks if m not in words]
                rows.sort(key=lambda i: (-self.value_marks(i, rest), (self.price_of(i) if self.price_of(i) is not None else float("inf")) if cheapest else 0))
                seen.append(f"{' '.join(words)!r}" + (f" ({len(pages)} pages)" if len(pages) > 1 else "") + ": " + (", ".join(rows[:6]) or "no row of that kind"))
                if rows:
                    opened = self.fill_facts([i for i in rows if i not in self.full][:min(3, budget)], self.tail() + 4)
                    budget -= len(opened)
                    if opened:
                        seen.append("opened: " + " | ".join(opened)[:2400])
                    break
        if not seen:
            return ""
        self.trace.append({"kind": "value_search", "seen": [x[:200] for x in seen]})
        if self.word_mode() == "any" and self.id_sorted() is not False:
            together = "by each value's own distinctive word (this store's search takes any word)"
        elif self.word_mode() == "any":
            together = "together (this store's search takes any word and lists the rows holding the most of them first)"
        else:
            together = "together as its listings write them, narrowed until the matches fit the pages, every page read"
        return f"[Kyo searched each such item's required values {together} and read the first rows of its kind] " + "\n".join(seen)

    def own_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[tuple[str, str, int, list[str]]]:
        """The key table's rows of the category that fits this item best (another category read so far belongs to another
        item or to a listing the request points at)."""
        item = self.items[number - 1]
        own = self.item_category(item)
        if own is not None:
            return [row for row in table if row[0] == own]
        fits = {label: self.label_fit(label, item) for label, _, _, _ in table}
        best = max(fits.values(), default=0)
        if best <= 0 and (len(self.items) == 1 or not any(self.label_fit(label, it) > 0 for label, _, _, _ in table for it in self.items)):
            # an item whose name no category label matches (and no label fits any item, as when the records carry no
            # category): every key read is its own (a question on none reveals nothing; a basket brief whose item names
            # no label fits once left the planner without keys and the interview sent no question)
            return list(table)
        return [row for row in table if best > 0 and fits[row[0]] == best]

    def item_richness(self, number: int) -> float:
        """The median count of attribute keys on this item's listings read in full; 0.0 when none was read."""
        counts = sorted(len(_fact_block(r) or {}) for r in self.hn_records(number))
        return float(counts[len(counts) // 2]) if counts else 0.0

    def hn_records(self, number: int) -> list[dict[str, Any]]:
        """The listings read in full whose category fits this item best (as own_keys picks the item's category: every
        listing when no category label fits a lone item, or fits no item at all)."""
        item = self.items[number - 1]
        recs = [self.full[i] for i in dict.fromkeys(self.seen_order) if self.full.get(i) and _fact_block(self.full[i])]
        cat_key = self.category_key()
        if not cat_key:
            return recs
        own = self.item_category(item)
        if own is not None:
            # (none read in full yet: no keys rather than another category's keys)
            return [r for r in recs if str(r.get(cat_key) or "") == own]
        groups: dict[str, list[dict[str, Any]]] = {}
        for r in recs:
            groups.setdefault(str(r.get(cat_key) or "listings"), []).append(r)
        fits = {label: self.label_fit(label, item) for label in groups}
        best = max(fits.values(), default=0)
        if best <= 0:
            if len(self.items) == 1 or not any(self.label_fit(label, it) > 0 for label in groups for it in self.items):
                return recs
            return []
        return [r for label, rs in groups.items() if fits[label] == best for r in rs]

    def hn_rank_all(self, numbers: list[int], first: list[str]) -> dict[int, list[str]] | None:
        """The learned plan: each item's keys over its read listings, most likely hidden need first (_hn_order), from one
        RANK_PLAN call for every item and each key's statistics; a key the request asks to check leads. None when no item
        has a listing read in full (the PLAN_ALL plan then runs)."""
        recs = {n: self.hn_records(n) for n in numbers}
        if not any(recs.values()):
            return None
        vals: dict[int, dict[str, list[str]]] = {}
        raw: dict[int, dict[str, list[str]]] = {}
        for n in numbers:
            vals[n], raw[n] = {}, {}
            for r in recs[n]:
                seen: set[str] = set()
                for k, v in (_fact_block(r) or {}).items():
                    nk = _hn_key(k)
                    if not nk or nk in seen:
                        continue
                    seen.add(nk)
                    vals[n].setdefault(nk, []).append(re.sub(r"\s+", " ", str(v).lower()).strip(" ."))
                    raw[n].setdefault(nk, []).append(str(v)[:60])
        shown = [n for n in numbers if vals[n]]
        blocks = []
        for place, n in enumerate(shown, 1):
            rows = sorted(raw[n].items(), key=lambda kv: (-len(kv[1]), kv[0]))
            blocks.append(f"PRODUCT {place}: {self.items[n - 1].name.lower()} - keys on its {len(recs[n])} read listings (key: carried by, different values: examples)\n"
                          + "\n".join(f"- {k}: on {len(vs)}, {len(dict.fromkeys(vs))} different: " + " | ".join(list(dict.fromkeys(vs))[:4]) for k, vs in rows))
        got = self.ask_json(RANK_PLAN + "\n\nREQUEST:\n" + self.request + "\n\n" + "\n\n".join(blocks), [HEAVY, LIGHT], 2400) or {}
        picks: dict[int, list[str]] = {n: [] for n in numbers}
        storied: dict[int, set[str]] = {n: set() for n in numbers}
        for prod in _items(got.get("products")):
            if not isinstance(prod, dict):
                continue
            place = _count(prod.get("product")) or 1
            if not 1 <= place <= len(shown):
                continue
            n = shown[place - 1]
            for r in _items(prod.get("ranked")):
                if not isinstance(r, dict):
                    continue
                lab = str(r.get("key") or "").strip().lower()
                if lab and lab not in picks[n]:
                    picks[n].append(lab)
                    if str(r.get("story") or "").strip():
                        storied[n].add(lab)
        asked_first = _stem(" ".join(first))
        lanes: dict[int, list[str]] = {}
        self.hn_keys = {}
        for n in numbers:
            if not vals[n]:
                lanes[n] = []
                continue
            lane = _hn_order(list(vals[n]), vals[n], len(recs[n]), self.request, picks[n], storied[n])
            lead = [k for k in lane if _stem(k) and _stem(k) <= asked_first]
            lanes[n] = lead + [k for k in lane if k not in lead]
            self.hn_keys[n] = {_stem(k) for k in lane}
            self.trace.append({"kind": "hn_rank", "item": n, "reads": len(recs[n]), "picks": picks[n][:8], "storied": sorted(storied[n])[:4], "lane": lanes[n][:8]})
        return lanes

    def plan_all(self, table: list[tuple[str, str, int, list[str]]], first: list[str]) -> dict[int, list[str]]:
        """One plan for every item at once (the stronger reader of the story first): each item's properties to ask about,
        best first, from its own keys; an item the answer leaves without picks while its listings show keys gets a plan
        in one more call for the items left out (race-24 baskets replayed on the records read before the first question:
        the planner gave every pick to the first item, or none at all, in 8 of 36 plans); then the coverage guard."""
        numbers = list(range(1, len(self.items) + 1))
        learned = self.hn_rank_all(numbers, first)
        if learned is not None:
            self.trace.append({"kind": "plan_all", "lanes": {n: v[:8] for n, v in learned.items()}, "learned": True})
            return learned
        lanes: dict[int, list[str]] = {n: [] for n in numbers}
        hinted: dict[int, set[str]] = {n: set() for n in numbers}
        self.plan_picks(numbers, table, first, lanes, hinted)
        missing = [n for n in numbers if not lanes[n] and self.own_keys(n, table)]
        if missing and len(numbers) > 1 and self.time_left() > CLOSING + QUESTION_TIME:
            self.plan_picks(missing, table, first, lanes, hinted)
            self.trace.append({"kind": "plan_all_missing", "items": missing, "picks": {n: len(lanes[n]) for n in missing}})
        shapes = self.key_shapes()
        for number in lanes:
            lane = self.guard_lane(number, lanes[number], hinted[number], table, first)
            # a key that joins several choices in one (a version picker) follows the item's other picks
            lanes[number] = [x for x in lane if shapes.get(_words(x)) != "joined"] + [x for x in lane if shapes.get(_words(x)) == "joined"]
        self.trace.append({"kind": "plan_all", "lanes": {n: v[:8] for n, v in lanes.items()}, "hinted": {n: sorted(v) for n, v in hinted.items() if v}})
        return lanes

    def plan_picks(self, numbers: list[int], table: list[tuple[str, str, int, list[str]]], first: list[str],
                   lanes: dict[int, list[str]], hinted: dict[int, set[str]]) -> None:
        """One PLAN_ALL call for the items `numbers` (each under its own number): their picks join `lanes`, the picks with
        story words `hinted`. Up to R5_LAST picks for a lone item, LIST_MIXED for each of several (a message about one of
        several items names at most that many before its last messages)."""
        def differ(label: str, name: str) -> str:
            count = self.key_distinct.get((label, name))
            return f", {count} different value{'s' if count != 1 else ''}" if isinstance(count, int) else ""
        shapes = self.key_shapes()

        def joined(name: str) -> str:
            # (race-24 baskets replayed: with this mark the planner put such keys among an item's first three picks 11
            # times instead of 32, and the hidden need among the first three 45 times in 80 instead of 39)
            return " [values join several choices in one: ask last]" if shapes.get(_words(name)) == "joined" else ""
        items, blocks = [], []
        for number in numbers:
            item = self.items[number - 1]
            settled = "; ".join(m for m in item.musts + item.told if m not in item.dropped) or "nothing"
            items.append(f"item {number}: {item.name} - settled by the request: {settled}")
            rows = self.own_keys(number, table)
            blocks.append(f"item {number} ({item.name}):\n" + ("\n".join(
                f"- {name} (on {carried} of {self.__dict__.get('label_reads', {}).get(label, carried)}{differ(label, name)}): " + " | ".join(values) + joined(name)
                for label, name, carried, values in rows) or "(no full listing records yet)"))
        count = R5_LAST if len(self.items) == 1 else LIST_MIXED
        prompt = PLAN_ALL.replace("COUNT", str(count)) + "\n\nREQUEST:\n" + self.request + "\n\nITEMS:\n" + "\n".join(items)
        if first:
            prompt += "\n\nASK FIRST (the request asks to be asked about these):\n" + "\n".join(first)
        prompt += "\n\nATTRIBUTE KEYS SEEN ON EACH ITEM'S LISTINGS:\n" + "\n".join(blocks)
        plan = self.ask_json(prompt, [HEAVY, LIGHT], 2400) or {}
        for pick in _items(plan.get("ask")):
            if not isinstance(pick, dict):
                continue
            number = _count(pick.get("item")) or (numbers[0] if len(numbers) == 1 else 0)
            if number not in numbers or number not in lanes:
                continue
            # one property per label: a label naming two is cut to the first
            label = re.split(r"\s+(?:and|or)\s+|[/,;(]", str(pick.get("label") or ""))[0].strip().rstrip("?.")
            if not label or len(label.split()) > 5 or any(_words(label) == _words(x) for x in lanes[number]):
                continue
            lanes[number].append(label)
            if str(pick.get("hint") or "").strip():
                hinted[number].add(_words(label))

    def guard_lane(self, number: int, lane: list[str], hinted: set[str], table: list[tuple[str, str, int, list[str]]], first: list[str]) -> list[str]:
        """The coverage guard on one item's plan. A pick the story backs (one item: any hinted pick; several items: the
        story reader's plain pointer, read_hints) or the request asks to check keeps its place and leads. Among the first
        three picks, another pick gives way to one of the item's GUARD_TOP most carried keys when that key is carried by a
        share of the item's read listings at least GUARD_GAP larger (the displaced pick follows the first three); once
        FLOOR_READS listings are read, a pick fewer than KEY_FLOOR of them carry comes after the carried ones."""
        rows = self.own_keys(number, table)
        if not rows:
            return lane
        reads = max(1, max(self.__dict__.get("label_reads", {}).get(label, carried) for label, _, carried, _ in rows))
        share = {_words(name): carried / reads for _, name, carried, _ in rows}

        def share_of(label: str) -> float:
            if _words(label) in share:
                return share[_words(label)]
            return max((v for k, v in share.items() if _stem(k) == _stem(label)), default=0.0)
        strong = (self.__dict__.get("strong_hint") or {}).get(number)
        asked_first = _stem(" ".join(first))

        def backed(label: str) -> bool:
            if bool(_stem(label)) and _stem(label) <= asked_first:
                return True
            return _words(label) in hinted and (len(self.items) == 1 or bool(strong and _stem(strong) == _stem(label)))
        stated = [_stem(m.split(":")[0]) for m in self.items[number - 1].musts]
        top = [k for k in self.item_keys(number, table, GUARD_TOP + len(stated)) if not any(s and s == _stem(k) for s in stated)][:GUARD_TOP]
        lane = list(lane)
        for key in top:
            if any(_words(key) == _words(x) for x in lane[:3]):
                continue
            weak = next((i for i, x in enumerate(lane[:3]) if not backed(x) and share_of(x) + GUARD_GAP <= share_of(key)), None)
            if weak is None:
                continue
            moved = lane[weak]
            rest = [x for x in lane if _words(x) not in (_words(key), _words(moved))]
            lane = rest[:weak] + [key] + rest[weak:]
            lane.insert(min(3, len(lane)), moved)
        if reads >= FLOOR_READS:
            carried = [x for x in lane if backed(x) or share_of(x) * reads >= KEY_FLOOR]
            lane = carried + [x for x in lane if x not in carried]
        lead = [x for x in lane if backed(x)]
        return lead + [x for x in lane if x not in lead]

    def plan_message(self, number: int, table: list[tuple[str, str, int, list[str]]], first: list[str], sent: list[tuple[int, str, str]]) -> list[str]:
        """The open properties for this message about one item, best first: the interview's plan for this item (plan_all,
        made once from this item's own keys; labels no key names are dropped once the item has opened listings), then
        properties earlier messages named after their first three and no answer settled, then the item's own most carried
        keys. A property an answer settled or one of an earlier message's first three names is not asked again."""
        item = self.items[number - 1]
        keys = self.own_keys(number, table)
        if self.__dict__.get("lanes") is None:
            self.lanes = self.plan_all(table, first)
        own = [_stem(name) for _, name, _, _ in keys] + sorted((self.__dict__.get("hn_keys") or {}).get(number, ()), key=sorted)
        # the plan's labels not asked about yet: the first of them leads this message
        done = [_stem(label) for n, label in self.asked_labels if n == number]
        plan = {"labels": [x for x in self.lanes.get(number) or [] if _stem(x) not in done]}
        chosen: list[str] = []
        for raw in _items(plan.get("labels")):
            # one property per label: a label naming two is cut to the first
            label = re.split(r"\s+(?:and|or)\s+|[/,;(]", str(raw or ""))[0].strip().rstrip("?.")
            # a label no key of this item's listings names reveals nothing (unless the request asks to check it)
            known = not own or any(_stem(label) == k for k in own) or (not sent and any(_stem(label) <= _stem(line) for line in first))
            if label and known and len(label.split()) <= 5 and not self.foreign_key(number, label, table) and all(_words(label) != _words(x) for x in chosen):
                chosen.append(label)
        self.trace.append({"kind": "plan_message", "item": number, "labels": chosen})
        pick = chosen[0] if chosen else None
        for name in self.list_named.get(number, []):
            if all(_words(name) != _words(x) for x in chosen):
                chosen.append(name)
        for name in self.item_keys(number, table, 14):
            if all(_words(name) != _words(x) for x in chosen):
                chosen.append(name)
                self.topup.add(name)
        told = [_stem(t.split(":")[0]) for t in item.told]
        stated = [_stem(t.split(":")[0]) for t in item.musts]
        # a key one of whose listing values the request itself names ("<value> <product>") is settled by the request even
        # when the brief did not write it down as a requirement: it goes last
        req_words = self.item_lines(item)
        said = {_stem(name) for label, name, _, _ in keys
                if any(len(v) >= 3 and re.search(r"[a-z]", v) and f" {v} " in req_words
                       for v in (" ".join(re.findall(r"[a-z0-9]+", x.lower())) for x in self.key_values.get((label, name), ())))}
        asked = [_stem(label) for n, label in self.asked_labels if n == number]
        # a property an answer settled or a message led with is not asked again under any spelling that holds its words; a
        # property the request states is skipped among the code's own keys (the model already saw the request)
        left = [label for label in chosen
                if not any(k and k <= _stem(label) for k in told)
                and not any(k and k == _stem(label) for k in stated)
                and not (label in self.topup and any(k and (k <= _stem(label) or _stem(label) <= k) for k in stated))
                and not any(_stem(label) == a for a in asked)]
        if (self.__dict__.get("hn_keys") or {}).get(number):
            # a learned plan already weighs a key whose value the request names (value_in_req): keep its order
            said = set()
        if not any(n == number for n, _ in self.list_places):
            return [label for label in left if _stem(label) not in said] + [label for label in left if _stem(label) in said]
        ahead = (self.__dict__.get("lane_ahead") or {}).get(number)
        if ahead is not None:
            # the last list about this item: its unused properties first, in the order set when its answer was read
            # (settle_list), then the rest of the plan in its own order
            front = list(dict.fromkeys(label for a in ahead for label in left if _stem(label) == _stem(a)))
            order = front + [label for label in left if label not in front]
            return [label for label in order if _stem(label) not in said] + [label for label in order if _stem(label) in said]
        # a later message about this item: the model's first pick when no list named it yet (it usually follows the request's
        # story), then every other property by its weight (KEY_PRIOR by its rank among the item's most carried keys) times
        # the chance that each earlier place in a list left it uncovered (a never-named key keeps its whole weight)
        ranked = [stem for stem in (_stem(name) for name in self.item_keys(number, table, 40)) if stem not in said]

        def missed(label: str) -> float:
            chance = 1.0
            for place in self.list_places.get((number, _stem(label)), []):
                chance *= 1.0 - LIST_REACH[min(place, len(LIST_REACH) - 1)]
            return chance

        def prior(label: str) -> float:
            stem = _stem(label)
            rank = ranked.index(stem) if stem in ranked else len(KEY_PRIOR)
            return KEY_PRIOR[rank] if rank < len(KEY_PRIOR) else 0.01
        lead = pick if pick in left and (number, _stem(pick)) not in self.list_places and _stem(pick) not in said else None
        rest = sorted((label for label in left if label != lead), key=lambda label: (_stem(label) in said, -prior(label) * missed(label)))
        return ([lead] if lead else []) + rest

    def item_lines(self, item: Item) -> str:
        """The request's sentences that name this item (a word of its name), as plain lowercase words between spaces; ''
        when none does. Only these settle a property by naming its value: a story sentence's adjective names no value of the product."""
        own = {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", item.name.lower())}
        lines = [line for line in re.split(r"(?<=[.!?;])\s+", self.request)
                 if own & {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", line.lower())}]
        return (" " + " ".join(re.findall(r"[a-z0-9]+", " ".join(lines).lower())) + " ") if lines else ""

    def item_keys(self, number: int, table: list[tuple[str, str, int, list[str]]], limit: int = 4) -> list[str]:
        """The most carried keys of the category that matches an item (its label or the words of its name)."""
        item = self.items[number - 1]
        settled = " ".join(item.musts).lower()
        # only the category that fits this item best: in a bundle another item's shelf can share a word with it
        fits = {label: self.label_fit(label, item) for label, _, _, _ in table}
        best = max(fits.values(), default=0)
        rows: list[tuple[bool, int, bool, int, int, str]] = []
        once: list[str] = []
        for order, (label, name, carried, values) in enumerate(table):
            # (one item whose name no category label matches: every key read is its own)
            near = (best > 0 and fits[label] == best) or (best <= 0 and len(self.items) == 1)
            if near and name not in settled and name not in once and all(name != r[5] for r in rows):
                if carried < 2:
                    once.append(name)   # a key one opened listing carries comes last
                    continue
                # most carried first; a key whose values are bare figures with a unit after a word-valued one carried as
                # often; then the one showing more different values (a need tells listings apart)
                measured = sum(1 for v in values if re.match(r"^\s*[\d.,/x -]+\s*[a-z]{0,6}\s*$", v)) * 2 > len(values)
                # a key whose value differs on every listing carrying it reads as a list of purchase options or an
                # identifier and comes after the others, unless its values share words (a maker or series word with a
                # different model on each listing): that is a property like any other
                seen = sorted((self.__dict__.get("key_values") or {}).get((label, name)) or set(values))
                distinct = self.key_distinct.get((label, name), len(set(values)))
                recur = sum(1 for v in seen if set(re.findall(r"[a-z]{3,}", v)) & set(re.findall(r"[a-z]{3,}", " ".join(o for o in seen if o != v))))
                apart = carried >= 3 and distinct >= carried and recur * 2 < len(seen)
                rows.append((apart, -carried, measured, -distinct, order, name))
        shapes = self.key_shapes()
        ranked = [r[5] for r in sorted(rows)]
        plain = [n for n in ranked if not shapes.get(_words(n))]
        return (plain + [n for n in ranked if shapes.get(_words(n)) in ("bundle", "joined")] + once + [n for n in ranked if shapes.get(_words(n)) == "code"])[:limit]

    def key_shapes(self) -> dict[str, str]:
        """How each attribute key's values look across every opened listing (keys by their plain words): "code" when most
        values are links, or single letter-and-digit tokens that differ on nearly every listing (they name a listing, its
        media or its model, not a property a shopper picks); "bundle" when most values pack three or more features into
        one; else "". Such keys are asked after the others."""
        full = self.__dict__.get("full") or {}
        mark = len(full)
        cached = self.__dict__.get("shapes_cache")
        if cached and cached[0] == mark:
            return cached[1]
        values: dict[str, list[str]] = {}
        for record in full.values():
            for key, value in (_fact_block(record) or {}).items():
                text = str(value).strip().lower()
                if text:
                    values.setdefault(_words(key), []).append(text)
        out: dict[str, str] = {}
        for name, seen in values.items():
            link = sum(1 for v in seen if "://" in v or v.startswith("www."))
            token = [v for v in seen if " " not in v and len(v) >= 6 and re.search(r"\d", v) and re.search(r"[a-z]", v)]
            packed = sum(1 for v in seen if len([p for p in re.split(r"[,;]", v) if p.strip()]) >= 3)
            if link >= SHAPE_CODED * len(seen) or (len(seen) >= 3 and len(token) >= SHAPE_CODED * len(seen) and len(set(token)) >= 0.8 * len(token)):
                out[name] = "code"
            elif packed >= SHAPE_PACKED * len(seen):
                out[name] = "bundle"
            elif re.search(PICKER_KEY, name) or (len(seen) >= 3 and sum(1 for v in seen if re.search(JOIN_MARK, v)) >= SHAPE_JOINED * len(seen)
                                                  and len(set(seen)) >= 0.7 * len(seen)):
                out[name] = "joined"
            else:
                out[name] = ""
        self.shapes_cache = (mark, out)
        return out

    def list_names(self, number: int, labels: list[str], limit: int = LIST_SIZE) -> list[str]:
        """The properties of one message in the plan's order (keys the request hints at, then keys an earlier message named
        after its first three, then the listed keys in order), no two spellings of one property, up to `limit`."""
        names: list[str] = []
        own = _stem(self.items[number - 1].name)

        def same(a: str, b: str) -> bool:
            # one property under two spellings: equal words, equal letters without spaces, or words that differ only by
            # one- or two-letter marks or the item's own name ("<key>" / "<mark> <key>", "<key>" / "<item> <key>"); a
            # key whose extra words say more ("<key>" / "<key> <other word>") is another property
            wa, wb = _stem(a), _stem(b)
            if wa == wb or re.sub(r"[^a-z0-9]", "", a.lower()) == re.sub(r"[^a-z0-9]", "", b.lower()):
                return True
            small, big = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
            return bool(small) and small < big and all(len(w) <= 2 or w in own for w in big - small)
        for name in labels:
            if len(names) < limit and not any(same(name, n) for n in names):
                names.append(name)
        return names

    def list_question(self, number: int, names: list[str]) -> str:
        return f"Which {', '.join(names[:-1])} or {names[-1]} would you like for the {self.items[number - 1].name}?"

    def question(self, number: int, label: str) -> str:
        return f"What {label} would you like for the {self.items[number - 1].name}?"

    def send(self, questions: list[tuple[int, str, str]], floor: int = 6) -> list[tuple[int, str, str]]:
        tool = self.roles["ask"]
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
            answer = reply.get("observation")
            words = self.spoken(answer)
            sent.append((number, text, words))
            self.done_log.append(f"step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})")
            self.done_steps.append(self.step)
            self.trace.append({"kind": "ask", "q": text, "a": words[:300]})
            self.msg_refused = isinstance(answer, dict) and bool(answer.get("error"))
            if self.msg_refused:
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        """Add what the answers stated to the ledger; `told` collects the new requirements for the summary."""
        many = len(self.items) > 1
        for entry in _items(heard.get("needs")):
            if not isinstance(entry, dict) or not str(entry.get("need") or "").strip():
                continue
            number = min(max(1, _count(entry.get("item")) or 1), len(self.items))
            need = str(entry["need"]).strip()
            if need not in self.items[number - 1].told:
                self.items[number - 1].told.append(need)
                told.append(f"item {number}: {need}" if many else need)
            if entry.get("points") is True and (number, need) not in self.refs:
                self.refs.append((number, need))
        for entry in _items(heard.get("drop")):
            if isinstance(entry, dict) and str(entry.get("property") or "").strip():
                item = self.items[min(max(1, _count(entry.get("item")) or 1), len(self.items)) - 1]
                gone = _words(str(entry["property"]).split(":")[0])
                hit = [m for m in item.musts + item.told if m not in item.dropped and _words(m.split(":")[0]) == gone]
                item.dropped.extend(hit)
                told.extend(f"dropped {m}" for m in hit)
        for entry in _items(heard.get("free")):
            if isinstance(entry, dict) and entry.get("property"):
                number = min(max(1, _count(entry.get("item")) or 1), len(self.items))
                self.items[number - 1].free.append(str(entry["property"]))
        if isinstance(heard.get("budget"), (int, float)) and not isinstance(heard.get("budget"), bool) and heard["budget"] > 0:
            self.budget = heard["budget"]

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...] = (HEAVY, LIGHT)) -> dict[str, Any]:
        prompt = HEAR + "\n\nITEMS:\n" + "\n".join(f"item {n}: {it.name}" for n, it in enumerate(self.items, 1))
        prompt += "\n\nQUESTIONS AND ANSWERS:\n" + "\n".join(f"{i}. ({f'about item {n}' if n else 'about the items it names'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1))
        return self.ask_json(prompt, list(models), 1500) or {}

    def gate(self, stage: str) -> tuple[bool, str]:
        """Right before a checkout ("order") or an ending without a purchase ("end"): the steps the request asks for at
        that point, done by the model's choice of store calls (a message to the shopper, a page, any store tool) until
        it finds none missing for the cart as it is now. Returns whether to go on, and what to tell the agent."""
        steps = [p for p in self.process if p["when"] == stage]
        if not steps or self.finished or not self.gate_due(stage):
            return True, ""
        ending = {self.roles.get("buy"), self.roles.get("refuse")} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}"
                 for t in self.tools if t["function"]["name"] not in ending]
        said: list[str] = []
        nudged = False
        for _ in range(GATE_ROUNDS):
            prompt = (GATE.replace("STAGE", "place the order" if stage == "order" else "end without a purchase")
                      + "\n\nREQUEST:\n" + self.request + "\n\nSTEPS DUE NOW:\n" + "\n".join(f"- {p['step']}" for p in steps)
                      + "\n\nLEDGER:\n" + self.ledger() + "\n\nCART NOW: " + self.cart_text()
                      + "\n\nRECORD (messages and step calls so far):\n" + ("\n".join(f"{i}. {line}" for i, line in enumerate(self.done_log, 1)) or "(nothing yet)")
                      + ("\n\nSTORE NOTES SEEN:\n" + "\n".join(self.notes[-4:]) if self.notes else "")
                      + f"\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {'order' if stage == 'order' else 'ending'} itself takes one)"
                      + "\n\nTOOLS:\n" + "\n".join(tools))
            # the light model decides; after a nudge, the heavy one
            got = self.ask_json(prompt, [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY], 2000)
            if got is None:
                break
            told: list[str] = []
            hold = ""
            if said:
                # what a reply to the gate's own call asks for (earlier answers are the interviewer's to read)
                self.take_heard({"needs": got.get("needs")}, told)
                hold = str(got.get("hold") or "").strip()
            call = got.get("call") if isinstance(got.get("call"), dict) else None
            self.trace.append({"kind": "gate", "stage": stage, "call": _clip(call, 200), "steps": _clip(got.get("steps"), 120), "hold": hold[:200], "told": told})
            if told or hold:
                self.version += 1
                return False, ("Before going on, Kyo did the steps the request asks for:\n" + "\n".join(said) + "\n" if said else "") + (
                    "The shopper's reply changes the task: " + "; ".join(told + ([hold] if hold else [])) + ". Fix the cart for it, then check out again.")
            name = str((call or {}).get("tool") or "")
            # a step called done must point at the record line that did it; at the order, a step that takes a
            # message is about the final cart, so its line must come after the cart last changed
            shown = [e for e in _items(got.get("steps")) if isinstance(e, dict)]
            talk = stage == "order" and any(p["messages"] > 0 for p in steps)
            lines = range(1, len(self.done_log) + 1)
            proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
            unproven = [e for e in shown if e.get("done") is not True or not any((_count(n) or 0) in proof for n in _items(e.get("lines")))]
            if not call and unproven and not said and not nudged and self.roles.get("ask") and self.msg_used < self.msg_limit and self.left() >= 2:
                nudged = True
                self.trace.append({"kind": "gate_unproven", "steps": _clip(unproven, 120)})
                self.done_log.append(f"(Kyo: no line made since the cart last changed at step {self.cart_at} shows " + "; ".join(str(e.get("step") or "") for e in unproven)[:200]
                                     + f" done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)")
                self.done_steps.append(-1)
                continue
            if not call or name not in self.schemas or name in ending:
                if not call:
                    self.gate_ok.add((stage, self.cart_mark() + f"#{self.version}"))
                break
            if self.left() < 2 or (name == self.roles.get("ask") and self.msg_used >= self.msg_limit):
                break
            faults: list[str] = []
            args = _shape(call.get("args") if isinstance(call.get("args"), dict) else {}, self.schemas[name], "args", faults)
            if faults:
                break
            if name == self.roles.get("ask"):
                text = next((v for v in args.values() if isinstance(v, str)), "")
                batch = self.send([(1, "", text)], 1)
                if not batch:
                    break
                self.gate_msgs += 1
                said.append(f"Q: {text}\nA: {batch[0][2]}")
                continue
            reply = self.act(name, args)
            if reply is None:
                break
            seen = reply.get("observation")
            self.absorb(seen)
            self.done_log.append(f"step {self.step}: {name} {_dump(args)} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})")
            self.done_steps.append(self.step)
            said.append(f"{name} {_dump(args)} -> {self.show(seen)[:400]}")
        return True, ("Before going on, Kyo did the steps the request asks for:\n" + "\n".join(said)) if said else ""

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
        return " ".join(found)[:800] if found else _dump(observation)[:400]

    # ---------- notes inside tool results ----------
    def loose_lines(self, observation: Any) -> list[str]:
        lines: list[str] = []
        if isinstance(observation, dict) and not self.ident(observation):
            for key, value in observation.items():
                if isinstance(value, str) and len(value.split()) >= 5:
                    lines.append(value)
                elif isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                    lines.extend(v for v in value if len(v.split()) >= 5)
                elif isinstance(value, dict) and not self.ident(value, False, 1):
                    for inner in value.values():
                        if isinstance(inner, str) and len(inner.split()) >= 6:
                            lines.append(inner)
        return [line for line in lines if line not in self.heard]

    def take_note(self, lines: list[str]) -> str:
        self.heard.update(lines)
        prompt = NOTE + "\n\nITEMS AND REQUIREMENTS NOW:\n" + self.ledger() + "\n\nTHE NOTE:\n" + "\n".join(lines)
        got = self.ask_json(prompt, [LIGHT, SPARE], 1200) or {}
        gone = [str(g) for g in _items(got.get("gone")) if isinstance(g, (str, int))]
        self.unavailable.update(g for g in gone if g in self.rows)
        self.note_sold = bool(gone) or got.get("sold_out") is True
        if self.note_sold and len(lines) == 1:
            # only a note that is nothing but the sell-out is remembered: the same words later mean the same thing
            self.sold_lines.update(lines)
        if got.get("kind") not in (None, "change"):
            return ""
        changed = []
        budget = got.get("budget")
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 and budget != self.budget:
            self.budget = budget
            changed.append(f"budget now {budget}")
        added: set[str] = set()
        drops = [e for e in _items(got.get("drop")) if isinstance(e, dict) and str(e.get("need") or "").strip()]
        adds = [e for e in _items(got.get("add")) if isinstance(e, dict) and str(e.get("need") or "").strip()]
        for entry in drops:
            item = self.items[min(max(1, _count(entry.get("item")) or 1), len(self.items)) - 1]
            target = str(entry["need"]).strip()
            live = [m for m in item.musts + item.told if m not in item.dropped]
            hit = [m for m in live if m == target]
            if not hit:
                hit = [m for m in live if _words(m.split(":")[0]) == _words(target.split(":")[0])][:1]
            item.dropped.extend(hit or [target])
            changed.append(f"dropped {target}")
        for entry in adds:
            item = self.items[min(max(1, _count(entry.get("item")) or 1), len(self.items)) - 1]
            need = str(entry["need"]).strip()
            if need in item.dropped:
                item.dropped.remove(need)
            if need not in item.musts + item.told:
                item.told.append(need)
            added.add(need)
            changed.append(f"added {need}")
        if gone:
            changed.append("unavailable: " + ", ".join(gone))
        if got.get("price_moved") is True:
            changed.append("a price changed")
        summary = str(got.get("summary") or "").strip()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or "; ".join(changed))
            self.rearm()
        return (summary + (" (" + "; ".join(changed) + ")" if changed else "")).strip()

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        return out

    def stated_fit(self, ident: str, need: str) -> bool | None:
        """Whether an opened listing's own attributes state one requirement ("property: value"), read by code only where
        that is plain: the attributes whose keys name the property decide. True when one of them holds every word of the
        value (for a list of values, of one of them; a figure only as the same words); False when such attributes exist
        and none does; None when no key names the property, or the value is a limit, a negation or a pointer to another
        listing."""
        prop, _, value = need.partition(":")
        prop, value = prop.strip(), " ".join(value.lower().split())
        # ('only' / 'just' at a value's ends stress it: a listing writing the value without them states it)
        value = EMPHASIS.sub("", value).strip()
        if not prop or not value or re.search(VALUE_OPEN, value, re.I) or re.search(VALUE_FLOOR, value, re.I):
            return None
        block = _fact_block(self.full.get(ident) or {}) or {}
        keys = [k for k in block if str(block[k]).strip() and _names(_stem(prop), _stem(k))]
        if RANGE_VALUE.match(value):
            # a required range: a figure inside it states it (a race 26 shopper wanted '100-249 mbps', and the listing
            # that passed wrote '100 mbps')
            got = [_range_fit(value, block[k]) for k in keys]
            return True if any(g is True for g in got) else False if got and all(g is False for g in got) else None
        wants = [_stem(o) for o in re.split(r"\s*(?:,|/|\bor\b)\s*", value) if o.strip()]
        if not wants or not all(wants):
            return None
        if not keys:
            # no key names the property: a short attribute value that holds every word of the required value states it
            # (a listing's variant field: in race 25 listings stating a required value only there passed); otherwise unknown
            short = [str(v) for v in block.values() if isinstance(v, str) and 0 < len(v) <= SHORT_VALUE]
            return True if any(w <= _stem(v) for v in short for w in wants) else None
        return any(w <= _stem(str(block[k])) for k in keys for w in wants)

    def evidence(self, observation: Any) -> str:
        ids: list[str] = []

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
            return ""
        many = len(self.items) > 1
        lines = []
        for ident in ids[:12]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            parts = []
            for number, need in needs[:8]:
                prop = need.split(":", 1)[0].strip()
                hits = [f"{k}={str(v)[:50]}" for k, v in block.items() if _names(_stem(prop), _stem(k))]
                tag = f"(item {number}) " if many else ""
                if hits:
                    parts.append(f"{tag}{prop} -> " + ", ".join(hits[:3]))
            if parts:
                lines.append(f"{ident}: " + "; ".join(parts))
        if not lines:
            return ""
        return "[evidence: keys whose names contain a requirement's property; one naming a different property (another part or aspect) decides nothing, and a key with another name may still hold the same property] " + " | ".join(lines)

    # ---------- checks ----------
    def cart_text(self) -> str:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        # a cart view older than the last cart change would show lines that are gone
        return "lines by Kyo's record of the cart calls (listing: units): " + _dump(self.cart_lines)

    def cart_ids(self) -> list[str]:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            text = _dump(self.cart_view)
            return [i for i in self.rows if i in text]
        return list(self.cart_lines)

    def record_of(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident)
        return _dump(_clip(record, 400))[:3000] if record else "(no record seen)"

    def others(self, skip: list[str], limit: int = 30) -> str:
        lines = []
        order = list(reversed(self.seen_order))
        if self.brief.get("pick") == "cheapest":
            # listings whose attributes were read first, each group cheapest first
            order.sort(key=lambda i: (i not in self.full, self.price_of(i) if self.price_of(i) is not None else float("inf")))
        for ident in order:
            if ident in skip or self.sold_out(ident):
                continue
            record = self.full.get(ident) or self.rows.get(ident)
            lines.append(_dump(_clip(record, 160))[:900])
            if len(lines) >= limit:
                break
        return "\n".join(lines)

    def check_key(self, ids: list[str]) -> str:
        return "|".join(sorted(ids)) + f"#{self.version}"

    def check_cart(self, ids: list[str] | None = None, limit: float = SPEND_SOFT) -> str:
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or self.cost > limit or not ids:
            return ""
        self.checked.add(key)
        prompt = CHECK + "\n\nREQUEST:\n" + self.request + "\n\nREQUIREMENTS IN FORCE:\n" + self.ledger()
        if lead:
            quantity = "; ".join(f"item {n}: quantity {it.qty}" for n, it in enumerate(self.items, 1))
            prompt += "\n\nCART (planned, judge these listings as if they were carted at the requested quantities: " + quantity + "):\n" + ", ".join(ids)
        else:
            prompt += "\n\nCART:\n" + self.cart_text()
        prompt += "\n\nRECORDS OF THE CART'S LISTINGS:\n" + "\n".join(f"{i}: " + ("SOLD OUT (the store says it can no longer be bought). " if self.sold_out(i) else "") + self.record_of(i) for i in ids)
        depts = self.dept_lines(ids)
        if depts:
            prompt += "\n\nCATEGORIES (each cart line's store category; per item, the store categories seen whose names share the item's words):\n" + depts
        ranked = self.brief.get("pick") in ("cheapest", "most", "least")
        if ranked:
            prompt += "\n\nOTHER LISTINGS SEEN (newest first):\n" + self.others(ids, 15)
        if not lead and not ranked and self.checker()[0] == HEAVY:
            # a held cart with no pick rule: the light model checks first and the heavy one only reviews a rejection
            got = self.ask_json(prompt, [LIGHT], 1500)
            if not got or got.get("ok") is False:
                got = self.ask_json(prompt, [HEAVY], 1500) or got
        else:
            got = self.ask_json(prompt, self.checker(), 1500)
        self.trace.append({"kind": "check", "cart": ids, "got": got})
        self.verdicts[key] = bool(got) and got.get("ok") is not False
        if not got or got.get("ok") is not False:
            return ""
        self.leads = [i for i in self.leads if i not in ids]
        problems = [str(p) for p in _items(got.get("problems"))][:5]
        better = [str(b) for b in _items(got.get("better")) if str(b) in self.rows and not self.sold_out(str(b))][:4]
        text = "A careful review says this cart is not right yet: " + "; ".join(problems or ["see the requirements"])
        if better:
            text += ". Listings that look better: " + ", ".join(better)
        return text + ". Fix the cart (or show the review is wrong by re-reading the records), then check out."

    def dept_lines(self, ids: list[str]) -> str:
        """Each cart line's store category, and per item the categories seen whose names share the item's words: a
        neighbouring category (a near kind of product on another shelf) shows up next to the right one."""
        key = self.category_key()
        if not key:
            return ""
        labels: list[str] = []
        for ident in self.seen_order:
            label = str((self.rows.get(ident) or {}).get(key) or "").strip()
            if label and label not in labels:
                labels.append(label)
        out = []
        for ident in ids:
            label = str((self.rows.get(ident) or {}).get(key) or "").strip()
            if label:
                out.append(f"{ident}: category {label!r}")
        for number, item in enumerate(self.items, 1):
            near = sorted((label for label in labels if self.label_fit(label, item)), key=lambda label: -self.label_fit(label, item))
            if near:
                out.append(f"item {number} ({item.name}): categories seen whose names share its words: " + ", ".join(repr(l) for l in near[:4]))
        return "\n".join(out)

    def trail(self) -> tuple[str, bool]:
        """Before a checkout: each requirement whose value is on another listing has every page of its chain opened.
        Kyo opens the links it can name itself; a link nobody has found yet holds the checkout back (twice at most).
        Returns what it saw and whether to hold the checkout."""
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        # a chain's links are pages: the page view (the offer view when it is apart from the attributes view)
        tool = self.roles.get("offer") or self.roles.get("open")
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        while pending and self.trails < 6 and self.cost < SPEND_HARD and self.time_left() > CLOSING:
            self.trails += 1
            records = []
            for ident in self.recent_ids(60, lambda i: True):
                # an opened page is the page view's record (with the attributes when they were read too)
                record = (self.full.get(ident) or self.rows.get(ident)) if ident in self.opened else None
                if record:
                    records.append("OPENED " + _dump(_clip(record, 300))[:1400])
                else:
                    records.append("ROW " + _dump(_clip(self.rows.get(ident), 80))[:300])
            prompt = TRAIL + "\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n" + "\n".join(pending)
            prompt += "\n\nRECORDS (newest first):\n" + "\n".join(records)
            got = self.ask_json(prompt, [LIGHT, HEAVY], 1800) or {}
            self.trace.append({"kind": "trail", "pending": pending, "got": _clip(got, 150)})
            reach: list[str] = []
            lost = []
            for chain in _items(got.get("chains")):
                if not isinstance(chain, dict):
                    continue
                need = next((p for p in pending if p == str(chain.get("need") or "").strip()), None) or (pending[0] if len(pending) == 1 else None)
                if not need:
                    continue
                links = [l for l in _items(chain.get("links")) if isinstance(l, dict)]
                ids = [str(l.get("id") or "").strip() for l in links]
                if chain.get("done") is True and links and all(i in self.opened for i in ids) and str(chain.get("value") or "").strip() \
                        and ids[-1] and self.sends_on(ids[-1], need.split(":", 1)[0]):
                    # the last page shows a value but its own words send this property on ("for <property>, see the
                    # ... , not this item"): the chain goes on, and its value is the next page's
                    self.trace.append({"kind": "trail_onward", "need": need, "page": ids[-1]})
                    lost.append(f"{need} -> find the listing the page of {ids[-1]} sends this property on to")
                    continue
                if chain.get("done") is True and links and all(i in self.opened for i in ids) and str(chain.get("value") or "").strip():
                    self.ref_values[need] = str(chain["value"]).strip()
                    if str(chain.get("rule_value") or "").strip():
                        self.ref_rules[need] = str(chain["rule_value"]).strip()
                    self.version += 1
                    continue
                closed = [i for i in ids if i in self.rows and i not in self.opened]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    about = next((str(l.get("about") or "") for l, i in zip(links, ids) if i not in self.rows), "") or "the listing it points at"
                    lost.append(f"{need} -> find {about}")
            pending = [p for p in pending if p not in self.ref_values]
            if not reach or not tool or not target or self.left() < len(reach) + 4 or self.finished:
                break
            for ident in reach[: max(0, min(3, 6 - len(seen)))]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), "args", faults)
                if faults:
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get("observation"))
                seen.append(f"{ident}: " + self.show(reply.get("observation"))[:1500])
        text = ""
        if seen:
            text += "[Kyo opened the pages a requirement points at]\n" + "\n".join(seen) + "\n"
        if self.ref_values:
            text += "[values read from the pages requirements point at] " + "; ".join(f"{k} -> {v}" for k, v in self.ref_values.items()) + "\n"
        hold = bool(lost) and self.trail_blocks < 3 and self.left() > 5 and self.time_left() > CLOSING
        if hold:
            self.trail_blocks += 1
            text += ("The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: "
                     + " | ".join(lost[:3]) + ". Find each with one search holding its shop's name and the values the description names, leaving out the product kind and property names (a word search may need every word, and listings often lack those words; add the kind only if that finds nothing), open it (the"
                     " side-by-side view shows its notes too), and apply the value its page gives, then check out. If a listing still cannot be"
                     " found after that, check out anyway: an unresolved chain never justifies ending without a purchase.")
        return text, hold

    def sends_on(self, ident: str, prop: str) -> bool:
        """The page's own words send this property's value to another listing: a sentence naming the property that says
        the value is not this item's ("for <property>, see the ... , not this item", "... rather than this item")."""
        words = [w for w in re.findall(r"[a-z0-9]+", str(prop).lower()) if len(w) >= 3]
        if not words:
            return False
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
        walk(self.full.get(ident) or self.rows.get(ident) or {}, 0)
        not_here = r"\b(?:not|rather than|instead of)\s+(?:from\s+|by\s+|to\s+)?this\s+(?:item|one|listing|product|offer)\b"
        for text in texts:
            for sentence in re.split(r"(?<=[.!?;])\s+", text):
                low = sentence.lower()
                if re.search(not_here, low) and all(re.search(r"\b" + re.escape(w), low) for w in words):
                    return True
        return False

    def offer_tool(self) -> str | None:
        """Tool for re-reading a listing's live offer: the offer view when the store has one, else the single-listing view."""
        return self.roles.get("offer") or self.roles.get("open")

    def reread_offers(self) -> str:
        """Re-read each cart line with the store's offer view just before checkout: stock and price can change unannounced."""
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ""
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        if not stale or self.left() < len(stale) + 3:
            return ""
        lines = []
        for ident in stale:
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), "args", faults)
            if faults:
                break
            before = dict(self.rows.get(ident) or {})
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            observation = reply.get("observation")
            self.offer_seen[ident] = self.step
            self.observe(tool, observation)
            # compare the stored record, so a re-read that arrives wrapped together with a note still shows its change
            after = self.rows.get(ident) or {}
            moved = [k for k, v in after.items() if k in before and before[k] != v and not isinstance(v, (dict, list))]
            if moved:
                lines.append(f"{ident} changed ({', '.join(moved[:4])}): {_dump(_clip(observation, 300))[:900]}")
        self.trace.append({"kind": "reread", "ids": stale, "changed": len(lines)})
        if lines:
            self.version += 1
        return "\n".join(lines)

    def sold_out(self, ident: str) -> bool:
        """A note or a refusal named the listing as gone, or a flag of its own record turned from true to false."""
        return ident in self.unavailable or ident in self.gone

    def swap_hint(self) -> str:
        """A cart line whose newest record says it is sold out: name replacements among listings already read, once per line."""
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ""
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        text = f"[Kyo] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
        if picks and self.left() <= 6:
            return text + f" Few steps are left: in this turn add {picks[0]} at the requested quantity and remove the sold-out line (two calls), then check out. Other listings already read that appear to fit: {', '.join(picks[1:]) or 'none'}."
        if picks and self.brief.get("pick") == "cheapest":
            return text + f" Listings already read that appear to fit that item instead, cheapest first: {', '.join(picks)}. The pick rule is the cheapest, so unless you have already seen the whole fitting set, run one search under {picks[0]}'s price (the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        if picks:
            return text + f" Listings already read that appear to fit that item instead: {', '.join(picks)}. In this turn take the sold-out line out of the cart and add {picks[0]} at the requested quantity, then check out."
        return text + " Remove that line from the cart and add the best other listing that fits; search for one if none you have read fits."

    def find_sold(self) -> str:
        """A refusal said a chosen listing sold out without naming it: a lone cart line is that listing; several lines
        are re-read with the offer view so their records show which one. Returns what the re-read showed."""
        ids = [i for i in self.cart_ids() if i not in self.gone]
        if any(self.sold_out(i) for i in ids):
            return ""
        if len(ids) == 1:
            self.unavailable.add(ids[0])
            return ""
        return self.reread_offers() if ids else ""

    def replacements(self, lost: list[str]) -> list[str]:
        if self.cost > SPEND_SOFT:
            return []
        records = []
        for ident in self.recent_ids(25, lambda i: i not in lost and i not in self.gone and not self.sold_out(i)):
            records.append(_dump(_clip(self.full.get(ident) or self.rows.get(ident), 200))[:1200])
        if not records:
            return []
        prompt = SWAP + "\n\nREQUEST:\n" + self.request + "\n\nREQUIREMENTS IN FORCE:\n" + self.ledger()
        prompt += "\n\nSOLD-OUT CART LINE:\n" + "\n".join(f"{i}: {self.record_of(i)}" for i in lost) + "\n\nCART NOW:\n" + self.cart_text()
        prompt += "\n\nOTHER LISTING RECORDS SEEN (newest first):\n" + "\n".join(records)
        got = self.ask_json(prompt, self.checker(), 1200)
        fits: list[tuple[float, str]] = []
        for entry in _items((got or {}).get("fits")):
            ident = str(entry.get("id") if isinstance(entry, dict) else entry)
            price = entry.get("price") if isinstance(entry, dict) else None
            if ident in self.rows and ident not in lost and ident not in self.gone and ident not in self.cart_ids() and ident not in [i for _, i in fits]:
                fits.append((float(price) if isinstance(price, (int, float)) and not isinstance(price, bool) else float("inf"), ident))
        # sorted here: the model names fits well but orders them by price unreliably
        ranked = [i for _, i in sorted(fits, key=lambda f: f[0])] if self.brief.get("pick") == "cheapest" else [i for _, i in fits]
        self.trace.append({"kind": "swap", "lost": lost, "fits": fits})
        self.__dict__.setdefault("swap_fits", {}).update({i: ranked[:4] for i in lost})
        return ranked[:4]

    def mend_sold(self) -> bool:
        """Before a checkout with few steps left: a cart line the store now shows sold out is never bought. When the swap
        review already named listings that fit its item (or names them now, while a step is left for that), Kyo puts the
        first one in its place with the cart tool (steps, no model turn) and keeps a step for the checkout. True when the
        cart changed. (Simulated race-17 changes: three sold-out notes came with 2-8 steps left, and the forced finish
        ordered the sold-out line although the review had named replacements.)"""
        cart = self.roles.get("cart")
        lost = [i for i in self.cart_ids() if self.sold_out(i)]
        if not cart or not lost or self.finished:
            return False
        ident = lost[0]
        fits = self.__dict__.setdefault("swap_fits", {})
        picks = [p for p in fits.get(ident, []) if p not in self.cart_ids() and not self.sold_out(p)]
        if not picks and self.left() >= 3 and self.time_left() > CLOSING:
            picks = [p for p in self.replacements([ident]) if p not in self.cart_ids() and not self.sold_out(p)]
        if not picks:
            return False
        lines = {i: n for i, n in self.cart_lines.items() if i != ident and not self.sold_out(i)}
        lines[picks[0]] = self.cart_lines.get(ident, 1)
        calls = self.cart_calls(lines, [ident])
        if not calls or len(calls) + 1 > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), "args", faults)
            if faults:
                return False
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return False
            self.book_cart(cart, args, reply.get("observation"))
            self.observe(cart, reply.get("observation"))
        self.gone[ident] = self.step
        self.mended = f"{ident} is sold out: Kyo put {picks[0]} in its place in the cart (a listing the review found to fit that item)."
        self.trace.append({"kind": "mend_sold", "lost": ident, "pick": picks[0]})
        return True

    def cheap_swap(self) -> str:
        """Before a cheapest checkout: a cart line gives way to a cheaper opened listing of its own category whose own
        attributes state every requirement in force for its item (stated_fit True for each), in stock and inside the
        budget; Kyo makes the change with the cart tool (steps, no model turn), at most CHEAP_SWAPS times an episode. Not
        for an item a requirement ties to another listing, nor when fit codes or a main product tie the items together.
        (Race 24: 24 cart lines cost more than a passing line of their category; the agent had seen the cheaper one 12
        times.) The note for the model, or "" when nothing changed."""
        if self.brief.get("pick") != "cheapest" or self.finished or self.__dict__.get("cheap_swapped", 0) >= CHEAP_SWAPS:
            return ""
        cart_tool, cat_key = self.roles.get("cart"), self.category_key()
        if not cart_tool or not cat_key or self.main_item is not None or self.fit_list:
            return ""
        cart = self.cart_ids()
        units = {i: self.cart_lines.get(i, 1) for i in cart}
        pointed = {n for n, _ in self.refs}
        for line in cart:
            price, number = self.price_of(line), self.line_item(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or "").strip().lower()
            if price is None or not label or number is None or number in pointed:
                continue
            needs = [need for n, need in self.needs_now() if n == number]
            others = sum((self.price_of(i) or 0.0) * units[i] for i in cart if i != line)
            fits = []
            for ident in self.full:
                cost = self.price_of(ident)
                if ident in cart or cost is None or cost >= price or not self.buyable(ident) or self.sold_out(ident):
                    continue
                if str((self.rows.get(ident) or {}).get(cat_key) or "").strip().lower() != label:
                    continue
                if isinstance(self.budget, (int, float)):
                    spend = cost if self.brief.get("budget_scope") == "each" else cost * units[line] + others
                    if spend > self.budget + 1e-9:
                        continue
                if all(self.stated_fit(ident, need) is True for need in needs):
                    fits.append((cost, ident))
            if not fits:
                continue
            pick = min(fits)[1]
            lines = {i: units[i] for i in cart if i != line}
            lines[pick] = units[line]
            calls = self.cart_calls(lines, [line])
            if not calls or len(calls) + 2 > self.left():
                continue
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(cart_tool), "args", faults)
                if faults:
                    return ""
                reply = self.act(cart_tool, args)
                if reply is None or self.finished:
                    return ""
                self.book_cart(cart_tool, args, reply.get("observation"))
                self.observe(cart_tool, reply.get("observation"))
            self.cheap_swapped = self.__dict__.get("cheap_swapped", 0) + 1
            self.trace.append({"kind": "cheap_swap", "line": line, "pick": pick, "prices": [price, self.price_of(pick)], "needs": needs})
            return (f"The pick rule is the cheapest: {pick} at {self.price_of(pick):g} (opened; its own attributes state every "
                    f"requirement of that item) costs less than {line} at {price:g} in the same category, so Kyo put {pick} "
                    f"in the cart in its place.")
        return ""

    def listing_item(self, ident: str, key: str | None) -> int | None:
        """The basket item a listing belongs to by its store category label (the best fitting item); None when the
        listing shows no label or no label fits."""
        if not key:
            return None
        record = self.full.get(ident) or self.rows.get(ident) or {}
        label = record.get(key) if isinstance(record, dict) else None
        if not isinstance(label, str) or not label.strip():
            return None
        best = max((self.label_fit(label, item), -n, n) for n, item in enumerate(self.items, 1))
        return best[2] if best[0] > 0 else None

    def recent_ids(self, limit: int, keep: Any) -> list[str]:
        """Listing ids newest first, at most `limit`, the ones `keep` accepts. One item: the newest. A basket: the cart's
        lines, then every item an equal share of the places (its listings read in full before its search rows, newest
        first), then the rest by recency, so a long hunt for one item cannot push the other items' listings out of view
        (simulated race 26 baskets: a review shown the 30 newest records said one item had no listing in the records after
        eight of its listings had been read and one was in the cart, and the order was given up)."""
        order = [i for i in reversed(self.seen_order) if keep(i)]
        if len(self.items) < 2 or len(order) <= limit:
            return order[:limit]
        key = self.category_key()
        rank = {i: k for k, i in enumerate(order)}
        owner = {i: self.listing_item(i, key) for i in order}
        cart = set(self.cart_ids())
        picked = [i for i in order if i in cart][:limit]
        share = max(1, limit // len(self.items))
        for n in range(1, len(self.items) + 1):
            have = sum(1 for i in picked if owner.get(i) == n)
            for i in sorted((i for i in order if owner[i] == n), key=lambda x: (x not in self.full, rank[x])):
                if have >= share or len(picked) >= limit:
                    break
                if i not in picked:
                    picked.append(i)
                    have += 1
        for i in order:
            if len(picked) >= limit:
                break
            if i not in picked:
                picked.append(i)
        return sorted(picked, key=lambda i: rank[i])

    def audit(self) -> str:
        # an ending without a purchase scores nothing whenever a fitting listing was in reach, and one light review costs
        # far less than that: it runs at any spend short of the stop (the heavy fallbacks keep their own spend limits)
        if self.audited or self.cost >= SPEND_STOP:
            return ""
        self.audited = True
        got = self.audit_call()
        named = self.audit_fits(got)
        if not named:
            # rows whose page was never read can still fit: open the promising ones (one step) and look again
            rows = [str(i) for i in _items((got or {}).get("open")) if str(i) in self.rows and str(i) not in self.opened and not self.sold_out(str(i))]
            if rows and self.open_rows(rows):
                got = self.audit_call()
                named = self.audit_fits(got)
        if not named:
            return ""
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        return "A careful review thinks these listings may fit: " + "; ".join(f"item {k}: {', '.join(v)}" for k, v in named.items()) + (f" ({got.get('reason')})" if got.get("reason") else "") + ". Open them and buy what truly fits; end without a purchase only if each one fails."

    def audit_call(self) -> dict[str, Any] | None:
        records = []
        for ident in self.recent_ids(30, lambda i: not self.sold_out(i)):
            record = self.full.get(ident) if ident in self.full else None
            records.append(("OPENED " + _dump(_clip(record, 200))[:1200]) if record else ("ROW " + _dump(_clip(self.rows.get(ident), 120))[:500]))
        if not records:
            return None
        prompt = AUDIT + "\n\nREQUEST:\n" + self.request + "\n\nREQUIREMENTS IN FORCE:\n" + self.ledger()
        prompt += "\n\nLISTING RECORDS SEEN (newest first):\n" + "\n".join(records)
        # the light model looks first; the heavy one reviews when the light call failed (an ending must never go through
        # unreviewed) and, while spend allows, an audit that finds nothing fitting (the ending stands on it)
        got = self.ask_json(prompt, [LIGHT], 1500)
        if got is None and not (self.broke or self.no_credit or self.out_of_time) and self.cost < SPEND_HARD:
            got = self.ask_json(prompt, [HEAVY], 1500)
        elif not self.audit_fits(got) and self.checker()[0] == HEAVY:
            got = self.ask_json(prompt, [HEAVY], 1500) or got
        self.trace.append({"kind": "audit", "got": got})
        return got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get("fits")
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and not self.sold_out(str(i))][:4] for k, v in fits.items()}
        return {k: v for k, v in named.items() if v}

    def open_rows(self, rows: list[str]) -> bool:
        """Open listings seen only as search rows: side by side in one step when the store can, else the first two one by one."""
        many, joiner = self.compare_target(), self.roles.get("compare")
        tool = self.facts_tool()
        target = self.single_target(tool)
        if many and joiner and not self.compare_bare():
            plan = [(joiner, {many: rows[: self.compare_room()]})]
        elif tool and target:
            # more rows when steps and time are plentiful: a decline is wrong whenever a fitting row was left unread
            room = 4 if self.left() >= 15 and self.time_left() > CLOSING + 30 else 2
            plan = [(tool, {target: i}) for i in rows[:room]]
        else:
            return False
        if self.left() < len(plan) + 5:
            return False
        before = len(self.full)
        for name, args in plan:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(name), "args", faults)
            if faults:
                return False
            reply = self.act(name, args)
            if reply is None or self.finished:
                break
            self.observe(name, reply.get("observation"))
            if name == joiner and isinstance(args.get(many), list) and len(args[many]) > 1:
                if any(str(i) in _dump(reply.get("observation")) for i in args[many]):
                    self.compare_ok = max(self.compare_ok, len(args[many]))
                else:
                    self.compare_bad = min(self.compare_bad or 999, len(args[many]))
        self.trace.append({"kind": "audit_open", "rows": rows, "opened": len(self.full) - before})
        return len(self.full) > before

    def cart_calls(self, lines: dict[str, int], drop: list[str]) -> list[dict[str, Any]] | None:
        """Arguments that make the cart hold `lines` and none of `drop`, read off the cart tool's schema; None when it cannot be said."""
        name = self.roles.get("cart") or ""
        schema = self.schemas.get(name) or {}
        props = schema.get("properties") or {}
        for key, spec in props.items():
            shape = spec.get("items") if isinstance(spec, dict) and "array" in _kinds(spec) else None
            if isinstance(shape, dict) and isinstance(shape.get("properties"), dict):
                inner = shape["properties"]
                id_key = next((k for k, s in inner.items() if isinstance(s, dict) and "string" in _kinds(s) and "enum" not in s), None)
                count_key = next((k for k, s in inner.items() if isinstance(s, dict) and "integer" in _kinds(s)), None)
                if not id_key:
                    return None
                return [{key: [{id_key: i, **({count_key: n} if count_key else {})} for i, n in lines.items()]}]
        texts = [k for k, s in props.items() if isinstance(s, dict) and "string" in _kinds(s) and "enum" not in s]
        target = (next((k for t, k in self.id_args if t == name and k in texts), None)
                  or next((k for k in schema.get("required") or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None))
        count = next((k for k, s in props.items() if isinstance(s, dict) and "integer" in _kinds(s)), None)
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get("enum"), list) and len(s["enum"]) >= 2), None)
        if not target:
            return None
        calls: list[dict[str, Any]] = []
        for ident in drop:
            have = self.cart_lines.get(ident, 1)
            if mode:
                calls.append({target: ident, mode: props[mode]["enum"][1], **({count: have} if count else {})})
            elif count and self.cart_sets(name):
                calls.append({target: ident, count: 0})
            elif count and isinstance(props[count].get("minimum"), int) and props[count]["minimum"] <= -have:
                calls.append({target: ident, count: -have})
            else:
                return None
        for ident, want in lines.items():
            have = self.cart_lines.get(ident, 0) if ident in self.cart_ids() else 0
            if have == want:
                continue
            if have and not self.cart_sets(name):
                return None
            calls.append({target: ident, **({mode: props[mode]["enum"][0]} if mode else {}), **({count: want} if count else {})})
        return calls

    def complete_cart(self) -> str:
        """The agent ends without buying although the independent check confirmed a reviewed listing: Kyo carts the reviewed
        lines itself (one per item, keeping cart lines of the other items) and checks out, when a fresh check passes that cart."""
        cart, buy = self.roles.get("cart"), self.roles.get("buy")
        if self.completed or not self.confirmed or self.sold_out(self.confirmed) or not cart or not buy:
            return ""
        self.completed = True
        cat_key = self.category_key()

        def kind(ident: str) -> str:
            return str((self.rows.get(ident) or {}).get(cat_key) or "").strip().lower() if cat_key else ident

        plan: dict[str, int] = {}
        for number, ids in self.lead_items.items():
            index = _count(number)
            pick = next((i for i in ids if not self.sold_out(i)), None)
            if pick and index and 1 <= index <= len(self.items) and kind(pick) not in {kind(p) for p in plan}:
                plan[pick] = self.items[index - 1].qty
        if self.confirmed not in plan:
            return ""
        now = self.cart_ids()
        keep = {i: self.cart_lines.get(i, 1) for i in now if i not in plan and not self.sold_out(i) and kind(i) not in {kind(p) for p in plan}}
        drop = [i for i in now if i not in plan and i not in keep]
        if len(plan) + len({kind(i) for i in keep}) < len(self.items):
            return ""
        lines = {**keep, **plan}
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 > self.left():
            return ""
        # acting costs no model call; a cart the checks have not passed yet gets one check, allowed up to the hard spend cap
        self.fill_facts(list(lines), len(calls) + 3)
        self.check_cart(list(lines), SPEND_HARD)
        if not self.verdicts.get(self.check_key(list(lines))):
            return ""
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), "args", faults)
            if faults:
                return ""
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ""
            self.book_cart(cart, args, reply.get("observation"))
            self.observe(cart, reply.get("observation"))
            done.append(_dump(args))
        faults = []
        args = _shape(dict(self.brief.get("buy_args") or {}), self.schemas.get(buy), "args", faults)
        if faults:
            return ""
        replies = []
        # a refused checkout (a price, budget or stock change) gets one retry after re-reading the lines and a fresh check
        for attempt in range(2):
            if attempt:
                self.reread_offers()
                self.check_cart(list(lines), SPEND_HARD)
                if (not self.verdicts.get(self.check_key(list(lines))) or self.left() < 1 or self.finished
                        or any(self.sold_out(i) for i in lines)):
                    break
            go, said = self.gate("order")
            if said:
                replies.append(said)
            if not go:
                break
            reply = self.act(buy, args)
            self.trace.append({"kind": "completed", "lines": lines, "drop": drop, "reply": _clip(reply, 200)})
            if reply is None:
                break
            self.buys += 1
            if not reply.get("finished"):
                self.refused_at = self.step
            self.observe(buy, reply.get("observation"))
            replies.append(self.show(reply.get("observation")))
            if self.finished or reply.get("finished"):
                break
        if not replies:
            return ""
        return ("Not run (Kyo acted instead): the independent check confirmed " + self.confirmed + ", so Kyo set the cart (" + "; ".join(done)
                + ") and checked out. Store reply: " + " | then: ".join(replies))

    # ---------- tool use ----------
    def is_buy(self, name: str, args: dict[str, Any]) -> bool:
        if name != self.roles.get("buy"):
            return False
        fixed = self.brief.get("buy_args") if isinstance(self.brief.get("buy_args"), dict) else {}
        return all(args.get(k) == v for k, v in fixed.items())

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        if name != self.roles.get("refuse"):
            return False
        fixed = self.brief.get("refuse_args") if isinstance(self.brief.get("refuse_args"), dict) else {}
        return all(args.get(k) == v for k, v in fixed.items())

    def offered(self) -> list[dict[str, Any]]:
        left = self.left()
        ask = self.roles.get("ask")
        keep: set[str] | None = None
        ends = {self.roles.get("buy"), self.roles.get("refuse")} - {None}
        if left <= self.tail():
            keep = set(ends)
        elif left <= self.tail() + 3:
            keep = set(ends) | {self.roles.get("cart"), self.roles.get("cart_view")}
        elif left <= len(self.items) + 5 and self.buys == 0:
            keep = set(ends) | {self.roles.get("cart"), self.roles.get("cart_view"), self.roles.get("offer")}
        tools = [t for t in self.tools if t["function"]["name"] != ask]
        if keep is not None and ends:
            narrowed = [t for t in tools if t["function"]["name"] in keep]
            tools = narrowed or tools
        return tools

    def quiet(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        props = schema.get("properties") or {}
        out = dict(args)
        for key, spec in props.items():
            if not isinstance(spec, dict) or "string" not in _kinds(spec) or "enum" in spec:
                continue
            value = out.get(key)
            if value is None and key not in (schema.get("required") or []):
                continue
            text = str(value or "")
            named = any(ident in text for ident in self.rows) or self.brief.get("quiet_decline") is not False
            if named or not text:
                out[key] = "Sorry, nothing in the store meets all of your requirements, so I am not buying anything."[: spec.get("maxLength", 200)]
        return out

    def short_hold(self) -> str:
        """A checkout whose cart holds fewer buyable lines than the order has items, with some requested item no line is
        for: an order missing an item scores nothing (a decline is right when the store truly has no fitting listing for
        it), so the checkout is held once while steps are left to find that item."""
        if self.__dict__.get("short_held") or len(self.items) < 2:
            return ""
        cat_key = self.category_key()
        lines = [i for i in self.cart_ids() if not self.sold_out(i)]
        if not cat_key or not lines or len(lines) >= len(self.items):
            return ""
        labels = [str((self.rows.get(i) or {}).get(cat_key) or "") for i in lines]
        missing = [item for item in self.items if not any(self.label_fit(label, item) > 0 for label in labels)]
        if not missing or self.left() < 3 * len(missing) + self.tail() + 2:
            return ""
        self.short_held = True
        self.trace.append({"kind": "short_cart_held", "missing": [item.name for item in missing]})
        return ("Not run yet (no step used). The cart has no line for " + ", ".join(item.name for item in missing)
                + ", and an order missing a requested item scores nothing. Search that item's category (page through it and open"
                " the rows that may fit), put a listing that meets its requirements in the cart at its requested quantity, then"
                " check out. If the store truly has no listing meeting its requirements, end without a purchase instead.")

    def full_cart(self) -> bool:
        """The cart holds a line of each requested item's own kind, none shown sold out, and the total is within the budget."""
        lines = [i for i in self.cart_ids() if not self.sold_out(i)]
        if not lines or len(lines) < len(self.items) or len(lines) < len(self.cart_ids()):
            return False
        cat_key = self.category_key()
        if cat_key and not all(any(self.label_fit(str((self.rows.get(i) or {}).get(cat_key) or ""), item) > 0 for i in lines) for item in self.items):
            return False
        if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) and self.brief.get("budget_scope") != "each":
            total = 0.0
            for ident in lines:
                price = self.price_of(ident)
                if price is None:
                    return False
                total += price * max(1, _count(self.cart_lines.get(ident, 1)) or 1)
            if total > float(self.budget) + 1e-9:
                return False
        return True

    def resolve_ids(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        """A listing given by its title where a tool takes listing ids: use the id when one seen row has that title,
        otherwise say what is wrong, so no step is spent on a call the store cannot match."""
        if name not in {self.roles.get(r) for r in ("cart", "open", "offer", "compare")} - {None} or not self.id_key:
            return args, ""
        props = (self.schemas.get(name) or {}).get("properties") or {}
        free = [k for k, v in props.items() if isinstance(v, dict) and ("string" in _kinds(v) or "array" in _kinds(v)) and "enum" not in v]
        # only the tool's one free argument, and only where it is known to take ids (the cart, or a call seen carrying one);
        # a page or side-by-side view takes listing ids by its role, so a code from a listing's text sent there is caught
        # from its first call on (the title lookup below stays with the tools known to take ids)
        id_tool = name == self.roles.get("cart") or (len(free) == 1 and (name, free[0]) in self.id_args)
        viewer = name in {self.roles.get("open"), self.roles.get("compare")} - {None}
        if len(free) != 1 or not (id_tool or viewer):
            return args, ""

        def fix(value: Any) -> tuple[Any, str]:
            if isinstance(value, str) and value.strip() in self.rows:
                return value.strip(), ""
            if isinstance(value, str) and _id_like(value, True) and self.rows:
                # a code a listing's title carries (its part or model code), sent where the tool takes the listing's id: the
                # one seen listing whose own text writes that code as a whole word
                mark = re.compile(r"(?<![A-Za-z0-9])" + re.escape(value.strip()) + r"(?![A-Za-z0-9])", re.I)
                owners = [i for i, row in self.rows.items() if any(k != self.id_key and isinstance(v, str) and mark.search(v) for k, v in row.items())]
                if len(owners) == 1:
                    return owners[0], ""
                if owners:
                    return value, f"{value!r} is a code several listings carry ({', '.join(owners[:6])}), not a listing id; pass one listing id"
                # a code no seen listing carries, of another shape than this store's ids (they share a leading part): not an id
                heads: dict[str, int] = {}
                for known in self.rows:
                    lead = re.match(r"[A-Za-z]*[^A-Za-z0-9]?", known).group(0)
                    heads[lead] = heads.get(lead, 0) + 1
                head, many = max(heads.items(), key=lambda kv: kv[1])
                if head and many >= 0.9 * len(self.rows) and len(self.rows) >= 5 and not value.strip().startswith(head):
                    return value, (f"{value!r} is a code from a listing's text, not a listing id (this store's ids start with {head!r}); "
                                   "search for the code to find its listing, then use that listing's id")
            if not isinstance(value, str) or _id_like(value, True) or len(value.strip()) < 8 or not id_tool:
                return value, ""
            low = value.strip().lower()
            hits = [i for i, row in self.rows.items() if any(k != self.id_key and isinstance(v, str) and v.strip().lower().startswith(low) for k, v in row.items())]
            if len(hits) == 1:
                return hits[0], ""
            if hits:
                return value, f"several listings carry the text {value!r} ({', '.join(hits[:6])}); pass one listing id"
            return value, f"{value!r} is not a listing id; pass the id from the result rows (their {self.id_key} field)"

        out = dict(args)
        for key in free:
            if key not in args:
                continue
            fixed = [fix(v) for v in args[key]] if isinstance(args[key], list) else [fix(args[key])]
            problem = next((p for _, p in fixed if p), "")
            if problem:
                return args, problem
            out[key] = [v for v, _ in fixed] if isinstance(args[key], list) else fixed[0][0]
        return out, ""

    def cart_sets(self, name: str) -> bool:
        """A cart tool whose count may be exactly 0 and that has no mode for taking lines off sets a line's quantity: 0 removes it."""
        props = self.schemas.get(name, {}).get("properties") or {}
        if any(isinstance(s, dict) and isinstance(s.get("enum"), list) and len(s["enum"]) >= 2 for s in props.values()):
            return False
        return any(isinstance(s, dict) and "integer" in _kinds(s) and s.get("minimum") == 0 for s in props.values())

    def keep_lines(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        """A cart call that sends the whole cart as one list of lines replaces the cart: a held, buyable line of a
        requested item that no line of the new list is for would be thrown away (and an order missing an item scores
        nothing), so it is put back into the list at its held count. A line of the same item as a new line is a swap and
        stays out."""
        if name != self.roles.get("cart") or not self.cart_lines or len(self.items) < 2:
            return args, ""
        cat_key = self.category_key()
        if not cat_key:
            return args, ""

        def item_of(ident: str) -> int | None:
            label = str((self.rows.get(ident) or {}).get(cat_key) or "")
            fits = [(self.label_fit(label, item), n) for n, item in enumerate(self.items)]
            best = max(fits, default=(0, None))
            return best[1] if best[0] > 0 and [f for f, _ in fits].count(best[0]) == 1 else None

        for key, value in args.items():
            if not isinstance(value, list) or not value or not all(isinstance(line, dict) for line in value):
                continue
            new_ids = [next((v for v in line.values() if isinstance(v, str) and v in self.rows), None) for line in value]
            if not all(new_ids):
                return args, ""
            template = value[0]
            id_field = next((k for k, v in template.items() if v == new_ids[0]), None)
            count_field = next((k for k, v in template.items() if k != id_field and _count(v) is not None and not isinstance(v, str)), None)
            if not id_field or not count_field:
                return args, ""
            covered = {item_of(i) for i in new_ids}
            kept = []
            for ident, count in self.cart_lines.items():
                if ident in new_ids or not count or self.sold_out(ident):
                    continue
                n = item_of(ident)
                if n is None or n in covered:
                    continue
                kept.append(dict(template, **{id_field: ident, count_field: count}))
                covered.add(n)
            if not kept:
                return args, ""
            self.trace.append({"kind": "kept_lines", "lines": [line[id_field] for line in kept]})
            return ({**args, key: list(value) + kept},
                    "\n[Kyo] This tool sets the whole cart, so Kyo kept the held line"
                    + ("s " if len(kept) > 1 else " ") + ", ".join(f"{line[id_field]} x{line[count_field]}" for line in kept)
                    + " of the other requested item" + ("s" if len(kept) > 1 else "") + " in the list you sent.")
        return args, ""

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get("properties") or {}
        removal = False
        for key, value in args.items():
            options = (spec.get(key) or {}).get("enum")
            if isinstance(options, list) and len(options) >= 2 and value in options[1:]:
                removal = True
        loose_count = next((_count(v) for v in args.values() if _count(v) is not None and not isinstance(v, str)), None)
        lines: list[tuple[str, int | None]] = []
        whole = False
        for key, value in args.items():
            if isinstance(value, list):
                shape = (spec.get(key) or {}).get("items") or {}
                if not value and isinstance(shape, dict) and (shape.get("type") == "object" or "properties" in shape):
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
            self.cart_lines = {i: c for i, c in lines if c and c > 0}
            return
        sets = self.cart_sets(name)
        for ident, count in lines:
            have = self.cart_lines.get(ident, 0)
            if removal:
                # a removal without a count takes off one unit (the store's default), not the whole line
                have = have - (count if count else 1)
            elif sets:
                have = count if count is not None else 1
            else:
                have = have + (count if count is not None else 1)
            if have > 0:
                self.cart_lines[ident] = have
            else:
                self.cart_lines.pop(ident, None)

    def sync_cart(self, observation: Any, name: str | None = None, args: dict[str, Any] | None = None) -> str:
        """Read the cart from a cart tool's own reply when it lists the cart's lines (listing records, each with one
        small count): "synced" when that list was read and is now Kyo's record, "unreadable" when such a list is there
        but its counts cannot be told apart from other small numbers, "none" when the reply carries no such list."""
        lists: list[list[Any]] = []

        def walk(node: Any, depth: int) -> None:
            if depth > 3:
                return
            if isinstance(node, list):
                if all(isinstance(r, dict) for r in node):
                    lists.append(node)
                return
            if isinstance(node, dict):
                for value in node.values():
                    walk(value, depth + 1)

        if not isinstance(observation, dict) or self.ident(observation):
            return "none"
        walk(observation, 0)
        touched = [v for value in (args or {}).values() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and v in self.rows]
        with_ids = [rows for rows in lists if rows and any(self.ident(r, True) for r in rows)]
        # the list that carries the listing just changed, else any list of listing records; an empty list is the
        # emptied cart only when it is the reply's one list
        rows = next((r for r in with_ids if any(self.ident(x, True) in touched for x in r)), with_ids[0] if with_ids else None)
        if rows is None:
            if len(lists) == 1 and not lists[0]:
                rows = lists[0]
            else:
                return "none"
        idents = [self.ident(r, True) for r in rows]
        if not all(idents):
            return "unreadable"
        key = self.count_key
        if not key and rows:
            keys = [k for k in rows[0] if k != self.price_key
                    and all(isinstance(r.get(k), int) and not isinstance(r.get(k), bool) and 0 <= r[k] <= 99 for r in rows)]
            if len(keys) > 1 and name and args is not None:
                # several small numbers on each line: the one that matches Kyo's own arithmetic for the changed line
                saved = dict(self.cart_lines)
                self.note_cart(name, args)
                expected = dict(self.cart_lines)
                self.cart_lines = saved
                keys = [k for k in keys if all(r.get(k) == expected.get(i, 0) for r, i in zip(rows, idents) if i in touched)]
            if len(keys) != 1:
                return "unreadable"
            key = keys[0]
            self.count_key = key
        out: dict[str, int] = {}
        for row, ident in zip(rows, idents):
            count = row.get(key) if key else None
            if not isinstance(count, int) or isinstance(count, bool):
                return "unreadable"
            if count > 0:
                out[ident] = count
        self.cart_lines = out
        self.cart_view = observation
        self.cart_seen_at = self.step
        self.cart_shows_lines = True
        return "synced"

    def book_cart(self, name: str, args: dict[str, Any], observation: Any) -> None:
        """Record a cart call: from the reply's own line list when it can be read; a store that lists the cart after
        every change it made changed nothing when a reply has no list of listings at all (a refusal); otherwise
        (no list, or one that cannot be read) Kyo's own arithmetic."""
        self.cart_touched = True
        self.cart_at = self.step
        state = self.sync_cart(observation, name, args)
        if state == "synced":
            return
        if state == "none" and self.cart_shows_lines:
            self.trace.append({"kind": "cart_unchanged", "args": _clip(args, 60)})
            return
        self.note_cart(name, args)

    def show(self, observation: Any) -> str:
        text = _dump(_clip(observation, SHOW_CHARS))
        if len(text) > OBS_LIMIT:
            text = text[:OBS_LIMIT] + "...(cut)"
        return text

    def compare_target(self) -> str | None:
        schema = self.schemas.get(self.roles.get("compare") or "") or {}
        props = schema.get("properties") or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and "array" in _kinds(v)), None)
        if not target or any(k != target for k in schema.get("required") or []):
            return None
        return target

    def compare_room(self) -> int:
        """How many listings one side-by-side call may carry: once a call has failed, what the store has shown to work
        (a stated limit can be wrong), else the schema's limit, else what has worked."""
        spec = ((self.schemas.get(self.roles.get("compare") or "") or {}).get("properties") or {}).get(self.compare_target() or "") or {}
        cap = spec["maxItems"] if isinstance(spec.get("maxItems"), int) else None
        # the tool's own description can state a smaller limit per call than its schema allows ("up to 3 products per
        # call"): a call over it is refused and costs a step, so the stated limit caps the schema's
        name = self.roles.get("compare") or ""
        said = next((str(t["function"].get("description") or "") for t in self.tools if t["function"]["name"] == name), "")
        stated = re.search(r"\b(?:up to|at most|no more than|max(?:imum)?(?: of)?)\s+(\d{1,2})\s+(?:\w+\s+)?"
                           r"(?:listings?|items?|products?|offers?|ids?|entries|records?)\b", said, re.I)
        if stated and int(stated.group(1)) >= 2:
            cap = min(cap, int(stated.group(1))) if cap else int(stated.group(1))
        if self.compare_bad:
            # step down from the failed size (halving at most), never below what has worked or below two
            room = max(2, self.compare_ok, min(self.compare_bad - 1, max(2, self.compare_bad // 2)))
            return min(room, cap) if cap else room
        if cap:
            return cap
        return max(4, self.compare_ok)

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Several single-listing opens in one turn become one side-by-side call: one step instead of several."""
        opener, joiner, target = self.roles.get("open"), self.roles.get("compare"), self.single_target(self.roles.get("open"))
        many = self.compare_target()
        if not opener or not joiner or not target or not many or opener == joiner:
            return calls
        # only into a side-by-side view that shows what the opens would (attributes)
        if self.compare_bare():
            return calls
        picks: list[tuple[int, str]] = []
        for index, call in enumerate(calls):
            fn = call.get("function") or {}
            args = _json_obj(fn.get("arguments")) if isinstance(fn.get("arguments"), str) else None
            ident = str((args or {}).get(target) or "").strip()
            if fn.get("name") == opener and args and set(args) == {target} and ident in self.rows and ident not in self.gone:
                picks.append((index, ident))
        picks = picks[: self.compare_room()]
        if len(picks) < 2:
            return calls
        first = picks[0][0]
        out = []
        for index, call in enumerate(calls):
            if index == first:
                out.append({"id": call["id"], "type": "function", "function": {"name": joiner, "arguments": _dump({many: [i for _, i in picks]})}})
            elif index in {i for i, _ in picks}:
                out.append({"id": call["id"], "joined": True})
            else:
                out.append(call)
        self.trace.append({"kind": "joined", "ids": [i for _, i in picks]})
        return out

    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        calls = self.join_opens(calls)
        self.join_failed = False
        for index, call in enumerate(calls):
            allowed = {t["function"]["name"] for t in self.offered()}
            cid = call["id"]
            if call.get("joined"):
                if self.join_failed:
                    out.append((cid, "Not shown: the side-by-side call above showed nothing for these listings (this store shows fewer at once). Open this one on its own."))
                else:
                    out.append((cid, "Shown in the side-by-side result above: Kyo opened these listings together in one step."))
                continue
            fn = call.get("function") or {}
            name = fn.get("name")
            raw = fn.get("arguments")
            if self.finished:
                out.append((cid, "Not run: the episode is over."))
                continue
            if name == self.roles.get("ask"):
                out.append((cid, "Not run (no step used): Kyo's interviewer handles every message to the shopper."))
                continue
            if name not in self.schemas:
                out.append((cid, f"Not run (no step used): unknown tool. Tools: {', '.join(sorted(allowed))}."))
                continue
            if name not in allowed:
                out.append((cid, "Not run (no step used): too few steps are left for that; use: " + ", ".join(sorted(allowed)) + "."))
                continue
            if isinstance(raw, dict):
                args = raw
            else:
                args = _json_obj(raw) if (raw or "").strip() else {}
                if args is None:
                    out.append((cid, "Not run (no step used): the arguments were not one JSON object."))
                    continue
            faults: list[str] = []
            args = _shape(args, self.schemas[name], "args", faults)
            if faults:
                out.append((cid, "Not run (no step used): " + "; ".join(faults[:6])))
                continue
            args, wrong = self.resolve_ids(name, args)
            if wrong:
                out.append((cid, "Not run (no step used): " + wrong + "."))
                continue
            trimmed = ""
            if name == self.roles.get("cart"):
                try:
                    args, kept_note = self.keep_lines(name, args)
                except Exception as exc:
                    kept_note = ""
                    self.trace.append({"kind": "keep_lines_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
                trimmed += kept_note
            many = self.compare_target() if name == self.roles.get("compare") else None
            if many and isinstance(args.get(many), list) and len(args[many]) > self.compare_room() and self.compare_bad:
                room = self.compare_room()
                trimmed = f"\n[Kyo] Sent the first {room} listings only: this store shows at most {room} side by side. Not shown yet: {', '.join(map(str, args[many][room:]))}."
                args = {**args, many: args[many][:room]}
            target = self.single_target(name)
            if target and name in (self.roles.get("open"), self.roles.get("offer")) and str(args.get(target)) in self.gone:
                out.append((cid, f"Not run (no step used): {args[target]} sold out at step {self.gone[str(args[target])]} and will not come back. Replace its cart line with another fitting listing."))
                continue
            if name == self.roles.get("cart") and any((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str)):
                view = _dump(self.cart_view) if self.cart_seen_at >= self.cart_at else ""
                absent = [v for v in args.values() if isinstance(v, str) and v in self.rows and v not in self.cart_lines and v not in view and v not in self.cart_said]
                if absent:
                    out.append((cid, f"Not run (no step used): {absent[0]} is not in the cart, so there is nothing to take off. Cart now: " + self.cart_text()))
                    continue
            if self.is_refuse(name, args) and not self.__dict__.get("full_kept") and self.roles.get("buy") and self.full_cart():
                # an ending without a purchase while the cart holds a buyable line for every requested item within the budget
                # throws a built order away (race 19: every such ending, 8 of 8 across four agents, was wrong): check it out
                # instead, once; the checkout still passes the usual checks
                self.full_kept = True
                self.trace.append({"kind": "full_cart_checkout", "cart": self.cart_ids()})
                name, args = self.roles["buy"], dict(self.brief.get("buy_args") or {})
                trimmed += ("\n[Kyo] The cart holds a buyable line for every requested item within the budget, so Kyo checked it out instead of"
                            " ending without a purchase.")
            ending = self.is_buy(name, args) or self.is_refuse(name, args)
            if ending and len(calls) > 1:
                out.append((cid, "Not run (no step used): send the finishing call on its own, after reading your other results."))
                continue
            if not ending and self.left() <= self.tail() and (self.roles.get("buy") or self.roles.get("refuse")):
                out.append((cid, "Not run (no step used): the last steps are kept for checking out (with the shopper's approval of the basket when it is due) or ending without a purchase."))
                continue
            mark = name + _dump(args)
            if not ending and name != self.roles.get("cart") and mark in self.recent:
                out.append((cid, "Not run (no step used): you just made this same call and nothing changed; its result is above."))
                continue
            readers = {self.roles.get(r) for r in ("search", "open", "offer", "compare")} - {None}
            cached = self.read_cache.get(mark)
            if name in readers and cached and cached[0] == self.version:
                out.append((cid, f"Not run (no step used): the same call at step {cached[1]} returned this, and nothing has changed since:\n" + cached[2][:3000]))
                continue
            if target and name in readers and name != self.roles.get("compare") and self.shown_already(name, str(args.get(target))):
                out.append((cid, f"Not run (no step used): {args[target]} has shown everything this view gives since the last change. Its record: " + self.record_of(str(args[target]))))
                continue
            if many and isinstance(args.get(many), list) and args[many]:
                keep = [i for i in args[many] if not self.shown_already(name, str(i))]
                if not keep:
                    out.append((cid, "Not run (no step used): these listings have shown everything this view gives since the last change. Their records:\n"
                                + "\n".join(f"{i}: {self.record_of(str(i))}" for i in args[many])[:4000]))
                    continue
                if len(keep) < len(args[many]):
                    trimmed += f"\n[Kyo] Left out {', '.join(str(i) for i in args[many] if i not in keep)}: shown in full already, nothing changed since."
                    args = {**args, many: keep}
                    mark = name + _dump(args)
            if self.is_buy(name, args) and self.left() <= 6 and any(self.sold_out(i) for i in self.cart_ids()) and self.mend_sold():
                trimmed += "\n[Kyo] " + self.mended
            if ending and self.left() > 2 and self.time_left() > CLOSING - 25:
                if self.is_buy(name, args):
                    # a listing is bought only after its own page was read (a search row can leave out what the page
                    # states): read those pages first
                    unread = [i for i in self.cart_ids() if i not in self.opened]
                    if unread and self.left() > len(unread) + 1:
                        self.open_pages(unread, 1)
                    short = self.short_hold()
                    if short:
                        out.append((cid, short + "\nCart now: " + self.cart_text()))
                        continue
                    wider = self.wider_hold()
                    if wider:
                        out.append((cid, wider + "\nCart now: " + self.cart_text()))
                        continue
                    try:
                        fit_note = self.fit_hold()
                    except Exception as exc:
                        fit_note = ""
                        self.trace.append({"kind": "fit_hold_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
                    if fit_note:
                        out.append((cid, fit_note + "\nCart now: " + self.cart_text()))
                        continue
                    reread = self.reread_offers()
                    if self.cart_touched and self.cart_seen_at < self.cart_at and self.roles.get("cart_view") and self.left() > 3:
                        faults = []
                        view_args = _shape({}, self.schemas.get(self.roles["cart_view"]), "args", faults)
                        view = self.act(self.roles["cart_view"], view_args) if not faults else None
                        if view is not None:
                            self.cart_view = view.get("observation")
                            self.cart_seen_at = self.step
                            change = self.observe(self.roles["cart_view"], self.cart_view)
                            if change:
                                self.queued = []
                                out.append((cid, "Not run yet (no step used). Looking at the cart showed a change: " + change + "\nCart now: " + self.cart_text() + "\nApply the change, fix the cart if needed, then check out."))
                                continue
                    swap = self.swap_hint()
                    # the checkout is held back at most twice for a sold-out line, so a wrong cart record cannot stall the episode
                    held = [i for i in self.cart_ids() if i in self.gone] if self.held < 2 else []
                    if swap or held:
                        self.held += 0 if swap else 1
                        out.append((cid, "Not run yet (no step used). " + (swap or f"{', '.join(held)} in the cart is sold out: replace that line first.") + "\nCart now: " + self.cart_text()))
                        continue
                    chain, hold = self.trail()
                    if hold:
                        out.append((cid, "Not run yet (no step used). " + chain + "\nCart now: " + self.cart_text()))
                        continue
                    # the check judges attributes: read the cart lines' own (and, for a cheapest pick, a few cheaper rows')
                    read = self.fill_facts(self.cart_ids(), self.tail() + 3)
                    try:
                        self.cheap_hunt()
                    except Exception as exc:
                        self.trace.append({"kind": "cheap_hunt_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
                    try:
                        read += self.list_below()
                    except Exception as exc:
                        self.trace.append({"kind": "list_below_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
                    read += self.cheaper_rows()
                    try:
                        swapped = self.cheap_swap()
                    except Exception as exc:
                        swapped = ""
                        self.trace.append({"kind": "cheap_swap_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
                    if swapped:
                        trimmed += "\n[Kyo] " + swapped
                    verdict = self.check_cart()
                    if verdict:
                        seen = ("Kyo read these listings' attributes for the check (one step each):\n" + "\n".join(read) + "\n") if read else ""
                        out.append((cid, "Not run yet. " + (swapped + "\n" if swapped else "") + chain + seen + verdict + "\nCart now: " + self.cart_text()))
                        continue
                    if reread and self.cost > SPEND_SOFT:
                        out.append((cid, "Not run yet (no step used). Kyo re-read the cart's listings just now:\n" + reread + "\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first."))
                        continue
                elif self.time_left() > CLOSING + 15:
                    # a held ending needs one more model turn to act on the reason; without that time the decline goes through
                    if self.left() > 5:
                        review = self.audit()
                        if review:
                            out.append((cid, "Not run yet (no step used). " + review))
                            continue
                        if self.leads and self.left() > 4 and self.refuse_blocks == 0:
                            self.refuse_blocks = 1
                            self.trace.append({"kind": "refuse_blocked", "leads": list(self.leads)})
                            out.append((cid, "Not run yet (no step used). The review found listings that appear to fit: " + ", ".join(self.leads) + ". Open them if needed, put the best fitting one in the cart (respecting the pick rule) and check out. End without a purchase only if each of them clearly fails a requirement; then say which one in your text and send the ending call again."))
                            continue
                        if self.leads and self.left() > 4 and self.refuse_blocks == 1:
                            self.refuse_blocks = 2
                            first = self.leads[0]
                            self.check_cart([first], SPEND_HARD)
                            if self.verdicts.get(self.check_key([first])) and first in self.leads:
                                self.confirmed = first
                                self.trace.append({"kind": "refuse_blocked", "confirmed": first})
                                out.append((cid, f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."))
                                continue
            if self.is_refuse(name, args) and self.left() <= 5 and not self.late_held and self.time_left() > CLOSING + 15:
                # too late for the review: a decline here usually throws away a built cart because time ran out
                lines = [i for i in self.built if not self.sold_out(i)]
                fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
                missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and not fresh)]
                if len(lines) >= len(self.items) and len(missing) + 1 <= self.left():
                    self.late_held = True
                    self.trace.append({"kind": "late_decline_held", "lines": lines, "missing": missing})
                    redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else "Check out the cart as it is."
                    out.append((cid, "Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. "
                                + redo + " End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again."))
                    continue
            if self.is_refuse(name, args) and not self.leads and not self.pushed and self.left() > self.max_steps // 3 and self.time_left() > CLOSING + 15:
                self.pushed = True
                out.append((cid, f"Not run yet (no step used). {self.left()} steps are still left, so search in ways you have not tried before ending: browse the category of each requested item and page through it with the token or offset the store returns, try single-word value queries and the property's other names, and open the listings that might fit. End without a purchase only after that."))
                continue
            if self.is_refuse(name, args):
                done = self.complete_cart()
                if done:
                    out.append((cid, done + (" [episode finished]" if self.finished else "")))
                    continue
                args = self.quiet(name, args)
            if ending and self.left() >= 2 and self.time_left() > LAST_CALL + 12:
                go, said = self.gate("order" if self.is_buy(name, args) else "end")
                if not go:
                    out.append((cid, "Not run yet. " + said + "\nCart now: " + self.cart_text()))
                    continue
                if said:
                    trimmed = "\n[Kyo] " + said + trimmed
            reply = self.act(name, args)
            if reply is None:
                out.append((cid, "The call failed (network or server). You may try again."))
                continue
            observation = reply.get("observation")
            if many and isinstance(args.get(many), list) and len(args[many]) > 1:
                shown = _dump(observation)
                if not any(str(i) in shown for i in args[many]):
                    # a size limit only when every id is a listing the store has shown (an unknown id fails a call too)
                    if all(str(i) in self.rows for i in args[many]):
                        self.compare_bad = min(self.compare_bad or 999, len(args[many]))
                    self.join_failed = True
                    trimmed += f"\n[Kyo] The side-by-side view showed nothing for {len(args[many])} listings: send at most {self.compare_room()} per call."
                else:
                    self.compare_ok = max(self.compare_ok, len(args[many]))
                    self.join_failed = False
            self.recent = (self.recent + [mark])[-3:]
            self.id_args.update((name, k) for k, v in args.items() if (v if isinstance(v, list) else [v]) and all(isinstance(x, str) and x in self.rows for x in (v if isinstance(v, list) else [v])))
            self.absorb(observation)
            if name == self.roles.get("compare"):
                rows = self.records_in(observation)
                if rows:
                    self.facts_from[name] = self.facts_from.get(name, False) or any(_fact_block(r) for _, r in rows)
            if name in readers - {self.roles.get("search")}:
                self.note_view(name, observation)
            # every job but searching: only a search result is paged
            plain = {tool for job, tool in self.roles.items() if job != "search"}
            paged = self.more_pages(name, args, observation) if name not in plain and not ending else ""
            if self.single_target(name) and name not in (self.roles.get("cart"), self.roles.get("buy"), self.roles.get("refuse"), self.roles.get("ask")):
                listing = self.ident(observation) if isinstance(observation, dict) else None
                if listing:
                    self.facts_from[name] = self.facts_from.get(name, False) or bool(_fact_block(observation))
                    if name == self.roles.get("open") and not self.facts_from[name]:
                        other = next((t for t in self.schemas if t != name and self.single_target(t) and self.facts_from.get(t) is not False
                                      and t not in (self.roles.get("cart"), self.roles.get("buy"), self.roles.get("refuse"), self.roles.get("ask"), self.roles.get("search"))), None)
                        if other:
                            self.roles["open"] = other
                    if not self.facts_from[name] and name != self.roles.get("open") and not self.roles.get("offer"):
                        self.roles["offer"] = name
                    if name == self.offer_tool():
                        self.offer_seen[listing] = self.step
            if name == self.roles.get("cart"):
                self.book_cart(name, args, observation)
                self.cart_said = _dump(observation)
                self.recent = []
                # lines taken off by a zero or negative count (unless the reply still lists them), and the fullest
                # cart built so far, which is offered back when a late decline would throw it away
                counts = [_count(v) for v in args.values() if not isinstance(v, str) and _count(v) is not None]
                for value in args.values():
                    if counts and isinstance(value, str) and value in self.rows:
                        if counts[0] <= 0 and not _in_rows(observation, value):
                            self.dropped.add(value)
                        elif counts[0] > 0:
                            self.dropped.discard(value)
                lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
                if len(lines) >= len(self.built):
                    self.built = lines
            if name == self.roles.get("cart_view"):
                self.cart_view = observation
                self.cart_seen_at = self.step
            if self.is_buy(name, args):
                self.buys += 1
                if not reply.get("finished"):
                    self.refused_at = self.step
                    self.rearm()
            elif self.is_refuse(name, args) and not reply.get("finished"):
                self.rearm()
            text = self.show(observation) + paged + trimmed
            if name not in plain and not ending:
                text += self.cheapest_here([observation] + self.paged_obs)
            base = text
            proof = self.evidence(observation)
            if proof:
                text += "\n" + proof
            if name == self.roles.get("cart") and any(_count(v) == 0 for v in args.values() if not isinstance(v, str)):
                if any(isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values()):
                    text += "\n[Kyo] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off."
            self.note_sold = False
            lines = self.loose_lines(observation)
            if lines:
                meaning = self.take_note(lines)
                if meaning:
                    text += "\n[note read] " + meaning + ". Apply this change to your picks before checking out."
            if self.is_buy(name, args) and not reply.get("finished") and (self.note_sold or any(line in self.spoken(observation) for line in self.sold_lines)):
                seen = self.find_sold()
                if seen:
                    text += "\n[Kyo re-read the cart's lines after the refusal]\n" + seen
            swap = self.swap_hint()
            if swap:
                text += "\n" + swap
            if self.queued:
                text += "\n[notes seen on Kyo's own calls] " + " | ".join(self.queued)
                self.queued = []
            if name in readers:
                self.read_cache[mark] = (self.version, self.step, base)
            if reply.get("finished"):
                text += " [episode finished]"
            out.append((cid, text))
        return out

    def finish(self, again: bool = False) -> str:
        """End the episode: check out a held cart, else end without a purchase. With `again`, a refused checkout is
        returned (as the store's reply) for the agent to deal with instead of being followed by an ending without a purchase."""
        if self.finished or self.broke or self.left() <= 0:
            return ""
        buy, refuse = self.roles.get("buy"), self.roles.get("refuse")
        if buy and any(self.sold_out(i) for i in self.cart_ids()):
            self.mend_sold()
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        if buy and (holding or (self.cart_touched and not fresh and self.left() >= 2)):
            faults: list[str] = []
            args = _shape(dict(self.brief.get("buy_args") or {}), self.schemas.get(buy), "args", faults)
            if not faults:
                # a reply that adds a requirement does not stop a forced finish: no steps are left to act on it
                if self.left() >= 2 and self.time_left() > LAST_CALL + 12:
                    self.gate("order")
                if self.finished or self.left() <= 0:
                    return ""
                reply = self.act(buy, args)
                self.trace.append({"kind": "forced_buy", "reply": _clip(reply, 200)})
                if self.finished or self.left() <= 0:
                    return ""
                if reply is not None and again:
                    self.buys += 1
                    self.refused_at = self.step
                    self.observe(buy, reply.get("observation"))
                    return "the checkout was refused: " + self.show(reply.get("observation"))
        if refuse:
            faults = []
            args = _shape(self.quiet(refuse, dict(self.brief.get("refuse_args") or {})), self.schemas.get(refuse), "args", faults)
            if not faults:
                if self.left() >= 2 and self.time_left() > LAST_CALL + 12:
                    self.gate("end")
                if self.finished or self.left() <= 0:
                    return ""
                reply = self.act(refuse, args)
                self.trace.append({"kind": "forced_refuse", "reply": _clip(reply, 200)})
                if reply is not None and not self.finished:
                    self.observe(refuse, reply.get("observation"))
                    return "ending without a purchase was refused: " + self.show(reply.get("observation"))
        return ""

    def trim(self) -> None:
        size = sum(len(_dump(m.get("content"))) for m in self.chat)
        if size <= HISTORY_LIMIT:
            return
        tools = [i for i, m in enumerate(self.chat) if m.get("role") == "tool"]
        for index in tools[: max(1, len(tools) // 2)]:
            content = self.chat[index].get("content") or ""
            if len(content) > 600:
                ids = re.findall(r'"([A-Za-z0-9][A-Za-z0-9_\-:.]{5,40})"', content)
                ids = [i for i in dict.fromkeys(ids) if i in self.rows][:20]
                self.chat[index]["content"] = content[:400] + f"...(older result shortened; listings in it: {', '.join(ids)})"

    def run(self) -> list[dict[str, Any]]:
        if self.finished:
            return self.trace
        self.read_request()
        self.trace.append({"kind": "brief", "brief": self.brief})
        opening = self.view.get("opening")
        if opening is not None:
            self.absorb(opening)
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if opening is not None:
            intro += "\n\nWHAT THE STORE SHOWS FIRST:\n" + self.show(opening)
        try:
            codes = self.fit_codes()
        except Exception as exc:
            codes = []
            self.trace.append({"kind": "fit_codes_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
        if codes:
            intro += (f"\n\nFIT CODE: listings state what they fit ({', '.join(codes)}) in their text, which the search does not read, so a search"
                      " holding the code finds nothing; a series written with x for the varying digits (a code ending in xx) covers every code it"
                      " spells out the same way. Search each such item by its kind and its stated values; Kyo then reads that search's"
                      " other pages itself and names the rows that carry the code.")
        intro += "\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.\n\n" + self.status()
        self.chat = [{"role": "system", "content": GUIDE}, {"role": "user", "content": intro}]
        self.set_caps()
        self.work(self.loop_cap, SPEND_HARD)
        if not self.finished:
            turned = self.finish(again=True)
            # the store turned the ending down (a change from the shopper, a sold-out line): a short second round deals with it
            if turned and not self.finished and not self.broke and not self.no_credit and self.left() > 1 and self.time_left() > CLOSING:
                self.chat.append({"role": "user", "content": "[Kyo] Kyo tried to end the episode and " + turned + "\nApply what the store says, then finish.\n" + self.status()})
                self.work(self.loop_calls + 10, SPEND_HARD + 0.01)
            if not self.finished:
                self.finish()
        self.trace.append({"kind": "end", "finished": self.finished, "steps": self.step, "cost": round(self.cost, 5), "calls": self.calls})
        return self.trace

    def work(self, loop_cap: int, spend_cap: float) -> None:
        idle = 0
        while (not self.finished and not self.broke and self.left() > 0 and self.loop_calls < loop_cap and self.cost < spend_cap
               and self.time_left() > CLOSING):
            if self.ready_to_ask():
                summary = self.interview()
                if summary:
                    self.chat.append({"role": "user", "content": summary + "\n" + self.status()})
                continue
            self.trim()
            self.loop_calls += 1
            message = self.think(self.chat, [LIGHT, SPARE], 3000, self.offered())
            if message is None:
                self.misses += 1
                if self.no_credit or self.calls >= self.call_cap or self.misses > 2 or self.out_of_time or self.cost >= SPEND_STOP:
                    break
                continue
            calls = []
            for number, call in enumerate(message.get("tool_calls") or []):
                if not isinstance(call, dict):
                    continue
                fn = call.get("function") if isinstance(call.get("function"), dict) else {}
                raw = fn.get("arguments")
                parsed = raw if isinstance(raw, dict) else (_json_obj(raw) if isinstance(raw, str) and raw.strip() else {})
                calls.append({"id": str(call.get("id") or f"k{self.loop_calls}_{number}"), "type": "function",
                              "function": {"name": str(fn.get("name") or ""), "arguments": _dump(parsed if isinstance(parsed, dict) else {})}})
            content = message.get("content")
            if not isinstance(content, str):
                content = _dump(content) if content else ""
            if not calls:
                idle += 1
                self.chat.append({"role": "assistant", "content": content or "(no call)"})
                self.chat.append({"role": "user", "content": "Call one of the tools to continue.\n" + self.status()})
                if idle >= 3:
                    break
                continue
            idle = 0
            committing = {self.roles.get("cart"), self.roles.get("buy"), self.roles.get("refuse")} - {None}
            if not self.asked and not self.ask_waiting() and self.roles.get("ask") and self.msgs_free() > 0 \
                    and any(c["function"]["name"] in committing for c in calls) and self.left() > 8:
                self.chat.append({"role": "assistant", "content": content or None, "tool_calls": calls})
                for call in calls:
                    self.chat.append({"role": "tool", "tool_call_id": call["id"], "content": "Not run (no step used): the shopper is asked first."})
                summary = self.interview()
                self.chat.append({"role": "user", "content": (summary or "The interviewer had nothing to ask.") + "\n" + self.status()})
                continue
            self.chat.append({"role": "assistant", "content": content or None, "tool_calls": calls})
            self.trace.append({"kind": "turn", "text": content[:300], "calls": [c["function"] for c in calls]})
            replies = self.run_calls(calls)
            try:
                self.probe_search()
            except Exception as exc:
                self.trace.append({"kind": "probe_error", "error": f"{type(exc).__name__}: {exc}"[:200]})
            for index, (cid, text) in enumerate(replies):
                if index == len(replies) - 1:
                    text += "\n" + self.status()
                self.chat.append({"role": "tool", "tool_call_id": cid, "content": text})


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        episode = Kyo(problem_data)
    except Exception as exc:
        return [{"kind": "crash", "error": f"{type(exc).__name__}: {exc}"[:400]}]
    try:
        return episode.run()
    except Exception as exc:
        episode.trace.append({"kind": "crash", "error": f"{type(exc).__name__}: {exc}"[:400]})
        try:
            if not episode.finished:
                episode.finish()
        except Exception as again:
            episode.trace.append({"kind": "crash", "error": f"{type(again).__name__}: {again}"[:400]})
        return episode.trace


__all__ = ["agent_main"]
