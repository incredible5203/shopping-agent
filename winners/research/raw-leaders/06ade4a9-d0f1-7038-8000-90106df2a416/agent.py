"""cand_v700d: a shopping agent for ORO daily worlds (v700 series), first built on Cloud.py (the race-3 winner by weighted
score) and since rewritten in its own class layout, with new transport, world-reading, cart, stock, finishing,
several-product, question, pointer and cheapest-walk logic and a per-task model-spend design (v700d C):
- a requirement given by pointing at another listing (a seller's listing of some kind with some facts, or the listing
  its notes point to) is followed by code: the listing is found by the seller field and category label learned from the
  store's rows, read with the details and notes tools, seller-note redirects are followed (model-judged, eight hops at
  most), and the end value becomes the requirement with the relation the model read (differ, same, at most, at least,
  within); while not followed it fails no listing and never justifies a decline;
- a candidate whose seller notes send a revealed need's property to another listing is judged there (or dropped), and
  the notes of a listing about to be carted are read first;
- under a cheapest rule the code searches the item's required values by words, walks the item's category under the
  price ceiling learned to hold, lowering it until the matches fit the visible pages, opens the cheapest in-stock rows
  that carry the required values and keeps two verified backups, within a step share that leaves the other items theirs;
- a request may ask for several products: the reading lists them (kind, quantity, stated requirements each), the cart
  must hold exactly one line per product at its quantity, every check runs per product (a listing belongs to the
  product whose category label it carries), and two kinds the store sells as one joined category are one product;
- questions carry one property each, go out one at a time, name their product and are spread over the products; a
  reply asking for one question at a time brings the property back alone; a 'don't mind' frees nothing stated;
- every HTTP request of the episode is paced (its own token bucket) and transient failures are waited out with growing
  pauses whose jitter comes from the episode's own text; a model refused with 401/403/404 is dropped for the episode,
  402 ends model calls, and the models count as unavailable only after a stretch of time without one reply;
- a failed reading of the request falls back to a code mapping of the tool roles (argument shapes first; a mode value's
  side read from the description clause that names it) and a plan read from the request text, and is tried again
  whenever the models answer again;
- the price, count, stock, notes and category keys are learned from the store's own records (the basket's payable
  identity, a price filter's bound, a stock flag that flips or that a refused call meets, which fields only lookups
  carry, how labels cluster in search results), and one merged view per listing joins rows, offers, spec sheets and
  basket lines;
- the cart is tracked from the store's own basket views (a count of 0 removes a line; whether a repeated add adds or
  sets units is learned, and an unsure cart is read before the order);
- seller-note redirects are checked only against needs the shopper revealed (a stated need is graded on the listing's
  own fact);
- right before every checkout the code re-reads every basket line's stock through the lookup tool learned to carry
  it; a sold-out line is replaced by the next verified fit, a refused checkout is repaired and ordered again, and a
  decline needs code evidence that nothing fitting, in stock and in budget exists;
- the forced finish fills enum fields from the schema, runs once, and orders the best candidate when steps or time
  run out.
"""
from __future__ import annotations

from json import dumps as json_dumps, loads as json_loads
from re import escape as re_escape, findall as re_findall, finditer as re_finditer, fullmatch as re_fullmatch, match as re_match
from re import search as re_search, split as re_split, sub as re_sub
from time import monotonic, sleep
from typing import Any

from src.agent.proxy_client import ProxyClient

MAIN_MODEL = "anthropic/claude-haiku-5.5"
BACKUP_MODEL = "openai/gpt-6-luna"
SETUP_MODEL = "anthropic/claude-sonnet-5.5"
JUDGE_MODEL = "anthropic/claude-sonnet-5.5"
READ_MODEL = "anthropic/claude-haiku-5.5"

TASK_SECONDS = 265.0
WRAP_UP_SECONDS = 70.0
FORCE_SECONDS = 28.0
OBS_CHARS = 16000
MAX_TURNS = 80

# HTTP pacing and patience (v700a): the ~30 parallel episodes of a sandbox share one proxy bucket (30 r/s, burst 50)
# for model and world calls alike, so each episode keeps its own rate under a share of it and waits out a 429.
PACE_GAP = 0.15          # least seconds between two HTTP requests of this episode
PACE_RATE = 0.7          # sustained HTTP requests a second of this episode (its own token bucket) ...
PACE_BURST = 4.0         # ... of which this many may leave together
PACE_FLOOR = 0.25        # the least rate after proxy throttling (each proxy 429 or 503 halves the rate)
PACE_STEP = 0.05         # rate regained per reply once PACE_CALM seconds have passed since the last throttle
PACE_CALM = 30.0
DOWN_SECONDS = 45.0      # the models count as unavailable after this long without one reply (and 4+ failed tries)
CALL_PATIENCE = 30.0     # seconds one reading or loop call may spend waiting out transient failures (other calls: half)
MODEL_TRIES = 4          # tries of one model in one call through proxy throttling
COOL_SECONDS = 60.0      # a model whose own failures ended its tries goes last on the ladder this long
WORLD_TRIES = 6          # transient failures of one world call before it counts as failed
LOST_TURNS = 6           # loop replies in a row that never came before the code finishes
DOWN_RESERVE = 110.0     # while the models are down, the loop waits for the next probe until this many seconds are left
PROBE_SECONDS = 10.0     # least seconds between two probes of models that are down
ALL_MODELS = [MAIN_MODEL, BACKUP_MODEL, SETUP_MODEL]
REF_HOPS = 8             # listings followed along one chain of seller notes at most (v700c P2)
REF_READS = 4            # candidate listings whose details are read to tell which one a pointer names
WALK_SEARCHES = 4        # price-ceiling searches of one cheapest walk (v700c G2) ...
WALK_PAGES = 5           # ... further pages it reads ...
WALK_READS = 6           # ... and listings it opens
# model spend (v700d C): token caps sized for hidden reasoning, a per-task governor, row texts cut for the loop's eyes
LOOP_TOKENS = 4000       # the loop reply's cap (3 of 361 v700c loop replies were cut at 2,500)
READ_TOKENS = 3000       # the listener, pointer hops and parses, the cheap audit (small caps come back empty)
PLAN_TOKENS = 4000       # the planner (9 of 39 v700c planner replies were cut at 2,000: a failed or repeated plan each)
CHECK_TOKENS = 3000      # the cheap checker (the dear one keeps 1,500)
SETUP_TOKENS = 2500      # the request reading (its longest v700c reply used 1,377 of 1,500)
SPEND_CAP = 0.03         # model spend of a one-product task above which the judges stay on the cheap model ...
SPEND_PER_ITEM = 0.35    # ... raised by this share for each further product
ROW_TEXT = 240           # search rows' texts as the loop model sees them (the records keep them whole)

SYSTEM_PROMPT = """You act for one shopper in a simulated shop and can only use the tools provided. Scoring is binary: 1 for a finish that is right in every detail, 0 otherwise. Right means: one order line per product the request names and no other line; each line satisfies what the shopper wrote about that product, every hidden need they disclose when asked and every change they announce mid-task; quantities are correct and the order total stays inside the budget; a request for the cheapest (or the best) gets exactly that one; and each working rule the request lays down is respected. If the shop holds nothing that satisfies all of it, you finish by declining, in the manner the request prescribes.

STEPS AND TOOLS
- Every tool call uses up a step, a failed one too, and the supply of steps is fixed; reasoning costs no step.
- Independent calls may share one reply (say, the details of several listings) and run in sequence. An order or a decline always travels on its own.
- If a tool returns several listings per call (comparison style), batch your candidate reads through it.
- Each shop names its tools, arguments and outputs its own way: read every tool's description and schema closely, use exactly the argument names and allowed values they define, and work out from the early results which tool reveals price, availability and the full property list.
- A tool can be closed for the moment (the status line under the results names the open ones): a call to it is not run and uses no step, so pick from the open tools.
- Listings carry category labels; find early the one this shop gives the product. Among similar labels take the one that matches the request's wording in full, and search and buy inside it.
- Search can be crippled: a cap on visible rows or pages, ordering by id instead of relevance or price, all words mandatory, filters that work in one mode only. Hold the total a search reports against the rows actually shown, and keep narrowing (sharper words, category or price filters, later pages) until the relevant set is fully visible.

ASKING THE SHOPPER
- Some needs were never written down; the shopper discloses one only to a message about that very property, and answers just the FIRST thing a message raises. So put exactly ONE property in each message: a brief, friendly, plain question naming it, maybe with an example value or two. With several products requested, open with the product ("For the <product>, ..."); asking about one product discloses nothing about another. Give no instructions, mention no lists, labels, positions or rules, and never pack two questions together.
- An answer of "don't mind", "no preference" or "anything is fine" leaves the property open. An answer naming a preference or a limit becomes a hard requirement, worded exactly as given (numbers too).
- If a planner exists, it picks and sends your questions as soon as the details of two or three listings of the wanted kind are open (for every product requested), so open them in your first moves. Answers then show up with their meaning attached: each disclosed need binds like a stated one, so search again with it plus the stated values.
- Asking on your own: first open two or three listings' details, then ask about what the story suggests (who will use it, how it has to look, where or how it is used), then about properties that vary across the candidates. Skip anything the request already decides, and stay within the message allowance.

HOW TO WORK
- A request can prescribe procedure: the number of listings to view or compare, the checks to make, the things to tell the shopper, what a remark must hold, the way to decline. Such rules are graded like requirements, so carry each out to the letter. A rule to view or open N listings asks for N listings that fully fit, each one opened through the details tool.
- Should the shopper ask you something (to confirm a change, for instance), the reply is sent for you while messages are left; the change binds you either way.
- Wishes ("ideally", "would be nice", "if possible") are not requirements: use them only to choose among items that already meet everything, and never let one override a cheapest rule.
- When something can only come from the shopper (no price limit given, or two wishes that might not both be met, where the shopper has to rank them), ask before choosing.

WHEN THINGS CHANGE
- Mid-task the shopper may alter the brief: a different budget, up or down; a requirement removed, swapped or added; a price going up; something selling out. One line may hold several such changes, and lines can turn up inside any tool result (an extra field of sentences) or alongside an order attempt. From the moment it arrives a change applies: recheck the pick and the backups against it, and under a cheapest or best rule choose afresh among what is acceptable now.
- An order attempt may be REFUSED. Its result then holds a "refusal" field even if the rest looks fine; nothing in the cart changed and the episode goes on. Read the refusal, apply all it says, take out of the cart whatever stopped fitting (a sold-out line, for one), put in the next verified fit, recheck stock and price, and send the order again.
- Stock and prices can also move without a word. Hence the recheck of both just before each order attempt: an item whose present price times quantity exceeds the present budget has stopped fitting.

JUDGING A LISTING (the grade rests on this)
- Only the listing's own property for a requirement can satisfy it, and only by stating the value. Key names come in many spellings (spaces, dots, underscores, prefixes) and a property may be spread over several keys: every key naming it counts. Compare values by meaning: matching one entry of a comma-separated list suffices, singular equals plural, near synonyms count, case is irrelevant. Sharing a first few letters is no match, and neither is a wider or another class (girls does not mean women, and plain unisex does not mean female).
- Fall back on the title or description only when the listing has no key at all for the property. A key of its own saying something else sinks the listing whatever its title claims.
- A title that names another value of a required property (another colour, material, size, count or kind than the one required) and not the required one sinks the listing too, even where its own key states the required value: choose a fit whose title does not contradict the requirement.
- A neighbouring property's value is no evidence (a length field says nothing about style, the lining's material is not the material).
- Treat numbers as numbers, with units converted; a limit's edge value passes; a range passes only if all of it is inside the limit.
- Honour exclusions ("nothing with X") and closed lists ("only A or B").
- The category settles the product kind, so never ask a property to repeat the category's name. Still, the listing must be the kind requested: where the shop labels categories, it belongs to the label that matches the wording of the request taken as a whole (a wish for "A or B" matches a category "A & B", not the narrower neighbour "B"). Two kinds linked by "and" or "&" under one quantity, which the shop stocks as ONE category ("A and B"), form a single product: one line from that category. The item must be in stock when the request wants it on hand, and price times quantity may reach the budget but not exceed it.
- A property offering several values, the required one among them (a comma list), is a plain match, not conflicting evidence. Evidence conflicts only where the listing's own keys disagree about the property with values that cannot both hold; only then, and only if no cheapest or best rule decides, favour the cleaner candidate.

CHEAPEST OR BEST
- "Cheapest" means the lowest price among EVERY item that meets all requirements; one fit found proves nothing. Use a tool's price filter if it has one, push the price limit down until all remaining rows are visible, order the visible candidates by price yourself and check them in rising price order: the first full fit, with each cheaper candidate checked and ruled out, is the answer. Keep the following fits as backups.
- "Best" on some measure (largest, longest, highest, most and the like) works the same way: compare EVERY fitting item on that measure and take the extreme one. A listing stating no value for the measure cannot win.

FINISHING
- Keep the verified fits of each requested product ranked, with a backup at the least; the first choice may sell out at checkout.
- Before any order attempt make sure the cart holds exactly one line per requested product, the chosen listing of that product at its required quantity, and nothing besides (remove every other line, a second listing of the same product included); that you have re-read each line's stock and price after your last cart change; that all lines are in stock; and that the order total is inside the budget.
- Decline only when a thorough search turns up nothing meeting every requirement. If any listing could have satisfied the stated requirements together with the disclosed needs, a decline scores 0; so if the choice is between ordering such a listing and declining, order it. Decline exactly the way the request's rule says, and where substitutes are not wanted the remark may not name, describe or hint at any listing (no ids, titles or prices).
- Plan the steps: place your first order attempt with seven or more steps still left so a refusal can be dealt with; once 7 steps are left, only the cart, stock-check and finishing tools remain open. Settle on a choice: each change to the cart costs a step, so do not swap back and forth.
- Each reply calls at least one tool. Keep its text brief: the requirements as they now stand, the verified fits with their price and stock, and what you do next."""

REF_KEYS = """"relation": "differ" when the value must be other than that listing's value, "same" when it must be that value, "at most" or "at least" when it must not be above or below it, "within" when it must lie inside a margin around it; "seller": the seller, shop or brand given for that other listing, exactly as written; "kind": its kind or category of product, as written; "facts": a list of {"property": ..., "value": ...} for the facts that pick that listing out ("property" is "" when only a value is given); "margin": for "within" the margin as a number, else null."""

SETUP_PROMPT = """Read the shopper's request and the store's tool list below, then answer with a single compact JSON object (no indentation, no other text) holding these keys (leave out a key whose value would be an empty list or an empty string):

"items": one entry per DISTINCT product requested, in the order the request names them (mostly one; at times two or three, each with a quantity of its own). An entry is an object:
  "product": the kind of product, worded as in the request.
  "quantity": units of a single listing to order (an integer; 1 unless the request wants several). What is normally sold as one piece, a pair of shoes or a set say, counts as 1.
  "requirements": strings, one for each firm condition the request places on THIS product, written "property: constraint", carrying the exact value, limit, exclusion or closed list the shopper gave; a numeric limit reads "at least <number> <unit>", "at most <number> <unit>" or "between <a> and <b> <unit>". No price, stock, quantity, budget or plain wish here, and no repeat of the product kind or its category. Shipping speed, delivery dates and arrival times are no product condition (the shop records none of them), and words forming part of a category's name (a season, an occasion, an audience) are already covered by that category. Only a condition the request spells out, a property with a value the shopper gives, is a requirement; whatever the story only implies (a situation in which some property matters, a look or feel mentioned in passing) belongs under "hints".
Two kinds linked by "and" or "&" under one quantity, the way shop categories are named ("pots and pans"), make ONE entry unless each kind gets a quantity or conditions of its own.
"references": one object per stated condition whose value is set by pointing at ANOTHER listing rather than named outright (whatever some seller's page shows for some kind of product, or the listing that page leads to): {"item": number of its entry, "property": that entry's property concerned, "relation", "seller", "kind", "facts", "margin"}, where """ + REF_KEYS + """ The condition also stays in its entry's "requirements", in the request's own words. Empty if there are none.
"hints": objects {"item": entry number (1, 2, ...), "property": ..., "likely": ..., "why": ...} for product properties the story points to but gives no value for, in the words a listing would use ("water resistance" for a watch worn swimming, "pile height" for a rug a door must clear), with the value the story suggests in "likely" ("" if none), and in "why" the request's own words. Hints steer the first questions and the choice among items that already fit; they never exclude an item. Empty for a plain request.
"price_cap": the highest total price for the whole order, as a number; null if none is given.
"currency": the unit the request's prices are given in, or null.
"in_stock_only": true if the request accepts only items actually available.
"priority": "cheapest" only when the request explicitly wants the lowest-priced fitting option; "best" only when it explicitly wants the best on some measure; else "none". Remarks that money is short or every penny matters do not ask for the cheapest; they merely explain the cap.
"priority_detail": for "best", what it is measured by; else "".
"message_budget": how many messages the shopper lets you send, an integer, or null if unstated.
"step_budget": how many moves or steps the request permits, an integer, or null if unstated.
"rules": every procedural instruction for the assistant (how many listings to view, what to verify or report, how to decline, what to avoid, what to include), copied word for word. What the shopper plans to do personally is story, not a rule.
"soft_wants": what the shopper would like without strictly needing it ("ideally", "preferably", "would be nice", "if possible"); never in "requirements".
"ask_first": things only the shopper can settle, to be asked before choosing: the budget when the request gives no price limit, which of two wishes weighs more when the request warns both may not be possible (both wishes then also go into soft_wants, not requirements), or whatever the request says to confirm with the shopper. Empty if none.
Account for each sentence of the request: as a requirement, a rule, a hint, a soft want, the priority, a budget, or plain story. A sentence that may be a rule goes into "rules".
"decline_no_names": true if the request's decline instructions rule out offering, naming or suggesting any substitute or alternative; false if they want something named; null if the request says nothing about it.
"roles": the tool for each of "search", "details", "view", "message", "cart", "cart_view", "order", "decline". "message" sends the shopper a message; "cart" puts things into or takes them out of the cart; "order" buys or checks out; "decline" ends the task without a purchase. The code has read the roles from the schemas already (THE CODE'S READING OF THE ROLES, under the tool list): give here, with exact tool names, only the roles it maps wrongly or leaves out although a tool fills them; {} when its reading is right. A role that no tool fills stays out.
"finish_args": if a single tool both buys and ends without buying, {"order": {...}, "decline": {...}} with the argument values choosing each, e.g. {"order": {"action": "purchase"}, "decline": {"action": "leave"}}, but only when THE CODE'S FINISHING VALUES are wrong or missing; else null.
"""

INTERPRET_PROMPT = """You help a shopping assistant understand what a shopper has just said. A request can cover several products; they are numbered under ITEMS below, and each need belongs to one of them. Answer with a single JSON object, no other text, holding:
"meaning": a short sentence with what the shopper means.
"one_at_a_time": true if the line merely asks the assistant to ask less at once (one question at a time, only the first or main one, the rest later) and gives no value; false otherwise.
"confused": true if the line merely says the shopper did not follow the question (wants it again, shorter or simpler) and gives no value; false otherwise.
"first_property": if one_at_a_time or confused is true, the first property the assistant's message raised, in that message's words; else "".
"needs": fresh firm requirements, each {"item": number of the item concerned, "need": "property: constraint"} with the value, limit, exclusion or closed list exactly as the shopper put it and the property named as the shopper names it (an answer to a question about one property is about that property, never about a look-alike property of the request); a numeric limit reads "at least <number> <unit>", "at most <number> <unit>" or "between <a> and <b> <unit>". An answer to a question about one item concerns that item.
"references": one object per need the shopper sets by pointing at ANOTHER listing instead of naming the value (whatever some seller's page shows for some kind of product, or the listing that page leads to): {"item": item number, "property": the item's property concerned, "relation", "seller", "kind", "facts", "margin"}, where """ + REF_KEYS + """ The need also goes into "needs" as "property: <the shopper's own words>". Empty if there are none.
"no_preference": objects {"item": item number, "property": a property the shopper says they do not care about}. Never a requirement stated in the request itself.
"dropped": objects {"item": item number, "requirement": an earlier requirement, as written, that the shopper explicitly lets go}. A line that only says they don't mind, or that they did not follow, lets nothing go.
"new_budget": the new highest total price for the whole order as a number, or null.
"unavailable": true if the shopper reports that something can't be bought any more (sold out, gone, out of stock, a disabled button); false otherwise.
"requirements_now": an object from every item's number (a string: "1", "2", ...) to that item's full list of firm requirements after all the shopper has said so far, rebuilt from the request, all previous shopper lines and this one, each "property: constraint" (numeric limits in the same at least / at most / between form). Every earlier requirement stays unless the shopper dropped or replaced it; a replaced value keeps only its newest form; every newly disclosed need is added. No price, stock, quantity or product category, and never one taken from the story in the request or from how you see the situation: just what the request spells out and what the shopper said.
"reply": if the shopper asks the assistant something or wants a confirmation, a short plain answer that responds and names the change itself (confirming the new value, for example); else "".
A single line may hold several changes: report all of them. A requirement swapped for another is both dropped (the old) and a new need (the new). When the shopper ranks two wishes, the preferred one is a need. A budget the shopper names is new_budget. A plain wish ("ideally", "would be nice") is no need. Take the shopper literally but kindly: homely, figurative or indirect wording that names a value is still a firm wish for that value; treat a value as ruled out only if the shopper plainly asks to avoid it. A figure with a comparison (at most, at least, under, over, no more than) is a limit; keep its unit. A newly named budget overrides the earlier one whether it goes up or down, even if the shopper presents it as good news. If the shopper only says they don't mind, have no preference or are fine with anything, the property asked about goes into no_preference (unless the request itself states it). When the line only asks for one question at a time or only says they did not follow, set one_at_a_time or confused and leave needs, no_preference and dropped empty."""

VERIFY_PROMPT = """You are the final checker: a shopping assistant is about to place an order, and the task counts only if the item meets every requirement listed below. Judge it from the records shown and nothing else, by these rules:
- A requirement is met only by a property of the item itself that states the value. Keys come in many spellings (spaces, dots, underscores, prefixes) and a property may sit under several keys; any key naming it counts. Values match by meaning: one entry of a comma list suffices, singular and plural and near synonyms count, case is irrelevant. A look-alike word or a wider or other class does not count.
- Title or description count only if the item has no key at all for the property; a key of its own that says otherwise fails the item whatever the title claims.
- A neighbouring property's value is no evidence.
- Seller notes can say a property is to be read on (taken from, referred to) another listing. That holds only for a need the shopper revealed during the conversation (shown below as revealed needs), never for a requirement the request itself states. For such a revealed need the item's own value does not count: judge it by the other listing's value if a record of that listing is shown, and as not shown otherwise. For a stated requirement the item's own value counts, whatever its notes say.
- Numbers: convert units first; a limit's edge passes; a range passes only if all of it is inside the limit.
- Exclusions and closed lists hold.
- A requirement written as a bracketed note about a pointer to another listing, not followed or not found, fails no item.
- It has to be the kind of product requested; where listings carry a category label, the item's label must be the one matching the full wording of the request, rather than a narrower or adjacent label.
- With several products requested, the item is judged only against the requirements of the product it is meant as (given below), and must be that kind of product.
- When the item's own property states a different value, that requirement fails, whatever the title suggests.
- A title that names another value of a required property (another colour, material, size, count or kind than the one required) and not the required value fails that requirement too, even where a key of its own states the required value.
- Price times quantity must not exceed the budget (equal passes). A record showing it out of stock fails it.
- A plain wish ("ideally", "would be nice") marked as not required is no requirement.
Where records disagree (on price or stock, say), the newest record counts.
Answer with a single JSON object, no other text: {"item": "<id of the item>", "fits": true|false, "sure": true|false, "problems": ["<a requirement not met or not shown>", ...]}, where "sure" is false when some requirement could only be judged by a judgement call (a near synonym or a broader word, a unit conversion, the title standing in for a missing key, records that disagree, a seller-note redirect) and true when each one was read plainly off a property. Answer fits=false only for a requirement the records plainly fail, or one none of the records addresses; a missing record of stock or price is no failure."""

PLAN_PROMPT = """You plan the questions a shopping assistant sends to a shopper. The shopper keeps hidden needs, each the value of one property of one requested product; a need comes out only when a message asks about exactly that property of that product. A message raising two or more things gets no answer ("one at a time, please"), and one about anything else gets a polite "don't mind". A request may cover several products, each shown below as an ITEM with what is known of it. Per item pick up to QUESTION_COUNT distinct properties, the most promising first:
0. first, whatever is listed under MUST BE LEARNED FROM THE SHOPPER and still unasked, put plainly (under item 1 if it concerns the whole order). For the budget, ask the most they would spend. For a choice between two wishes, give both values with their properties, e.g. "If one listing can't have both, would you rather have the <value> <property> or the <value> <property>?";
1. then properties the item's listings really carry in the details below, favouring (a) one the request's story points to indirectly (who the item is for or who wears or uses it, how it should appear in photos or to other people, where or how it gets used) and (b) properties describing what the product is like whose values differ between listings (pattern, shape, closure, length, function, type or style variant, who it is made for) over logistics (warranty, condition, pack size, lists of variants or sizes, years). When an item shows CORE PROPERTIES (carried by most of its opened listings), pick only from those for it.
Never pick a property the request already decides for the item (its stated requirements, price, stock, quantity), never ask again about a property already asked for that item, never use two questions on near-duplicates (say two style-like properties, or one property under two spellings), and steer clear of properties none of the item's listings carry. Name properties as the item's listings name them. Each question is a single short, plain, friendly sentence to the shopper about that ONE property, in the listings' wording, maybe with one or two sample values taken from the listings; with several items it names its item, e.g. "For the <item>, do you have a preference for the <property>, such as <value> or <value>?", and with one item just "Do you have a preference for the <property>, such as <value> or <value>?". No instructions, no lists, no second question, never two items in one question.
Under "not_choices" give per item the CORE PROPERTIES shown for it that are no choice a shopper makes about the product itself but listing logistics or identity (condition, a warranty, a model or variant code, a list of options or variants, origin, care instructions); an empty list if every one is a real choice.
Answer with a single JSON object, no other text: {"questions": [{"item": item number, "property": "...", "question": "..."}, ...], "not_choices": [{"item": item number, "properties": ["...", ...]}, ...]}."""

AUDIT_PROMPT = """A shopping assistant is about to tell the shopper that the store has nothing suitable. Go through the listing records below against the requirements. Count a requirement as met when a property of the listing itself gives the value: any key spelling counts, so do one entry of a comma list, singular or plural and near synonyms, but a wider or other class does not; title or description count only for a property the listing has no key for; compare numbers with units converted, and a limit's edge passes; the price must fit the budget and the item must not show as out of stock; a requirement written as a bracketed note about a pointer to another listing, not followed or not found, fails no listing.
Answer with a single JSON object, no other text: {"possible_fits": [listing ids that look like they meet every requirement, best first, 5 at most], "reason": "<one sentence>"}."""

REF_PROMPT = """A shopping assistant follows a pointer from one store listing to another. Below are the records of ONE listing (its properties and, when shown, its seller notes) and ONE property. Seller notes sometimes say that a property of this listing is to be taken from (read on, looked up on, referred to) another listing, which they name by its seller or shop, its kind or category of product, and a few of its facts. Return ONE JSON object and nothing else:
{"sends_elsewhere": true only when the notes say that THIS property (or the same property under a close name) is to be taken from another listing, else false,
 "seller": the seller or shop of that other listing, exactly as written ("" when not named),
 "kind": its kind or category of product, as written ("" when not named),
 "facts": [{"property": the property or "", "value": the value}, ...] the facts the notes give to single that listing out,
 "not_these": [the sellers, names or values the notes say that listing is NOT],
 "value": when the notes do not send the property elsewhere, the value this listing's own notes or properties state for it, as written ("" when none states it)}"""

REF_PARSE_PROMPT = """A shopper's requirement below may give its value by pointing at ANOTHER store listing instead of naming the value (the value shown on some seller's page for some kind of product, or on the listing that page points to). Return ONE JSON object and nothing else: {"reference": true or false, "item": the number of the requested item it is about, "property": the property it is about, "relation", "seller", "kind", "facts", "margin"}, where """ + REF_KEYS

_llm = ProxyClient(timeout=70, max_retries=1, retry_delay=1)
_env = ProxyClient(timeout=95, max_retries=1, retry_delay=1)   # one try per send: env_call paces and resends (A4)

def _clip(node: Any, size: int, level: int = 0) -> Any:
    """A JSON value with each string longer than `size` cut to that length (an ellipsis marks the cut); whatever lies
    more than eight levels down is dropped."""
    if level > 8:
        return None
    if isinstance(node, (list, dict)):
        cut = [(key, _clip(part, size, level + 1)) for key, part in (node.items() if isinstance(node, dict) else enumerate(node))]
        return dict(cut) if isinstance(node, dict) else [part for _, part in cut]
    return node[:size] + "..." if isinstance(node, str) and len(node) > size else node


def _id_like(value: Any) -> bool:
    """A string shaped like a listing id (4-64 characters, no spaces)."""
    return isinstance(value, str) and re_fullmatch(r"[A-Za-z0-9][A-Za-z0-9_\-:.]{3,63}", value) is not None


def _compact(value: Any, room: int = OBS_CHARS) -> str:
    """One-line JSON (any value that JSON cannot hold as its text), at most `room` characters and a cut mark."""
    try:
        text = json_dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        text = str(value)
    return text if len(text) <= room else text[:room] + "...(cut)"


_NOTHING = object()                               # (no conversion applies / no JSON value)


def _json_or_nothing(text: str) -> Any:
    try:
        return json_loads(text)
    except ValueError:
        return _NOTHING


def _parse_json_object(text: Any) -> dict[str, Any] | None:
    """The JSON object a model replied with: the whole reply (a code fence taken off) when it is JSON, else the span
    from its first opening brace to its last closing one; None for anything else (a list, a cut-off or broken
    object)."""
    if not isinstance(text, str):
        return None
    body = text.strip()
    if body.startswith("```"):
        body = re_sub(r"^```[A-Za-z]*", "", body).strip()
        body = body[:-3].strip() if body.endswith("```") else body
    whole = _json_or_nothing(body)
    if whole is _NOTHING:
        start, end = body.find("{"), body.rfind("}")
        whole = _json_or_nothing(body[start:end + 1]) if 0 <= start < end else None
    return whole if isinstance(whole, dict) else None


# ---- tool arguments against their JSON schema: plain conversions first, then every broken rule named --------------

_JSON_TYPES = {"string": (str,), "integer": (int,), "number": (int, float), "boolean": (bool,), "object": (dict,), "array": (list,)}


def _is_type(value: Any, kind: str) -> bool:
    """A value of one JSON-schema type (true and false count as booleans only, never as numbers)."""
    if kind == "null":
        return value is None
    allowed = _JSON_TYPES.get(kind)
    if allowed is None:
        return True
    return isinstance(value, allowed) and (kind == "boolean" or not isinstance(value, bool))


def _to_integer(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and re_fullmatch(r"\s*-?\d+(\.0+)?\s*", value):
        return int(float(value))
    return _NOTHING


def _to_number(value: Any) -> Any:
    if isinstance(value, str) and re_fullmatch(r"\s*-?\d+(\.\d+)?\s*", value):
        number = float(value)
        return int(number) if number.is_integer() else number
    return _NOTHING


def _to_string(value: Any) -> Any:
    return str(value) if _num(value) else _NOTHING


def _to_boolean(value: Any) -> Any:
    if isinstance(value, str) and value.lower() in ("true", "false"):
        return value.lower() == "true"
    return _NOTHING


_CONVERTERS = {"integer": _to_integer, "number": _to_number, "string": _to_string, "boolean": _to_boolean}


def _converted(value: Any, kinds: list[str]) -> Any:
    """The value in a type the schema allows: unchanged when it has one already (a whole float made an integer when
    integers are allowed), else through the first allowed type a plain conversion reaches."""
    if not kinds:
        return value
    if any(_is_type(value, kind) for kind in kinds):
        if "integer" in kinds and isinstance(value, float) and value.is_integer():
            return int(value)
        return value
    for kind in kinds:
        convert = _CONVERTERS.get(kind)
        got = convert(value) if convert else _NOTHING
        if got is not _NOTHING:
            return got
    return value


_LIMITS = (("minimum", "below minimum", lambda v, b: v < b), ("maximum", "above maximum", lambda v, b: v > b),
           ("exclusiveMinimum", "must be above", lambda v, b: v <= b), ("exclusiveMaximum", "must be below", lambda v, b: v >= b))


class _ArgCheck:
    """Tool arguments against their JSON schema: plain conversions first (a whole float or a numeric text to a number, a
    number to text, 'true'/'false' to a boolean), an enum value matched whatever its case, an over-long string cut;
    every broken rule is named by its path, nested elements and arguments included."""

    def __init__(self) -> None:
        self.broken: list[str] = []

    def walk(self, value: Any, schema: Any, path: str) -> Any:
        if not isinstance(schema, dict):
            return value
        kinds = _kinds(schema)
        value = _converted(value, kinds)
        if kinds and not any(_is_type(value, kind) for kind in kinds):
            self.broken.append(f"{path}: expected {'/'.join(kinds)}")
            return value
        value = self.choice(value, schema, path)
        if isinstance(value, str):
            return self.text(value, schema, path)
        if _num(value):
            self.broken += [f"{path}: {words} {schema[key]}" for key, words, breaks in _LIMITS
                            if isinstance(schema.get(key), (int, float)) and breaks(value, schema[key])]
            return value
        if isinstance(value, list):
            return self.array(value, schema, path)
        return self.record(value, schema, path) if isinstance(value, dict) else value

    def choice(self, value: Any, schema: dict[str, Any], path: str) -> Any:
        if "enum" in schema:
            options = schema["enum"]
            if value not in options and isinstance(value, str):
                value = next((o for o in options if isinstance(o, str) and o.lower() == value.strip().lower()), value)
            if value not in options:
                self.broken.append(f"{path}: must be one of {options}")
        if "const" in schema and value != schema["const"]:
            self.broken.append(f"{path}: must equal {schema['const']!r}")
        return value

    def text(self, value: str, schema: dict[str, Any], path: str) -> str:
        shortest, longest = schema.get("minLength"), schema.get("maxLength")
        if _num(shortest) and len(value) < shortest:
            self.broken.append(f"{path}: shorter than {shortest} characters")
        return value[:longest] if _num(longest) and len(value) > longest else value

    def array(self, value: list[Any], schema: dict[str, Any], path: str) -> list[Any]:
        fewest, most = schema.get("minItems"), schema.get("maxItems")
        if _num(fewest) and len(value) < fewest:
            self.broken.append(f"{path}: needs at least {fewest} items")
        if _num(most) and len(value) > most:
            self.broken.append(f"{path}: allows at most {most} items")
        each = schema.get("items")
        return [self.walk(part, each, f"{path}[{spot}]") for spot, part in enumerate(value)] if isinstance(each, dict) else value

    def record(self, value: dict[str, Any], schema: dict[str, Any], path: str) -> dict[str, Any]:
        fields = schema.get("properties") or {}
        self.broken += [f"{path}.{name}: required" for name in schema.get("required") or [] if name not in value]
        if schema.get("additionalProperties") is False:
            self.broken += [f"{path}.{name}: not an allowed argument" for name in value if name not in fields]
        return {name: (self.walk(part, fields[name], f"{path}.{name}") if name in fields else part) for name, part in value.items()}


def _check(value: Any, schema: dict[str, Any], path: str) -> tuple[Any, list[str]]:
    """(the value as the tool will take it, the rules of `schema` it breaks)."""
    checker = _ArgCheck()
    fixed = checker.walk(value, schema, path)
    return fixed, checker.broken


def _long_lines(node: Any, level: int = 0) -> list[str]:
    """The texts of four words or more in a value and its nested lists (ten items of a list, four levels down), in
    order: what a tool pushes as shopper lines."""
    if level > 4:
        return []
    if isinstance(node, str):
        return [node] if len(node.split()) >= 4 else []
    if isinstance(node, list):
        return [line for part in node[:10] for line in _long_lines(part, level + 1)]
    return []


def _ids_in(node: Any, level: int = 0) -> set[str]:
    """Every id-shaped string a value holds under a key that says id (six levels down)."""
    found: set[str] = set()
    if level > 6:
        return found
    parts = node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ()
    for key, part in parts:
        if isinstance(node, dict) and isinstance(part, str) and "id" in key.lower() and _id_like(part):
            found.add(part)
        else:
            found |= _ids_in(part, level + 1)
    return found


_FILLER = set("a an the of and with must be is are has have having include includes including exactly only should that it its any made from".split())
_TITLE_KEY = r"(?i)title|heading|name|option|variant"
_SHELF_KEY = r"(?i)categor|aisle|shelf|department|section"
_NOT_A_FACT = r"(?i)price|cost|budget|stock|quantit|deliver|arriv|ship|categor|^(?:product|item|kind)(?: type)?$"
_ADD_WORDS = r"(?i)add|hold|put|keep|plus|insert|reserve|increase|take"
_REMOVE_WORDS = r"(?i)remov|releas|drop|minus|delet|discard|clear|decreas"
_ORDER_SIDE = r"buy|bought|purchas|\border|\bpay|\bpaid"               # plain verbs of buying (R3, R13)
_DECLINE_SIDE = r"cancel|declin|refus|abort|abandon|give up|\bquit|\bstop|without"   # ... and of not buying
_NEGATION = ("no", "not", "without", "nothing", "never", "nor")
_MONEY = r"price|cost|spend|budget|total|\bsum\b|\bpay|afford|\border\b|whole lot|money|wallet|\bcap\b|ceiling|[$€£]"   # (concept words and signs only: no currency names)
_COUNTED = r"\s*(?:messages?|questions?|notes?|steps?|moves?|actions?|tool|calls?|turns?|items?|units?|listings?|pieces?|times?)\b"   # (the task's own counts: no units)
DECLINE_TEXT = "Sorry, nothing in the store meets all of your requirements, so I am not ordering anything."


def _words(text: Any, join: bool) -> list[str]:
    """The words of a text for matching: lower case, possessives off; with `join` a figure is written
    together with the unit after it ('30 mm' and '30mm' read alike)."""
    low = re_sub(r"'s\b", "", "" if text is None else str(text).lower())
    if join:
        low = re_sub(r"(\d)\s+(?=[a-z%])", r"\1", low)
    return re_findall(r"[a-z0-9]+", low)


_SINGULAR = ((4, ("ies",), 3, "y"), (5, ("ches", "shes", "xes", "sses"), 2, ""), (4, ("s",), 1, ""))   # (least length, endings, cut, new end)


def _one(word: str) -> str:
    """A word in the singular by its ending alone: -ies becomes -y, -ches/-shes/-xes/-sses lose -es, a final -s goes
    (never the -s of -ss)."""
    for least, ends, cut, tail in _SINGULAR:
        if len(word) >= least and word.endswith(ends) and not (cut == 1 and word.endswith("ss")):
            return word[:-cut] + tail
    return word


def _one_edit(short: str, longer: str) -> bool:
    """Two words at most one letter apart (one changed, added or dropped letter): what stays once their common start and
    common end are taken off is one letter at most on each side."""
    head = 0
    while head < len(short) and short[head] == longer[head]:
        head += 1
    tail = 0
    while tail < len(short) - head and short[-1 - tail] == longer[-1 - tail]:
        tail += 1
    return max(len(short), len(longer)) - head - tail <= 1


def _same(one: str, other: str) -> bool:
    """One word in another number or form (tunik and tunic, stripe and striped, rectangle and rectangular), never a
    word and its '-less' opposite, never two different figures; no spelling, synonym or gender table (the model checks
    read meaning)."""
    a, b = _one(one), _one(other)
    if a == b:
        return True
    if re_search(r"\d", a + b):
        return False
    short, longer = (a, b) if len(a) <= len(b) else (b, a)
    gap = len(longer) - len(short)
    if longer.startswith(short):
        return len(short) >= 4 and gap <= 3
    lead = next((spot for spot, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    if lead >= max(5, len(short) - 2):
        return True
    return len(short) >= 5 and gap <= 1 and _one_edit(short, longer)


def _all_present(wanted: list[str], have: list[str]) -> bool:
    return bool(wanted) and all(any(_same(word, seen) for seen in have) for word in wanted)


def _stated(value: str, text: str) -> bool:
    """Every word of the value appears, in some form, among the words of the text; or the value written without spaces
    sits inside the text ('particle board' in 'particleboard')."""
    if any(_all_present([w for w in _words(value, join) if w not in _FILLER], _words(text, join)) for join in (True, False)):
        return True
    squeezed = re_sub(r"[^a-z0-9]+", "", value.lower())
    return len(squeezed) >= 8 and squeezed in re_sub(r"[^a-z0-9]+", "", str(text).lower())


def _plain(label: str) -> list[str]:
    """A label's words in the singular, short leading words (an 'a', a two-letter code) left out while more follow."""
    parts = _words(label, False)
    start = next((spot for spot, word in enumerate(parts[:-1]) if len(word) > 2), len(parts) - 1)
    return [_one(word) for word in parts[max(0, start):]]


def _names(label: str, prop: str, spare: set[str]) -> bool:
    """A fact label names a property when it holds the property's words (the product's own words may be left out) and at
    most two more, and holds 'type' when the property does: 'top material' names material, 'system memory' does not
    name memory type."""
    have, want = set(_plain(label)), set(_plain(prop))
    if want - {"type"} and not want - {"type"} <= have:
        want -= spare
    core = want - {"type"}
    if not core or not core <= have:
        return False
    return ("type" not in want or "type" in have or have == core) and len(have - want) <= 2


_BOUND_WORDS = ((r"\bno(?:t)?\s+(?:more|over|above)\b", False), (r"\bno(?:t)?\s+(?:less|fewer|under|below)\b", True),
                (r"at least|or (?:more|above|over)|minimum|\bmin\b|more than|\babove\b|\bover\b|>=|\d\+", True),
                (r"at most|up to|or (?:less|fewer|below|under)|maximum|\bmax\b|(?:less|fewer) than|\bunder\b|\bbelow\b|within|<=", False))
# (only the generic comparison words: the readings write a limit as "at least / at most / between", so no table of
#  comparative adjectives is needed)


def _bound(value: str) -> tuple[float | None, float | None] | None:
    """The bound a value states: 'at least 50 cm' -> (50, None); 'no more than 750 g' -> (None, 750); '2-5 kg' -> (2, 5);
    None when it states none."""
    text = value.lower().replace(",", "")
    figures = [float(n) for n in re_findall(r"\d+(?:\.\d+)?", text)]
    if not figures:
        return None
    ranged = re_search(r"between|\d\s*(?:to|-|and)\s*\d", text) and not re_search(r"up to|at (?:most|least)", text)
    if len(figures) >= 2 and ranged:
        return min(figures[:2]), max(figures[:2])
    lower_side = next((low for pattern, low in _BOUND_WORDS if re_search(pattern, text)), None)
    if lower_side is None:
        return None
    return (figures[0], None) if lower_side else (None, figures[0])


def _figures(text: str) -> list[tuple[float, str]]:
    """(number, unit in the singular) for every figure in a text."""
    low = str(text).lower().replace(",", "")
    return [(float(hit.group(1)), _one(hit.group(2))) for hit in re_finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*([a-z%\"]*)", low)]


_BLANK = r"(?i)\s*(?:n/?a|none|not specified|unknown|null|-|)\s*"
_EXCLUSION = r"^(?:not|no|without|anything but|anything except|except|excluding|avoid)\s+(.+)$"


def _sheet_pairs(sheet: dict[str, Any]) -> list[tuple[str, str]]:
    """(label, text) for every plain value of a listing record and of its first nested object (its facts), blanks out."""
    out: list[tuple[str, str]] = []
    for source in (sheet, _nested(sheet)):
        for label, raw in source.items():
            text = str(raw)
            if (isinstance(raw, str) or _num(raw)) and not re_fullmatch(_BLANK, text):
                out.append((str(label), text))
    return out


def _bound_verdict(value: str, span: tuple[float | None, float | None], texts: list[str], named: bool) -> str:
    """A bound is met by a figure inside it; a comparable figure outside it fails it only when a fact is named for it."""
    low, high = span
    unit = next((u for _, u in _figures(value) if u), "")
    seen = [figure for text in texts for figure in _figures(text)]
    if any((low is None or n >= low) and (high is None or n <= high) for n, _ in seen):
        return "yes"
    return "no" if named and any(u == unit or not u or not unit for _, u in seen) else "unshown"


def _word_verdict(value: str, texts: list[str], named: bool) -> str:
    """A value (or one of its 'or' / slash / comma options) stated by the evidence; a named fact stating another value
    fails it unless the two speak in different units."""
    options = [part for part in re_split(r"\s+or\s+|(?<=[a-z])\s*/\s*(?=[a-z])|,\s*(?!\d)", value) if part.strip()] or [value]
    if any(_stated(option, text) for option in options for text in texts):
        return "yes"
    units = {u for _, u in _figures(value) if u}
    foreign = bool(units) and any(u and u not in units for text in texts for _, u in _figures(text))
    return "no" if named and not foreign else "unshown"


def _reading(sheet: dict[str, Any], prop: str, value: str, spare: set[str]) -> tuple[str, str]:
    """The store's literal rule on one requirement ('yes', 'no' or 'unshown', with the evidence read): a value counts
    only when a fact named for the property states it, or the title or the variant options when no fact is named for
    it; a named fact stating something else loses whatever the title says; an excluded value stated there loses."""
    pairs = _sheet_pairs(sheet)
    titled = [text for label, text in pairs if re_search(_TITLE_KEY, label) and not re_search(_SHELF_KEY, label)]
    own = [(label, text) for label, text in pairs if not re_search(_TITLE_KEY, label) and _names(label, prop, spare)]
    texts = [text for _, text in own] or titled
    shown = "; ".join(f"{label}: {text[:60]}" for label, text in own[:2]) or "no fact named for it"
    span = _bound(value)
    banned = re_match(_EXCLUSION, value) if span is None else None
    if banned:
        verdict = "no" if any(_stated(banned.group(1), text) for text in texts) else "yes"
    elif span is not None:
        verdict = _bound_verdict(value, span, texts, bool(own))
    else:
        verdict = _word_verdict(value, texts, bool(own))
    return verdict, shown


def _entries(text: str) -> list[str]:
    """The entries of a fact's list value: split at commas and semicolons, never inside a figure (1,500)."""
    return [part.strip() for part in re_split(r"[;,](?!\d)", str(text)) if part.strip()] or [str(text)]


def _listed_reading(sheet: dict[str, Any], prop: str, value: str, spare: set[str]) -> tuple[str, str]:
    """The store's rule as the fits, the decline swap and the cart checks use it (E2): a value stated by a fact named for
    the property must stand in ONE entry of that fact's list value, all its words together (as the loop's and the
    checker's own rules say: one entry of a comma list); words spread over several entries state nothing, so the named
    fact then speaks against it. Bounds, exclusions and the title fallback read as in _reading."""
    verdict, shown = _reading(sheet, prop, value, spare)
    if verdict != "yes" or _bound(value) is not None or re_match(_EXCLUSION, value):
        return verdict, shown
    own = [text for label, text in _sheet_pairs(sheet) if not re_search(_TITLE_KEY, label) and _names(label, prop, spare)]
    if not own:
        return verdict, shown
    return _word_verdict(value, [entry for text in own for entry in _entries(text)], True), shown


def _num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _id_key(key: Any, value: Any) -> bool:
    """A key that names a listing id (R5): one of its words is 'id' (id, listing_id, productId), or a short word ends in
    it (pid, uid, guid) while the value is an id code (letters and digits, 6 characters at least); never a key that
    merely holds the two letters inside another word (width, side, a resolution)."""
    parts = [p.lower() for p in re_split(r"[_\-\s.:/]+", re_sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(key))) if p]
    if "id" in parts:
        return True
    code = isinstance(value, str) and len(value) >= 6 and re_search(r"\d", value) is not None and re_search(r"[A-Za-z]", value) is not None
    return code and any(p.endswith("id") and len(p) <= 4 for p in parts)


def _rid(record: Any) -> str | None:
    """The listing id a record carries: a value shaped like an id under a key that names an id."""
    if not isinstance(record, dict):
        return None
    return next((v for k, v in record.items() if isinstance(v, str) and _id_like(v) and _id_key(k, v)), None)


def _id_records(value: Any, depth: int = 0, home: tuple[dict[str, Any], str] | None = None) -> list[tuple[dict[str, Any], tuple[dict[str, Any], str] | None]]:
    """Every dict of an observation that carries a listing id, with (the dict holding its list, the list's key) for a
    record that sits in a list, or None for a record on its own. A dict inside a record (its facts) is part of that
    record, not a listing of its own; only top-level records and list elements count."""
    found: list[tuple[dict[str, Any], tuple[dict[str, Any], str] | None]] = []
    if depth > 6:
        return found
    if isinstance(value, dict):
        own = _rid(value)
        if own:
            found.append((value, home))
        for key, item in value.items():
            if isinstance(item, list):
                for element in item[:300]:
                    if isinstance(element, dict):
                        found += _id_records(element, depth + 1, (value, str(key)))
            elif isinstance(item, dict) and not own:
                found += _id_records(item, depth + 1, None)
    elif isinstance(value, list):
        for element in value[:300]:
            found += _id_records(element, depth + 1, home)
    return found


def _unwrap(observation: Any) -> Any:
    """A tool's own result inside a wrapper that also carries shopper lines ({result, [lines]})."""
    if isinstance(observation, dict) and len(observation) == 2:
        lines = [v for v in observation.values() if isinstance(v, list) and all(isinstance(x, str) for x in v)]
        others = [v for v in observation.values() if not (isinstance(v, list) and all(isinstance(x, str) for x in v))]
        if len(lines) == 1 and len(others) == 1:
            return others[0]
    return observation


def _faulty(observation: Any) -> bool:
    """A reply shaped like a fault: a small object holding only text (an error message, or a plain text reply)."""
    inner = _unwrap(observation)
    return isinstance(inner, dict) and 0 < len(inner) <= 2 and all(isinstance(v, str) for v in inner.values())


def _shape(observation: Any) -> str:
    """The shape of a reply: its keys (inside a shopper-line wrapper)."""
    inner = _unwrap(observation)
    return "|".join(sorted(str(k) for k in inner)) if isinstance(inner, dict) else type(inner).__name__


def _need_pair(requirement: Any) -> tuple[str, str] | None:
    """A requirement written 'property: constraint' as the (property, value) pair the store's rule can read, brackets
    out of the value; None for what is no product fact (price, stock, quantity, delivery, category, brand)."""
    prop, colon, value = str(requirement).partition(":")
    prop = prop.strip().lower()
    value = re_sub(r"\s*\([^)]*\)", "", value.strip().lower()).strip(" .")
    if not (colon and prop and value) or re_search(_NOT_A_FACT, prop) or re_search(r"(?i)\bbrand\b", prop):
        return None
    return prop, value


def _need_pairs(items: list[Any]) -> list[tuple[str, str]]:
    return [pair for pair in map(_need_pair, items) if pair is not None]


def _ref_facts(raw: Any) -> list[tuple[str, str]]:
    """The facts a model gave to single a listing out, as (property, value) pairs in lower case ('' for a bare value)."""
    out: list[tuple[str, str]] = []
    for fact in raw if isinstance(raw, list) else []:
        if isinstance(fact, dict):
            prop, value = str(fact.get("property") or ""), str(fact.get("value") or "")
        elif isinstance(fact, str):
            prop, value = "", fact
        else:
            continue
        prop, value = " ".join(re_sub(r"[()]", " ", prop).split()).lower(), " ".join(re_sub(r"[()]", " ", value).split()).lower()
        if value and (prop, value) not in out:
            out.append((prop, value))
    return out


def _clean(text: Any) -> str:
    return " ".join(re_sub(r"[()]", " ", str(text or "")).split()).strip(" .,;:'")


def _true(value: Any) -> bool:
    """A model's yes: JSON true, or the string 'true' (a string 'false' is no)."""
    return value is True or (isinstance(value, str) and value.strip().lower() == "true")


def _said(value: Any) -> bool | None:
    """A model's yes or no: JSON true / false or the same word as a string; None for anything else (left out)."""
    if isinstance(value, bool):
        return value
    word = value.strip().lower() if isinstance(value, str) else ""
    return True if word == "true" else False if word == "false" else None


_JOINER = r"(?i)\s+(?:and|&|\+)\s+|\s*[/&+]\s*"


def _acronym(word: str) -> str:
    """A two-letter word written in capitals keeps its form, also in the plural ('TVs' -> 'TV')."""
    return word[:-1] if len(word) == 3 and word.endswith("s") and word[:-1].isupper() else word


def _kind_stems(text: Any, head: bool = False) -> list[str]:
    """The content words of a product phrase, a label or a property, in one form each ('Garden Chairs' -> garden, chair):
    possessives off, lower case, figures and words under three letters left out, except a two-letter word written in
    capitals ('TV', 'PCs') and, in a kind's phrase (head), its last word ('a tv' -> tv: the head word); no spelling or
    synonym table."""
    words = re_findall(r"[A-Za-z][A-Za-z0-9]*", re_sub(r"'s\b", "", str(text if text is not None else "")))
    out = []
    for spot, word in enumerate(words):
        word = _acronym(word)
        if len(word) >= 3 or (len(word) == 2 and (word.isupper() or (head and spot == len(words) - 1))):
            out.append(_one(word.lower()))
    return out


def _item_stems(text: Any) -> list[str]:
    """Kind stems of a phrase whose parts may be joined ('pots and pans' -> pot, pan): the joining words drop out, and
    each part's last word stays (its head word, even of two letters)."""
    return [w for part in re_split(_JOINER, str(text if text is not None else "")) for w in _kind_stems(part, True)]


def _tokens(text: Any) -> list[str]:
    """Every word of a text of two letters or more, in one form each and in order (where a kind's head word or a fact's
    name is looked for in a question, a title or a search)."""
    words = re_findall(r"[A-Za-z][A-Za-z0-9]*", re_sub(r"'s\b", "", str(text if text is not None else "")))
    return [_one(_acronym(w).lower()) for w in words if len(_acronym(w)) >= 2]


def _prop_words(requirement: Any) -> frozenset[str]:
    """The words of a requirement's property ('toe style: bow' -> {toe, style}), or of a bare property name; 'type' is
    left out unless it is the only word ('lock type' -> {lock}, 'type' -> {type}), as the base's own checks compare."""
    words = frozenset(_kind_stems(str(requirement if requirement is not None else "").partition(":")[0]))
    return words - {"type"} or words


def _joined(text: Any, one: str, other: str) -> bool:
    """The text writes two kinds joined: their words within four words of each other with 'and', 'or', '&', '+', '/' or
    a comma between them ('pots and pans', 'lamps and lamp shades')."""
    tokens = re_findall(r"[a-z0-9]+|[&+/,]", re_sub(r"'s\b", "", str(text if text is not None else "").lower()))
    forms = [_one(t) for t in tokens]
    for p in [i for i, f in enumerate(forms) if f == one]:
        for q in [i for i, f in enumerate(forms) if f == other]:
            low, high = min(p, q), max(p, q)
            if 0 < high - low <= 5 and any(tokens[x] in ("and", "or", "&", "+", "/", ",") for x in range(low + 1, high)):
                return True
    return False


def _in_order(text: Any, label: Any) -> bool:
    """Every word of a label stands in the text, in the label's order."""
    want, have = _item_stems(label), _item_stems(text)
    spot = 0
    for word in want:
        if word not in have[spot:]:
            return False
        spot = have.index(word, spot) + 1
    return bool(want)


def _paging_key(key: Any) -> bool:
    """An argument or result key about paging (page numbers, offsets, tokens, limits)."""
    return re_search(r"(?i)page|offset|first|start|limit|skip|token|cursor|after|next|further", str(key)) is not None


def _side_score(text: Any) -> tuple[int, int]:
    """(buying words, not-buying words) in a text; a buying word right after a negation ('no purchase', 'without
    buying', 'not buy') counts as not buying."""
    low = re_sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(text if text is not None else ""))
    low = re_sub(r"[_\-]+", " ", low).lower()
    order = decline = 0
    for hit in re_finditer(_ORDER_SIDE, low):
        before = re_findall(r"[a-z']+", low[max(0, hit.start() - 24): hit.start()])[-2:]
        if any(word in _NEGATION for word in before):
            decline += 1
        else:
            order += 1
    decline += len(re_findall(_DECLINE_SIDE, low))
    return order, decline


def _finish_side(value: Any, context: Any = "") -> str | None:
    """'order' or 'decline' for a finishing mode by its own words and the words said about it; None when they say
    neither or both equally."""
    order, decline = _side_score(f"{value if value is not None else ''} {context or ''}")
    if order == decline:
        return None
    return "order" if order > decline else "decline"


def _enum_sides(description: Any, values: list[Any]) -> dict[str, str | None]:
    """The finishing side each value of a mode switch selects: its own words plus the clause of the tool's description
    that names it, from the value to the next value or the end of the sentence ('<value> buys what the basket holds;
    <other value> ends without buying')."""
    low = str(description or "").lower()
    spots = []
    for value in values:
        hit = re_search(r"(?<![a-z0-9])" + re_escape(str(value).lower()) + r"(?![a-z0-9])", low)
        spots.append(hit.start() if hit else -1)
    out: dict[str, str | None] = {}
    for value, start in zip(values, spots):
        clause = ""
        if start >= 0:
            stop = re_search(r"[;.]", low[start:])
            end = min([s for s in spots if s > start] + [start + stop.start() if stop else len(low)])
            clause = low[start:end]
        out[str(value)] = _finish_side(value, clause)
    return out


def _kinds(spec: Any) -> list[str]:
    kind = spec.get("type") if isinstance(spec, dict) else None
    if isinstance(kind, str):
        return [kind]
    return [k for k in kind if isinstance(k, str)] if isinstance(kind, list) else []


def _plain_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The messages with plain string contents (no cache marks), for the one retry after a 400."""
    out = []
    for message in messages:
        content = message.get("content")
        if isinstance(content, list):
            message = dict(message, content="\n".join(str(part.get("text") or "") for part in content if isinstance(part, dict)))
        out.append(message)
    return out


def _fault_of(result: Any) -> tuple[int | None, str, bool]:
    """A failed try's status and body text, and whether the failure is the model's own (a provider's error object, a
    200 without choices, no reply at all) rather than the proxy's own refusal (its rate limit page, a grant outage)."""
    data = getattr(result, "data", None)
    if isinstance(data, dict):
        inner = data.get("error") if isinstance(data.get("error"), dict) else {}
        code = inner.get("code")
        return (code if isinstance(code, int) and not isinstance(code, bool) else None), str(inner.get("message") or data)[:400].lower(), True
    error = getattr(result, "error", None)
    error = error if isinstance(error, dict) else {}
    status = error.get("status")
    status = status if isinstance(status, int) and not isinstance(status, bool) else None
    body = error.get("body")
    text = body if isinstance(body, str) else _compact(body)
    if isinstance(body, dict):
        provider = isinstance(body.get("error"), dict)
    else:
        provider = re_match(r"\s*\{\s*\"error\"\s*:\s*\{", str(body or "")) is not None
    return status, str(text or "")[:400].lower(), provider or status is None or status == 200


def _code_roles(tools: list[dict[str, Any]]) -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    """The tool roles read by code from the schemas and descriptions, used when the model's reading of the request
    fails and to fill roles it left out (R3). The shape of a tool's arguments decides first; plain words of what a
    role does break ties, a word of the split tool name counting double:
    - the shared finish: a required mode switch (no id, count or list) one of whose values buys and another does not,
      each value's side read from the description clause that names it (its values are the finish modes);
    - separate finishes: among tools with no required argument and nothing but optional text (a remark), the one with
      the largest not-buying margin is the decline, the one with the largest buying margin the order;
    - the shopper message: one required free text, long or named for the shopper, nothing else required;
    - the cart: a required id (free text) with a count or a mode switch, or a list of line objects;
    - the search: modes or optional text, no required id;
    - lookups: one required id and nothing else (the one about properties is the details, another one the view);
    - the cart view: an argument-free tool about the basket that is not a finish."""
    words = {                                 # plain words for what a role does (no tool's own name)
        "search": r"search|\bfind|\blook|brows|query",
        "details": r"detail|propert|attribut|\bfact",
        "view": r"price|stock|seller|\bcost",
        "message": r"message|shopper|customer|\bask|question|reply",
        "cart": r"basket|\bcart|\bbag\b|\badd|remov|\bput",
        "cart_view": r"basket|\bcart|\bbag\b",
    }
    rows: list[dict[str, Any]] = []
    for tool in tools:
        function = tool.get("function") if isinstance(tool, dict) else None
        if not isinstance(function, dict) or not isinstance(function.get("name"), str):
            continue
        params = function.get("parameters") if isinstance(function.get("parameters"), dict) else {}
        props = params.get("properties") if isinstance(params.get("properties"), dict) else {}
        props = {k: v for k, v in props.items() if isinstance(v, dict)}
        name = function["name"]
        named = re_sub(r"[_\-]+", " ", re_sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)).lower()
        strings = [k for k, s in props.items() if "string" in _kinds(s) and not s.get("enum")]
        req = [k for k in params.get("required") or [] if k in props]
        rows.append({
            "name": name, "named": named, "desc": str(function.get("description") or ""), "props": props, "req": req,
            "strings": strings, "ids": [k for k in req if k in strings],
            "enums": [k for k, s in props.items() if s.get("enum")],
            "counts": [k for k, s in props.items() if ("integer" in _kinds(s) or "number" in _kinds(s)) and not s.get("enum")],
            "lists": [k for k, s in props.items() if "array" in _kinds(s)],
            "objects": [k for k, s in props.items() if "array" in _kinds(s) and isinstance(s.get("items"), dict) and "object" in _kinds(s["items"])],
        })

    def hits(row: dict[str, Any], role: str) -> int:
        return 2 * len(re_findall(words[role], row["named"])) + len(re_findall(words[role], row["desc"].lower()))

    def margin(row: dict[str, Any]) -> tuple[int, int]:
        named, said = _side_score(row["named"]), _side_score(row["desc"])
        return 2 * named[0] + said[0], 2 * named[1] + said[1]

    def longest(row: dict[str, Any]) -> int:
        return max([int(row["props"][k].get("maxLength") or 0) for k in row["strings"]] or [0])

    roles: dict[str, str] = {}
    finish: dict[str, dict[str, Any]] = {}
    used: set[str] = set()

    def take(role: str, row: dict[str, Any] | None) -> None:
        if row is not None:
            roles[role] = row["name"]
            used.add(row["name"])

    for row in rows:
        if row["counts"] or row["lists"] or row["ids"]:
            continue
        for key in row["enums"]:
            values = list(row["props"][key]["enum"])
            sides = _enum_sides(row["desc"], values)
            buy = next((v for v in values if sides.get(str(v)) == "order"), None)
            stop = next((v for v in values if sides.get(str(v)) == "decline"), None)
            if buy is not None and stop is not None:
                take("order", row)
                roles["decline"] = row["name"]
                finish = {"order": {key: buy}, "decline": {key: stop}}
                break
        if "order" in roles:
            break
    free = [r for r in rows if not r["req"] and not r["counts"] and not r["lists"] and not r["enums"]]
    if "order" not in roles:
        texts = [r for r in rows if not r["counts"] and not r["lists"] and not r["enums"] and len(r["strings"]) == len(r["props"])]
        for pool in (free, texts):            # (a finish that requires a remark only when no argument-free one is found)
            sides = {r["name"]: margin(r) for r in pool if r["name"] not in used}
            if "decline" not in roles:
                take("decline", max((r for r in pool if r["name"] in sides and sides[r["name"]][1] > sides[r["name"]][0]),
                                    key=lambda r: sides[r["name"]][1] - sides[r["name"]][0], default=None))
            if "order" not in roles:
                take("order", max((r for r in pool if r["name"] in sides and r["name"] not in used and sides[r["name"]][0] > sides[r["name"]][1]),
                                  key=lambda r: sides[r["name"]][0] - sides[r["name"]][1], default=None))
    pool = [r for r in rows if r["name"] not in used and len(r["req"]) == 1 and r["ids"] and not r["counts"] and not r["lists"]
            and not r["enums"] and (longest(r) >= 200 or hits(r, "message") > 0)]
    take("message", max(pool, key=lambda r: (longest(r) >= 200, hits(r, "message"), longest(r)), default=None))
    pool = [r for r in rows if r["name"] not in used and (r["objects"] or (r["ids"] and (r["counts"] or r["enums"])))
            and hits(r, "cart") >= hits(r, "search")]
    take("cart", max(pool, key=lambda r: (hits(r, "cart") - hits(r, "search"), hits(r, "cart")), default=None))
    pool = [r for r in rows if r["name"] not in used and (r["enums"] or r["strings"]) and not r["ids"] and not r["objects"]]
    take("search", max(pool, key=lambda r: (hits(r, "search"), len(r["props"])), default=None))
    lookups = [r for r in rows if r["name"] not in used and len(r["req"]) == 1 and r["ids"] and not r["counts"] and not r["lists"]
               and not r["enums"]]
    if lookups:
        take("details", max(lookups, key=lambda r: hits(r, "details") - hits(r, "view")))
        take("view", max((r for r in lookups if r["name"] not in used), key=lambda r: hits(r, "view"), default=None))
    take("cart_view", max((r for r in free if r["name"] not in used and hits(r, "cart_view") > 0), key=lambda r: hits(r, "cart_view"),
                          default=None))
    return roles, finish


def _text_cap(query: Any) -> float | None:
    """A budget read by code from the request text (R6): only from a sentence about money (a spend, price or total word,
    or a currency sign); in it the figure with a currency sign before it first,
    else its one figure that is not a count of messages, steps or the like. None when unsure: a missed cap does little
    harm, a wrong one blocks every pick."""
    for sentence in re_split(r"(?<=[.!?;])\s+", " ".join(str(query or "").split()).lower()):
        if not re_search(_MONEY, sentence):
            continue
        figures = []
        for hit in re_finditer(r"(?<![\w.:/])(\d[\d,]*(?:\.\d+)?)(?![\w:/%])", sentence):
            if re_match(_COUNTED, sentence[hit.end():]):
                continue
            sign = re_search(r"[$€£]\s*$", sentence[max(0, hit.start() - 3): hit.start()]) is not None
            figures.append((not sign, float(hit.group(1).replace(",", ""))))
        priced = [f for odd, f in figures if not odd]
        if len(priced) == 1 or (not priced and len(figures) == 1):
            cap = priced[0] if priced else figures[0][1]
            return int(cap) if cap.is_integer() else cap
    return None


def _text_plan(query: Any) -> dict[str, Any]:
    """A plan read by code from the request text, for when the model's reading fails: the product phrase after a
    wanting verb, a budget from a sentence about money (a hint for the code's own picks, never a filter: R6), the
    message and step allowances, a cheapest wish. It holds no requirements: the loop model reads them from the
    request itself."""
    low = " ".join(str(query or "").split()).lower()
    plan: dict[str, Any] = {"product": "", "quantity": 1, "requirements": [], "hints": [], "price_cap": _text_cap(query), "currency": None,
                            "in_stock_only": False, "priority": "none", "priority_detail": "", "message_budget": None,
                            "step_budget": None, "rules": [], "soft_wants": [], "ask_first": [], "decline_no_names": None,
                            "from_text": True}
    messages = re_search(r"(\d+)\s+(?:messages?|questions?)", low)
    if messages:
        plan["message_budget"] = int(messages.group(1))
    steps = re_search(r"(\d+)\s+(?:steps?|moves?|actions?|tool calls?)", low)
    if steps:
        plan["step_budget"] = int(steps.group(1))
    if re_search(r"cheapest|lowest[- ]price|least expensive|smallest total|lowest total|lowest cost", low):
        plan["priority"] = "cheapest"
    want = re_search(r"\b(?:after|want|need|looking for|look for|find me|get me|buy|order)\s+(?:me\s+)?(?:(?:a|an|some|the|one|a pair of|a set of)\s+)?"
                     r"([a-z][a-z'&\- ]{1,40}?)(?=\s+(?:with|for|that|which|under|below|in|to|from|at|and|but|so|by|of|whose|where)\b|[,.;:!?]|$)", low)
    if want:
        plan["product"] = want.group(1).strip()
    return plan


class Pace:
    """This episode's HTTP pacing, shared by the model and the world calls (A1). A request waits for the least gap
    (PACE_GAP) after the episode's previous one and for a token of the episode's own bucket (PACE_RATE requests a
    second, PACE_BURST at once), so a turn's calls never leave as one burst and ~30 parallel episodes stay under the
    sandbox's shared proxy limit. Throttling by the proxy itself halves the rate (down to PACE_FLOOR) and empties the
    bucket; replies that come PACE_CALM seconds after the last throttle raise it again by PACE_STEP each. Waits while
    slowed and every retry pause carry a jitter drawn from the episode's own text and a running count (never from the
    clock), so parallel episodes refused together do not come back together."""

    def __init__(self, seed_text: Any = "") -> None:
        self.last = -1e9
        self.rate = PACE_RATE
        self.tokens = PACE_BURST
        self.filled = monotonic()
        self.calm_at = 0.0
        self.seed = sum((index + 1) * ord(ch) for index, ch in enumerate(str(seed_text or "")[:600])) % 9973
        self.count = 0
        self.slept = 0.0
        self.throttles = 0
        self.requests = 0

    def jitter(self) -> float:
        """0.75 .. 1.25, from the seed text and a running count."""
        self.count += 1
        return 0.75 + ((self.seed * 7919 + self.count * 104729) % 1000) / 2000.0

    def nap(self, seconds: float) -> None:
        if seconds > 0:
            sleep(seconds)
            self.slept += seconds

    def refill(self) -> None:
        now = monotonic()
        self.tokens = min(PACE_BURST, self.tokens + max(0.0, now - self.filled) * self.rate)
        self.filled = now

    def due(self) -> float:
        """Seconds until the next request may leave."""
        self.refill()
        need = max(self.last + PACE_GAP - monotonic(), (1.0 - self.tokens) / self.rate if self.tokens < 1.0 else 0.0)
        return need * self.jitter() if need > 0 and self.rate < PACE_RATE else need

    def wait(self) -> None:
        self.nap(self.due())
        self.refill()
        self.tokens -= 1.0
        self.last = monotonic()
        self.requests += 1

    def throttled(self) -> None:
        """The proxy itself refused (its rate limit, or a grant or allowlist outage): the whole episode slows down."""
        self.throttles += 1
        self.refill()
        self.rate = max(PACE_FLOOR, self.rate / 2)
        self.tokens = min(self.tokens, 0.0)
        self.calm_at = monotonic() + PACE_CALM

    def fine(self) -> None:
        if self.rate < PACE_RATE and monotonic() >= self.calm_at:
            self.refill()
            self.rate = min(PACE_RATE, self.rate + PACE_STEP)

    def backoff(self, tries: int, status: Any) -> float:
        """The pause before try tries + 1: 2/4/8 s after a 429 or 503, 1/2/4/8 s after another transient failure."""
        base = 2.0 if status in (429, 503) else 1.0
        return min(8.0, base * 2 ** max(0, tries - 1)) * self.jitter()


class Shelf:
    """What the store's own records teach (v700a B): which keys hold the price, the count, the stock, the category label
    and the seller notes, what each lookup tool's records carry, and one merged view per listing."""

    def shelf_state(self) -> None:
        self.records: list[Any] = []
        self.rows, self.sheets = {}, {}               # search rows and opened listings by id
        self.seen_ids, self.coverage, self.searches_done = set(), {}, 0
        self.side_cache: dict[str, dict[str, str | None]] = {}
        self.flat, self.key_at, self.homes = {}, {}, {}   # merged views; id -> key -> newest step; key -> 'row'/'one'/'line'
        self.listing_n = 0
        self.num_n, self.bool_n, self.false_n, self.zero_n, self.long_n = {}, {}, {}, {}, {}
        self.flips, self.zeroed, self.pairs, self.bound_hits, self.filter_hits = {}, {}, {}, {}, {}
        self.conc, self.caps = {}, {}                 # key -> [label share sum, pages]; tool -> key -> records carrying it
        self.line_keys: set[str] = set()
        self.kb_cache, self.last_args = {}, {}

    # ---- v700a B: what the store's own records teach -----------------------------------------------------------

    def absorb(self, name: str, args: dict[str, Any], observation: Any, at: int) -> None:
        """Learn from one observation which keys hold the price, the count, the stock, the category label and the seller
        notes, what each lookup tool's records carry, and merge every listing record into one view per id."""
        self.kb_cache = {}
        found = _id_records(observation)
        groups: dict[int, list[Any]] = {}
        for record, home in found:
            if home is not None:
                groups.setdefault(id(home[0]), [home[0], home[1], []])[2].append(record)
        basket_tools = {self.roles.get("cart"), self.roles.get("cart_view")} - {None}
        search = self.roles.get("search")
        lines_at: set[int] = set()
        for parent, key, lines in groups.values():
            if self.payable_proof(parent, key, lines) or name in basket_tools:
                lines_at.add(id(parent))
                self.line_keys.add(key)
        for parent, key, rows in groups.values():
            if id(parent) not in lines_at and (name == search or not search):
                self.page_stats(args, rows)
        for record, home in found:
            ident = _rid(record)
            if home is not None and id(home[0]) in lines_at:
                context = "line"
            elif home is not None and (name == search or not search):
                context = "row"
            else:
                context = "one"
            view = self.flat.setdefault(ident, {})
            stamp = self.key_at.setdefault(ident, {})
            if context != "line":
                self.listing_n += 1
            for key, value in record.items():
                if isinstance(value, (dict, list)):
                    continue
                key = str(key)
                self.homes.setdefault(key, set()).add(context)
                old = view.get(key)
                if context != "line":
                    stamp[key] = at
                    if isinstance(value, bool):
                        self.bool_n[key] = self.bool_n.get(key, 0) + 1
                        if value is False:
                            self.false_n[key] = self.false_n.get(key, 0) + 1
                        if isinstance(old, bool) and old != value:
                            self.flips[key] = self.flips.get(key, 0) + 1
                    elif _num(value):
                        self.num_n[key] = self.num_n.get(key, 0) + 1
                        if value == 0:
                            self.zero_n[key] = self.zero_n.get(key, 0) + 1
                        if _num(old) and old > 0 and value == 0:
                            self.zeroed[key] = self.zeroed.get(key, 0) + 1
                    elif isinstance(value, str) and context == "one" and len(value.split()) >= 8:
                        self.long_n[key] = self.long_n.get(key, 0) + 1
                if value is not None or key not in view:
                    view[key] = value
            if context == "one":
                cap = self.caps.setdefault(name, {})
                cap[""] = cap.get("", 0) + 1
                for key in record:
                    cap[str(key)] = cap.get(str(key), 0) + 1

    def payable_proof(self, parent: dict[str, Any], key: str, lines: list[dict[str, Any]]) -> bool:
        """A list of lines whose sum of one number times another (or the number alone) equals a total beside the list:
        a basket view, and a vote for that price key and count key."""
        totals = [float(v) for k, v in parent.items() if k != key and _num(v)]
        if not totals or not lines:
            return False
        numeric = [k for k in lines[0] if all(_num(line.get(k)) for line in lines)]
        proof = False
        for price in numeric:
            for count in [None] + [k for k in numeric if k != price]:
                total = sum(float(line[price]) * (float(line[count]) if count else 1.0) for line in lines)
                if total > 0 and any(abs(total - t) <= max(0.011, 0.0005 * abs(t)) for t in totals):
                    pair = f"{price}|{count or ''}"
                    self.pairs[pair] = self.pairs.get(pair, 0) + 1
                    proof = True
        return proof

    def page_stats(self, args: dict[str, Any], rows: list[dict[str, Any]]) -> None:
        """Search rows: how strongly each short label clusters on one value (a category label is shared by most rows of
        one search), which label equals a filter argument on every row, and which number stays under a numeric bound
        the search was given (a price filter)."""
        if len(rows) >= 3:
            for key in rows[0]:
                if any(row.get(key) == _rid(row) for row in rows):
                    continue
                texts = [v.strip().lower() for v in (row.get(key) for row in rows) if isinstance(v, str) and 0 < len(v.strip()) <= 80]
                if len(texts) < 0.7 * len(rows):
                    continue
                entry = self.conc.setdefault(str(key), [0.0, 0])
                entry[0] += max(texts.count(t) for t in set(texts)) / len(rows)
                entry[1] += 1
        if len(rows) >= 2:
            filters = [v.strip().lower() for k, v in (args or {}).items() if isinstance(v, str) and len(v.strip()) >= 3 and not _paging_key(k)]
            for key in rows[0]:
                values = [row.get(key) for row in rows]
                if filters and all(isinstance(v, str) for v in values) and any(all(v.strip().lower() == f for v in values) for f in filters):
                    self.filter_hits[str(key)] = self.filter_hits.get(str(key), 0) + 1
            bounds = [float(v) for k, v in (args or {}).items() if _num(v) and v > 0 and not _paging_key(k)]
            for key in rows[0]:
                values = [row.get(key) for row in rows]
                if bounds and all(_num(v) for v in values) and any(0.25 * b <= max(values) <= b for b in bounds):
                    self.bound_hits[str(key)] = self.bound_hits.get(str(key), 0) + 1

    def listing_key(self, key: str | None) -> bool:
        """A key that listing records outside the basket carry (search rows or lookups)."""
        return bool(key) and bool(self.homes.get(str(key), set()) & {"row", "one"})

    def price_key(self) -> str | None:
        """The key that holds a listing's price, learned from the store's records: the basket's payable identity (the
        key the listings outside the basket also carry; its partner is the count), a price filter's bound over its rows,
        the one number every listing carries; a key named like a price only breaks ties among these."""
        if "price" in self.kb_cache:
            return self.kb_cache["price"]
        score: dict[str, float] = {}
        for pair, n in self.pairs.items():
            price, _, count = pair.partition("|")
            if self.listing_key(price) and not (count and self.listing_key(count)):
                score[price] = score.get(price, 0.0) + 10.0 * n
        for key, n in self.bound_hits.items():
            score[key] = score.get(key, 0.0) + 3.0 * n
        top = max(self.num_n.values(), default=0)
        common = [k for k, n in self.num_n.items() if top and n >= 0.6 * top]
        for key in common:
            score[key] = score.get(key, 0.0) + (2.0 if len(common) == 1 else 0.0)
            if re_search(r"(?i)price|cost", key) and not re_search(r"(?i)total", key):
                score[key] = score.get(key, 0.0) + 0.5
        best = max(score, key=lambda k: score[k]) if score else None
        self.kb_cache["price"] = best if best and score[best] > 0 else None
        return self.kb_cache["price"]

    def count_key(self) -> str | None:
        """The key of a basket line's count: the partner of the price in the payable identity, a key only lines carry."""
        if "count" in self.kb_cache:
            return self.kb_cache["count"]
        price, best = self.price_key(), None
        for pair, _ in sorted(self.pairs.items(), key=lambda kv: -kv[1]):
            left, _, count = pair.partition("|")
            if left == price and count and not self.listing_key(count):
                best = count
                break
        self.kb_cache["count"] = best
        return best

    def stock_key(self) -> str | None:
        """The key most likely to tell whether a listing can be bought: the one flag the listings carry, one that flips
        for the same listing or reads false, or a number that falls to 0 for the same listing; a stock-like name only
        adds to such evidence. Listings are dropped by it only once stock_sure() confirms it (R11)."""
        if "stock" in self.kb_cache:
            return self.kb_cache["stock"]
        top = max(self.bool_n.values(), default=0)
        flags = [k for k, n in self.bool_n.items() if top and n >= 0.5 * top]
        score: dict[str, float] = {}
        for key in flags:
            value = (2.0 if len(flags) == 1 else 0.0) + (5.0 if self.flips.get(key) or key in self.stock_proof else 0.0) + (1.0 if self.false_n.get(key) else 0.0)
            if value > 0 and re_search(r"(?i)stock|avail", key):
                value += 0.5
            score[key] = value
        for key, n in self.zeroed.items():
            if key != self.price_key():
                score[key] = score.get(key, 0.0) + 5.0
        best = max(score, key=lambda k: score[k]) if score else None
        self.kb_cache["stock"] = best if best and score[best] > 0 else None
        return self.kb_cache["stock"]

    def stock_sure(self) -> bool:
        """The stock key is confirmed, so a listing it shows sold out may be dropped by code (R11): it flipped for one
        listing, a count fell to 0, a refused cart call or checkout met it false, its name says stock (the base's own
        reading), its words stand in the request ('in stock'), or the request wants items on hand and it is the one flag
        every listing carries with no number that reads 0 (a count that could be the stock instead). A lone flag
        without such evidence (it might mark something else) is left to the model, which sees it in the records."""
        if "sure" in self.kb_cache:
            return self.kb_cache["sure"]
        key = self.stock_key()
        sure = False
        if key:
            words = " ".join(_words(key, False))
            query = " ".join(_words(self.policy.get("query") or "", False))
            others = [k for k in self.bool_n if k != key and self.bool_n[k] >= 0.5 * self.bool_n[key]]
            counts = [k for k in self.zero_n if k not in (key, self.price_key()) and self.listing_key(k)]
            priced = self.num_n.get(self.price_key() or "", 0)
            sure = bool(self.flips.get(key) or self.zeroed.get(key) or key in self.stock_proof or re_search(r"(?i)stock|avail", key)
                        or (" " in words and re_search(r"(?<![a-z0-9])" + re_escape(words) + r"(?![a-z0-9])", query))
                        or (self.plan.get("in_stock_only") and key in self.bool_n and not others and not counts
                            and priced and self.bool_n[key] >= 0.9 * priced))
        self.kb_cache["sure"] = sure
        return sure

    def shelf_key(self) -> str | None:
        """The category label: the short label most rows of one search share (averaged over the search pages seen), a
        label every row of a filtered search equals; a category-like name only breaks ties."""
        if "shelf" in self.kb_cache:
            return self.kb_cache["shelf"]
        score: dict[str, float] = {}
        for key, (total, pages) in self.conc.items():
            if pages and self.listing_key(key) and key not in (self.price_key(), self.stock_key()):
                score[key] = total / pages + (0.3 if self.filter_hits.get(key) else 0.0) + (0.1 if re_search(_SHELF_KEY, key) else 0.0)
        best = max(score, key=lambda k: score[k]) if score else None
        self.kb_cache["shelf"] = best if best and score[best] >= 0.6 else None
        return self.kb_cache["shelf"]

    def notes_key(self) -> str | None:
        """The seller notes: long free text that single-listing lookups carry and search rows and basket lines never do."""
        if "notes" in self.kb_cache:
            return self.kb_cache["notes"]
        seen_rows = any("row" in where for where in self.homes.values())   # (only search rows show which text is not notes)
        pool = [k for k in self.long_n if seen_rows and not (self.homes.get(k, set()) & {"row", "line"})]
        self.kb_cache["notes"] = max(pool, key=lambda k: self.long_n[k]) if pool else None
        return self.kb_cache["notes"]

    def price_of(self, record: Any) -> float | None:
        """A listing's price by the learned key: its own record first, then its merged view."""
        key = self.price_key()
        if not key or not isinstance(record, dict):
            return None
        value = record.get(key)
        if not _num(value):
            value = (self.flat.get(_rid(record) or "") or {}).get(key)
        return float(value) if _num(value) else None

    def stock_of(self, record: Any) -> bool | None:
        """Whether a listing is in stock by the learned key once it is confirmed (R11): the newest value seen for it (its
        merged view) first."""
        key = self.stock_key()
        if not key or not isinstance(record, dict) or not self.stock_sure():
            return None
        view = self.flat.get(_rid(record) or "") or {}
        value = view.get(key) if key in view else record.get(key)
        if isinstance(value, bool):
            return value
        return value > 0 if _num(value) else None

    def shelf_of(self, record: Any) -> str:
        """A listing's category label by the learned key: its own record first, then its merged view."""
        key = self.shelf_key()
        if not key or not isinstance(record, dict):
            return ""
        value = record.get(key)
        if not (isinstance(value, str) and value.strip()):
            value = (self.flat.get(_rid(record) or "") or {}).get(key)
        return value.strip() if isinstance(value, str) else ""

    def listing_stock(self, ident: str) -> bool | None:
        return self.stock_of(self.flat.get(ident) or {"id": ident}) if ident in self.flat else None

    def lookup_tools(self) -> list[str]:
        """Tools that read one listing by its id (one required free string), other than the role tools that act."""
        taken = {self.roles.get(r) for r in ("search", "cart", "cart_view", "message", "order", "decline")}
        out = []
        for name, schema in self.schemas.items():
            props = schema.get("properties") or {}
            required = [k for k in schema.get("required") or [] if k in props]
            if name not in taken and len(required) == 1 and "string" in _kinds(props[required[0]]) and not props[required[0]].get("enum"):
                out.append(name)
        return out

    def stock_tool(self) -> str | None:
        """The lookup tool whose single records carried the stock key most often; before any did, the mapped view or
        details tool while untried. Never another tool (it could be the shopper message or have side effects) (R10)."""
        key = self.stock_key()
        if not key:
            return None
        tools = self.lookup_tools()
        shown = [t for t in tools if (self.caps.get(t) or {}).get(key)]
        if shown:
            return max(shown, key=lambda t: self.caps[t][key] / max(1, self.caps[t].get("", 1)))
        for role in ("view", "details"):
            tool = self.roles.get(role)
            if tool in tools and not (self.caps.get(tool) or {}).get(""):
                return tool
        return None

    def code_rereads(self) -> bool:
        """The code itself re-reads the cart's stock right before an order (a stock-carrying lookup is known and steps
        and time are left for it), so the model may be told it need not (R9)."""
        return self.stock_tool() is not None and self.steps_left() > 3 and self.time_left() > 15

    def lookup_args(self, tool: str, ident: str) -> dict[str, Any] | None:
        """Arguments that read one listing with a lookup tool: its last arguments with the id swapped, else its one
        required string."""
        schema = self.schemas.get(tool) or {}
        props = schema.get("properties") or {}
        last = self.last_args.get(tool)
        if last:
            args = {k: (ident if isinstance(v, str) and _id_like(v) and not (props.get(k) or {}).get("enum") else v) for k, v in last.items()}
        else:
            required = [k for k in schema.get("required") or [] if k in props]
            args = {required[0]: ident} if required else {}
        args, problems = _check(args, schema, "args")
        return None if problems or ident not in [v for v in args.values() if isinstance(v, str)] else args

    def revealed_demands(self, k: int | None = None) -> list[tuple[str, str]]:
        """The needs the shopper revealed during the conversation for item k (hidden and reference needs) as (property,
        value) pairs, leaving out any property the request itself states for it (R1): the store reads a stated property
        from the listing's own fact whatever its notes say, and applies seller-note redirects only to revealed needs."""
        k = self.item_k(k)
        if k is None:
            return []
        item = self.item_list()[k]
        stated = {frozenset(_plain(prop)) - {"type"} for prop, _ in _need_pairs([self.bare_req(k, r) for r in item["stated"]])}
        out: list[tuple[str, str]] = []
        for prop, value in _need_pairs([self.ref_form(k, r) for r in item["revealed"]]):
            words = frozenset(_plain(prop)) - {"type"}
            if words and words not in stated and (prop, value) not in out:
                out.append((prop, value))
        return out

    def notes_note(self, item: str) -> str:
        """A warning when the listing's seller notes speak about a property the shopper revealed as a need (notes can
        send a property to another listing, and then the store grades that revealed need there); never for a
        requirement the request states (R1)."""
        key = self.notes_key()
        text = (self.flat.get(item) or {}).get(key) if key else None
        if not isinstance(text, str) or len(text.split()) < 6:
            return ""
        have = {_one(w) for w in _words(text, False)}
        named = []
        for prop, _ in self.revealed_demands(self.item_of(item)):
            judged = self.hops.get(f"{item}|{' '.join(sorted(_prop_words(prop)))}")
            if judged is not None:
                continue                                   # (the model read the notes for it: N1/N2 decide)
            core = [w for w in _plain(prop) if w != "type"]
            if core and all(any(_same(c, h) for h in have) for c in core) and prop not in named:
                named.append(prop)
        if not named:
            return ""
        return (f"The seller notes of {item} speak about {', '.join(named[:3])}: \"{text[:300]}\". When a listing's notes say a "
                "property is to be taken from another listing, the store grades that property by the other listing's value, "
                "not by this listing's own fact: check that before buying it.")


class Basket:
    """The cart as the store shows it (v700a C2): lines from basket views, else from the cart calls' own arguments,
    with what a repeated add does learned from the store."""

    def basket_state(self) -> None:
        self.cart_ids: list[str] = []
        self.cart_qty: dict[str, int] = {}
        self.cart_known = self.cart_view_empty = self.cart_used = self.cart_unsure = False
        self.last_cart_view: Any = None
        self.cart_changed_at, self.cart_view_at = 0, -1
        self.cart_state: dict[str, str] = {}
        self.add_signature: str | None = None
        self.cart_adds: bool | None = None            # a repeated add adds units (True) or sets the count (False) (R7)
        self.pending_add: tuple[str, int, int] | None = None
        self.pending_shape: tuple[str, str, bool] | None = None
        self.ok_shapes, self.fault_shapes = set(), set()   # reply shapes of accepted cart calls; of lookups given a bad id
        self.cart_checked, self.qty_warned = set(), set()

    # ---- v700a C2: the cart as the store shows it ----------------------------------------------------------------

    def array_cart(self) -> bool:
        props = (self.schemas.get(self.roles.get("cart") or "") or {}).get("properties") or {}
        return any("array" in _kinds(s) and isinstance(s.get("items"), dict) and "object" in _kinds(s["items"]) for s in props.values() if isinstance(s, dict))

    def basket_args(self, lines: list[tuple[str, int]]) -> dict[str, Any] | None:
        """Arguments of a cart tool that takes the whole basket as a list of lines."""
        schema = self.schemas.get(self.roles.get("cart") or "") or {}
        props = schema.get("properties") or {}
        key = next((k for k, s in props.items() if isinstance(s, dict) and "array" in _kinds(s) and isinstance(s.get("items"), dict)), None)
        if key is None:
            return None
        item = props[key]["items"]
        inner = item.get("properties") or {}
        strings = [k for k, s in inner.items() if "string" in _kinds(s)]
        id_key = next((k for k in item.get("required") or [] if k in strings), strings[0] if strings else None)
        count_key = next((k for k, s in inner.items() if "integer" in _kinds(s) or "number" in _kinds(s)), None)
        if id_key is None:
            return None
        args = {key: [({id_key: i, count_key: q} if count_key else {id_key: i}) for i, q in lines]}
        args, problems = _check(args, schema, "args")
        return None if problems else args

    def cart_removal(self, name: str, args: dict[str, Any]) -> bool:
        """A cart call that takes a line out: a count of 0, or a mode that removes (by its words; else any mode other
        than the first add's)."""
        if name != self.roles.get("cart") or not isinstance(args, dict):
            return False
        props = (self.schemas.get(name) or {}).get("properties") or {}
        for key, value in args.items():
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            if _num(value) and not spec.get("enum") and value == 0:
                return True
        modes = {k: v for k, v in args.items() if isinstance(props.get(k), dict) and "enum" in props[k]}
        if not modes:
            return False
        if any(re_search(_REMOVE_WORDS, str(v)) for v in modes.values()):
            return True
        if any(re_search(_ADD_WORDS, str(v)) for v in modes.values()):
            return False
        return self.add_signature is not None and _compact(modes) != self.add_signature

    def basket_view(self, observation: Any) -> dict[str, int] | None:
        """The basket as a basket view shows it (id -> count, in the store's order), or None when the observation holds
        no basket lines; an empty list of lines is an empty basket."""
        count, price = self.count_key(), self.price_key()
        queue = [(observation, 0)]
        while queue:
            value, depth = queue.pop(0)
            if not isinstance(value, dict) or depth > 4:
                continue
            for key in self.line_keys:
                lines = value.get(key)
                if isinstance(lines, list) and all(isinstance(x, dict) for x in lines):
                    out: dict[str, int] = {}
                    for line in lines:
                        ident = _rid(line)
                        if not ident:
                            continue
                        n = line.get(count) if count else next((v for k, v in line.items() if isinstance(v, int) and not isinstance(v, bool) and k != price), 1)
                        out[ident] = int(n) if _num(n) else 1
                    return out
            queue += [(v, depth + 1) for v in value.values() if isinstance(v, dict)]
        return None

    def cart_refused(self, observation: Any) -> bool:
        """A cart call the store refused (R17): a small text-only reply whose shape a lookup gave for a bad id, or one
        whose shape differs from an accepted cart reply's. A text-only reply of a shape never seen is not taken for a
        refusal: the cart follows its arguments and the basket view is read before the order (cart_unsure)."""
        if not _faulty(observation):
            return False
        shape = _shape(observation)
        if shape in self.ok_shapes:
            return False
        return shape in self.fault_shapes or bool(self.ok_shapes)

    def learn_shapes(self, name: str, observation: Any) -> None:
        """Reply shapes: an accepted cart reply (not text-only) and a lookup's or search's text-only reply (a fault)."""
        if name == self.roles.get("cart"):
            if not _faulty(observation) and isinstance(_unwrap(observation), dict):
                self.ok_shapes.add(_shape(observation))
        elif name == self.roles.get("search") or name in self.lookup_tools():
            if _faulty(observation):
                self.fault_shapes.add(_shape(observation))

    def learn_cart(self, view: dict[str, int], before: dict[str, int], name: str, args: dict[str, Any]) -> None:
        """From a basket view: whether a repeated add adds units or sets the count (R7), and whether a text-only cart
        reply of a new shape was accepted (R17)."""
        if name == self.roles.get("cart") and not self.array_cart() and not self.cart_removal(name, args):
            ident, n = self.call_line(name, args)
            if ident and before.get(ident):
                self.pending_add = (ident, before[ident], n or 1)
        if self.pending_add:
            ident, old, n = self.pending_add
            got = view.get(ident)
            if old + n != n and got == old + n:
                self.cart_adds = True
            elif old + n != n and got == n:
                self.cart_adds = False
            self.pending_add = None
        if self.pending_shape:
            shape, ident, removal = self.pending_shape
            if ident:
                (self.ok_shapes if (ident in view) != removal else self.fault_shapes).add(shape)
            self.pending_shape = None

    def call_line(self, name: str, args: dict[str, Any]) -> tuple[str | None, int | None]:
        """The listing id and the positive count of a per-line cart call (None for what it does not carry)."""
        props = (self.schemas.get(name) or {}).get("properties") or {}
        ident = next((v for k, v in args.items() if isinstance(v, str) and not (props.get(k) or {}).get("enum") and v.strip() and " " not in v.strip()), None)
        n = next((v for k, v in args.items() if isinstance(v, int) and not isinstance(v, bool) and not (props.get(k) or {}).get("enum")), None)
        return ident, (n if isinstance(n, int) and n > 0 else None)

    def track_cart(self, name: str, args: dict[str, Any], observation: Any, at: int) -> None:
        """The cart from the store's basket view when the observation shows one; otherwise from the cart call's own
        arguments: a list of lines replaces the basket (a line sent with count 0 is left out: R8); a removal takes its
        line out; an add of a new line sets its count; a repeated add adds or sets units as basket views showed the store
        doing (R7; until one did, the cart counts as unsure and the basket view is read before the order)."""
        cart = self.roles.get("cart")
        view = self.basket_view(observation)
        refused = name == cart and self.cart_refused(observation)
        ident, n = self.call_line(name, args) if name == cart and not self.array_cart() else (None, None)
        removal = name == cart and self.cart_removal(name, args)
        if refused and ident and self.stock_key() and (self.flat.get(ident) or {}).get(self.stock_key()) is False:
            self.stock_proof.add(self.stock_key())     # the cart refused a listing its flag shows sold out (R11)
            self.kb_cache = {}
        if view is not None:
            self.learn_cart(view, dict(self.cart_qty), name, args)
            self.cart_qty = view
            self.cart_known = True
            self.cart_unsure = False
            self.cart_view_empty = not view
        elif name == cart and not refused:
            self.cart_view_empty = False
            lists = [v for v in args.values() if isinstance(v, list)]
            if lists:
                lines: dict[str, int] = {}
                for line in lists[0]:
                    one = _rid(line) or next((v for v in line.values() if isinstance(v, str) and _id_like(v)), None) if isinstance(line, dict) else (line if _id_like(line) else None)
                    count = next((v for v in line.values() if isinstance(v, int) and not isinstance(v, bool)), 1) if isinstance(line, dict) else 1
                    if one and count > 0:
                        lines[one] = count
                self.cart_qty = lines
            elif ident and removal:
                old = self.cart_qty.get(ident, 0)
                if n is not None and old > n and self.cart_adds is not False:
                    self.cart_qty[ident] = old - n             # (a store that adds units takes that many out)
                    self.cart_unsure = self.cart_unsure or self.cart_adds is None
                else:
                    self.cart_qty.pop(ident, None)
            elif ident:
                old = self.cart_qty.get(ident)
                if old is None:
                    self.cart_qty[ident] = n or 1
                elif self.cart_adds:
                    self.cart_qty[ident] = old + (n or 1)
                else:
                    self.cart_qty[ident] = n or old
                    if self.cart_adds is None:
                        self.pending_add = (ident, old, n or 1)
                        self.cart_unsure = True
            if _faulty(observation) and _shape(observation) not in self.ok_shapes:
                self.cart_unsure = True                     # (a text-only reply of a new shape: was it accepted?)
                self.pending_shape = (_shape(observation), ident or "", removal)
            self.cart_known = True
        if name == cart and not refused:
            if self.add_signature is None and not self.cart_removal(name, args):
                self.add_signature = _compact({k: v for k, v in args.items() if isinstance(((self.schemas.get(name) or {}).get("properties") or {}).get(k), dict) and "enum" in self.schemas[name]["properties"][k]})
            self.cart_changed_at = at
        self.cart_ids = list(self.cart_qty)

    def remove_args(self, ident: str) -> dict[str, Any] | None:
        """Arguments that take one line out of the cart, read from the cart tool's schema (None when it cannot)."""
        schema = self.schemas.get(self.roles.get("cart") or "") or {}
        props = schema.get("properties") or {}
        if self.array_cart():
            return self.basket_args([(i, q) for i, q in self.cart_qty.items() if i != ident])
        strings = [k for k, s in props.items() if isinstance(s, dict) and "string" in _kinds(s) and not s.get("enum")]
        id_key = next((k for k in schema.get("required") or [] if k in strings), strings[0] if strings else None)
        args: dict[str, Any] = {}
        removing = False
        for key, spec in props.items():
            if not isinstance(spec, dict):
                continue
            if spec.get("enum"):
                values = list(spec["enum"])
                pick = next((v for v in values if re_search(_REMOVE_WORDS, str(v))), None)
                if pick is None:
                    add = next((v for v in values if re_search(_ADD_WORDS, str(v))), None)
                    pick = next((v for v in values if v != add), None) if add is not None else None
                if pick is None:
                    return None
                args[key] = pick
                removing = True
            elif "integer" in _kinds(spec) or "number" in _kinds(spec):
                low = spec.get("minimum")
                if low is None or low <= 0:
                    args[key] = 0
                    removing = True
                else:
                    args[key] = max(low, self.cart_qty.get(ident) or low)
            elif key == id_key:
                args[key] = ident
        if id_key is None or not removing:
            return None
        args, problems = _check(args, schema, "args")
        return None if problems else args


class Checkout:
    """Calls the code makes itself, the stock gate before a checkout and the candidates that replace a sold-out line
    (v700a D)."""

    def checkout_state(self) -> None:
        self.order_attempts = self.refusals = self.empty_holds = 0
        self.order_checked = self.decline_checked = self.audited = self.forced = self.search_guarded = False
        self.audit_owed = False                       # a dear audit waits for the next decline (C5)
        self.stock_holds: dict[str, int] = {}         # sold-out line sets an order was held for, and how often
        self.dead_ids, self.stock_proof = set(), set()
        self.refused_at = -1
        self.rule_told: set[str] = set()
        self.verdicts: dict[str, str] = {}

    # ---- v700a D: calls the code makes itself, the stock gate, candidates ---------------------------------------

    def code_calls(self, calls: list[tuple[str | None, dict[str, Any] | None]], why: str) -> str:
        """World calls the code makes itself (stock re-reads, line swaps, a forced cart, a search by code): sent together
        in one envelope, booked like the model's calls, and summed up in one line for the model."""
        actions = [{"name": n, "args": a} for n, a in calls if n and isinstance(a, dict)][:16]
        actions = actions[: max(0, self.steps_left())]
        if not actions or self.finished or self.dead:
            return ""
        before = self.step
        reply = self.env_call(actions)
        self.log("code_calls", why=why, step=before + 1, actions=actions, reply=reply)
        if reply is None:
            return f"[{why}, by the code: the call failed]"
        observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
        parts = []
        for index, action in enumerate(actions[: len(observations)]):
            text = self.digest(action["name"], action["args"], observations[index], before + 1 + index, code=True)
            ident = next((v for v in action["args"].values() if isinstance(v, str) and _id_like(v)), "")
            stock = self.listing_stock(ident) if ident and action["name"] in self.lookup_tools() else None
            short = "in stock" if stock else "OUT OF STOCK" if stock is False else _compact(observations[index])[:200]
            note = text.split("\n[note] ", 1)[1] if "\n[note] " in text else ""
            parts.append(f"{action['name']} {ident}: {short}".replace("  ", " ") + (f" ({note})" if note else ""))
        return f"[{why}, by the code: " + "; ".join(parts) + "]"

    def replacement(self, line: str, taken: set[str], forced: bool) -> str | None:
        """The next fit for a sold-out line, among the listings of the same requested item, on its category: a verified fit
        (the cheapest under a cheapest rule, else the preferred one); in the forced finish also one that contradicts
        nothing, then the best row seen."""
        k = self.item_of(line)
        if k is None:
            return None
        shelf = self.shelf_of(self.flat.get(line) or {})
        pools = [self.proven(k)] + ([self.plausible(k), self.row_picks(k)] if forced else [])
        for pool in pools:
            fits = [(i, p) for i, p in pool if i not in taken and i not in self.dead_ids and self.listing_stock(i) is not False
                    and (not shelf or not self.shelf_of(self.flat.get(i) or {}) or self.shelf_of(self.flat.get(i) or {}) == shelf)
                    and not self.rule_fails(i)]
            if fits:
                return self.preferred(self.within_hint(fits, k) if forced else fits, k)
        return None

    def within_hint(self, fits: list[tuple[str, float | None]], k: int | None = None) -> list[tuple[str, float | None]]:
        """The code's own picks within the rough budget it read from the request text while no model reading gave one
        (R6): those within it when some are, else all of them (a misread cap must not block every pick)."""
        cap = self.budget_hint if self.budget_now is None else None
        if not _num(cap) or not fits:
            return fits
        inside = []
        for ident, price in fits:
            price = price if price is not None else self.price_of(self.flat.get(ident) or {})
            if price is not None and price * self.quantity_of(ident, k) <= cap + 1e-9:
                inside.append((ident, price))
        return inside or fits

    def view_args(self) -> dict[str, Any] | None:
        """Arguments for the basket view tool (one that requires none), or None when there is no such tool."""
        tool = self.roles.get("cart_view")
        schema = self.schemas.get(tool or "")
        if not tool or schema is None or [k for k in schema.get("required") or [] if k in (schema.get("properties") or {})]:
            return None
        args, problems = _check({}, schema, "args")
        return None if problems else args

    def candidates_line(self, line: str) -> str:
        """In-stock, in-budget listings of a line's item and category, cheapest first, each marked verified, opened or
        unopened (listings whose stock is not known count only while the stock key is unconfirmed)."""
        k = self.item_of(line)
        shelf = self.shelf_of(self.flat.get(line) or {})
        proven = {i for i, _ in self.proven(k)} if k is not None else set()
        sure = self.stock_sure()
        pool = []
        for ident, view in self.flat.items():
            stock = self.listing_stock(ident)
            if ident == line or ident in self.dead_ids or stock is False or (sure and stock is not True) or not self.affordable(view, k):
                continue
            if shelf and self.shelf_of(view) != shelf or ident in self.cart_ids or self.rule_fails(ident):
                continue
            price = self.price_of(view)
            mark = "verified" if ident in proven else "opened" if ident in self.sheets else "unopened"
            pool.append((0 if mark == "verified" else 1, price if price is not None else float("inf"), ident, mark))
        pool.sort()
        return ", ".join(f"{i} ({p:g}, {m})" if p != float("inf") else f"{i} ({m})" for _, p, i, m in pool[:6])

    def order_ready(self, forced: bool = False) -> tuple[bool, str]:
        """Right before a checkout (D1): re-read the stock of every basket line not read since the last cart change or
        refusal, through the lookup tool learned to carry stock; a line found sold out is replaced by code with the next
        verified fit of its category, or taken out when another live line of its category is in the cart. When the
        tracked cart may differ from the store's (R7, R17), the basket view is read first. Returns (hold the order, a
        note for the model)."""
        cart = self.roles.get("cart")
        notes: list[str] = []
        view_args = self.view_args()
        if self.cart_unsure and view_args is not None and self.steps_left() > 3 and self.time_left() > 12:
            notes.append(self.code_calls([(self.roles.get("cart_view"), view_args)], "basket view before the order"))
            self.cart_unsure = False                    # (one read per unsure spell, whatever the view showed)
        lines = list(self.cart_ids)
        if not lines:
            if self.cart_view_empty and not forced:     # (the store's own basket view showed no line)
                self.empty_holds += 1
                if self.empty_holds <= 2:                  # (twice at most, then the call goes: never a deadlock, R12)
                    return True, " ".join([n for n in notes if n] + ["the cart is empty, so the order would fail: put the chosen item in the cart first, then order."])
            return False, " ".join(n for n in notes if n)
        key, tool = self.stock_key(), self.stock_tool()
        since = max(self.cart_changed_at, self.refused_at)
        stale = [i for i in lines if (self.key_at.get(i) or {}).get(key or "", -1) <= since] if key else []
        if stale and tool and self.steps_left() > len(stale) + 1 and self.time_left() > 10:
            notes.append(self.code_calls([(tool, self.lookup_args(tool, i)) for i in stale], "stock re-read before the order"))
        notes_tool = self.notes_tool()
        unread = [] if forced or not notes_tool else [
            i for i in self.cart_ids if not (notes_tool == tool and i in stale) and notes_tool not in self.read_with.get(i, set())
            and not self.notes_of(i) and self.revealed_demands(self.item_of(i))]
        reads = [(notes_tool, self.lookup_args(notes_tool, i)) for i in unread] if notes_tool else []
        reads = [(t, a) for t, a in reads if a is not None]
        if reads and self.steps_left() > len(reads) + 2 and self.time_left() > 12:
            notes.append(self.code_calls(reads, "seller notes of the cart lines"))
        if self.refused_at >= 0 and key and key not in self.stock_proof and any((self.flat.get(i) or {}).get(key) is False for i in self.cart_ids):
            self.stock_proof.add(key)                   # a refused checkout, and a cart line the flag shows sold out (R11)
            self.kb_cache = {}
        dead = [i for i in self.cart_ids if self.listing_stock(i) is False]
        if not dead:
            if not forced:
                for line in self.cart_ids:
                    told = f"{line}|{self.ledger_version}|notes"
                    if told in self.rule_told:
                        continue
                    self.redirect_judge(line, False)
                    fails = self.redirect_fails(line)
                    if fails:
                        more = self.candidates_line(line)
                        advice = (f"By its seller notes {line} does not meet: " + "; ".join(fails[:3]) + ". The store grades a revealed need on the "
                                  "listing the notes send it to, so take it out and put in the next fit of its kind" + (f": {more}" if more else "") + ".")
                    else:
                        advice = self.notes_note(line)
                    if advice:
                        self.rule_told.add(told)
                        return True, " ".join([n for n in notes if n] + [advice + " If you are certain it fits, order again."])
            return False, " ".join(n for n in notes if n)
        self.dead_ids.update(dead)
        live = [i for i in self.cart_ids if i not in dead]
        plan: list[tuple[str, str | None]] = []
        taken = set(self.cart_ids)
        for line in dead:
            shelf = self.shelf_of(self.flat.get(line) or {})
            owner = self.item_of(line) if len(self.item_list()) > 1 else None
            if (any(self.item_of(i) == owner for i in live) if owner is not None
                    else shelf and any(self.shelf_of(self.flat.get(i) or {}) == shelf for i in live)):
                plan.append((line, None))              # (another live line of the same requested item stays: M3)
                continue
            pick = self.replacement(line, taken, forced)
            if pick is None:
                break
            plan.append((line, pick))
            taken.add(pick)
        picks = [pick for _, pick in plan if pick]
        need = len(plan) + len(picks) * (2 if tool else 1) + 1
        removable = self.array_cart() or all(self.remove_args(line) is not None for line, _ in plan)
        if len(plan) == len(dead) and cart and removable and self.steps_left() > need and self.time_left() > 12:
            if self.array_cart():
                keep = [(i, q) for i, q in self.cart_qty.items() if i not in dead]
                keep += [(pick, self.cart_qty.get(line) or 1) for line, pick in plan if pick]
                calls: list[tuple[str | None, dict[str, Any] | None]] = [(cart, self.basket_args(keep))]
            else:
                calls = []
                for line, pick in plan:
                    calls.append((cart, self.remove_args(line)))
                    if pick:
                        calls.append((cart, self.cart_args(pick, self.cart_qty.get(line))))
            notes.append(self.code_calls(calls, "sold-out lines swapped"))
            if picks and tool and self.steps_left() > len(picks) + 1:
                notes.append(self.code_calls([(tool, self.lookup_args(tool, i)) for i in picks], "stock re-read of the new lines"))
            if self.cart_unsure and view_args is not None and self.steps_left() > 2 and self.time_left() > 10:
                notes.append(self.code_calls([(self.roles.get("cart_view"), view_args)], "basket view after the swap"))
                self.cart_unsure = False
            if not any(i in self.cart_ids for i in dead) and all(p in self.cart_ids for p in picks) \
                    and not any(self.listing_stock(i) is False for i in self.cart_ids):
                swapped = "; ".join(f"{line} -> {pick}" if pick else f"{line} taken out" for line, pick in plan)
                text = " ".join(n for n in notes if n) + f" Sold-out lines were replaced by the next verified fit: {swapped}."
                alone = [line for line, pick in plan if not pick]
                if alone:                                  # (R16: the request may want two items of that kind)
                    more = self.candidates_line(alone[0])
                    text += (f" {', '.join(alone)} was taken out without a replacement because another line of its category stays in the "
                             "cart; if the request wants two different items of that kind, add the next fit of it" + (f": {more}" if more else "") + ".")
                return False, text
        listing = self.candidates_line(dead[0])
        text = (f"The stock re-read shows {', '.join(dead)} OUT OF STOCK (an order holding a sold-out line scores 0). Take it out of "
                "the cart, put in the next fit of its kind, and order again" + (": in-stock, in-budget listings of that kind, "
                "verified fits first, then by price: " + listing if listing else "") + ".")
        held = "|".join(sorted(dead))
        self.stock_holds[held] = self.stock_holds.get(held, 0) + 1
        if self.stock_holds[held] > 2:                    # insisted on twice: the order goes (never a deadlock)
            return False, " ".join([n for n in notes if n] + [text])
        return True, " ".join([n for n in notes if n] + [text])

    def repairable(self) -> bool:
        """The cart can still become a valid order: a line that is not sold out, or a fit to replace a sold-out one."""
        taken = set(self.cart_ids)
        return any(self.listing_stock(i) is not False for i in self.cart_ids) or any(
            self.replacement(i, taken, False) for i in self.cart_ids)


class Pointers:
    """Requirements given by pointing at another listing and seller-note redirects on candidates (v700c P, N): found,
    read and followed by code, judged by the model hop by hop."""

    def pointer_state(self) -> None:
        self.refs: list[dict[str, Any]] = []          # requirements given by pointing at another listing
        self.hops: dict[str, dict[str, Any]] = {}     # 'id|property words' -> what that listing's notes say about it (judged)
        self.redirects: dict[str, dict[str, Any]] = {}   # 'id|property' -> a candidate's redirected revealed need, judged where sent
        self.read_with: dict[str, set[str]] = {}      # id -> the lookup tools it was read with
        self.pointer_rows: set[str] = set()           # listings only a pointer's search by code returned (P4)
        self.code_spent = {"pointers": 0, "walks": 0}  # steps the code spent on pointers/redirects and on cheapest walks

    # ---- v700c P, N, G: pointers to other listings, seller-note redirects, the cheapest walk --------------------

    def has_fit(self, k: int) -> bool:
        """Item k has a listing the code could cart: a verified fit, or (nothing to verify) an opened listing of it within
        the budget."""
        if self.proven(k):
            return True
        return not self.demands(k) and any(self.affordable(self.sheets[i], k) for i in self.own_sheets(k))

    def finish_reserve(self, k: int | None = None) -> int:
        """Steps kept for finishing (G4): a cart line for each item without one, the stock re-read, the order, and the
        repair of one refusal while none has come; with several items also a search, a read and a cart add for each
        item other than k with neither a cart line nor a fit yet. The code's own lookups stop once no more than this
        many are left."""
        n = len(self.item_list())
        missing = [j for j in range(n) if not self.lines_of(j)]
        others = sum(1 for j in missing if j != k and not self.has_fit(j)) if n > 1 else 0
        return 7 + n + len(missing) + (2 if self.refusals == 0 else 0) + 3 * others

    def can_spend(self, steps: int = 1, k: int | None = None) -> bool:
        """The code may spend this many steps on its own lookups for item k: they leave the finishing reserve and time
        for the rest."""
        return (not (self.finished or self.dead) and self.steps_left() - steps >= self.finish_reserve(k)
                and self.time_left() > WRAP_UP_SECONDS + 25)

    def walk_cap(self, k: int) -> int:
        """The steps one cheapest walk for item k may spend: those beyond the reserve, shared among the items that have
        no cart line yet (G4)."""
        n = len(self.item_list())
        missing = sum(1 for j in range(n) if not self.lines_of(j))
        return max(0, (self.steps_left() - self.finish_reserve(k)) // max(1, missing))

    def tell(self, text: str) -> None:
        """A note from the code to the loop model between its turns (the code's own calls and what they found)."""
        if not text:
            return
        last = self.messages[-1] if self.messages else None
        if last is not None and last.get("role") == "user" and isinstance(last.get("content"), str):
            last["content"] += "\n" + text
        else:
            self.messages.append({"role": "user", "content": text + "\n" + self.status()})

    def bare_prop(self, k: int | None, prop: Any) -> str:
        """A property named with its item's own kind as a tail ('pack type of the mints' for the mints, 'connectivity of
        the point & shoot cameras') is that property alone (P5): the tail after the last 'of' or 'for' is cut when all
        its words are the item's kind words or its category label's, or its head word is theirs (learned from the
        request and the store, no word list); anything else is kept as written."""
        text = str(prop if prop is not None else "")
        items = self.item_list()
        hit = re_match(r"(?is)^\s*(.+)\s+(?:of|for)\s+(?:the\s+|these\s+|this\s+|those\s+|my\s+|your\s+)?(.+?)\s*$", text)
        if not hit or k is None or not 0 <= k < len(items):
            return text
        core, tail = hit.group(1).strip(), hit.group(2)
        stems = _item_stems(tail)
        if not stems or len(stems) > 6 or not _prop_words(core):
            return text
        own = set(self.item_stems(k))
        if set(stems) <= own or (self.head(k) and _same(stems[-1], self.head(k))):
            return core
        label = _item_stems(self.item_shelf(k))
        if label and (set(stems) <= own | set(label) or _same(stems[-1], label[-1])):
            return core
        return text

    def bare_req(self, k: int | None, requirement: Any) -> Any:
        """A requirement (or a bare property) with its property's item tail cut (bare_prop)."""
        if not isinstance(requirement, str):
            return requirement
        prop, sep, value = requirement.partition(":")
        cut = self.bare_prop(k, prop)
        if cut == prop:
            return requirement
        return f"{cut}:{value}" if sep else cut

    def kind_claimed(self, label: str) -> bool:
        """A category label an item's own kind words name (a chain listing there may be one of the item's own)."""
        stems = set(_item_stems(label))
        return any(stems & set(self.item_stems(k)) for k in range(len(self.item_list())))

    def ref_relation(self, value: Any) -> str:
        """The relation of a pointer as the model gave it (its own five values); anything else constrains nothing."""
        text = " ".join(_words(value or "", False))
        for relation in ("at most", "at least", "within", "differ", "same"):
            if text == relation or (relation == "differ" and text.startswith("differ")):
                return relation
        return "unknown"

    def ref_add(self, entry: Any, default: int | None, source: str) -> dict[str, Any] | None:
        """Book a requirement given by pointing at another listing (P1): its item and property (its item tail cut), the
        relation the model read from the wording, and the seller, kind and facts that single the other listing out; a
        pointer needs a seller, or a kind and facts. One per item and property: a later reading of the same property
        words, or of overlapping ones naming the same seller and kind, updates one not followed yet."""
        if not isinstance(entry, dict) or ("reference" in entry and not _true(entry.get("reference"))):
            return None
        raw = " ".join(str(entry.get("property") or "").split()).strip(" .:").lower()
        seller, kind = _clean(entry.get("seller")), _clean(entry.get("kind"))
        facts = _ref_facts(entry.get("facts"))
        if not _prop_words(raw) or not (seller or (kind and facts)):
            return None
        n = len(self.item_list())
        k = self.item_index(entry.get("item"))
        if k is None:
            k = default if isinstance(default, int) and 0 <= default < n else (0 if n == 1 else self.item_for_prop(raw))
        k = 0 if k is None else k
        prop = " ".join(self.bare_prop(k, raw).split()).lower()
        words = _prop_words(prop)
        margin = entry.get("margin")
        margin = float(margin) if _num(margin) and margin > 0 else None
        relation = self.ref_relation(entry.get("relation"))
        for ref in self.refs:
            if ref["k"] != k:
                continue
            target = seller.lower() == ref["seller"].lower() and kind.lower() == ref["kind"].lower()
            if ref["words"] == words or (target and (ref["words"] <= words or words <= ref["words"])):
                if ref["status"] == "open" and not ref["chain"]:
                    ref.update(relation=ref["relation"] if relation == "unknown" else relation, seller=seller or ref["seller"],
                               kind=kind or ref["kind"], facts=facts or ref["facts"], margin=ref["margin"] if margin is None else margin)
                return ref
        ref = {"k": k, "prop": prop, "words": words, "relation": relation, "seller": seller, "kind": kind, "facts": facts,
               "margin": margin, "source": source, "status": "open", "value": None, "chain": [], "tries": 0, "why": "", "forms": set()}
        self.refs.append(ref)
        self.log("pointer", item=k, property=prop, relation=relation, seller=seller, of_kind=kind, facts=facts, source=source)
        return ref

    def ref_anchor(self, ref: dict[str, Any] | None, key: str) -> None:
        """A pointer the reading gave with no requirement line standing for it (P1) gets one in its item's list ('stated'
        or 'revealed'): a note naming the other listing, which the store's rule never reads, so the pointer is live and
        followed."""
        if ref is None or not 0 <= ref["k"] < len(self.items) or self.ref_live(ref):
            return
        where = " ".join(x for x in (f"{ref['seller']}'s" if ref["seller"] else "", ref["kind"]) if x)
        self.items[ref["k"]][key].append(f"{ref['prop']}: (pointer to {where})")
        self.kb_cache = {}

    def ref_of(self, k: int | None, requirement: Any) -> dict[str, Any] | None:
        """The pointer a requirement of item k stands for: the same item, and a property of the same words (item tails
        cut) whose value names the pointer's seller or kind or is a form the code wrote for it, or, a pointer the shopper
        revealed, any value of that very property when the request does not state it; a longer or shorter property
        name counts only with a value that names the pointer or is its form."""
        if not self.refs:
            return None
        prop, sep, value = str(requirement).partition(":")
        prop = self.bare_prop(k, prop)
        words = _prop_words(prop)
        if not sep or not words:
            return None
        low = " ".join(value.lower().split())
        several = len(self.item_list()) > 1
        for ref in self.refs:
            if several and k is not None and ref["k"] != k:
                continue
            exact = ref["words"] == words
            if not (exact or ref["words"] <= words or words <= ref["words"]):
                continue
            named = any(t and t.lower() in low for t in (ref["seller"], ref["kind"]))
            if named or low in ref["forms"] or (exact and ref["source"] == "revealed" and not self.states(ref["k"], prop)):
                return ref
        return None

    def ref_text(self, ref: dict[str, Any], prop: str) -> str:
        """The requirement a pointer stands for now (P2, P3): once followed, its relation applied to the value found
        ('<p>: not <v>' for a value that must differ, '<p>: at most <v>', a window for 'within', '<p>: <v>' for the
        same); until then a bracketed note, which the store's rule never reads, so it fails no listing."""
        value, relation = ref.get("value"), ref["relation"]
        if ref["status"] == "resolved" and value and relation != "unknown":
            text = value
            if relation == "differ":
                text = f"not {value}"
            elif relation in ("at most", "at least"):
                text = f"{relation} {value}"
            elif relation == "within" and ref["margin"]:
                figures = _figures(value)
                if figures:
                    number, unit = figures[0]
                    text = f"between {number - ref['margin']:g} and {number + ref['margin']:g}" + (f" {unit}" if unit else "")
        else:
            where = " ".join(x for x in (f"{ref['seller']}'s" if ref["seller"] else "", ref["kind"]) if x)
            facts = ", ".join(" ".join(x for x in fact if x) for fact in ref["facts"][:3])
            state = {"open": "not followed yet", "stuck": "not found"}.get(ref["status"], "its relation unclear")
            text = "(" + _clean(f"a value read on another listing, {where}" + (f" with {facts}" if facts else "")
                                + f", by a pointer {state}, so it fails no listing") + ")"
        ref["forms"].add(" ".join(text.lower().split()))
        return f"{prop}: {text}"

    def ref_form(self, k: int | None, requirement: Any) -> Any:
        """A requirement as the code's checks read it: its property's item tail cut (P5), then a pointer's own form
        (ref_text) when it stands for one, else the requirement itself."""
        requirement = self.bare_req(k, requirement)
        ref = self.ref_of(k, requirement) if self.refs else None
        if ref is None:
            return requirement
        return self.ref_text(ref, str(requirement).partition(":")[0].strip())

    def ref_live(self, ref: dict[str, Any]) -> bool:
        """The pointer still stands for a requirement of its item (a drop of that property ends it)."""
        items = self.item_list()
        if not 0 <= ref["k"] < len(items):
            return False
        item = items[ref["k"]]
        return any(self.ref_of(ref["k"], r) is ref for r in list(item["stated"]) + list(item["revealed"]) + list(item["current"] or []))

    def loose_refs(self) -> list[dict[str, Any]]:
        """Pointers that stand for a requirement but have not given a value (not followed yet, or not found)."""
        return [ref for ref in self.refs if ref["status"] != "resolved" and self.ref_live(ref)]

    def pointer_ids(self) -> set[str]:
        """The listings read on pointers' and redirects' chains (P4)."""
        out = {i for ref in self.refs for i in ref["chain"]}
        return out | {i for info in self.redirects.values() for i in info.get("chain") or []}

    def ref_suspect(self, need: Any, k: int | None = None) -> bool:
        """A revealed value the listener gave no pointer for that may still be one (P1): eight words or more that no
        opened listing states, or that name a short field value of this store's listings (a seller, a brand, a
        category label)."""
        value = str(need).partition(":")[2]
        if len(value.split()) < 8:
            return False
        if not self.sheets_stating(str(need), k)[0]:
            return True                                    # (so long a value that no opened listing states)
        said = " " + " ".join(_words(value, False)) + " "
        for view in list(self.flat.values())[:800]:
            for key, item in view.items():
                if isinstance(item, str) and 4 <= len(item) <= 40 and not _id_key(key, item):
                    words = " ".join(_words(item, False))
                    if words and len(words.split()) <= 4 and f" {words} " in said:
                        return True
        return False

    def ref_parse(self, k: int, need: str) -> None:
        """One model call reads a revealed value that may be a pointer (P1)."""
        prompt = REF_PARSE_PROMPT + "\n\nITEMS (the products the request asks for, numbered):\n" + self.items_text()
        prompt += f"\n\nTHE REQUIREMENT (of item {k + 1}):\n{need}"
        result = self.judge(prompt, READ_TOKENS, [READ_MODEL, JUDGE_MODEL])
        if isinstance(result, dict) and _true(result.get("reference")):
            self.ref_anchor(self.ref_add(dict(result, item=result.get("item") or k + 1), k, "revealed"), "revealed")

    def ref_step(self) -> bool:
        """Follow the next pointer not followed yet (between the model's turns, at most twice each) while steps beyond the
        finishing reserve and time are left; what it found goes to the loop model (P2)."""
        for ref in self.refs:
            if ref["status"] != "open" or ref["tries"] >= 2 or ref["relation"] == "unknown" or not self.ref_live(ref):
                continue
            if not self.can_spend(2, ref["k"]):
                return False
            ref["tries"] += 1
            self.tell(self.ref_resolve(ref))
            return True
        return False

    def ref_resolve(self, ref: dict[str, Any]) -> str:
        """Follow one pointer to the end of its chain and turn the value found into the requirement (P2); the
        requirement version moves only when the pointer's status or value changed."""
        before = (ref["status"], ref["value"])
        value, chain, why = self.follow(ref["seller"], ref["kind"], ref["facts"], ref["prop"], [], True, ref["k"])
        ref["chain"] = chain
        if value:
            ref["status"], ref["value"] = "resolved", value
        elif why not in ("no steps", "notes not judged"):
            ref["status"], ref["why"] = "stuck", why
        else:
            ref["why"] = why
        if (ref["status"], ref["value"]) != before:
            self.ledger_version += 1
        self.sync_flat()
        self.log("pointer_followed", item=ref["k"], property=ref["prop"], status=ref["status"], value=value, chain=chain, why=why)
        prop, whose = ref["prop"], self.of_item(ref["k"])
        where = " ".join(x for x in (f"{ref['seller']}'s" if ref["seller"] else "", ref["kind"]) if x)
        if ref["status"] == "resolved":
            return (f"[pointer followed by the code{whose}] The shopper's need for the {prop} points at {where} ({' -> '.join(chain)}): "
                    f"the {prop} there is '{value}', so the requirement now reads '{self.ref_text(ref, prop)}'. The listings read on the "
                    "way are only pointers, not candidates (unless they are the requested kind and fit).")
        lost = ("several listings fit that description and its facts do not tell them apart" if why == "ambiguous" else "that listing was not found")
        return (f"[pointer followed by the code{whose}] The shopper's need for the {prop} points at {where}, but "
                + (lost if not chain else f"its value could not be read ({why})")
                + ("; it will be tried again" if ref["status"] == "open" and ref["tries"] < 2 else "")
                + ". Until then it constrains nothing: choose by the other requirements, and never decline because of it.")

    def follow(self, seller: str, kind: str, facts: list[tuple[str, str]], prop: str, against: list[str], steps: bool,
               k: int | None = None) -> tuple[str | None, list[str], str]:
        """The value of item k's property at the end of a chain of seller notes (REF_HOPS listings at most, never one
        already on the chain): find the listing named by seller, kind and facts, read its properties and notes, and
        while its notes send the property to another listing (judged by the model) go on there. With steps False only
        listings already read count. Returns (the value, the listings visited, why it stopped)."""
        chain: list[str] = []
        for _ in range(REF_HOPS):
            ident, why = self.ref_find(seller, kind, facts, set(chain), against, steps, k)
            if not ident:
                return None, chain, why
            chain.append(ident)
            if not self.ref_read(ident, steps, k):
                return None, chain, "no steps" if steps else "not read"
            said = self.hop_judge(ident, prop, k)
            if said is None:
                return None, chain, "notes not judged"
            if said["sends"]:
                seller, kind, facts, against = said["seller"], said["kind"], said["facts"], said["against"]
                continue
            value = self.own_value(ident, prop, k) or _clean(said.get("value")).lower()
            return (value or None), chain, ("" if value else "the property is not stated there")
        return None, chain, "too many hops"

    def seller_of(self, view: dict[str, Any], seller: str, loose: bool = False) -> bool:
        """A listing of the named seller: one of its short fields (whichever field holds the name: a seller, shop or brand
        field, learned from the record itself, never named) equals the name; with loose, holds it as words."""
        name = " ".join(_words(seller, False))
        if not name:
            return False
        for key, value in view.items():
            if isinstance(value, str) and 0 < len(value) <= 60 and not _id_key(key, value):
                have = " ".join(_words(value, False))
                if have == name or (loose and f" {name} " in f" {have} "):
                    return True
        return False

    def kind_fits(self, view: dict[str, Any], kind: str) -> bool:
        """A listing of the named kind: its category label has the kind's words (one form each), or the kind holds the
        label's; a listing whose label is not known is not ruled out."""
        label = self.shelf_of(view)
        if not label:
            return True
        want, have = set(_item_stems(kind)), set(_item_stems(label))
        return bool(want) and (want <= have or have <= want)

    def listing_text(self, ident: str) -> str:
        sheet = self.sheets.get(ident) or {}
        facts = next((v for v in sheet.values() if isinstance(v, dict)), {})
        parts = [f"{key} {value}" for key, value in facts.items() if isinstance(value, (str, int, float))]
        parts += [str(v) for v in (self.flat.get(ident) or {}).values() if isinstance(v, str)]
        return " ; ".join(parts)

    def fact_score(self, ident: str, facts: list[tuple[str, str]], against: list[str]) -> int:
        """How well a listing matches the facts a pointer gives: a fact named for the property that states the value 2,
        one that states another value -1, the value written anywhere in its records 1; a 'not this one' named -2."""
        sheet = self.sheets.get(ident)
        text = self.listing_text(ident)
        score = 0
        for prop, value in facts:
            if sheet is not None and prop:
                verdict = _reading(sheet, prop, value, set())[0]
                if verdict in ("yes", "no"):
                    score += 2 if verdict == "yes" else -1
                    continue
            if _stated(value, text):
                score += 1
        return score - 2 * sum(1 for other in against if other and _stated(other, text))

    def ref_find(self, seller: str, kind: str, facts: list[tuple[str, str]], avoid: set[str], against: list[str], steps: bool,
                 k: int | None = None) -> tuple[str | None, str]:
        """The listing a pointer names (P2): of the seller (a short field equal to the name) and the kind (its label),
        the one stating most of the facts. The listings seen come first; when none states every fact, a search by code
        with the seller's name, the facts' values and the kind's words (then without the values, then the name alone)
        looks for more, and the listings it returns are kept (rows only it returned are no item's own, P4); the details
        of up to REF_READS candidates are read when the facts must decide between them. Of several candidates, one is
        named only when its score is above every other's (and above 0 when facts were given); else none ('ambiguous',
        or 'no steps' / 'not read' while details that could decide were not read)."""
        def pool(loose: bool) -> list[str]:
            return [i for i, view in self.flat.items() if i not in avoid and (not seller or self.seller_of(view, seller, loose))
                    and (not kind or self.kind_fits(view, kind))]

        def full(ident: str) -> bool:
            return all(self.fact_score(ident, [fact], []) > 0 for fact in facts)
        found = pool(False)
        search = self.roles.get("search")
        if steps and search and not any(full(i) for i in found):
            kind_words = " ".join(p.strip() for p in re_split(_JOINER, kind) if p.strip())
            values = " ".join(v for _, v in facts[:3] if not re_search(r"\d[.,]\d", v))
            tried: set[str] = set()
            for words in (f"{seller} {values} {kind_words}", f"{seller} {kind_words}", seller):
                words = " ".join(words.split())
                if not words or words.lower() in tried:
                    continue
                tried.add(words.lower())
                args = self.search_args(search, words)
                if args is None or not self.can_spend(2, k):
                    break
                before, known = len(self.records), set(self.flat)
                self.code_calls([(search, args)], "search for the listing a pointer names")
                self.code_spent["pointers"] += 1
                returned = {_rid(r) for r, home in _id_records(_unwrap(self.records[-1])) if home is not None} if len(self.records) > before else set()
                self.pointer_rows.update(i for i in returned if i and i not in known)
                found = pool(False)
                if [i for i in found if i in returned]:
                    found = [i for i in found if i in returned]     # (the search with the facts' words singled them out)
                    break
                if found and not values:
                    break
        if not found:
            found = pool(True)
        if not found:
            return None, "not found"
        if len(found) == 1:
            return found[0], "one"
        unread = False
        if facts:
            details = self.roles.get("details")
            ranked = sorted(found, key=lambda i: (-self.fact_score(i, facts, against), i))
            calls = [(details, self.lookup_args(details, i)) for i in ranked if i not in self.sheets][:REF_READS] if details in self.lookup_tools() else []
            calls = [(t, a) for t, a in calls if a is not None]
            if calls and steps and self.can_spend(len(calls) + 1, k):
                self.code_calls(calls, "details of the listings a pointer may name")
                self.code_spent["pointers"] += len(calls)
            elif calls:
                unread = True
        ranked = sorted(found, key=lambda i: (-self.fact_score(i, facts, against), i))
        top, second = (self.fact_score(i, facts, against) for i in ranked[:2])
        if top > second and top >= (1 if facts else 0):
            return ranked[0], f"the best of {len(found)} by the facts"
        if unread:
            return None, "no steps" if steps else "not read"
        return None, "ambiguous"

    def notes_tool(self) -> str | None:
        """The lookup tool that carries seller notes (learned): the one whose single records carried the notes key; else
        one whose single records carry a text key that search rows and basket lines never carry (notes are often empty);
        else, while untried, the mapped view tool."""
        tools = self.lookup_tools()
        key = self.notes_key()
        if key:
            shown = [t for t in tools if (self.caps.get(t) or {}).get(key)]
            if shown:
                return max(shown, key=lambda t: self.caps[t][key] / max(1, self.caps[t].get("", 1)))
        own = [k for k, where in self.homes.items() if where == {"one"} and not self.num_n.get(k) and not self.bool_n.get(k)]
        texty = [t for t in tools if any((self.caps.get(t) or {}).get(k) for k in own)]
        if texty:
            return max(texty, key=lambda t: sum((self.caps.get(t) or {}).get(k, 0) for k in own))
        view = self.roles.get("view")
        if view in tools and not (self.caps.get(view) or {}).get(""):
            return view
        return None

    def notes_of(self, ident: str) -> str:
        """A listing's seller notes as read (by the learned notes key), else ''."""
        key = self.notes_key()
        text = (self.flat.get(ident) or {}).get(key) if key else None
        return text if isinstance(text, str) else ""

    def notes_text(self, ident: str) -> str:
        """The notes, or while the notes key is not known, the long texts only single-listing reads gave."""
        return self.notes_of(ident) or " ".join(v for k, v in (self.flat.get(ident) or {}).items()
                                                if isinstance(v, str) and len(v.split()) >= 8 and not (self.homes.get(k, set()) & {"row", "line"}))

    def ref_read(self, ident: str, steps: bool, k: int | None = None) -> bool:
        """A listing on a chain is read with the details tool and the tool learned to carry notes (what is missing, when
        steps may be spent). False when something is missing and cannot be read."""
        details, notes = self.roles.get("details"), self.notes_tool()
        calls = []
        if ident not in self.sheets and details in self.lookup_tools():
            calls.append((details, self.lookup_args(details, ident)))
        if notes and notes != details and notes not in self.read_with.get(ident, set()) and not self.notes_of(ident):
            calls.append((notes, self.lookup_args(notes, ident)))
        calls = [(t, a) for t, a in calls if a is not None]
        if not calls:
            return True
        if not steps or not self.can_spend(len(calls), k):
            return False
        self.code_calls(calls, "a listing on a pointer's chain")
        self.code_spent["pointers"] += len(calls)
        return True

    def kind_spare(self, k: int | None) -> set[str]:
        """Words a property of item k may carry besides its own (the item's kind and category label words, and the
        joining words the base reads past): a listing's fact label may leave them out (P5)."""
        label = self.item_shelf(k) if k is not None else ""
        return self.spare(k) | set(_item_stems(label)) | _FILLER

    def hop_judge(self, ident: str, prop: str, k: int | None = None) -> dict[str, Any] | None:
        """What a listing's notes say about one property of item k (judged by the model, cached): whether they send it to
        another listing (its seller, kind, facts, the ones it is not) or the value they state. No call when the listing
        has no notes or they mention none of the property's own words (its item tail cut and its item's kind words left
        out, P5); None when the model gave no reading (tried again later)."""
        slot = f"{ident}|{' '.join(sorted(_prop_words(prop)))}"
        if slot in self.hops:
            return self.hops[slot]
        notes = self.notes_text(ident)
        bare = self.bare_prop(k, prop)
        spare = self.kind_spare(k)
        core = ([w for w in _plain(bare) if w != "type" and w not in spare] or [w for w in _plain(bare) if w != "type"]
                or _plain(bare))
        have = {_one(w) for w in _words(notes, False)}
        if not notes or not any(any(_same(c, h) for h in have) for c in core):
            self.hops[slot] = {"sends": False, "seller": "", "kind": "", "facts": [], "against": [], "value": ""}
            return self.hops[slot]
        prompt = REF_PROMPT + f"\n\nTHE PROPERTY: {bare}\n\nRECORDS OF THE LISTING {ident} (oldest first):\n" + "\n".join(self.item_records(ident))
        result = self.judge(prompt, READ_TOKENS, [READ_MODEL, JUDGE_MODEL])
        if not isinstance(result, dict) or "sends_elsewhere" not in result:
            return None                                    # (no reading: the v700b notes warning stays the fallback)
        seller, kind = _clean(result.get("seller")), _clean(result.get("kind"))
        against = [_clean(x) for x in result.get("not_these") or [] if isinstance(x, str) and _clean(x)] if isinstance(result.get("not_these"), list) else []
        said = {"sends": _true(result.get("sends_elsewhere")) and bool(seller or kind), "seller": seller, "kind": kind,
                "facts": _ref_facts(result.get("facts")), "against": against, "value": _clean(result.get("value"))}
        self.hops[slot] = said
        self.log("notes_judged", id=ident, property=prop, said=said)
        return said

    def own_value(self, ident: str, prop: str, k: int | None = None) -> str:
        """A listing's own fact for a property of item k: a key named for it (one whose words are the property's own
        first; the item tail cut and the item's kind words may be left out, P5), the value most of them give."""
        sheet = self.sheets.get(ident) or {}
        facts = next((v for v in sheet.values() if isinstance(v, dict)), {})
        bare, spare = self.bare_prop(k, prop), self.kind_spare(k)
        named = [(str(key), str(v).strip()) for key, v in facts.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)
                 and not re_fullmatch(r"(?i)\s*(?:n/?a|none|not specified|unknown|null|-|)\s*", str(v)) and _names(str(key), bare, spare)]
        exact = [(key, v) for key, v in named if _prop_words(key) == _prop_words(bare)]
        values = [v for _, v in exact or named]
        return max(values, key=values.count).lower() if values else ""

    def redirect_judge(self, ident: str, steps: bool = False) -> None:
        """Seller-note redirects on a candidate (N1, N2; revealed needs only, R1): for each revealed need of its item whose
        property its notes mention, the model judges whether the notes send that property to another listing; when they
        do, the property is judged on that listing (the chain's end value: from listings already read, or reading them when
        steps may be spent)."""
        k = self.item_of(ident)
        if k is None or not self.notes_text(ident):
            return
        for prop, _ in self.revealed_demands(k):
            said = self.hop_judge(ident, prop, k)
            if not said or not said["sends"]:
                continue
            slot = f"{ident}|{prop}"
            info = self.redirects.setdefault(slot, {"value": None, "chain": [], "status": "open", "why": "",
                                                     "target": " ".join(x for x in (f"{said['seller']}'s" if said["seller"] else "", said["kind"]) if x)})
            if info["status"] == "resolved" or (info["status"] == "stuck" and not steps):
                continue
            value, chain, why = self.follow(said["seller"], said["kind"], said["facts"], prop, said["against"], steps, k)
            if value:
                info.update(value=value, chain=chain, status="resolved", why="")
            elif steps or why not in ("no steps", "not read", "not found"):
                info.update(chain=chain, status="stuck", why=why)
            self.log("redirect", id=ident, property=prop, info={k2: v for k2, v in info.items() if k2 != "chain"}, chain=chain)

    def redirect_fails(self, ident: str) -> list[str]:
        """The revealed needs a candidate fails by its seller notes (N2; no model call, no step): a property its notes send
        elsewhere fails unless the value at the end of that chain meets the need."""
        if not self.redirects:
            return []
        k = self.item_of(ident)
        out = []
        for prop, value in self.revealed_demands(k) if k is not None else []:
            info = self.redirects.get(f"{ident}|{prop}")
            if not info:
                continue
            found = info.get("value")
            if found and _reading({"facts": {prop: found}}, prop, value, set())[0] == "yes":
                continue
            where = info.get("target") or "another listing"
            out.append(f"{prop}: {value} (its seller notes send the {prop} to {where}" + (f", whose {prop} is {found}" if found else ", not found among the listings read")
                       + f"; its own {prop} does not count)")
        return out

    def commit_notes(self, target: str) -> None:
        """Before a listing goes into the cart (N1): when the shopper revealed needs for its item, its seller notes are
        read through the tool learned to carry them unless read already (one step) and judged for redirects; a redirect
        whose target is not among the listings read is followed with steps only when no other verified fit of the item
        is free of redirects."""
        k = self.item_of(target)
        if k is None or target not in self.sheets or not self.revealed_demands(k):
            return
        tool = self.notes_tool()
        if tool and tool not in self.read_with.get(target, set()) and not self.notes_of(target) and self.can_spend(1, k):
            args = self.lookup_args(tool, target)
            if args is not None:
                self.code_calls([(tool, args)], "seller notes of the listing to be carted")
        self.redirect_judge(target, False)
        unsure = [s for s, info in self.redirects.items() if s.startswith(target + "|") and info["status"] == "open"]
        if unsure and not [i for i, _ in self.proven(k) if i != target] and self.can_spend(3, k):
            self.redirect_judge(target, True)


class Walk:
    """The cheapest walk (v700c G): what searches teach (page size, depth, ceilings that hold, the category filter) and
    the walk of an item's category under a price ceiling."""

    def walk_state(self) -> None:
        self.search_facts: dict[str, Any] = {"ok": {}, "bad": {}, "shelf": {}, "size": 0, "depth": None, "token": None, "offset": None}
        self.search_seen: dict[str, tuple[list[dict[str, Any]], int | None, Any]] = {}   # a search's exact arguments -> (rows, total, next token)
        self.walks: dict[int, dict[str, Any]] = {}    # item -> what its last cheapest walk covered
        self.tell_later = ""                          # a code note for the model's next turn

    def mode_of(self, args: dict[str, Any]) -> str:
        """The mode switches of a search call (its required or few-valued enum arguments) as one signature."""
        schema = self.schemas.get(self.roles.get("search") or "") or {}
        props, required = schema.get("properties") or {}, set(schema.get("required") or [])
        return _compact({k: v for k, v in sorted(args.items()) if isinstance(props.get(k), dict) and props[k].get("enum")
                         and (k in required or len(props[k]["enum"]) <= 4)})

    def page_arg(self) -> str | None:
        """The search tool's paging argument (a page number or token), from its schema."""
        props = (self.schemas.get(self.roles.get("search") or "") or {}).get("properties") or {}
        pool = [k for k, s in props.items() if isinstance(s, dict) and _paging_key(k) and not s.get("enum")
                and ("integer" in _kinds(s) or "string" in _kinds(s))]
        return sorted(pool, key=lambda k: "page" not in k.lower())[0] if pool else None

    def page_offset(self) -> bool:
        """The search's paging argument counts results to skip (an offset), not pages: learned from a next token that
        stepped by the rows shown, else read from its schema description or the clause of the tool's description that
        names it (G1)."""
        learned = self.search_facts.get("offset")
        if learned is not None:
            return bool(learned)
        key = self.page_arg()
        if not key:
            return False
        name = self.roles.get("search") or ""
        spec = ((self.schemas.get(name) or {}).get("properties") or {}).get(key)
        desc = next((str(t["function"].get("description") or "") for t in self.tools if t["function"].get("name") == name), "")
        clause = " ".join(c for c in re_split(r"[;.]\s*", desc) if re_search(r"(?<![A-Za-z0-9_])" + re_escape(key) + r"(?![A-Za-z0-9_])", c))
        own = str(spec.get("description") or "") if isinstance(spec, dict) else ""
        return re_search(r"(?i)\bskip|\boffset", own + " " + clause) is not None

    def words_key(self, name: str) -> str | None:
        """The search tool's free-text argument for words (as search_args reads it from the tool itself)."""
        args = self.search_args(name, "zzqxw") if name else None
        return next((k for k, v in (args or {}).items() if v == "zzqxw"), None)

    def learn_search(self, args: dict[str, Any], observation: Any) -> None:
        """What a search teaches (G1): the page size (rows on a page while more exist), whether the paging argument is an
        offset (its next token stepped by the rows shown) or a page number (it stepped by one), the visible depth (a
        page asked for by number whose next token stops while matches remain), whether a numeric argument held as a price
        ceiling in this mode (every row priced at or under it, the dearest within four times of it) or broke (a row above
        it), and which text argument filtered the category (every row's label equals it). Its rows are kept by its exact
        arguments, so the walk never sends it again."""
        inner = _unwrap(observation)
        if not isinstance(inner, dict):
            return
        rows = [r for r, home in _id_records(inner) if home is not None]
        total = next((v for k, v in inner.items() if isinstance(v, int) and not isinstance(v, bool) and not _paging_key(k)), None)
        tokens = [k for k in inner if _paging_key(k) and not isinstance(inner[k], (dict, list))]
        token = inner.get(tokens[0]) if tokens else None
        facts = self.search_facts
        if tokens:
            facts["token"] = tokens[0]
        if rows or total is not None:
            self.search_seen[json_dumps(args, sort_keys=True, default=str)] = (rows, total, token)
        name = self.roles.get("search") or ""
        props = (self.schemas.get(name) or {}).get("properties") or {}
        page_arg = self.page_arg()
        given = args.get(page_arg) if page_arg else None
        if isinstance(token, int) and not isinstance(token, bool) and len(rows) > 2:
            step = token - given if isinstance(given, int) and not isinstance(given, bool) else None
            if step is None:
                facts["offset"] = True if token == len(rows) else False if token == 2 else facts["offset"]
            else:
                facts["offset"] = True if step == len(rows) else False if step == 1 else facts["offset"]
        page = 1 if given is None else given
        if rows and (token is not None or (total is not None and total > len(rows))):
            facts["size"] = max(facts["size"], len(rows))
        if (rows and token is None and not self.page_offset() and isinstance(page, int) and page >= 2 and total is not None
                and facts["size"] and total > page * facts["size"]):
            facts["depth"] = page if facts["depth"] is None else min(facts["depth"], page)
        prices = [self.price_of(r) for r in rows]
        priced = bool(rows) and all(p is not None for p in prices)
        mode = self.mode_of(args)
        modes = _parse_json_object(mode) or {}
        words = self.words_key(name)
        for key, value in args.items():
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            if _paging_key(key) or key in modes:
                continue
            slot = f"{mode}|{key}"
            if _num(value) and not spec.get("enum") and value > 0 and priced:
                if any(p > float(value) + 1e-9 for p in prices):
                    facts["bad"][slot] = facts["bad"].get(slot, 0) + 1
                elif max(prices) >= 0.25 * float(value):
                    facts["ok"][slot] = facts["ok"].get(slot, 0) + 1
            elif isinstance(value, str) and value.strip() and key != words and rows:
                if {self.shelf_of(r).lower() for r in rows} == {value.strip().lower()}:
                    facts["shelf"][slot] = facts["shelf"].get(slot, 0) + 1

    def visible_rows(self) -> int | None:
        """How many rows of one search can be seen at most: the page size times the visible depth (learned, else the
        paging argument's maximum in the schema); for an offset-style paging argument its maximum plus one page; None
        while unknown."""
        size, depth = self.search_facts["size"], self.search_facts["depth"]
        spec = ((self.schemas.get(self.roles.get("search") or "") or {}).get("properties") or {}).get(self.page_arg() or "")
        top = int(spec["maximum"]) if isinstance(spec, dict) and _num(spec.get("maximum")) and spec["maximum"] >= 0 else None
        if self.page_offset():
            return top + size if size and top is not None else None
        if depth is None and top is not None and top >= 1:
            depth = top
        return size * depth if size and depth else None

    def clause_modes(self, key: str) -> dict[str, Any] | None:
        """The required mode values that go with a search argument, read from the clause of the tool's description that
        names the argument (one value of each mode switch named there); {} when no mode is required; None when unsure."""
        name = self.roles.get("search") or ""
        schema = self.schemas.get(name) or {}
        props = schema.get("properties") or {}
        desc = next((str(t["function"].get("description") or "") for t in self.tools if t["function"].get("name") == name), "")
        clause = next((c for c in re_split(r"[;.]\s*", desc) if re_search(r"(?<![A-Za-z0-9_])" + re_escape(key) + r"(?![A-Za-z0-9_])", c)), "")
        out: dict[str, Any] = {}
        for mode in schema.get("required") or []:
            spec = props.get(mode) if isinstance(props.get(mode), dict) else {}
            if not spec.get("enum"):
                continue
            named = [v for v in spec["enum"] if re_search(r"(?i)(?<![a-z0-9_])" + re_escape(str(v)) + r"(?![a-z0-9_])", clause)]
            if len(named) != 1:
                return None
            out[mode] = named[0]
        return out

    def walk_config(self, label: str) -> tuple[dict[str, Any], str] | None:
        """How to list one category under a price ceiling (G1): the mode and text argument that filtered the category in
        a search seen (every row's label equal to it; a mode where a ceiling held first, then one where none broke, then
        the most seen), else an enum argument whose values hold the label, with the mode values its description clause
        names; and the numeric argument that held as a price ceiling in that mode, else
        the only numeric argument not seen to break there. None when the store has shown no way."""
        name = self.roles.get("search")
        schema = self.schemas.get(name or "") or {}
        props = schema.get("properties") or {}
        facts = self.search_facts
        base: dict[str, Any] | None = None

        def held(mode: str) -> tuple[int, int]:
            """(a numeric argument held as a ceiling in this mode, none broke there)"""
            ok = [s for s in facts["ok"] if s.rpartition("|")[0] == mode and not facts["bad"].get(s)]
            return (1 if ok else 0, 0 if any(s.rpartition("|")[0] == mode for s in facts["bad"]) and not ok else 1)
        for slot in sorted(facts["shelf"], key=lambda s: (held(s.rpartition("|")[0]), facts["shelf"][s]), reverse=True):
            mode, _, key = slot.rpartition("|")
            if key in props:
                spec = props[key] if isinstance(props[key], dict) else {}
                spelled = next((v for v in spec.get("enum") or [] if isinstance(v, str) and v.strip().lower() == label.lower()), label)
                base = dict(_parse_json_object(mode) or {}, **{key: spelled})
                break
        if base is None:
            for key, spec in props.items():
                if isinstance(spec, dict) and spec.get("enum") and not _paging_key(key):
                    spelled = next((v for v in spec["enum"] if isinstance(v, str) and v.strip().lower() == label.lower()), None)
                    modes = self.clause_modes(key) if spelled is not None else None
                    if modes is not None:
                        base = dict(modes, **{key: spelled})
                        break
        if base is None:
            return None
        mode = self.mode_of(base)
        numeric = [k for k, s in props.items() if isinstance(s, dict) and ("integer" in _kinds(s) or "number" in _kinds(s))
                   and not s.get("enum") and not _paging_key(k)]
        good = [k for k in numeric if facts["ok"].get(f"{mode}|{k}") and not facts["bad"].get(f"{mode}|{k}")]
        fresh = [k for k in numeric if not facts["bad"].get(f"{mode}|{k}")]
        key = good[0] if good else (fresh[0] if len(fresh) == 1 else None)
        if key is None:
            return None
        checked, problems = _check(base, schema, "args")
        return (checked, key) if not problems else None

    def walk_call(self, args: dict[str, Any], why: str = "cheapest walk: the category under a price ceiling") -> tuple[list[dict[str, Any]], int | None, Any, int] | None:
        """One search for the walk: its rows, its total, its next token and the steps it took (0 when the same search was
        seen before: its kept rows are used, G1); None when the call failed."""
        key = json_dumps(args, sort_keys=True, default=str)
        if key in self.search_seen:
            rows, total, token = self.search_seen[key]
            return rows, total, token, 0
        before = len(self.records)
        self.code_calls([(self.roles.get("search"), args)], why)
        if len(self.records) == before:
            return None
        self.code_spent["walks"] += 1
        rows, total, token = self.search_seen.get(key) or ([], None, None)
        return rows, total, token, 1

    def walk_values(self, k: int) -> list[str]:
        """Item k's required values that a listing can carry as words (no bound, no exclusion)."""
        return [v for _, v in self.demands(k) if _bound(v) is None and not re_match(r"(?:not|no|without)\s", v)]

    def walk_due(self, k: int) -> bool:
        """A cheapest walk for item k is worth running (G2): none ran yet, or since the last one its category label
        changed, new required values make a word search useful, or its cheapest verified fit is dearer than the price
        the last walk started from (the band above it was never listed)."""
        last = self.walks.get(k)
        if not last:
            return True
        fits = self.proven(k)
        start = fits[0][1] if fits and fits[0][1] is not None else None
        return (self.item_shelf(k) != last["label"] or bool(set(self.walk_values(k)) - last["values"])
                or (start is not None and start > last["start"] + 1e-9))

    def value_search(self, k: int, values: list[str], pages: int) -> tuple[int, list[str]]:
        """One word search by code for item k's required values (those without figures) and its kind's words, cut to the
        words argument's length (G2), and up to `pages` further pages while all its matches fit the visible pages: where
        the store matches property values by words, the rows it returns carry the values (carries). None when a word
        search holding those values was already made. Returns (the steps spent, the values searched)."""
        search = self.roles.get("search")
        words = [v for v in values if not re_search(r"\d", v)]
        if not search or not words or any(all(_stated(v, text) for v in words) for text, _ in self.search_log):
            return 0, []
        key = self.words_key(search)
        spec = ((self.schemas.get(search) or {}).get("properties") or {}).get(key or "")
        limit = int(spec["maxLength"]) if isinstance(spec, dict) and _num(spec.get("maxLength")) else 200
        seen: set[str] = set()
        phrase: list[str] = []
        for word in " ".join(words + [str(self.item_list()[k]["product"] or "")]).split():
            if word.lower() not in seen and len(" ".join(phrase + [word])) <= limit:
                seen.add(word.lower())
                phrase.append(word)
        args = self.search_args(search, " ".join(phrase)) if phrase else None
        if args is None or not self.can_spend(2, k):
            return 0, []
        why = "cheapest walk: a word search for the required values"
        got = self.walk_call(args, why)
        if got is None:
            return 0, []
        rows, total, token, spent = got
        page_arg, visible = self.page_arg(), self.visible_rows()
        while (token is not None and page_arg and pages > 0 and total is not None and visible is not None and total <= visible
               and self.can_spend(2, k)):
            got = self.walk_call(dict(args, **{page_arg: token}), why)
            if got is None:
                break
            spent += got[3]
            pages -= 1
            token = got[2]
        return spent, words

    def carrier_floor(self, k: int, label: str, values: list[str]) -> float | None:
        """The price of the cheapest listing seen on item k's category that carries every required value (carries), in
        stock and within the budget: the walk never lowers its ceiling below it (G2)."""
        if not values:
            return None
        prices = [self.price_of(view) for ident, view in self.flat.items() if self.shelf_of(view) == label
                  and self.listing_stock(ident) is not False and self.affordable(view, k) and self.carries(k, ident) >= len(values)]
        prices = [p for p in prices if p is not None]
        return min(prices) if prices else None

    def ceiling_walk(self, k: int) -> str:
        """The cheapest walk for item k (G2), within walk_cap's steps: one word search for its required values (value
        carriers), then its category under the ceiling learned to hold, from the price of its cheapest verified fit (else
        its share of the budget), lowered while more rows match than the search can show (to the price that would leave
        four fifths of the visible count, read from the page's prices as a share of the total; at most by half each
        time, never below the cheapest row seen that carries every required value); once they fit, the further pages
        are read; then the cheapest unread rows carrying the required values are opened (steps kept for that from the
        start). A way whose first page shows no row, a row of another label or a row above the ceiling does not list the
        category: it is forgotten and the next way is tried once. A search seen before takes no step. Stops where the
        finishing reserve begins. Returns a summary for the model ('' when no walk was possible)."""
        label = self.item_shelf(k)
        if not label or not self.price_key() or self.walk_config(label) is None:
            return ""
        cap = self.walk_cap(k)
        if cap < 2:
            return ""
        values = self.walk_values(k)
        spent, searched = self.value_search(k, values, 2 if cap >= 10 else 0) if cap >= 4 else (0, [])
        fits = self.proven(k)
        start = fits[0][1] if fits and fits[0][1] is not None else None
        if start is None and _num(self.budget_now):
            start = float(self.budget_now) / max(1, self.item_list()[k]["quantity"])
        floor = self.carrier_floor(k, label, values)
        keep = min(3, max(1, (cap - spent) // 2))         # (steps kept for opening rows)
        page_arg = self.page_arg()
        searches = pages = 0
        complete, upto = False, None
        tried: list[Any] = []
        for _ in range(2 if start is not None and start > 0 else 0):   # (a ceiling that broke is learned: the next way is tried once)
            config = self.walk_config(label)
            if config is None or config in tried:
                break
            tried.append(config)
            base, key = config
            spec = ((self.schemas.get(self.roles.get("search") or "") or {}).get("properties") or {}).get(key) or {}
            whole = "number" not in _kinds(spec)
            ceiling: Any = int(start) if whole else start
            broke, first = False, True
            while searches < WALK_SEARCHES and spent < cap - keep and self.can_spend(2, k):
                args = dict(base, **{key: ceiling})
                got = self.walk_call(args)
                if got is None:
                    break
                searches += 1
                rows, total, token, fresh = got
                spent += fresh
                prices = [p for p in (self.price_of(r) for r in rows) if p is not None]
                mode = self.mode_of(base)
                if any(p > float(ceiling) + 1e-9 for p in prices) or any(self.shelf_of(r) not in ("", label) for r in rows) or (first and not rows):
                    broke = True                           # (this way does not list the category under a ceiling: forgotten)
                    self.search_facts["bad"][f"{mode}|{key}"] = self.search_facts["bad"].get(f"{mode}|{key}", 0) + 1
                    for slot in [s for s in self.search_facts["shelf"] if s.rpartition("|")[0] == mode]:
                        self.search_facts["shelf"].pop(slot)
                    break
                first = False
                upto = ceiling
                if total is None or total <= len(rows):
                    complete = total is not None
                    break
                visible = self.visible_rows()
                if visible is None:                        # (depth unknown: as many pages as the walk may read)
                    visible = (self.search_facts["size"] or len(rows)) * (WALK_PAGES + 1)
                if total <= visible:
                    while token is not None and page_arg and pages < WALK_PAGES and spent < cap - keep and self.can_spend(2, k):
                        got = self.walk_call(dict(args, **{page_arg: token}))
                        if got is None:
                            break
                        pages += 1
                        spent += got[3]
                        token = got[2]
                    complete = token is None
                    break
                if not prices:
                    break
                ranked = sorted(prices)                    # (rows come in the store's own order: a sample of the band's prices)
                aim = ranked[max(0, min(len(ranked) - 1, int(0.8 * len(ranked) * visible / total) - 1))]   # (aim under the visible count)
                lower = max(aim if aim < float(ceiling) else (ranked[0] + float(ceiling)) / 2, float(ceiling) / 2, floor or 0.0)
                lower = int(lower) if whole else round(lower, 2)
                if lower >= ceiling:
                    break
                ceiling = lower
            if not broke:
                break
        if upto is None and not searched:
            return ""
        self.walks[k] = {"label": label, "upto": upto, "complete": complete, "searches": searches, "pages": pages,
                         "start": start if start is not None else float("inf"), "values": frozenset(values)}
        reads = self.walk_reads(k, max(0, cap - spent))
        fits = self.proven(k)
        shown = ", ".join(f"{i} ({p:g})" if p is not None else i for i, p in fits[:3])
        self.log("cheapest_walk", item=k, label=label, upto=upto, complete=complete, searches=searches, pages=pages, reads=reads, fits=fits[:3], cap=cap, spent=spent, searched=searched, floor=floor)
        parts = [f"a word search for {', '.join(searched)} marked the listings that carry it"] if searched else []
        if upto is not None:
            parts.append(f"'{label}' was listed under a price limit of {upto:g}"
                         + (f" (every match up to {upto:g} seen)" if complete else f" (not every match up to {upto:g} could be seen)"))
        parts.append(f"{reads} of its cheapest unread in-stock listings" + (" that carry the required values" if values else "") + " were opened")
        return f"[cheapest walk by the code{self.of_item(k)}] " + "; ".join(parts) + "; verified fits by price now: " + (shown or "none") + "."

    def walk_reads(self, k: int, room: int) -> int:
        """Open item k's cheapest unread rows of its category (in stock, within the budget), at most `room` of them: first
        the rows cheaper than its best verified fit, then the next ones until two backups are verified. When the item has
        required values and some such row carries one, only rows that carry one are opened (more values first, then
        the cheaper); when none does, two rows at most (WALK_READS at most, never into the finishing reserve)."""
        details = self.roles.get("details")
        label = (self.walks.get(k) or {}).get("label") or self.item_shelf(k)
        if details not in self.lookup_tools() or not label:
            return 0
        values = self.walk_values(k)
        room = min(room, WALK_READS)
        reads = loose = 0
        while reads < room and self.can_spend(2, k):
            fits = self.proven(k)
            best = fits[0][1] if fits and fits[0][1] is not None else float("inf")
            pool = []
            for ident, row in self.rows.items():
                view = self.flat.get(ident) or row
                if ident in self.sheets or ident in self.dead_ids or self.listing_stock(ident) is False or not self.affordable(view, k):
                    continue
                price = self.price_of(view)
                if price is not None and self.shelf_of(view) == label:
                    pool.append((price, ident, self.carries(k, ident) if values else 0))
            carriers = [x for x in pool if x[2] >= 1]
            if values and carriers:
                pool = carriers                            # (rows that carry a required value only)
            elif values:
                pool = pool if loose < 2 else []           # (none carries one: two plain rows at most)
            pool.sort(key=lambda x: (-x[2], x[0], x[1]))
            confirm = [i for p, i, _ in pool if p < best]
            backups = [i for p, i, _ in pool if p >= best][: max(0, 3 - len(fits))] if fits else []
            take = (confirm or backups)[: max(0, min(3, room - reads, self.steps_left() - self.finish_reserve(k) - 1))]
            if values and not carriers:
                take = take[: max(0, 2 - loose)]
                loose += len(take)
            calls = [(details, self.lookup_args(details, i)) for i in take]
            calls = [(t, a) for t, a in calls if a is not None]
            if not calls:
                break
            self.code_calls(calls, "cheapest walk: details of the cheapest unread listings")
            self.code_spent["walks"] += len(calls)
            reads += len(calls)
        return reads

    def carries(self, k: int, ident: str) -> int:
        """How many of item k's required values a row carries: written in its own short texts, or the row came back from
        a word search whose words hold the value (a store that matches property values by words)."""
        values = self.walk_values(k)
        if not values:
            return 0
        text = " ".join(str(v) for v in (self.flat.get(ident) or self.rows.get(ident) or {}).values() if isinstance(v, str))
        found = [words for words, ids in self.search_log if ident in ids]
        return sum(1 for v in values if _stated(v, text) or any(_stated(v, words) for words in found))

    def walk_gate(self, target: str) -> tuple[str, str]:
        """The first cart add of an item under a cheapest rule (and later ones when a walk is due again: walk_due) (G2,
        G3): the walk runs first; when it finds a verified fit cheaper than the listing being carted, the add is held
        once and the model is told the cheapest fit and its backups. Returns (the hold text or '', the walk's summary)."""
        if self.plan.get("priority") != "cheapest":
            return "", ""
        k = self.item_of(target)
        if k is None or not self.walk_due(k) or not self.can_spend(3, k):
            return "", ""
        summary = self.ceiling_walk(k)
        fits = self.proven(k)
        price = self.latest_price(target)
        cheaper = [(i, p) for i, p in fits if i != target and p is not None and price is not None and p < price - 1e-9]
        if not summary or not cheaper:
            return "", summary
        best, low = cheaper[0]
        backups = ", ".join(f"{i} ({p:g})" if p is not None else i for i, p in [f for f in fits if f[0] != best][:2])
        return (summary + f" The cheapest verified fit{self.of_item(k)} is {best} ({low:g}), cheaper than {target} ({price:g})"
                + (f"; next fits: {backups}" if backups else "") + ". Put that one in the cart instead; if you are certain about yours, send the same call again."), summary


class Ledger:
    """The products a request asks for and their requirements (v700b M), and two kinds the store sells as one joined
    category (v700b J)."""

    def ledger_state(self) -> None:
        self.plan: dict[str, Any] = {}
        self.roles: dict[str, str] = {}
        self.finish_args: dict[str, dict[str, Any]] = {}
        self.items: list[dict[str, Any]] = []         # product, quantity, stated, revealed, dropped, free, current, hints, asked
        self.stated, self.revealed, self.free, self.dropped = [], [], [], []
        self.current: list[str] | None = None
        self.budget_now = self.budget_hint = self.shopper_budget = None   # the budget; a cap read by code (R6); one the shopper announced (R2)
        self.ledger_version = 0
        self.setup_failed, self.setup_tries, self.setup_answered = False, 0, False
        self.merge_checked: set[str] = set()
        self.owner_hint: dict[str, int] = {}          # a line the code carted for an item, when its label tells no owner
        self.search_log: list[tuple[str, list[str]]] = []   # (a search's words, the listings it returned): label provenance
        self.fits_shown = ""

    # ---- v700b M: several products per request -----------------------------------------------------------------

    def new_item(self, product: Any, quantity: Any, stated: list[str]) -> dict[str, Any]:
        if isinstance(quantity, str) and re_fullmatch(r"\s*\d+\s*", quantity):
            quantity = int(quantity)
        quantity = int(quantity) if _num(quantity) and float(quantity).is_integer() and quantity >= 1 else 1
        return {"product": str(product or "").strip(), "quantity": quantity, "stated": list(dict.fromkeys(stated)), "revealed": [],
                "dropped": [], "free": [], "current": None, "hints": [], "asked": []}

    def copy_item(self, item: dict[str, Any]) -> dict[str, Any]:
        return {key: (list(value) if isinstance(value, list) else value) for key, value in item.items()}

    def virtual_item(self) -> dict[str, Any]:
        """The one item of an episode whose request was never read into items (the flat lists and the plan)."""
        item = self.new_item(self.plan.get("product"), self.plan.get("quantity"), [r for r in self.stated if r not in self.dropped])
        item.update(revealed=[r for r in self.revealed if r not in self.dropped], dropped=list(self.dropped), free=list(self.free),
                    current=self.current, hints=list(self.plan.get("hints") or []))
        return item

    def item_list(self) -> list[dict[str, Any]]:
        return self.items if self.items else [self.virtual_item()]

    def ensure_items(self) -> None:
        if not self.items:
            self.items = [self.virtual_item()]

    def set_items(self, plan: dict[str, Any]) -> None:
        """The products the request asks for, from the reading's item list (M1): one entry per different product with its
        quantity and stated requirements; a reading without one (a text plan, an older reply shape) gives one item from
        its product, quantity and requirements. A hint goes to the item it names, else to every item."""
        items = []
        for entry in plan.get("items") if isinstance(plan.get("items"), list) else []:
            if not isinstance(entry, dict):
                continue
            stated = [str(r) for r in entry.get("requirements") or [] if isinstance(r, (str, int, float)) and str(r).strip()]
            if str(entry.get("product") or "").strip() or stated:
                items.append(self.new_item(entry.get("product"), entry.get("quantity"), stated))
        if not items:
            stated = [str(r) for r in plan.get("requirements") or [] if isinstance(r, (str, int, float)) and str(r).strip()]
            items = [self.new_item(plan.get("product"), plan.get("quantity"), stated)]
        for hint in plan.get("hints") or []:
            spot = self.item_index(hint.get("item") if isinstance(hint, dict) else None, len(items))
            for k in ([spot] if spot is not None else range(len(items))):
                items[k]["hints"].append(hint)
        self.items = items
        for entry in plan.get("references") if isinstance(plan.get("references"), list) else []:
            self.ref_anchor(self.ref_add(entry, None, "stated"), "stated")   # (P1: a stated requirement given by a pointer)
        self.queue, self.planned, self.probes, self.reask, self.merge_checked = {}, {}, {}, [], set()
        self.not_choice, self.owner_hint = {}, {}
        self.refresh_plan()

    def refresh_plan(self) -> None:
        """The plan's product and quantity for the one-item paths, and the flat requirement lists."""
        if self.items:
            self.plan["product"] = self.items[0]["product"] if len(self.items) == 1 else " + ".join(it["product"] for it in self.items)
            self.plan["quantity"] = self.items[0]["quantity"]
        self.sync_flat()

    def sync_flat(self) -> None:
        """The flat requirement lists (unions over the items) that the trace and one-item code read."""
        if not self.items:
            return

        def union(key: str) -> list[str]:
            return list(dict.fromkeys(r for item in self.items for r in item[key]))
        self.stated, self.revealed, self.dropped, self.free = union("stated"), union("revealed"), union("dropped"), union("free")
        if all(item["current"] is None for item in self.items):
            self.current = None
        else:
            self.current = list(dict.fromkeys(r for k in range(len(self.items)) for r in self.item_reqs(k)))
        self.kb_cache = {}

    def carry_items(self, old: list[dict[str, Any]]) -> None:
        """What the shopper said under an earlier reading (needs, drops, 'don't mind', questions asked) goes to the new
        reading's item of the same kind (by product words; else the same place; else the first)."""
        n = len(self.items)
        for index, item in enumerate(old):
            if not (item["revealed"] or item["dropped"] or item["free"] or item["asked"]):
                continue
            stems = set(_item_stems(item["product"]))
            scores = [(len(stems & set(self.item_stems(k))), -k) for k in range(n)]
            best = max(scores) if scores else (0, 0)
            k = -best[1] if best[0] > 0 else (index if index < n else 0)
            for key in ("revealed", "free", "asked"):
                self.items[k][key] += [r for r in item[key] if r not in self.items[k][key]]
            for drop in item["dropped"]:
                self.drop_need(k, drop)
        self.sync_flat()

    def item_k(self, k: int | None) -> int | None:
        """An item's index as given (checked), or the one item's when none is given."""
        n = len(self.item_list())
        if k is not None:
            return k if isinstance(k, int) and 0 <= k < n else None
        return 0 if n == 1 else None

    def item_index(self, value: Any, n: int | None = None) -> int | None:
        """The item a reply names: its number (1-based, also inside 'item 2'), else the one item whose kind it names."""
        n = len(self.item_list()) if n is None else n
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)) and float(value).is_integer() and 1 <= int(value) <= n:
            return int(value) - 1
        if isinstance(value, str):
            text = value.strip()
            hit = re_search(r"\d+", text)
            if hit and len(text) <= 12 and 1 <= int(hit.group()) <= n:
                return int(hit.group()) - 1
            stems = set(_tokens(text))
            named = [k for k in range(min(n, len(self.items))) if self.head(k) and self.head(k) in stems]
            if len(named) == 1:
                return named[0]
        return None

    def item_stems(self, k: int) -> list[str]:
        items = self.item_list()
        return _item_stems(items[k]["product"]) if 0 <= k < len(items) else []

    def head(self, k: int) -> str:
        """The head word of an item's kind (the last content word of its phrase: 'silver charger' -> charger)."""
        stems = self.item_stems(k)
        return stems[-1] if stems else ""

    def item_name(self, k: int | None) -> str:
        items = self.item_list()
        if k is None or not (0 <= k < len(items)):
            return "item"
        return items[k]["product"] or self.item_shelf(k) or f"item {k + 1}"

    def of_item(self, k: int | None) -> str:
        return "" if len(self.item_list()) <= 1 or k is None else f" (item {k + 1}, {self.item_name(k)})"

    def items_text(self) -> str:
        return "\n".join(f"{k + 1}) {item['product'] or 'the requested product'} (quantity {item['quantity']})" for k, item in enumerate(self.item_list()))

    def item_reqs(self, k: int) -> list[str]:
        """Item k's requirements now: the listener's latest full list when it gave one, plus every stated or revealed
        requirement whose property it left out (a 'don't mind' or a confused reply frees nothing the request states,
        Q4); else the stated and the revealed ones (drops have taken theirs out)."""
        items = self.item_list()
        if not (0 <= k < len(items)):
            return []
        item = items[k]
        if item["current"] is None:
            reqs = item["stated"] + item["revealed"]
        else:
            have = {_prop_words(self.bare_req(k, r)) for r in item["current"]}
            reqs = list(item["current"]) + [r for r in item["stated"] + item["revealed"] if _prop_words(self.bare_req(k, r)) not in have]
        return list(dict.fromkeys(self.ref_form(k, r) for r in reqs if str(r).strip()))

    def item_ledger(self, k: int) -> str:
        return self.requirement_line(k, "no stated requirement", [])

    def states(self, k: int | None, text: Any) -> bool:
        """The request itself states a requirement on this property of item k."""
        words = _prop_words(text)
        items = self.item_list()
        if not words or k is None or not (0 <= k < len(items)):
            return False
        for requirement in items[k]["stated"]:
            have = _prop_words(requirement)
            if have and (have <= words or words <= have):
                return True
        return False

    def drop_need(self, k: int, text: str) -> None:
        """Take a requirement the shopper let go of out of item k's lists (by its text, or by its property's words)."""
        item = self.items[k]
        words = _prop_words(self.bare_req(k, text))

        def gone(r: str) -> bool:
            return r == text or (bool(words) and _prop_words(self.bare_req(k, r)) == words)
        for key in ("stated", "revealed"):
            item[key] = [r for r in item[key] if not gone(r)]
        if item["current"] is not None:
            item["current"] = [r for r in item["current"] if not gone(r)]
        if text not in item["dropped"]:
            item["dropped"].append(text)

    def spare(self, k: int | None) -> set[str]:
        """The item's own kind words (the store's rule may leave them out of a fact label)."""
        items = self.item_list()
        product = items[k]["product"] if k is not None and 0 <= k < len(items) else self.plan.get("product")
        return {_one(w) for w in _words(product or "", False)}

    def quantity_of(self, ident: Any = None, k: int | None = None) -> int:
        """The quantity of the item a listing belongs to (1 when it belongs to no known item)."""
        items = self.item_list()
        if k is None:
            k = 0 if len(items) == 1 else (self.item_of(ident) if isinstance(ident, str) and ident else None)
        if k is not None and 0 <= k < len(items):
            return items[k]["quantity"]
        return 1

    def item_shelf(self, k: int | None) -> str:
        """Item k's category label: with one item the base's top shelf; with several the label the one-to-one pairing of
        items and labels gives it (item_labels); '' when it has none (M3)."""
        items = self.item_list()
        if len(items) <= 1:
            return self.top_shelf()
        if k is None or not (0 <= k < len(items)):
            return ""
        return self.item_labels()[1][k] or ""

    def label_pool(self) -> dict[str, dict[str, Any]]:
        """Each category label seen on listings: how many listings carry it (seen, opened), the words of each one's short
        texts (title, labels, seller) and the fact names of each opened one."""
        if "label_pool" in self.kb_cache:
            return self.kb_cache["label_pool"]
        pool: dict[str, dict[str, Any]] = {}
        aside = self.pointer_ids() | self.pointer_rows
        for ident, view in self.flat.items():
            label = self.shelf_of(view)
            if not label or (ident in aside and not self.kind_claimed(label)):
                continue                                   # (P4: a pointer chain's listings and rows are no item's own)
            entry = pool.setdefault(label, {"seen": 0, "opened": 0, "texts": [], "keys": []})
            entry["seen"] += 1
            entry["texts"].append(set(_tokens(" ".join(str(v) for v in view.values() if isinstance(v, str) and len(v) <= 300))))
            if ident in self.sheets:
                entry["opened"] += 1
                facts = next((v for v in self.sheets[ident].values() if isinstance(v, dict)), {})
                entry["keys"].append({_prop_words(key) for key in facts})
        self.kb_cache["label_pool"] = pool
        return pool

    def item_labels(self) -> tuple[dict[str, list[int]], list[str | None]]:
        """Which requested item each category label seen on listings belongs to (M3), one label per item and one item per
        label. Each (item, label) pair is scored by what the store shows, never by a word list:
        - the label's words naming the item's kind (its head word counts double);
        - the share of the label's rows among the rows of the searches whose words name that item only (provenance);
        - how much more often the label's listings carry the item's own kind words in their short texts (titles) than
          any other label's listings do;
        - how much more often its opened listings carry a fact named like a requirement only that item states.
        The pairing with the highest total wins (then more opened, then more seen listings). An item left without a label
        takes the only label left (elimination), or shares the label its kind's words name when another item holds it
        (two items of one category). Returns (label -> its items, item -> its label or None)."""
        if "item_labels" in self.kb_cache:
            return self.kb_cache["item_labels"]
        items = self.item_list()
        n = len(items)
        pool = self.label_pool()
        labels = sorted(pool)

        def only(sets: list[set[Any]], k: int) -> set[Any]:
            return sets[k] - set().union(*[sets[j] for j in range(n) if j != k])
        stems = [set(self.item_stems(k)) for k in range(n)]
        mine = [only(stems, k) or stems[k] for k in range(n)]
        values = [{w for r in items[k]["stated"] if not re_search(r"\d", str(r).partition(":")[2]) for w in _kind_stems(str(r).partition(":")[2])} for k in range(n)]
        values = [only(values, k) for k in range(n)]
        props = [{p for p in (_prop_words(r) for r in items[k]["stated"] if ":" in str(r)) if p} for k in range(n)]
        props = [only(props, k) for k in range(n)]
        votes: list[dict[str, int]] = [{} for _ in range(n)]
        for text, ids in self.search_log:
            said = set(_tokens(text))
            named = [k for k in range(n) if mine[k] & said or values[k] & said]
            if len(named) == 1:                           # (a search naming two items votes for neither)
                for ident in ids:
                    label = self.shelf_of(self.flat.get(ident) or {})
                    if label:
                        votes[named[0]][label] = votes[named[0]].get(label, 0) + 1

        def lead(table: dict[str, float], label: str) -> float:
            return max(0.0, table[label] - max([table[x] for x in labels if x != label] or [0.0]))
        fit: list[dict[str, float]] = []
        words: list[dict[str, int]] = []
        for k in range(n):
            head = self.head(k)
            text = {}
            keys = {}
            for label in labels:
                entry = pool[label]
                text[label] = (sum(sum(1 for t in entry["texts"] if w in t) for w in mine[k]) / (len(mine[k]) * max(1, entry["seen"]))) if mine[k] else 0.0
                keys[label] = (sum(1 for have in entry["keys"] if any(p <= key for p in props[k] for key in have)) / entry["opened"]) if props[k] and entry["opened"] else 0.0
            total = sum(votes[k].values())
            row: dict[str, float] = {}
            named: dict[str, int] = {}
            for label in labels:
                have = set(_item_stems(label))
                named[label] = len(stems[k] & have) + (1 if head and head in have else 0)
                score = 4.0 * named[label] + (2.0 * votes[k].get(label, 0) / total if total else 0.0) + 2.0 * lead(text, label) + lead(keys, label)
                if score >= 0.15:
                    row[label] = score
            fit.append(row)
            words.append(named)
        options = [sorted(fit[k], key=lambda label, k=k: -fit[k][label])[:6] for k in range(n)]
        best: list[Any] = [(-1.0, 0, 0), [None] * n]

        def walk(k: int, used: tuple[str, ...], total: float, opened: int, seen: int, picks: list[str | None]) -> None:
            if k == n:
                key = (round(total, 6), opened, seen)
                if key > best[0]:
                    best[0], best[1] = key, list(picks)
                return
            for label in options[k]:
                if label not in used:
                    walk(k + 1, used + (label,), total + fit[k][label], opened + pool[label]["opened"], seen + pool[label]["seen"], picks + [label])
            walk(k + 1, used, total, opened, seen, picks + [None])
        walk(0, (), 0.0, 0, 0, [])
        shelf: list[str | None] = best[1]
        for k in range(n):
            named_labels = [label for label in labels if words[k][label] > 0]
            if shelf[k] is None and named_labels:         # (two items of one category: they share its label)
                shelf[k] = max(named_labels, key=lambda l, k=k: (words[k][l], pool[l]["opened"], pool[l]["seen"]))
        free = [label for label in labels if label not in shelf]
        empty = [k for k in range(n) if shelf[k] is None]
        if len(empty) == 1 and len(free) == 1:
            shelf[empty[0]] = free[0]                     # (elimination: the only item and the only label left)
        owners: dict[str, list[int]] = {}
        for k, label in enumerate(shelf):
            if label:
                owners.setdefault(label, []).append(k)
        self.kb_cache["item_labels"] = (owners, shelf)
        return owners, shelf

    def best_item(self, record: Any, ks: list[int]) -> int | None:
        """Among items ks, the one whose kind words a listing's short texts (title, labels) carry most, then (two items
        of one kind) the one whose requirements its own opened facts meet more; None on a tie."""
        text = " ".join(str(v) for v in (record or {}).values() if isinstance(v, str) and len(v) <= 300) if isinstance(record, dict) else ""
        have = set(_tokens(text))
        ident = _rid(record) if isinstance(record, dict) else None
        sheet = self.sheets.get(ident) if ident else None
        scores = []
        for k in ks:
            head = self.head(k)
            fits = 0
            if sheet is not None:
                readings = [_reading(sheet, prop, value, self.spare(k))[0] for prop, value in self.demands(k)]
                fits = readings.count("yes") - readings.count("no")
            scores.append((len(set(self.item_stems(k)) & have) + (1 if head and head in have else 0), fits, k))
        scores.sort(key=lambda s: (-s[0], -s[1]))
        if not scores or (scores[0][0] <= 0 and scores[0][1] <= 0) or (len(scores) > 1 and scores[1][:2] == scores[0][:2]):
            return None
        return scores[0][2]

    def item_of(self, ident: Any) -> int | None:
        """The requested item a listing belongs to (M3): the one item; else the item its category label is paired with
        (item_labels; two items sharing a label: by its title's words); a label no item holds goes to the one item
        without a label (by elimination); a listing without a label by its title's words, or to the item the code carted
        it for; None when it belongs to none (or it cannot be told)."""
        items = self.item_list()
        if len(items) <= 1:
            return 0
        if not isinstance(ident, str) or not ident:
            return None
        key = ("item_of", ident)
        if key in self.kb_cache:
            return self.kb_cache[key]
        view = self.flat.get(ident) or self.rows.get(ident) or self.sheets.get(ident) or {}
        label = self.shelf_of(view)
        found = None
        if label:
            claims = self.item_labels()[0].get(label, [])
            if len(claims) == 1:
                found = claims[0]
            elif claims:
                found = self.best_item(view, claims)
            else:
                unnamed = [k for k in range(len(items)) if not self.item_shelf(k)]
                found = unnamed[0] if len(unnamed) == 1 else self.best_item(view, unnamed) if unnamed else None
        else:
            found = self.best_item(view, list(range(len(items))))
        if found is None and 0 <= self.owner_hint.get(ident, -1) < len(items):
            found = self.owner_hint[ident]
        self.kb_cache[key] = found
        return found

    def own_sheets(self, k: int | None) -> list[str]:
        """The opened listings of item k."""
        if len(self.item_list()) <= 1:
            pointers, top = self.pointer_ids(), self.top_shelf()
            return [i for i in self.sheets if i not in pointers or (top and self.shelf_of(self.flat.get(i) or self.sheets[i]) == top)]
        return [i for i in self.sheets if self.item_of(i) == k] if k is not None else []

    def lines_of(self, k: int | None) -> list[str]:
        """The cart lines of item k."""
        if len(self.item_list()) <= 1:
            return list(self.cart_ids)
        return [i for i in self.cart_ids if self.item_of(i) == k] if k is not None else []

    def item_for_prop(self, text: Any) -> int | None:
        """The item whose own opened listings carry a fact named like this property (store-learned), when one does."""
        items = self.item_list()
        if len(items) <= 1:
            return 0
        words = _prop_words(text)
        if not words:
            return None
        scores = []
        for k in range(len(items)):
            carried = 0
            for ident in self.own_sheets(k):
                facts = next((v for v in self.sheets[ident].values() if isinstance(v, dict)), {})
                carried += 1 if any(words <= set(_kind_stems(key)) for key in facts) else 0
            scores.append(carried)
        best = max(scores)
        return scores.index(best) if best > 0 and scores.count(best) == 1 else None

    def item_in_text(self, text: Any) -> int | None:
        """The item a text names first (by its kind's head word); the one item; None when it names none."""
        items = self.item_list()
        if len(items) <= 1:
            return 0
        stems = _tokens(text)
        spots = [(stems.index(self.head(k)), k) for k in range(len(items)) if self.head(k) and self.head(k) in stems]
        return min(spots)[1] if spots else None

    def names_item(self, text: Any) -> bool:
        """The text names one of the requested items (by its kind's head word)."""
        said = set(_tokens(text))
        return any(self.head(k) and self.head(k) in said for k in range(len(self.item_list())))

    def fewest_item(self) -> int:
        """The item the questions go to next (Q2): the fewest answered probes, then fewer revealed needs, then order."""
        items = self.item_list()
        return min(range(len(items)), key=lambda j: (self.probes.get(j, 0), len(items[j]["revealed"]), j))

    def prop_in_text(self, text: Any) -> tuple[int | None, str]:
        """The property a question names, as a fact of the requested items' own opened listings (the fact name with the
        most words that the question carries, in the store's spelling), and the one item whose listings carry it (None
        when several or none do)."""
        said = set(_tokens(text))
        holders: dict[str, set[int]] = {}
        size: dict[str, int] = {}
        for k in range(len(self.item_list())):
            for ident in self.own_sheets(k):
                facts = next((v for v in self.sheets[ident].values() if isinstance(v, dict)), {})
                for key in facts:
                    words = _prop_words(key)
                    if words and words <= said:
                        name = re_sub(r"[_.\-]+", " ", str(key)).strip()
                        holders.setdefault(name, set()).add(k)
                        size[name] = len(words)
        if not holders:
            return None, ""
        name = max(holders, key=lambda h: (size[h], -len(holders[h]), h))
        return (next(iter(holders[name])) if len(holders[name]) == 1 else None), name

    def call_item(self, name: str, args: dict[str, Any]) -> int | None:
        """The requested item of the listing a call is about (a cart, detail or offer call), when it names one."""
        if name == self.roles.get("message") or len(self.item_list()) <= 1:
            return None
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.flat), None)
        return self.item_of(ident) if ident else None

    def log_search(self, args: dict[str, Any], observation: Any) -> None:
        """Which listings a search returned for which words (M3: the rows of a search whose words name one item vote for
        that item's category label)."""
        ids = list(dict.fromkeys(i for i in (_rid(r) for r, home in _id_records(observation) if home is not None) if i))
        if ids:
            self.search_log = (self.search_log + [(" ".join(str(v) for v in args.values() if isinstance(v, str)), ids[:80])])[-40:]

    def entry_item(self, entry: Any, keys: tuple[str, ...], default: int | None) -> tuple[int | None, str]:
        """(item, text) of one listener entry: an object naming its item, or a bare string for the default item."""
        if isinstance(entry, dict):
            text = next((str(entry[key]).strip() for key in keys if isinstance(entry.get(key), str) and entry[key].strip()), "")
            k = self.item_index(entry.get("item"))
            return (k if k is not None else default), text
        if isinstance(entry, str):
            return default, entry.strip()
        return default, ""

    def item_status(self, k: int) -> str:
        item = self.item_list()[k]
        lines = self.lines_of(k)
        if not lines:
            where = "no line in the cart yet"
        else:
            where = "in the cart: " + ", ".join(f"{i} x{self.cart_qty.get(i, '?')}" for i in lines)
            if len(lines) > 1:
                where += " (one line only: take the others out)"
        return f"{k + 1}) {self.item_name(k)} x{item['quantity']}: {where}"

    def cart_layout(self) -> dict[str, Any]:
        """The cart against the requested items (M2): each item's lines, the items without a line, the lines of no known
        item, and whether those lines may well be the missing items' own ('unclear': as many of them as missing items,
        each on a label of its own that no item's line carries, or on no label at all: which item each is could not be
        told, so they are no strays and no reason to add a line)."""
        n = len(self.item_list())
        own = {k: self.lines_of(k) for k in range(n)}
        missing = [k for k in range(n) if not own[k]]
        unowned = [i for i in self.cart_ids if n > 1 and self.item_of(i) is None]
        taken = {self.shelf_of(self.flat.get(i) or {}) for k in range(n) for i in own[k]} - {""}
        marks = [m for m in (self.shelf_of(self.flat.get(i) or {}) for i in unowned) if m]
        unclear = bool(missing) and len(unowned) == len(missing) and len(set(marks)) == len(marks) and not set(marks) & taken
        return {"own": own, "missing": missing, "unowned": unowned, "unclear": unclear}

    def keep_line(self, k: int, lines: list[str]) -> str:
        """Of an item's several lines, the one to keep: a verified fit in stock, else a line in stock, else the first."""
        fits = [i for i, _ in self.proven(k)]
        return next((i for i in fits if i in lines and self.listing_stock(i) is not False),
                    next((i for i in lines if self.listing_stock(i) is not False), lines[0]))

    def cart_total(self) -> float | None:
        priced = [(self.latest_price(i), self.cart_qty.get(i) or 1) for i in self.cart_ids]
        return sum(p * q for p, q in priced) if priced and all(p is not None for p, _ in priced) else None

    def cart_faults(self) -> list[tuple[str, Any, Any]]:
        """What keeps the cart from being exactly one line per requested item at its quantity within the budget (M2), in
        fixing order: ('extra', line, k) another line of an item that has one to keep, ('stray', line, None) a labelled
        line of no requested item, ('count', line, k) a line at another count than its item's quantity, ('unclear',
        lines, missing items), ('missing', None, k) an item without a line, ('budget', total, cap)."""
        items = self.item_list()
        layout = self.cart_layout()
        faults: list[tuple[str, Any, Any]] = []
        for k, lines in layout["own"].items():
            if len(lines) > 1:
                keep = self.keep_line(k, lines)
                faults += [("extra", i, k) for i in lines if i != keep]
        if layout["unclear"]:
            faults.append(("unclear", list(layout["unowned"]), list(layout["missing"])))
        else:
            faults += [("stray", i, None) for i in layout["unowned"] if self.shelf_of(self.flat.get(i) or {})]
        out = {f[1] for f in faults if f[0] in ("extra", "stray")}
        for k, lines in layout["own"].items():
            for i in lines:
                got = self.cart_qty.get(i)
                if i not in out and isinstance(got, int) and not isinstance(got, bool) and got != items[k]["quantity"]:
                    faults.append(("count", i, k))
        if not layout["unclear"] and len(items) > 1:
            faults += [("missing", None, k) for k in layout["missing"]]
        total, cap = self.cart_total(), self.budget_now
        if _num(cap) and total is not None and total > cap + 1e-9:
            faults.append(("budget", total, cap))
        return faults

    def cart_note(self) -> str:
        """The cart against the request before an order (M2; once per cart and ledger version): exactly one line per
        requested item, at its quantity, no line of no requested item, and the order's total within the budget; lines
        whose item could not be told are named as such, not as strays."""
        if not self.cart_ids:
            return ""
        items = self.item_list()
        key = "cart|" + _compact(sorted(self.cart_qty.items())) + f"|{self.ledger_version}"
        if key in self.rule_told:
            return ""
        several = len(items) > 1
        faults = self.cart_faults()
        if not (several or not self.plan.get("from_text")):
            faults = [f for f in faults if f[0] == "budget"]

        def whose(k: int) -> str:
            return f"item {k + 1} ({self.item_name(k)})" if several else "the requested item"
        problems = []
        told: set[int] = set()
        for kind, a, b in faults:
            if kind == "extra" and b not in told:
                told.add(b)
                lines = self.lines_of(b)
                problems.append(f"{len(lines)} lines for {whose(b)}: {', '.join(lines)}; keep only the chosen one")
            elif kind == "count":
                problems.append(f"{a} is in the cart {self.cart_qty.get(a)} times, {whose(b)} needs {items[b]['quantity']}")
            elif kind == "missing":
                problems.append(f"{whose(b)} has no line yet")
            elif kind == "unclear":
                problems.append(f"which requested item {', '.join(a)} is could not be told from the store's labels: check that each line is one of "
                                + ", ".join(whose(k) for k in b) + " (one line per item)")
            elif kind == "budget":
                problems.append(f"the order's total {a:g} is over the budget {b:g}")
        stray = [a for kind, a, _ in faults if kind == "stray"]
        if stray:
            problems.append("lines of no requested item: " + ", ".join(stray))
        if not problems:
            return ""
        self.rule_told.add(key)
        return ("The cart does not match the request yet: " + "; ".join(problems) + ". The order must hold exactly one line per requested item, at "
                "its quantity, and no other line, within the budget. Fix the cart, or send the order again if you are certain.")

    def fix_call(self, fault: tuple[str, Any, Any]) -> tuple[str, dict[str, Any], str] | None:
        """One cart call that removes one cart fault: an extra or stray line out, or a line set to its item's quantity."""
        cart = self.roles.get("cart")
        kind, line, k = fault
        if not cart or kind not in ("extra", "stray", "count"):
            return None
        if kind == "count":
            want = self.item_list()[k]["quantity"]
            args = self.cart_args(line, want)
            what = f"{line} was set to {want}, the quantity item {k + 1} ({self.item_name(k)}) needs"
        else:
            args = self.remove_args(line) or {}
            what = f"{line} was taken out (" + (f"a second line of item {k + 1}, {self.item_name(k)}" if kind == "extra" else "a line of no requested item") + ")"
        return (cart, args, what) if args else None

    # ---- v700b J: two kinds the store sells as one joined category ----------------------------------------------

    def merge_joined(self) -> str:
        """Two requested kinds that the store sells as ONE category are one product (J): a category label seen on rows
        that joins two parts ('A and B', 'A & B', 'A/B': the store's own label), two items of equal quantity whose head
        words sit one in each part, and a request that writes the two kinds joined (within four words) or the label's
        words in order. Only before any cart call or product question; the merged item keeps both items' requirements."""
        n = len(self.items)
        if n < 2 or self.cart_used or self.item_asked:
            return ""
        labels: dict[str, int] = {}
        for view in self.flat.values():
            label = self.shelf_of(view)
            if label and label not in self.merge_checked:
                labels[label] = labels.get(label, 0) + 1
        query = str(self.policy.get("query") or "")
        for label in sorted(labels, key=lambda l: -labels[l]):
            sides = [set(_kind_stems(s, True)) for s in re_split(_JOINER, label) if s.strip()]
            if len(sides) == 2:
                a, b = sides
                for i in range(n):
                    for j in range(i + 1, n):
                        hi, hj = self.head(i), self.head(j)
                        if not hi or not hj or hi == hj or self.items[i]["quantity"] != self.items[j]["quantity"]:
                            continue
                        apart = (hi in a and hj in b and not (hi in b and hj in a)) or (hi in b and hj in a and not (hi in a and hj in b))
                        if apart and (_joined(query, hi, hj) or _in_order(query, label)):
                            return self.merge_items(i, j, label)
            self.merge_checked.add(label)
        return ""

    def merge_items(self, i: int, j: int, label: str) -> str:
        one, other = self.items[i], self.items[j]
        kinds = set(self.item_stems(i)) | set(self.item_stems(j))

        def plain(requirement: str) -> str:
            """The requirement without a bracket that names one of the two kinds ('lid type: glass (pans)')."""
            return re_sub(r"\s*\(([^)]*)\)", lambda m: "" if set(_item_stems(m.group(1))) & kinds else m.group(0), str(requirement)).strip()
        merged = self.new_item(label, one["quantity"], [plain(r) for r in one["stated"] + other["stated"]])
        for key in ("revealed", "dropped", "free", "asked"):
            merged[key] = list(dict.fromkeys(one[key] + other[key]))
        merged["hints"] = one["hints"] + [h for h in other["hints"] if h not in one["hints"]]
        if one["current"] is not None or other["current"] is not None:
            merged["current"] = list(dict.fromkeys((one["current"] or one["stated"] + one["revealed"]) + (other["current"] or other["stated"] + other["revealed"])))
        self.items = self.items[:i] + [merged] + self.items[i + 1:j] + self.items[j + 1:]
        for ref in self.refs:                             # (pointers follow their item to its new place)
            ref["k"] = i if ref["k"] == j else ref["k"] - 1 if ref["k"] > j else ref["k"]
        self.queue, self.planned, self.probes, self.reask, self.merge_checked = {}, {}, {}, [], set()
        self.not_choice, self.owner_hint = {}, {}
        self.ledger_version += 1
        self.refresh_plan()
        self.log("merge_joined", label=label, items=[one["product"], other["product"]])
        return (f"The store sells '{label}' as ONE category: the request's '{one['product']}' and '{other['product']}' are one product of it, "
                f"so the order needs ONE line from that category (quantity {merged['quantity']}), not one line of each.")


class Talk:
    """One property per message, one message at a time, spread over the items (v700b Q)."""

    def talk_state(self) -> None:
        self.messages_used = 0
        self.message_budget: int | None = None
        self.heard, self.told_once = set(), set()
        self.said, self.asked, self.recent = [], [], []
        self.planner_on, self.pending_reply = True, ""
        self.queue: dict[int, list[dict[str, Any]]] = {}   # planned one-property questions per item, best first
        self.planned, self.probes = {}, {}            # item -> its opened listings when planned; -> questions it answered
        self.reask: list[dict[str, Any]] = []         # a property to ask again alone after a 'one question at a time' reply
        self.reasked: set[str] = set()
        self.asking: dict[str, Any] | None = None     # the planned question in flight: item, property, text
        self.last_reply: dict[str, Any] = {}          # how the listener read the last shopper reply
        self.ask_started = self.ask_forced = self.item_asked = False
        self.ask_wait: int | None = None              # the item whose listings the next question waits for
        self.plan_calls = self.plan_fails = 0         # planner calls made; failed (the planner stays on until 3: R4)
        self.not_choice: dict[int, set[frozenset[str]]] = {}   # item -> core labels the planner judged logistics (Q6)
        self.pushed: set[str] = set()                 # texts the last observation pushed in a list (heard once, not per question)
        self.push_item: int | None = None             # the item of the listing the last call was about (a drop's own item)

    # ---- v700b Q: one property per message, one message at a time, spread over the items -----------------------

    def askable(self, k: int, force: bool = False) -> bool:
        """Item k may be asked about now: one item only, a forced round (the actor is about to commit), few steps left, or
        two of its own listings opened (so its question can use their properties)."""
        return force or self.ask_forced or len(self.item_list()) <= 1 or self.steps_left() <= 18 or len(self.own_sheets(k)) >= 2

    def plan_due(self, k: int) -> bool:
        """Item k's questions are (re)planned: never planned yet, or planned on fewer than two of its own listings while
        two are open now (a queue planned blind is replaced); at most three planner calls (and fewer than three failed)."""
        if self.plan_calls >= 3 or self.plan_fails >= 3:
            return False
        if k not in self.planned:
            return True
        return self.planned[k] < 2 <= len(self.own_sheets(k))

    def open_question(self, k: int | None, prop: Any, again: bool = False) -> bool:
        """The property is still worth a message about item k: not settled by a requirement, not freed, not yet asked
        (a re-ask may repeat it)."""
        k = self.item_k(k) if k is not None or len(self.item_list()) <= 1 else None
        words = _prop_words(prop)
        if k is None or not words:
            return True
        item = self.item_list()[k]
        settled = [p for p, _ in self.demands(k)] + list(item["free"]) + ([] if again else list(item["asked"]))
        for text in settled:
            have = _prop_words(text)
            if have and (have <= words or words <= have):
                return False
        return True

    def next_question(self, force: bool = False) -> tuple[str, Any]:
        """The next message (Q2): a pending re-ask first; then, among the items whose questions are not used up, those
        with the fewest answered probes, and among them one that can be asked now (fewer revealed needs, then request
        order). ('wait', k) when the items with the fewest probes all wait for their listings; ('plan', k) when item k
        must be planned first; ('none', None) when nothing is left."""
        while self.reask:
            pick = self.reask.pop(0)
            if self.open_question(pick.get("item"), pick.get("property"), again=True):
                return "ask", pick
        n = len(self.item_list())
        for _ in range(4 * n + 4):
            pending = [k for k in range(n) if self.queue.get(k) or self.plan_due(k)]
            if not pending:
                return "none", None
            low = min(self.probes.get(k, 0) for k in pending)
            group = [k for k in pending if self.probes.get(k, 0) == low]
            ready = [k for k in group if self.askable(k, force)]
            if not ready:
                return "wait", group[0]
            k = min(ready, key=lambda j: (len(self.item_list()[j]["revealed"]), j))
            if self.plan_due(k):
                return "plan", k
            while self.queue.get(k):
                pick = self.queue[k].pop(0)
                if self.open_question(k, pick.get("property")):
                    return "ask", pick
        return "none", None

    def carriers(self, k: int | None, prop: Any) -> dict[str, int]:
        """The store's spellings of a property among item k's opened listings (keys whose words are the property's
        words), with the number of listings carrying each."""
        words = _prop_words(prop)
        counts: dict[str, int] = {}
        for ident in (self.own_sheets(k) if k is not None else list(self.sheets)):
            facts = next((v for v in self.sheets[ident].values() if isinstance(v, dict)), {})
            for key in facts:
                if words and _prop_words(key) == words:
                    name = re_sub(r"[_.\-]+", " ", str(key)).strip()
                    counts[name] = counts.get(name, 0) + 1
        return counts

    def store_label(self, k: int | None, prop: str) -> str:
        """The store's own spelling of a property among item k's opened listings (the key carried most often whose words
        are the property's words), for a re-ask."""
        counts = self.carriers(k, prop)
        return max(counts, key=lambda c: counts[c]) if counts else ""

    def name_item(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        """The actor's own question in a request for several products (Q1): one that names no requested item gets its
        item named ('For the <item>, ...': the item whose own opened listings carry the property the question names,
        else the item the questions go to next), and its reply is read as that item's (the listener's default item)."""
        items = self.item_list()
        self.asking = None
        if len(items) <= 1:
            return args
        props = (self.schemas.get(name) or {}).get("properties") or {}
        texts = [key for key, value in args.items() if isinstance(value, str) and value.strip() and "enum" not in (props.get(key) or {})]
        if not texts:
            return args
        key = max(texts, key=lambda t: len(args[t]))
        text = args[key].strip()
        k, label = self.prop_in_text(text)
        said = set(_tokens(text))
        named = [j for j in range(len(items)) if self.head(j) and self.head(j) in said]
        out = args
        if named:
            k = named[0] if len(named) == 1 else None
        else:
            k = self.fewest_item() if k is None else k
            longer = f"For the {self.item_name(k)}, " + text[:1].lower() + text[1:]
            limit = (props.get(key) or {}).get("maxLength")
            if not (isinstance(limit, int) and len(longer) > limit):
                checked, problems = _check(dict(args, **{key: longer}), self.schemas[name], "args")
                if not problems:
                    out = checked
                    self.log("question_named", item=k, text=longer[:200])
        if k is not None:
            self.asking = {"item": k, "property": label, "question": " ".join(str(v) for v in out.values() if isinstance(v, str)), "actor": True}
        return out

    def core_question(self, k: int | None, label: str) -> str:
        if k is None or len(self.item_list()) <= 1:
            return f"Do you have any preference for the {label}?"
        return f"For the {self.item_name(k)}, do you have any preference for the {label}?"

    def reask_text(self, k: int | None, prop: str) -> str:
        """The property alone, in the store's own spelling, naming the item when there are several (Q3)."""
        return self.core_question(k, self.store_label(k, prop) or prop)

    def plan_prompt(self, count: int) -> str:
        """The planner's prompt: the request, the requirements, what was asked, what must be learned first, then per item
        its story hints, its asked properties, its property menu and its core properties."""
        items = self.item_list()
        parts = [PLAN_PROMPT.replace("QUESTION_COUNT", str(count)), "THE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or ""),
                 "REQUIREMENTS SO FAR:\n" + self.ledger()]
        if self.asked:
            parts.append("ALREADY ASKED (with what the shopper said):\n" + "\n".join(self.asked))
        first = self.plan.get("ask_first") or []
        if first:
            parts.append("MUST BE LEARNED FROM THE SHOPPER: " + "; ".join(map(str, first)))
        for k, item in enumerate(items):
            block = [f"=== ITEM {k + 1}: " + (f"{self.item_name(k)} (quantity {item['quantity']})" if len(items) > 1 else "the requested product")]
            hinted = self.hints(k)
            if hinted:
                block.append("HINTS FROM THE STORY (properties the request points at without stating a value; ask about these first, each in the listings' "
                             "own words for it): " + "; ".join(p if not v else f"{p} (likely {v})" for p, v in hinted))
            if item["asked"]:
                block.append("ALREADY ASKED ABOUT IT: " + ", ".join(item["asked"]))
            block.append("PROPERTIES IN ITS LISTINGS' DETAILS SEEN SO FAR (name, number of listings, example values):\n" + (self.property_menu(k)[0] or "(none seen yet)"))
            core = self.core_labels(k)
            if core:
                block.append("CORE PROPERTIES (carried by most of its opened listings, not settled or asked yet; ask only about these): " + ", ".join(core))
            parts.append("\n".join(block))
        return "\n\n".join(parts)

    def plan_questions(self, urgent: bool = False) -> list[dict[str, Any]] | None:
        """One planner call: per item, ranked one-property questions (Q1); each item's questions keep to its core
        properties and go to its queue. Returns the planned list (the first one only for an urgent round), None when the
        call failed (the planner stays on until three calls failed: R4)."""
        prompt = self.plan_prompt(max(1, self.message_limit() - self.messages_used))
        sent_before = self.http["model"]
        result = self.judge(prompt, PLAN_TOKENS, [READ_MODEL, JUDGE_MODEL])
        called = self.http["model"] > sent_before
        self.plan_calls += 1 if called else 0
        if result is None:                    # (the call failed or gave no JSON: not 'no questions')
            self.plan_fails += 1 if called else 0
            self.log("planner_failed", fails=self.plan_fails, urgent=urgent)
            if self.plan_fails >= 3:
                self.planner_on = False
            return None
        planned = [q for q in result.get("questions") or [] if isinstance(q, dict) and str(q.get("question") or "").strip()]
        self.take_not_choices(result.get("not_choices"))
        if urgent:
            return planned[:1]
        self.queue_planned(planned)
        return planned

    def take_not_choices(self, entries: Any) -> None:
        """Q6: the core labels the planner judged logistics or identity, per item."""
        several = len(self.item_list()) > 1
        for entry in entries if isinstance(entries, list) else []:
            if isinstance(entry, dict):
                k = self.item_index(entry.get("item"))
                k = 0 if k is None and not several else k
                names = next((entry[key] for key in ("properties", "labels", "not_choices") if isinstance(entry.get(key), list)), [])
            elif isinstance(entry, str) and not several:
                k, names = 0, [entry]
            else:
                continue
            if k is None:
                continue
            for label in names:
                words = frozenset(_plain(str(label))) - {"type"}
                if isinstance(label, str) and words:
                    self.not_choice.setdefault(k, set()).add(words)
        if self.not_choice:
            self.log("not_choices", items={str(k): sorted(" ".join(sorted(w)) for w in v) for k, v in self.not_choice.items()})

    def queue_planned(self, planned: list[dict[str, Any]]) -> None:
        """Each item's planned questions, kept to its core properties, become its queue (a property asked already is not
        rewritten into another)."""
        items = self.item_list()
        several = len(items) > 1
        for k in range(len(items)):
            self.planned[k] = len(self.own_sheets(k))
        groups: dict[int, list[dict[str, Any]]] = {}
        for question in planned:
            k = self.item_index(question.get("item"))
            if k is None:
                k = self.item_in_text(question.get("question")) if several else 0
            if k is not None and self.open_question(k, question.get("property")):
                groups.setdefault(k, []).append(question)
        for k in range(len(items)):
            self.queue[k] = [{"item": k, "property": str(q.get("property") or ""), "question": str(q.get("question")).strip()}
                             for q in self.keep_core(groups.get(k, []), False, k)]
        self.log("questions_planned", queue={str(k): [q["property"] for q in v] for k, v in self.queue.items()})

    def send_question(self, pick: dict[str, Any], urgent: bool = False) -> bool:
        """Send one planned question (one message, one step) and book the reply: the item's answered probes grow unless the
        reply only asked for one question at a time (then the property comes back alone: Q3)."""
        tool = self.roles.get("message")
        if not tool:
            return False
        items = self.item_list()
        k = pick.get("item")
        k = k if isinstance(k, int) and 0 <= k < len(items) else (0 if len(items) == 1 else None)
        prop = str(pick.get("property") or "").strip()
        text = str(pick.get("question") or "").strip()
        if not text:
            return False
        if len(items) > 1 and k is not None and not urgent and self.head(k) and self.head(k) not in set(_tokens(text)):
            text = f"For the {self.item_name(k)}, " + text[:1].lower() + text[1:]
        args = self.message_args(text)
        args, problems = _check(args, self.schemas[tool], "args") if args else (None, ["no text argument"])
        if problems:
            self.planner_on = False
            return False
        sent = " ".join(str(v) for v in args.values() if isinstance(v, str))
        self.asking = {"item": k, "property": prop, "question": sent, "reask": bool(pick.get("reask")), "urgent": urgent}
        self.last_reply = {}
        about = f"the {prop}" if prop else "one thing"
        replies = self.speak(args, f"I will ask the shopper about {about}{self.of_item(k)}.", f"ask_{self.messages_used + 1}_{self.step}")
        shown = replies[0][1].split("\n[status]")[0][:400] if replies else ""
        self.asked.append(f"- {prop or 'question'}{self.of_item(k)}: asked \"{sent}\" -> {shown}")
        heard, self.asking = self.last_reply, None
        if not urgent:
            self.item_asked = True
            if k is not None and prop:
                self.ensure_items()
                if prop not in self.items[k]["asked"]:
                    self.items[k]["asked"].append(prop)
            if k is not None and heard.get("heard") and not heard.get("one"):
                self.probes[k] = self.probes.get(k, 0) + 1
        return True


_STOP = object()                                  # (a model call that must not go on to another model)


class Wire:
    """The episode's two lines out. Model calls climb a ladder of models, paced with the world calls and patient through
    throttling; world calls carry one envelope of actions, are re-sent on transient failures and re-synced on a step
    mismatch. Neither ever sleeps on the clock alone: every pause is the episode's own pace."""

    def wire_state(self) -> None:
        self.pace = Pace(str(self.policy.get("query") or "") + _compact(self.binding))
        self.banned: set[str] = set()                 # models refused for this episode (401/403/404)
        self.cool_until: dict[str, float] = {}        # models whose own failures ended their tries: last until then
        self.down_since: float | None = None          # the first failed try since the last reply
        self.streak, self.last_try = 0, -1e9          # failed tries since the last reply; the last try's time
        self.models_dead = False                      # 402 or a spent key: no more model calls
        self.http = {"model": 0, "env": 0}            # HTTP attempts sent
        self.cost = 0.0

    def models_down(self) -> bool:
        """No model reply for DOWN_SECONDS while the tries kept failing (4 or more), or for twice as long however few
        tries there were (tries that hang until their timeout)."""
        if self.down_since is None:
            return False
        quiet = monotonic() - self.down_since
        return quiet >= DOWN_SECONDS and (self.streak >= 4 or quiet >= 2 * DOWN_SECONDS)

    def log(self, kind: str, **fields: Any) -> None:
        """One trace entry."""
        self.trace.append({"kind": kind, **fields})

    def post(self, role: str, **fields: Any) -> None:
        """One message of the loop conversation, its fields in the order given."""
        self.messages.append({"role": role, **fields})

    def post_replies(self, replies: list[tuple[str, str]]) -> None:
        """The results of one batch of calls, the status under the last one."""
        for spot, (call_id, text) in enumerate(replies):
            self.post("tool", tool_call_id=call_id, content=text + ("\n" + self.status() if spot == len(replies) - 1 else ""))

    def fields_of(self, name: Any) -> dict[str, Any]:
        """A tool's argument properties ({} for an unknown tool)."""
        return (self.schemas.get(name) or {}).get("properties") or {}

    def spend_cap(self) -> float:
        """The task's model spend above which the judges stay on the cheap model (C6): SPEND_CAP for one product, more
        by SPEND_PER_ITEM for each further one."""
        return SPEND_CAP * (1 + SPEND_PER_ITEM * max(0, len(self.item_list()) - 1))

    def thrifty(self) -> bool:
        return self.cost > self.spend_cap()

    def thrift(self, models: list[str]) -> list[str]:
        """A judge's ladder under the spend governor: past the cap the dear model gives way to the cheap one and then the
        backup (priced like the cheap one), so a reading the cheap model fails still has a model to go to; spend never
        ends a check, a plan or a reading (and never makes a decline)."""
        if not self.thrifty():
            return models
        rungs: list[str] = []
        for model in models:
            for rung in ((READ_MODEL, BACKUP_MODEL) if model in (JUDGE_MODEL, SETUP_MODEL) else (model,)):
                if rung not in rungs:
                    rungs.append(rung)
        return rungs

    def models_unavailable(self) -> bool:
        return self.models_dead or not [m for m in ALL_MODELS if m not in self.banned] or self.models_down()

    def ladder(self, models: list[str]) -> list[str]:
        """The models to try in turn: the given ones once each and never a banned one (every model still allowed when
        none of them is), those cooling down after their own failures last."""
        rungs = [m for spot, m in enumerate(models) if m not in models[:spot] and m not in self.banned]
        rungs = rungs or [m for m in ALL_MODELS if m not in self.banned]
        now = monotonic()
        return sorted(rungs, key=lambda m: self.cool_until.get(m, 0.0) > now)

    def infer(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None, models: list[str], max_tokens: int,
              patience: float | None = None) -> dict[str, Any] | None:
        """One model call, paced and patient (A2): proxy throttling is waited out on the same model (2/4/8 s pauses with
        a jitter drawn from the episode's own text); a model's own transient failure is retried once while another
        model is left, then that model cools down; 400/413/422 once more with a plain body; a model refused with
        401/403/404 is dropped for the episode; 402 or a spent key ends model calls; once the models have been down a
        while, one try every 10 s at most."""
        if self.models_dead:
            return None
        rungs = self.ladder(models)
        if not rungs:
            return None
        probing = self.models_down()
        if probing:
            if monotonic() - self.last_try < PROBE_SECONDS:
                return None
            rungs = rungs[:1]
        allowance = patience if patience is not None else CALL_PATIENCE if tools else CALL_PATIENCE / 2
        started = monotonic()
        for spot, model in enumerate(rungs):
            if spot and monotonic() - started > allowance:
                break
            got = self.try_model(model, messages, tools, max_tokens, (spot + 1 < len(rungs), probing, started, allowance))
            if got is _STOP:
                return None
            if got is not None:
                return got
        return None

    def try_model(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None, max_tokens: int,
                  budget: tuple[bool, bool, float, float]) -> Any:
        """The tries of one model: its reply, None to go on to the next model, or _STOP."""
        spare, probing, started, allowance = budget
        plain, tries = False, 0
        while True:
            if self.time_left() < FORCE_SECONDS - 10:
                return _STOP
            body = self.request_body(model, messages, tools, max_tokens, plain)
            self.pace.wait()
            left = self.time_left()
            if left < FORCE_SECONDS - 10:
                return _STOP
            _llm.timeout = int(max(8, min(75, left - FORCE_SECONDS + 15)))
            self.last_try = monotonic()
            self.http["model"] += 1
            result = _llm.post_verbose("/inference/chat/completions", body)
            if isinstance(result.data, dict) and result.data.get("choices"):
                return self.took(model, result.data)
            status, text, own = _fault_of(result)
            self.streak += 1
            self.down_since = monotonic() if self.down_since is None else self.down_since
            self.log("inference_failure", model=model, status=status, error=text[:300])
            if status == 402 or (status in (401, 403) and "limit" in text and ("key" in text or "credit" in text)):
                self.models_dead = True
                return _STOP
            if status in (401, 403, 404):
                self.banned.add(model)
                return None
            if status in (400, 413, 422):
                if plain:
                    return None
                plain = True
                continue
            if not own and status in (429, 503):
                self.pace.throttled()
            tries += 1
            pause = self.pace.backoff(tries, status)
            spent = tries >= (2 if own and spare else MODEL_TRIES) or monotonic() - started + pause > allowance
            if probing or spent or self.time_left() - pause < FORCE_SECONDS - 10:
                if own:
                    self.cool_until[model] = monotonic() + COOL_SECONDS
                return None
            self.pace.nap(pause)

    def took(self, model: str, data: dict[str, Any]) -> dict[str, Any] | None:
        """A reply came: the pace eases, the outage clock stops and its cost is booked. The message, or None when it holds
        neither text nor tool calls (then the next model is tried)."""
        self.pace.fine()
        self.down_since, self.streak = None, 0
        self.cool_until.pop(model, None)
        usage = data.get("usage") or {}
        if isinstance(usage, dict) and isinstance(usage.get("cost"), (int, float)):
            self.cost += float(usage["cost"])
        choices = data["choices"]
        first = choices[0] if isinstance(choices, list) and choices else {}
        message = first.get("message") if isinstance(first, dict) else None
        if isinstance(message, dict) and (message.get("content") or message.get("tool_calls")):
            return message
        self.log("inference_failure", model=model, error="empty")
        return None

    def request_body(self, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None, max_tokens: int,
                     plain: bool) -> dict[str, Any]:
        """The request for one try: plain string contents after a 400; for an Anthropic model a conversation's first and
        last messages carry cache marks from its first turn on (C2: the tools and instructions, the same for every
        episode of a world, are read back from the cache, and each turn writes only its new end)."""
        if plain:
            sent = _plain_messages(messages)
        elif model.startswith("anthropic/") and len(messages) >= 2:
            sent = [dict(m) for m in messages]
            for spot in (0, len(sent) - 1):
                text = sent[spot].get("content")
                if isinstance(text, str) and text:
                    sent[spot]["content"] = [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]
        else:
            sent = messages
        body: dict[str, Any] = {"model": model, "messages": sent, "temperature": 0, "max_tokens": max_tokens}
        if tools:
            body.update(tools=tools, tool_choice="auto")
        return body

    def env_call(self, actions: list[dict[str, Any]], floor: float = 3.0) -> dict[str, Any] | None:
        """One envelope to the world, paced like the model calls (A4): 429, 503, 504, no reply or a broken body is resent
        unchanged after a growing pause (the session replays a re-sent step; WORLD_TRIES at most; no pause begun with
        fewer than `floor` seconds left); a 409 naming the expected step re-syncs (3 at most); 402 ends the episode;
        500 (a quarantined session) and other 4xx fail the call at once."""
        envelope: dict[str, Any] = dict(self.binding)
        envelope["step"] = self.step + 1
        envelope.update({"action": actions[0]} if len(actions) == 1 else {"actions": actions})
        tries = resyncs = 0
        while tries < WORLD_TRIES and self.time_left() >= 2:
            self.pace.wait()
            left = self.time_left()
            if left < 2:
                return None
            _env.timeout = int(max(3, min(95, left - 1)))
            self.http["env"] += 1
            result = _env.post_verbose("/environment/call", envelope)
            if isinstance(result.data, dict):
                return self.landed(result.data, len(actions))
            fault = result.error if isinstance(result.error, dict) else {}
            status, text = fault.get("status"), str(fault.get("body") or "")
            self.log("env_failure", status=status, body=text[:300])
            move = self.world_fault(status, text, resyncs)
            if move == "resync":
                resyncs += 1
                envelope["step"] = self.step + 1
                continue
            if move != "retry":
                return None
            tries += 1
            pause = self.pace.backoff(tries, status)
            if tries >= WORLD_TRIES or self.time_left() - pause < max(3.0, floor):
                return None
            self.pace.nap(pause)
        return None

    def world_fault(self, status: Any, text: str, resyncs: int) -> str:
        """What a failed world call calls for: 'retry' (a transient failure), 'resync' (the step the session expects, set
        here) or 'stop' (402 ends the episode, a 409 for a finished episode, other client errors and 500)."""
        if status == 402:
            self.dead = True
            return "stop"
        if status == 409:
            expected = re_search(r"expected (\d+)", text)
            if "finished" in text:
                self.finished = True
                return "stop"
            if not expected or resyncs >= 3:
                return "stop"
            self.step = int(expected.group(1)) - 1
            return "resync"
        if status in (400, 401, 403, 404, 422, 500):
            return "stop"
        if status == 429:
            self.pace.throttled()     # the proxy's rate limit (a world 503/504 is the runtime's own trouble)
        return "retry"

    def landed(self, data: dict[str, Any], sent: int) -> dict[str, Any]:
        """A world reply: the step moves to the one it names (else by the actions sent), and a finish is booked."""
        self.pace.fine()
        self.step = data["step"] if isinstance(data.get("step"), int) else self.step + sent
        if data.get("finished"):
            self.finished = True
        return data

    def judge(self, prompt: str, max_tokens: int = 700, models: list[str] | None = None, governed: bool = True) -> dict[str, Any] | None:
        """One model reading that answers in JSON (None when no model answered or the answer held no object); its ladder
        passes the spend governor unless the reading guards a listing or a decline (governed=False)."""
        ladder = models or [JUDGE_MODEL, MAIN_MODEL]
        reply = self.infer([{"role": "user", "content": prompt}], None, self.thrift(ladder) if governed else ladder, max_tokens)
        return _parse_json_object(reply.get("content") or "") if reply else None


class Desk:
    """The model readers: the request (setup), the shopper's lines (the listener), one listing against its item's
    requirements (the checker) and the records seen before a decline (the audit)."""

    def setup_content(self) -> list[dict[str, Any]]:
        """The reading's message: the instructions, the tool list and the code's own reading of the tool roles (the same
        for every episode of a world, so cached), then this episode's request and opening."""
        tools = "\n".join(f"- {f['name']}: {f.get('description', '')} | arguments: {_compact(f.get('parameters') or {})}"
                          for f in (tool["function"] for tool in self.tools))
        roles, finish = _code_roles(self.tools)
        known = "THE CODE'S READING OF THE ROLES: " + json_dumps(roles, sort_keys=True) + "\nTHE CODE'S FINISHING VALUES: " + (json_dumps(finish, sort_keys=True) if finish else "none")
        request = "REQUEST:\n" + str(self.policy.get("query") or "")
        if self.policy.get("opening") is not None:
            request += "\n\nOPENING OBSERVATION:\n" + _compact(self.policy.get("opening"))
        return [{"type": "text", "text": SETUP_PROMPT + "\n\nTOOLS:\n" + tools + "\n\n" + known, "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": request}]

    def setup(self, ladder: list[str] | None = None) -> None:
        """Read the request once: items, budget, rules, tool roles and finishing modes. A failed reading falls back to the
        code's own (tool roles from the schemas, a plan from the request text), and roles the reading left out are
        filled by code."""
        self.setup_tries += 1
        reply = self.infer([{"role": "user", "content": self.setup_content()}], None, ladder or [SETUP_MODEL, BACKUP_MODEL], SETUP_TOKENS, CALL_PATIENCE)
        self.setup_answered = self.setup_answered or reply is not None
        plan = _parse_json_object(reply.get("content") or "") if reply else None
        plan = plan or {}
        code_roles, code_finish = _code_roles(self.tools)
        self.setup_failed = not plan
        if self.setup_failed:
            plan = _text_plan(self.policy.get("query"))
            self.log("setup_fallback", roles=code_roles, plan=plan)
        self.plan = plan
        given = plan.get("roles") if isinstance(plan.get("roles"), dict) else {}
        self.roles = {role: tool for role, tool in given.items() if isinstance(tool, str) and tool in self.schemas}
        for role, tool in code_roles.items():
            if not self.roles.get(role):
                self.roles[role] = tool
        modes = plan.get("finish_args")
        self.finish_args = {side: args for side, args in modes.items() if side in ("order", "decline") and isinstance(args, dict)} if isinstance(modes, dict) else {}
        shared = self.roles.get("order") == self.roles.get("decline") == code_roles.get("order")
        if not self.finish_args and code_finish and shared:
            self.finish_args = code_finish
        self.take_limits(plan)

    def take_limits(self, plan: dict[str, Any]) -> None:
        """The reading's message allowance, items, budget (a cap read by code is a hint only: R6; a budget the shopper
        announced survives any reading: R2) and step allowance; with no budget anywhere the shopper is asked first."""
        allowance = plan.get("message_budget")
        if _num(allowance) and allowance >= 0:
            self.message_budget = int(allowance)
        self.set_items(plan)
        rough = bool(plan.get("from_text"))
        cap = plan.get("price_cap")
        self.budget_hint = cap if rough else None
        self.budget_now = self.shopper_budget if self.shopper_budget is not None else None if rough else cap
        if plan and not rough and self.budget_now is None and self.roles.get("message"):
            first = "the most the shopper wants to spend, since the request states no price limit (skip if the same thing is listed again here)"
            plan["ask_first"] = [first] + [str(a) for a in plan.get("ask_first") or [] if a]
        steps = plan.get("step_budget")
        if _num(steps) and 0 < steps < self.max_steps:
            self.max_steps = int(steps)

    def retry_setup(self) -> None:
        """A reading of the request that failed is tried again whenever the models answer again (R2; questions asked
        meanwhile do not block it, and a budget the shopper announced stays, see setup); a model reading replaces the
        text plan and its brief goes to the loop model, and what the shopper said meanwhile moves to the new reading's
        items. A retry that fails again restores the earlier reading's plan, roles, finish modes, items, budget and limits
        (R15)."""
        old = [self.copy_item(it) for it in self.items]
        keep = (self.plan, dict(self.roles), dict(self.finish_args), [self.copy_item(it) for it in self.items], self.budget_now, self.budget_hint,
                self.message_budget, self.max_steps)
        first = [READ_MODEL, SETUP_MODEL, BACKUP_MODEL] if self.setup_answered else [SETUP_MODEL, BACKUP_MODEL]
        self.setup(self.thrift(first))    # (a dear reading is paid for once: C9; one that never came cost nothing)
        self.kb_cache = {}
        if self.setup_failed:
            (self.plan, self.roles, self.finish_args, self.items, self.budget_now, self.budget_hint,
             self.message_budget, self.max_steps) = keep
            self.sync_flat()
            self.log("plan_again_failed", tries=self.setup_tries)
            return
        self.carry_items(old)
        brief = self.brief()
        self.log("plan_again", plan=self.plan, roles=self.roles)
        if brief:
            self.messages.append({"role": "user", "content": "A fuller reading of the request is now available:\n" + brief + "\n" + self.status()})

    def brief(self) -> str:
        """The reading as the loop model first sees it (to be checked against the request itself)."""
        if not self.plan:
            return ""
        rough = bool(self.plan.get("from_text"))
        opening = ("A rough reading of the request by code (the reading model was not available): take every requirement from the request itself."
                   if rough else "A first reading of the request (check it against the request itself):")
        return "\n".join([opening] + self.brief_products() + self.brief_terms(rough))

    def brief_products(self) -> list[str]:
        items = self.item_list()
        if len(items) <= 1:
            named = [f"- product: {self.plan.get('product')}"] if self.plan.get("product") else []
            return named + [f"- quantity: {self.plan.get('quantity') or 1}"] + [f"- stated requirement: {r}" for r in items[0]["stated"]]
        out = [f"- products requested: {len(items)} different ones; the order needs exactly one cart line for each, at its quantity, and no other line:"]
        for k, item in enumerate(items):
            out.append(f"  {k + 1}) {item['product'] or 'item ' + str(k + 1)}, quantity {item['quantity']}")
            out += [f"     - stated requirement: {r}" for r in item["stated"]]
        return out

    def brief_terms(self, rough: bool) -> list[str]:
        plan = self.plan
        ranked = plan.get("priority") in ("cheapest", "best")
        detail = f" ({plan.get('priority_detail')})" if plan.get("priority_detail") else ""
        cap = f"- price cap (total): {plan.get('price_cap')} {plan.get('currency') or ''}".rstrip()
        terms = ((plan.get("price_cap") is not None, cap + (" (a figure the code found in a sentence about money: check it against the request)" if rough else "")),
                 (bool(plan.get("in_stock_only")), "- only items in stock / on hand"),
                 (ranked, f"- choose the {plan.get('priority')}{detail} among all fitting items"),
                 (not ranked, "- no cheapest/best rule was found: any item that meets every requirement within the budget is right, so do not spend steps "
                              "hunting for the lowest price (unless the request itself says otherwise)"))
        out = [text for wanted, text in terms if wanted]
        for lead, key in (("- nice to have, NOT required (only a tie-breaker): ", "soft_wants"), ("- must be learned from the shopper first: ", "ask_first"),
                          ("- rule: ", "rules")):
            out += [f"{lead}{entry}" for entry in plan.get(key) or []]
        if self.message_budget is not None:
            out.append(f"- messages to the shopper allowed: {self.message_budget}")
        out.append(f"- steps allowed: {self.max_steps}")
        hinted = [h for h in plan.get("hint_properties") or [] if isinstance(h, str)]
        if hinted:
            out.append("- properties the story may hint at (ask about these first, one per message): " + ", ".join(hinted))
        return out

    # ---- the listener --------------------------------------------------------------------------------------------

    def listen_prompt(self, fresh: list[str], question: str | None, asking: dict[str, Any] | None) -> str:
        parts = [INTERPRET_PROMPT, "THE SHOPPER'S REQUEST (for context):\n" + str(self.policy.get("query") or ""),
                 "ITEMS (the products the request asks for, numbered):\n" + self.items_text(), "REQUIREMENTS SO FAR:\n" + self.ledger()]
        if self.said:
            parts.append("EARLIER EXCHANGES WITH THE SHOPPER (oldest first):\n" + "\n".join(self.said[-12:]))
        if question:
            about = ""
            if asking and len(self.items) > 1 and asking.get("item") is not None:
                about = f" (about item {asking['item'] + 1}, the {self.item_name(asking['item'])})"
            parts.append(f"THE ASSISTANT ASKED{about}:\n" + question)
        parts.append("THE SHOPPER NOW SAID:\n" + "\n".join(fresh))
        return "\n\n".join(parts)

    def interpret(self, lines: list[str], question: str | None) -> str:
        """The listener (one model call) reads shopper lines: new needs per item, properties the shopper does not mind,
        drops, a new budget, a stock-out, each item's full requirement list, and whether the line only asks for one
        question at a time or did not understand. A reply text can repeat for another question, so the reply's own text
        counts as heard per question (Q5); a text pushed in a list (an event, a history) is heard once. Code keeps every
        stated requirement unless the shopper's own words let it go (Q4), a drop that names no item and fits several
        items goes to the item the call was about (else the asked item) or to none; a 'one question at a time' reply
        brings the first property back alone (Q3), and a confused reply to a question that named no item brings it back
        once naming the item (shopper section 10.2)."""
        def heard_key(line: str) -> str:
            return line if line in self.pushed else f"{question or ''}\n{line}"
        fresh = [line for line in lines if heard_key(line) not in self.heard]
        if not fresh:
            return ""
        self.heard.update(heard_key(line) for line in fresh)
        if self.time_left() < WRAP_UP_SECONDS:
            return ""
        self.ensure_items()
        asking = self.asking if self.asking and question is not None and self.asking.get("question") == question else None
        prompt = self.listen_prompt(fresh, question, asking)
        self.said.append((f"asked: {question} -> " if question else "") + "shopper: " + " / ".join(fresh))
        result = self.judge(prompt, READ_TOKENS, [READ_MODEL, JUDGE_MODEL])
        if not result:
            return ""
        self.last_reply = {"heard": True}
        return self.apply_reading(result, fresh, question, asking)

    def apply_reading(self, result: dict[str, Any], fresh: list[str], question: str | None, asking: dict[str, Any] | None) -> str:
        """What the listener read, applied to the items: full lists, new needs (and their pointers), freed properties,
        drops, a new budget, a stock-out; then the re-asks a meta reply calls for. Returns the note for the loop model."""
        listed = {key: (result.get(key) if isinstance(result.get(key), list) else [])
                  for key in ("needs", "references", "no_preference", "dropped")}
        n = len(self.items)
        if asking and asking.get("item") is not None:
            default = asking["item"]
        else:
            default = 0 if n == 1 else (self.item_in_text(question) if question else None)
        meta = bool(result.get("one_at_a_time")) and not listed["needs"]
        said = set(_kind_stems(" ".join(fresh)))
        self.take_full_lists(result.get("requirements_now"), said | set(_kind_stems(question)) if question is not None else None)
        notes: list[str] = []
        added = self.take_needs(listed["needs"], listed["references"], default, notes, said, asking)
        dropped = False
        if not meta:
            self.take_free(listed["no_preference"], default)
            dropped = self.take_drops(listed["dropped"], default, question, said, notes)
        budget = result.get("new_budget")
        moved = _num(budget) and budget > 0
        if moved and budget != self.budget_now:
            self.budget_now = self.shopper_budget = budget
            notes.append(f"new budget: {budget}")
        if result.get("unavailable"):
            notes.append("an item became unavailable; remove it from the cart and do not order it")
        notes += self.stating_notes(added)
        if (dropped or moved) and self.plan.get("priority") == "cheapest":
            notes.append("the set of fitting items has changed: search again (items excluded before may fit now) and re-pick the cheapest that fits before ordering")
        self.ledger_version += 1 if notes else 0
        self.sync_flat()
        confused = bool(result.get("confused")) and not added
        self.last_reply.update({"one": meta, "confused": confused, "revealed": bool(added)})
        self.queue_reasks(result, meta, confused, default, question, asking, notes)
        if asking and asking.get("actor") and asking.get("item") is not None and not meta:
            self.count_probe(asking["item"], asking.get("property"))   # (the actor's own question counts for its item's rotation: Q2)
        answer = str(result.get("reply") or "").strip()
        if answer and self.roles.get("message") and "?" in "".join(fresh):
            self.pending_reply = answer
        meaning = "Meaning: " + str(result.get("meaning") or "")
        return meaning + f" ({'; '.join(notes)})" if notes else meaning

    def take_full_lists(self, now: Any, named: set[str] | None = None) -> None:
        """The listener's full requirement list per item (a bare list for one item); lists holding anything but texts are
        ignored. In a reply to a question (named: the words of the reply and of the question) a stated requirement keeps
        its value unless those words name its property (E3)."""
        if isinstance(now, list) and len(self.items) == 1:
            pairs = [(0, now)]
        else:
            pairs = [(self.item_index(key), reqs) for key, reqs in now.items()] if isinstance(now, dict) else []
        for k, reqs in pairs:
            if k is not None and isinstance(reqs, list) and all(isinstance(r, str) for r in reqs):
                kept = [r for r in reqs if r.strip()]
                self.items[k]["current"] = kept if named is None else self.keep_stated(k, kept, named)

    def keep_stated(self, k: int, reqs: list[str], named: set[str]) -> list[str]:
        """Q4 for the full lists (E3): an entry that gives a stated requirement's property another value, while the reply
        and its question do not name that property, is the stated requirement again (a listener can file the answer about
        one property under a stated look-alike one)."""
        stated = list(self.items[k]["stated"])
        out: list[str] = []
        for r in reqs:
            words = _prop_words(self.bare_req(k, r))
            same = [s for s in stated if words and _prop_words(self.bare_req(k, s)) == words]
            keep = same if same and r not in same and not words <= named else [r]
            out += [x for x in keep if x not in out]
        return out

    def asked_form(self, k: int, need: str, said: set[str], asking: dict[str, Any] | None) -> str:
        """E3: a need the listener filed under a property the reply does not name, in answer to a question about a
        property the reply does name, is booked under the asked property."""
        prop = str((asking or {}).get("property") or "").strip()
        if not prop or (asking or {}).get("item") not in (None, k) or ":" not in need:
            return need
        words, asked = _prop_words(self.bare_req(k, need)), _prop_words(self.bare_req(k, prop))
        if not words or not asked or words == asked or words <= said or not asked <= said:
            return need
        return f"{prop}: {need.partition(':')[2].strip()}"

    def take_free(self, entries: list[Any], default: int | None) -> None:
        """Properties the shopper does not mind (Q4: never one the request states)."""
        for entry in entries:
            k, prop = self.entry_item(entry, ("property", "requirement"), default)
            if prop and k is not None and not self.states(k, prop):
                if prop not in self.items[k]["free"]:
                    self.items[k]["free"].append(prop)
                self.last_reply["free"] = True

    def stating_notes(self, added: list[tuple[int, str]]) -> list[str]:
        """For each new need (not a pointer): the opened listings that state it, or that none does yet."""
        out = []
        for k, need in added:
            if ":" not in need or self.ref_of(k, need) is not None:
                continue
            stating = self.sheets_stating(need, k)[0]
            if stating:
                out.append(f"opened listings that state {need.strip()}: " + ", ".join(stating[:6]))
            elif self.sheets:
                out.append(f"no opened listing states {need.strip()} yet: search for it")
        return out

    def count_probe(self, k: int, prop: Any) -> None:
        self.probes[k] = self.probes.get(k, 0) + 1
        if prop and prop not in self.items[k]["asked"]:
            self.items[k]["asked"].append(prop)

    def take_needs(self, needs: list[Any], references: list[Any], default: int | None, notes: list[str], said: set[str] | None = None,
                   asking: dict[str, Any] | None = None) -> list[tuple[int, str]]:
        """New needs go to their items (a need of no named item to the item whose listings carry its property, else the
        first), under the asked property when the listener filed one under another (E3: asked_form); a pointer the
        listener read is booked and anchored; a long revealed value without one may be parsed."""
        items = self.items
        added: list[tuple[int, str]] = []
        for entry in needs:
            k, need = self.entry_item(entry, ("need", "requirement"), default)
            if not need:
                continue
            k = self.item_for_prop(need) if k is None else k
            k = 0 if k is None else k
            need = self.asked_form(k, need, said or set(), asking)
            if need not in items[k]["revealed"]:
                items[k]["revealed"].append(need)
                added.append((k, need))
                notes.append(f"new requirement{self.of_item(k)}: {need}")
        for entry in references:
            ref = self.ref_add(entry, default, "revealed")
            if ref is not None:
                self.ref_anchor(ref, "revealed")
                notes.append(f"a need given by pointing at another listing{self.of_item(ref['k'])}: the code follows the pointer")
        for k, need in added:
            if self.ref_of(k, need) is None and self.ref_suspect(need, k):
                self.ref_parse(k, need)
        return added

    def take_drops(self, drops: list[Any], default: int | None, question: str | None, said: set[str], notes: list[str]) -> bool:
        """Requirements the shopper let go of (Q4: a reply that does not name the property drops nothing stated; a drop
        that names no item and that several items state goes to the call's own item, else the asked one, else none)."""
        n = len(self.items)
        dropped = False
        for entry in drops:
            k, drop = self.entry_item(entry, ("requirement", "need", "property"), default if n == 1 else None)
            if not drop:
                continue
            words = _prop_words(drop)
            targets = [k] if k is not None else [j for j in range(n) if any(r == drop or (words and _prop_words(r) == words) for r in self.item_reqs(j))]
            if len(targets) > 1:
                near = self.push_item if self.push_item in targets else (default if default in targets else None)
                if near is None:
                    notes.append(f"the shopper let go of '{drop}' without saying for which product, and "
                                 + ", ".join(f"item {j + 1} ({self.item_name(j)})" for j in targets)
                                 + " state it: it is kept for each until the shopper's words point to one")
                    continue
                targets = [near]
            for j in targets:
                if question is not None and self.states(j, drop) and not (words and words <= said):
                    continue
                self.drop_need(j, drop)
                dropped = True
                notes.append(f"dropped{self.of_item(j)}: {drop}")
        return dropped

    def queue_reasks(self, result: dict[str, Any], meta: bool, confused: bool, default: int | None, question: str | None,
                     asking: dict[str, Any] | None, notes: list[str]) -> None:
        """A 'one question at a time' reply brings its first property back alone (Q3); a confused reply to a question that
        named no product brings it back once naming one."""
        n = len(self.items)
        if meta:
            prop = str(asking.get("property") or "") if asking else str(result.get("first_property") or "").strip()
            k = default if default is not None or n == 1 else self.item_for_prop(prop)   # (a re-ask without its item reveals nothing)
            key = f"{k}|{prop.lower()}"
            if prop and (k is not None or n == 1) and key not in self.reasked and not (asking and asking.get("reask")):
                self.reasked.add(key)
                self.reask.append({"item": k, "property": prop, "question": self.reask_text(k, prop), "reask": True})
                notes.append(f"the shopper wants one question at a time: the {prop} is asked again on its own")
            return
        if not (confused and n > 1 and question and not self.names_item(question)) or (asking and (asking.get("reask") or asking.get("urgent"))):
            return
        prop = (str(asking.get("property") or "") if asking else "") or str(result.get("first_property") or "").strip()
        k = asking.get("item") if asking and asking.get("item") is not None else (self.item_for_prop(prop) if prop else None)
        k = self.fewest_item() if k is None else k
        key = f"{k}|{(prop or question).lower()}"
        if key not in self.reasked:                    # (a question naming no item never reveals: ask it once naming one)
            self.reasked.add(key)
            text = self.reask_text(k, prop) if prop else f"For the {self.item_name(k)}, " + question[:1].lower() + question[1:]
            self.reask.append({"item": k, "property": prop, "question": text, "reask": True})
            notes.append(f"the question named no product, so it is asked again for the {self.item_name(k)}")

    # ---- the checker and the audit ------------------------------------------------------------------------------

    def item_records(self, item: str) -> list[str]:
        """The newest four records that carry the listing's id as one of their values (eight are gathered at most), each
        clipped."""
        found: list[str] = []
        stack: list[tuple[Any, int]] = [(record, 0) for record in reversed(self.records)]
        while stack and len(found) < 8:
            node, level = stack.pop()
            if level > 6:
                continue
            if isinstance(node, dict) and any(isinstance(v, str) and v == item for v in node.values()):
                text = _compact(_clip(node, 400))[:2500]
                if text not in found:
                    found.append(text)
            elif isinstance(node, (dict, list)):
                parts = list(node.values()) if isinstance(node, dict) else list(node)
                stack += [(part, level + 1) for part in reversed(parts)]
        return found[-4:]

    def verify_cart(self) -> str:
        """The checker on the line to order (one item), or on each line against its own item's requirements (M3)."""
        if not self.cart_ids:
            return ""
        lines = self.cart_ids if len(self.item_list()) > 1 else self.cart_ids[-1:]
        return next((verdict for verdict in (self.verify_item(line, "ORDER") for line in lines) if verdict), "")

    def verify_prompt(self, item: str, purpose: str, k: int | None, records: list[str]) -> str:
        items = self.item_list()
        parts = [VERIFY_PROMPT, "THE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or "")]
        if len(items) > 1 and k is not None:
            mine = (f"THIS ITEM IS MEANT AS item {k + 1} of the {len(items)} requested products: the {self.item_name(k)} (quantity {items[k]['quantity']})."
                    + "\n\nITS CURRENT REQUIREMENTS (stated, revealed and changed):\n" + self.item_ledger(k))
            if self.budget_now is not None:
                mine += f"\nThe whole order's total price must be at most {self.budget_now} {self.plan.get('currency') or ''}".rstrip() + "."
            parts.append(mine)
        else:
            parts.append("CURRENT REQUIREMENTS (stated, revealed and changed):\n" + self.ledger()
                         + ("\nThe item must be one of the requested products, judged against that product's requirements." if len(items) > 1 else ""))
        revealed = [f"{prop}: {value}" for prop, value in self.revealed_demands(k)]
        parts.append("REVEALED NEEDS (said by the shopper during the conversation, not stated in the request; seller-note redirects apply to these only): "
                     + ("; ".join(revealed) if revealed else "none"))
        parts.append(f"THE ITEM TO {purpose}: {item}\nRECORDS OF THIS ITEM SEEN IN THE STORE (oldest first):\n" + "\n".join(records))
        if self.last_cart_view is not None:
            parts.append("LATEST CART VIEW:\n" + _compact(self.last_cart_view)[:3000])
        labels = self.row_labels()
        if labels:
            parts.append("LABELS THAT RECUR ON THIS STORE'S LISTINGS (with counts; the item's category label must be the one that matches the request's wording as a whole, not a neighbouring one):\n" + labels)
        return "\n\n".join(parts)

    def verify_item(self, item: str, purpose: str) -> str:
        """The independent checker on one listing about to be carted or ordered (one model reading per listing and
        requirement version): '' when it fits or no check could be made, else the problems it found."""
        if self.time_left() < WRAP_UP_SECONDS + 20:
            return ""
        slot = f"{item}|{self.ledger_version}"
        if slot not in self.verdicts:
            records = self.item_records(item)
            if not records:
                return ""
            self.verdicts[slot] = self.check_listing(item, purpose, records)
        return self.verdicts[slot]

    def check_listing(self, item: str, purpose: str, records: list[str]) -> str:
        """One check of a listing (C3): the cheap model first. The dear one reads when the cheap one finds a problem, and
        then whatever the spend (a wrong 'does not fit' turns the actor away from a right listing, toward a decline), or
        while the spend governor allows when the cheap one gives no reading or is unsure about a listing the store's rule
        does not prove; the dear verdict then holds. No dear reading is begun near the wrap-up."""
        k = self.item_of(item)
        prompt = self.verify_prompt(item, purpose, k, records)
        first = self.judge(prompt, CHECK_TOKENS, [READ_MODEL])
        result, by = first, "cheap"
        refuted = first is not None and _said(first.get("fits")) is False
        if self.doubtful(first, item, k) and (refuted or not self.thrifty()) and self.time_left() >= WRAP_UP_SECONDS:
            second = self.judge(prompt, 1500, [JUDGE_MODEL, MAIN_MODEL], governed=False)
            if second is not None:
                result, by = second, "dear"
        self.log("verify", item=item, result=result, by=by, first=first if by == "dear" else None)
        if not result or _said(result.get("fits")) is not False:
            return ""
        named = [str(p) for p in result.get("problems") or []][:5]
        return (f"An independent check says {item} does NOT meet every requirement{self.of_item(k)}: " + "; ".join(named)
                + ". Unless you are certain the check is wrong, choose another fully verified fit.")

    def doubtful(self, reading: dict[str, Any] | None, item: str, k: int | None) -> bool:
        """The cheap check is not enough: no reading, any verdict but a plain fit, or a fit it marked unsure (or one with
        a requirement the store's rule finds unshown, E5) while the store's rule does not prove the listing."""
        if reading is None or _said(reading.get("fits")) is not True:
            return True
        unsure = _said(reading.get("sure")) is False or self.unshown(item, k)
        return unsure and item not in {i for i, _ in self.proven(k)}

    def unshown(self, item: str, k: int | None) -> bool:
        """E5: a current requirement that the listing's opened facts do not show at all (no fact named for it, and the
        title does not state it): a judgement call by the checker's own rules, so a cheap 'sure' cannot close it."""
        sheet, k = self.sheets.get(item), self.item_k(k)
        if sheet is None or k is None:
            return False
        product = self.spare(k)
        return any(_listed_reading(sheet, p, v, product)[0] == "unshown" for p, v in self.demands(k))

    def audit_prompt(self) -> str | None:
        """The audit's reading: every listing record seen (opened facts first, newest first, within a size); None when
        nothing was seen."""
        blocks: list[str] = []
        size = 0
        for text, room in [(_compact(self.sheets[i]), 24000) for i in reversed(list(self.sheets))] + [
                (_compact(_clip(r, 120)), 30000) for r in reversed(self.records)]:
            if size + len(text) <= room:
                blocks.append(text)
                size += len(text)
        if not blocks:
            return None
        return "\n\n".join([AUDIT_PROMPT, "THE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or ""),
                            "CURRENT REQUIREMENTS:\n" + self.ledger(), "LISTING RECORDS SEEN (newest first):\n" + "\n".join(blocks)])

    def audit_decline(self) -> str:
        """Before a decline, one model reading of the records seen: the listings that may still fit, '' when none. The
        cheap model reads first. When it names none (it agrees with the decline) the dear model reads at once; when it
        names some, the dear reading is owed to the next decline, after the actor has turned those down (C5). A decline is
        the finish that never scores, so the dear reading is not held back by the spend governor; each reading runs
        once."""
        if self.audited or self.time_left() < WRAP_UP_SECONDS + 30:
            return ""
        self.audited = True
        prompt = self.audit_prompt()
        if prompt is None:
            return ""
        result = self.judge(prompt, READ_TOKENS, [READ_MODEL])
        if _audit_fits(result):
            self.audit_owed = True
        elif self.time_left() >= WRAP_UP_SECONDS + 15:
            result = self.judge(prompt, 2500, [JUDGE_MODEL, MAIN_MODEL], governed=False) or result
        return self.audit_note(result)

    def owed_audit(self) -> str:
        """The dear audit owed since the cheap one named listings the actor has now turned down (one reading, while steps
        and time are left to act on what it names)."""
        if not self.audit_owed or self.steps_left() <= 4 or self.time_left() < WRAP_UP_SECONDS + 15:
            return ""
        self.audit_owed = False
        prompt = self.audit_prompt()
        return self.audit_note(self.judge(prompt, 2500, [JUDGE_MODEL, MAIN_MODEL], governed=False)) if prompt else ""

    def audit_note(self, result: dict[str, Any] | None) -> str:
        self.log("audit", result=result)
        named = _audit_fits(result)
        if not named:
            return ""
        why = f" ({result.get('reason')})" if result.get("reason") else ""
        return ("An independent check thinks these listings may meet every requirement: " + ", ".join(named) + why
                + ". Verify them (details, stock, price) and buy the right one; decline only if each one truly fails.")


def _dicts_in(node: Any, level: int = 0) -> Any:
    """Every object inside a JSON value, outermost first (pre-order), at most six levels down."""
    if level > 6:
        return
    if isinstance(node, dict):
        yield node
        for part in node.values():
            if isinstance(part, (dict, list)):
                yield from _dicts_in(part, level + 1)
    elif isinstance(node, list):
        for part in node:
            yield from _dicts_in(part, level + 1)


def _priced(fits: list[tuple[str, float | None]], limit: int) -> str:
    """'id (price), id (price)' for the first `limit` of (id, price) pairs; an unknown price is left out."""
    return ", ".join(f"{i} ({p:g})" if p is not None else i for i, p in fits[:limit])


def _first_id(record: dict[str, Any]) -> str | None:
    """The first id-shaped string a record holds under a key that says id."""
    return next((v for k, v in record.items() if isinstance(v, str) and "id" in str(k).lower() and _id_like(v)), None)


def _coded(text: str) -> bool:
    """A value that is a code rather than a word: one token of letters, figures, dashes or underscores with a figure."""
    return re_search(r"\d", text) is not None and re_fullmatch(r"[A-Za-z0-9_\-]+", text) is not None


def _inner_of(observation: Any) -> Any:
    """A two-part result's own object (its first object value), else the result itself."""
    if isinstance(observation, dict) and len(observation) == 2:
        return next((part for part in observation.values() if isinstance(part, dict)), observation)
    return observation


def _count_of(record: dict[str, Any]) -> int | None:
    """The first whole number a result holds under a key that is not about paging (a search's match count)."""
    return next((v for k, v in record.items() if isinstance(v, int) and not isinstance(v, bool) and not _paging_key(k)), None)


def _row_list(record: dict[str, Any]) -> list[dict[str, Any]] | None:
    """The first non-empty list of objects among a record's values (search rows, basket lines)."""
    return next((part for part in record.values() if isinstance(part, list) and part and all(isinstance(x, dict) for x in part)), None)


def _plain_facts(record: dict[str, Any]) -> dict[str, Any] | None:
    """The first non-empty object of plain values among a record's values (a listing's facts)."""
    return next((part for part in record.values() if isinstance(part, dict) and part and all(isinstance(x, (str, int, float)) for x in part.values())), None)


def _nested(record: dict[str, Any]) -> dict[str, Any]:
    """The first object among a record's values ({} when none)."""
    return next((part for part in record.values() if isinstance(part, dict)), {})


def _sheet_copy(record: dict[str, Any]) -> dict[str, Any]:
    """A listing record as kept: nested objects whole, every other value clipped."""
    return {key: part if isinstance(part, dict) else _clip(part, 160) for key, part in record.items()}


def _row_copy(row: dict[str, Any]) -> dict[str, Any]:
    """A search row as kept: plain values only, long texts left out."""
    return {key: part for key, part in row.items() if isinstance(part, (str, int, float, bool)) and not (isinstance(part, str) and len(part) > 160)}


def _tool_book(policy: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """The world's tools (OpenAI function format) and each one's argument schema (an empty object schema when none)."""
    tools = [t for t in policy.get("tools") or [] if isinstance(t, dict) and isinstance(t.get("function"), dict)]
    book: dict[str, dict[str, Any]] = {}
    for tool in tools:
        spec = tool["function"]
        book[spec["name"]] = spec.get("parameters") or {"type": "object", "properties": {}}
    return tools, book


_NARROWING = ((1, ("order", "decline"), False), (3, ("order", "decline", "cart"), False),
              (7, ("order", "decline", "cart", "cart_view", "view"), True))   # (steps left at most, roles kept, only before an order or after a refusal)


def _results_of(reply: dict[str, Any]) -> list[Any]:
    """The observations a world reply carries, one per action sent."""
    many = reply.get("observations")
    return many if isinstance(many, list) else [reply.get("observation")]


def _add_mode(values: list[Any]) -> Any:
    """The value of a cart mode switch that adds (by its words), else the first that does not remove, else the first."""
    return next((v for v in values if re_search(_ADD_WORDS, str(v))), None) or next((v for v in values if not re_search(_REMOVE_WORDS, str(v))), values[0])


def _filler(spec: dict[str, Any], text: str) -> Any:
    """A required argument's value in a finish the code sends: an enum's first value, the remark for a free text, true
    for a flag, a count of one at least; _NOTHING for anything else."""
    kinds = _kinds(spec)
    if spec.get("enum"):
        return spec["enum"][0]
    if "string" in kinds:
        return text[: spec.get("maxLength", len(text))]
    if "boolean" in kinds:
        return True
    if "integer" in kinds or "number" in kinds:
        return max(1, spec.get("minimum", 1))
    return _NOTHING


def _identity(values: list[str]) -> bool:
    """Values that name an identity rather than a choice: three or more, all different, each long or a long code."""
    return len(values) >= 3 and len(set(values)) == len(values) and all(len(v.split()) >= 5 or (re_search(r"\d", v) and len(v) >= 12) for v in values)


def _audit_fits(result: Any) -> list[str]:
    return [str(x) for x in (result or {}).get("possible_fits") or [] if isinstance(x, (str, int))][:5] if isinstance(result, dict) else []


def _trim_rows(node: Any, level: int = 0) -> Any:
    """A search result for the loop model's eyes (C7): in every list of listing rows, a text longer than ROW_TEXT is cut
    (the records the code keeps stay whole; a lookup's records, several listings' included, are shown whole)."""
    if level > 4:
        return node
    if isinstance(node, dict):
        return {key: _trim_rows(part, level + 1) for key, part in node.items()}
    if not isinstance(node, list):
        return node
    if node and all(isinstance(x, dict) for x in node) and any(_rid(x) for x in node):
        return [{key: (part[:ROW_TEXT] + "..." if isinstance(part, str) and len(part) > ROW_TEXT else part) for key, part in row.items()} for row in node]
    return [_trim_rows(part, level + 1) for part in node]


class Lens:
    """What the loop model is shown and what the episode keeps of the store: the status line under every turn, the
    requirement ledger, the proven fits, search coverage, shopper lines found in results, the menu of properties, and
    the records of listings opened and rows seen."""

    def requirement_line(self, k: int, empty: str, middle: list[str]) -> str:
        """One item's requirements now ('(stated)' and '(revealed by the shopper)' until the listener gave a full list),
        then `middle`, what is no longer required and what the shopper does not care about."""
        item = self.item_list()[k]
        if item["current"] is not None:
            parts = self.item_reqs(k)
        else:
            parts = [f"{self.ref_form(k, r)} (stated)" for r in item["stated"]] + [f"{self.ref_form(k, r)} (revealed by the shopper)" for r in item["revealed"]]
        pieces = ["; ".join(parts) if parts else empty] + middle
        if item["dropped"]:
            pieces.append("no longer required: " + "; ".join(item["dropped"]))
        if item["free"]:
            pieces.append("shopper does not care about: " + ", ".join(item["free"]))
        return "; ".join(pieces)

    def ledger(self) -> str:
        """The requirements now (M4): one line for one item (with the budget and quantity); per item for several, with
        the budget of the whole order."""
        items = self.item_list()
        budget = f"total price at most {self.budget_now} {self.plan.get('currency') or ''}".rstrip() if self.budget_now is not None else ""
        if len(items) <= 1:
            return self.requirement_line(0, "see the request", ([budget] if budget else []) + [f"quantity {items[0]['quantity']}"])
        text = " | ".join(f"item {k + 1} ({self.item_name(k)}, quantity {item['quantity']}): {self.item_ledger(k)}" for k, item in enumerate(items))
        return text + (f" | {budget} for the whole order" if budget else "")

    def status(self) -> str:
        """The status under the newest reply: steps, messages and time; the requirements; per item its cart line; a
        waiting question; story hints; the proven fits when they changed; sold-out listings; the finishing advice."""
        items = self.item_list()
        several = len(items) > 1
        left = self.steps_left()
        sent = f"messages sent {self.messages_used}" + (f" of {self.message_budget}" if self.message_budget is not None else "")
        text = f"[status] steps used {self.step} of {self.max_steps}, {left} left; {sent}; about {int(max(0, self.time_left() - FORCE_SECONDS))} s left." + self.open_note()
        text += "\n[requirements now] " + self.ledger()
        if several:
            text += "\n[items] " + " | ".join(self.item_status(k) for k in range(len(items)))
            layout = self.cart_layout()
            if layout["unowned"]:
                text += (" | in the cart, but which requested item each is could not be told from the store's labels: " + ", ".join(layout["unowned"])
                         + " (check that each is one of the items without a line)") if layout["unclear"] else (
                    " | in the cart but of no requested item: " + ", ".join(layout["unowned"]))
            text += ". The order needs exactly one line per item, at its quantity, and no other line."
        if self.planner_on and self.ask_wait is not None and 0 <= self.ask_wait < len(items):
            text += f"\n[questions] the shopper is asked about the {self.item_name(self.ask_wait)} once two of its listings' details have been opened: open them next."
        hints = self.hints()
        if hints:
            text += ("\n[story hints] " + "; ".join(f"{p} (likely {v})" if v else p for p, v in hints)
                     + ": ask about these before anything else, then prefer the fit that matches; never reject an item or decline over a hint.")
        text += self.fits_line()
        if self.dead_ids:
            text += "\n[sold out] " + ", ".join(sorted(self.dead_ids)[:6]) + ": never order these."
        return text + self.pace_advice(left, several)

    def open_note(self) -> str:
        """The tools closed this turn, named under the fixed tool list (C1): the open ones once the steps run short, else
        that the planner sends the questions."""
        every = {t["function"]["name"] for t in self.tools}
        names = self.open_names()
        closed = every - names
        if not closed:
            return ""
        if closed - {self.roles.get("message")}:
            return " Tools open now: " + ", ".join(sorted(names)) + " (other calls are not run)."
        return " Questions to the shopper go out through the planner, not through your calls."

    def pace_advice(self, left: int, several: bool) -> str:
        one = "one verified line per requested item" if several else "one verified line"
        if left <= 2:
            return " LAST STEPS: order now if the cart holds a fit; decline only when no listing fits at all."
        if left <= 5 or self.time_left() < WRAP_UP_SECONDS:
            tail = " and order it (the code re-reads its stock right before the order)" if self.code_rereads() else ", re-check its stock, then order it"
            return f" FINISH NOW: fix the cart to {one}{tail}; decline only if nothing you opened can fit."
        if self.order_attempts == 0 and left <= 14:
            best = "your best verified fit of each requested item" if several else "your best verified fit"
            return (f" Steps are running low: within the next few steps put {best} in the cart and order; searching and reading details end when 7 steps "
                    "remain, and a refused order needs about 4 steps to repair.")
        return ""

    def shown_change(self, line: str) -> str | None:
        """The fits line shown before this one when they differ (this one becomes the shown one), else None."""
        if line == self.fits_shown:
            return None
        before, self.fits_shown = self.fits_shown, line
        return before

    def fits_line(self) -> str:
        """The proven fits (per item when there are several), shown to the loop whenever the set changes (the v3 line keeps
        a ranked list and a proven backup)."""
        items = self.item_list()
        if len(items) > 1:
            fits_by = [self.proven(k) for k in range(len(items))]
            line = " | ".join(f"item {k + 1} ({self.item_name(k)}): " + (_priced(fits, 4) or "none yet") for k, fits in enumerate(fits_by))
            before = self.shown_change(line)
            if before is None:
                return ""
            if any(fits_by):
                return ("\n[fits by the store's facts, per item] opened listings whose own facts state every current requirement of their item, within "
                        "budget and in stock, by price: " + line + ".")
            return "\n[fits by the store's facts] no opened listing states every current requirement of its item now." if before else ""
        fits = self.proven(0)
        before = self.shown_change(_priced(fits, 5))
        if before is None:
            return ""
        if not fits:
            return "\n[fits by the store's facts] none of the opened listings states every current requirement in its own facts now." if before else ""
        tail = " Only one so far: a second fit is the backup if this one sells out or its price moves." if len(fits) == 1 and self.order_attempts == 0 else ""
        favourite = self.preferred(fits, 0) if len(fits) > 1 and self.hints(0) else fits[0][0]
        if favourite != fits[0][0]:
            tail += f" {favourite} matches the story's hint: prefer it unless the shopper's own words or a cheapest rule say otherwise."
        return ("\n[fits by the store's facts] opened listings whose own facts state every current requirement, within budget and in stock, by price: "
                + _priced(fits, 5) + "." + tail)

    def page_note(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """How many matches of a search are still unseen (counted over its pages, for searches of 60 matches or fewer)."""
        inner = _inner_of(observation) if name == self.roles.get("search") else None
        total = _count_of(inner) if isinstance(inner, dict) else None
        if total is None:
            return ""
        fields = self.fields_of(name)
        unpaged = {k: v for k, v in args.items() if not _paging_key(k)}
        words = " ".join(str(v) for k, v in unpaged.items() if isinstance(v, str) and not (fields.get(k) or {}).get("enum"))
        entry = self.coverage.setdefault(name + _compact(unpaged), {"label": words, "total": total, "seen": set()})
        entry["total"] = total
        entry["seen"].update(i for i in (_first_id(row) for row in _row_list(inner) or []) if i)
        left = total - len(entry["seen"])
        if left <= 0 or total > 60:
            return ""
        return f"This search matched {total} listings; {len(entry['seen'])} of them seen so far, {left} more on its further pages."

    def note_observation(self, name: str, observation: Any, at: int = 0) -> str:
        """Code notes on one result: a used-up budget, a refused order (counted, the order check re-armed), shopper lines
        carried by a result that is no reply to a message; every id-shaped value is remembered."""
        if isinstance(observation, (dict, list)):
            self.seen_ids |= _ids_in(observation)
        if not isinstance(observation, dict):
            return ""
        notes = []
        if observation.get("error") == "budget_exceeded":
            if name == self.roles.get("message") or self.message_budget is not None:
                self.message_budget = self.messages_used if self.message_budget is None else min(self.message_budget, self.messages_used)
            notes.append("That budget is used up; do not call this tool again.")
        if "refusal" in observation:
            self.refusals, self.refused_at, self.order_checked = self.refusals + 1, max(self.refused_at, at), False
            notes.append("THE ORDER WAS REFUSED and the episode continues; the cart is unchanged. Apply every change in the refusal, fix the cart "
                         "(remove any line that is no longer acceptable, such as a sold-out item), re-check stock and price of the new pick, and order again.")
            return " ".join(notes)
        carried = [] if len(observation) < 2 or name == self.roles.get("message") else [
            line for part in observation.values() if isinstance(part, list) and part and all(isinstance(v, str) for v in part) for line in _long_lines(part)]
        if carried:
            notes.append("This result carries a message from the shopper (a change). Apply it: " + " | ".join(carried[:4]))
        return " ".join(notes)

    def property_menu(self, k: int | None = None) -> tuple[str, int]:
        """The properties the opened listings carry (of item k's own listings when there are several), with counts and
        sample values; and how many fact sets were read."""
        menu: dict[str, list[Any]] = {}             # label -> [listings carrying it, up to five sample values]
        sets = 0
        if len(self.item_list()) > 1:
            sources = [self.sheets[i] for i in self.own_sheets(k)] if k is not None else []
        else:
            sources = self.records
        for node in (d for source in sources for d in _dicts_in(source)):
            short = [(key, value) for key, value in node.items() if isinstance(value, str) and 0 < len(value) <= 70]
            if len(short) < 5:
                continue
            sets += 1
            for key, value in short:
                if _coded(value) and ("-" in value or "_" in value):
                    continue
                entry = menu.setdefault(re_sub(r"[_.]+", " ", str(key)).strip().lower(), [0, []])
                entry[0] += 1
                if value.lower() not in entry[1] and len(entry[1]) < 5:
                    entry[1].append(value.lower())
        ranked = sorted(menu, key=lambda label: -menu[label][0])[:28]
        return "\n".join(f"- {label} (in {menu[label][0]} listings): " + " | ".join(menu[label][1]) for label in ranked), sets

    def row_labels(self) -> str:
        """Short values that recur under one key of the records seen (2 to 8 different ones, one seen twice at least):
        the store's labels, for the checker to tell a category from its neighbours."""
        tally: dict[str, dict[str, int]] = {}
        for node in (d for record in self.records for d in _dicts_in(record) if len(d) >= 4):
            for key, value in node.items():
                if isinstance(value, str) and 0 < len(value) <= 40 and not _coded(value):
                    bucket = tally.setdefault(str(key), {})
                    bucket[value] = bucket.get(value, 0) + 1
        out = []
        for key, bucket in tally.items():
            if 2 <= len(bucket) <= 8 and max(bucket.values()) >= 2 and sum(bucket.values()) >= 4:
                ranked = sorted(bucket.items(), key=lambda pair: -pair[1])
                out.append(f"- {key}: " + " | ".join(f"{value} (x{count})" for value, count in ranked))
        return "\n".join(out[:12])

    def remember(self, name: str, observation: Any) -> None:
        """Keep the record of every opened listing (one carrying a facts object, short texts clipped) and every search row
        (plain values, long texts left out); a page of rows mostly without facts counts as a search."""
        if not isinstance(observation, dict):
            return
        inner = observation
        if len(observation) == 2:
            inner = next((part for part in reversed(list(observation.values())) if isinstance(part, dict)), observation)
        ident = _first_id(inner)
        if ident and _plain_facts(inner) is not None:
            self.sheets[ident] = _sheet_copy(inner)
        rows = _row_list(inner)
        if rows is None or name in (self.roles.get("cart_view"), self.roles.get("cart")):
            return
        detailed = 0
        for row in rows:
            key = _first_id(row)
            if not key:
                continue
            self.rows[key] = _row_copy(row)
            if _plain_facts(row) is not None:
                self.sheets[key] = _sheet_copy(row)
                detailed += 1
        self.searches_done += 1 if detailed * 2 < len(rows) else 0

    def latest_price(self, item: str) -> float | None:
        """The listing's newest price in any record (a cart or bag view after a price move included)."""
        for record in reversed(self.records):
            for node in _dicts_in(record):
                if any(isinstance(v, str) and v == item for v in node.values()):
                    price = self.price_of(node)
                    if price is not None:
                        return price
        return self.price_of(self.sheets.get(item) or self.rows.get(item) or {})


def _token_list(text: Any) -> list[str]:
    return re_findall(r"[a-z0-9]+", str(text).lower())


def _covers(words: set[str], other: Any) -> bool:
    """A property's words (type left out) and another property's: one holds the other ('heel type' and 'heel')."""
    have = set(_plain(str(other)))
    core = have - {"type"}
    return words <= have or (bool(core) and core <= words)


class Rules:
    """The store's literal rule applied to candidates (a requirement is met when the listing's own fact for its
    property states the value): proven fits, plausible ones, failures, and the notes that hold a cart add, an order or a
    decline while the rule says otherwise."""

    def finish_side(self, tool: str, key: str, value: Any) -> str | None:
        """'order' or 'decline' for one value of a finishing tool's mode switch, from its own words and the clause of
        the tool's description that names it (R3, R14)."""
        spec = ((self.schemas.get(tool) or {}).get("properties") or {}).get(key)
        values = list(spec.get("enum") or []) if isinstance(spec, dict) else []
        if value not in values:
            return _finish_side(value)
        slot = f"{tool}|{key}"
        if slot not in self.side_cache:
            desc = next((t["function"].get("description") for t in self.tools if t["function"].get("name") == tool), "")
            self.side_cache[slot] = _enum_sides(desc, values)
        return self.side_cache[slot].get(str(value))

    def intent(self, name: str, args: dict[str, Any]) -> str | None:
        """'order' or 'decline' for a call of a finishing tool; one tool may do both, told apart by its mode argument (the
        reading's finishing modes first, then the side the mode value's own words say, else its first value orders)."""
        order, decline = self.roles.get("order"), self.roles.get("decline")
        if name not in (order, decline):
            return None
        if order != decline:
            return "order" if name == order else "decline"
        matched = [side for side in ("decline", "order") if self.finish_args.get(side) and all(args.get(k) == v for k, v in self.finish_args[side].items())]
        if matched:
            return matched[0]
        fields = self.fields_of(name)
        mode = next((key for key, spec in fields.items() if isinstance(spec, dict) and spec.get("enum") and args.get(key) is not None), None)
        if mode is None:
            return "order"
        return self.finish_side(name, mode, args[mode]) or ("order" if args[mode] == fields[mode]["enum"][0] else "decline")

    def mode_signature(self, name: str, args: dict[str, Any]) -> str:
        """A call's mode switches (its enum arguments) as one signature (a cart add and a removal differ by it)."""
        fields = (self.schemas.get(name) or {}).get("properties") or {}
        return _compact({k: v for k, v in args.items() if isinstance(fields.get(k), dict) and "enum" in fields[k]})

    def sheets_stating(self, need: str, k: int | None = None) -> tuple[list[str], list[str]]:
        """Opened listings (of item k, when there are several) whose own fact for the property states the value (or whose
        title does, when they carry no fact for it), and those whose fact states something else."""
        prop, _, value = need.partition(":")
        named = {w for w in _token_list(prop) if w != "type"}
        wanted = set(_token_list(value))
        bounded = re_search(r"\d", value) and re_search(r"(?i)most|least|under|over|up to|between", value)
        if not named or not wanted or bounded:
            return [], []
        stating, other = [], []
        for ident in [i for i in self.sheets if k is None or len(self.item_list()) <= 1 or self.item_of(i) == k]:
            sheet = self.sheets[ident]
            facts = _nested(sheet)
            keys = [key for key in facts if named <= set(_token_list(str(key).replace("_", " ")))]
            texts = [str(facts[key]).lower() for key in keys] or [" ".join(str(v) for v in sheet.values() if isinstance(v, str)).lower()]
            if any(wanted <= set(_token_list(text)) for text in texts):
                stating.append(ident)
            elif keys:
                other.append(ident)
        return stating, other

    def hints(self, k: int | None = None) -> list[tuple[str, str]]:
        """The story's hints from the setup for item k (every item's when None), (property, likely value): properties the
        request points at without stating a value. They choose the questions and break ties among fits; they never reject
        an item (on the story pack pass 6b lost five tasks by hunting for story details as if they were requirements)."""
        items = self.item_list()
        out: list[tuple[str, str]] = []
        for j in ([k] if k is not None else range(len(items))):
            if not (isinstance(j, int) and 0 <= j < len(items)):
                continue
            settled = [prop for prop, _ in self.demands(j)] + list(items[j]["free"])
            for hint in items[j]["hints"]:
                if isinstance(hint, dict):
                    prop, likely = str(hint.get("property")).strip().lower(), str(hint.get("likely") or "").strip().lower()
                else:
                    prop, likely = str(hint or "").strip().lower(), ""
                words = set(_plain(prop)) - {"type"}
                if words and not any(_covers(words, s) for s in settled) and prop not in [p for p, _ in out]:
                    out.append((prop, likely))
        return out[:4]

    def preferred(self, fits: list[tuple[str, float | None]], k: int | None = None) -> str:
        """Among the proven fits of item k, the cheapest whose own facts state a hint's likely value, else the cheapest; a
        cheapest or best rule outranks any hint."""
        if not fits:
            return ""
        if self.plan.get("priority") in ("cheapest", "best"):
            return fits[0][0]
        k = self.item_k(k) if k is not None or len(self.item_list()) <= 1 else self.item_of(fits[0][0])
        product, hinted = self.spare(k), self.hints(k)
        return next((ident for ident, _ in fits if any(v and _reading(self.sheets.get(ident) or {}, p, v, product)[0] == "yes" for p, v in hinted)), fits[0][0])

    def cart_args(self, ident: str, quantity: int | None = None) -> dict[str, Any]:
        """Arguments that put one listing in the cart at the required quantity, read from the cart tool's schema (a cart
        tool taking a list of lines gets the current lines plus this one)."""
        name = self.roles.get("cart") or ""
        count = quantity if isinstance(quantity, int) and not isinstance(quantity, bool) and quantity > 0 else self.quantity_of(ident)
        if self.array_cart():
            return self.basket_args([(i, q) for i, q in self.cart_qty.items() if i != ident] + [(ident, count)]) or {}
        fields = self.fields_of(name)
        texts = [key for key, spec in fields.items() if isinstance(spec, dict) and "string" in _kinds(spec) and not spec.get("enum")]
        slot = next((key for key in (self.schemas.get(name) or {}).get("required") or [] if key in texts), texts[0] if texts else None)
        args: dict[str, Any] = {}
        for key, spec in ((k, s) for k, s in fields.items() if isinstance(s, dict)):
            if spec.get("enum"):
                args[key] = _add_mode(list(spec["enum"]))
            elif "integer" in _kinds(spec) or "number" in _kinds(spec):
                args[key] = max(count, spec.get("minimum", 1))
            elif key == slot:
                args[key] = ident
        return args

    def demands(self, k: int | None = None) -> list[tuple[str, str]]:
        """The current requirements of item k (of the one item when None; of every item when there are several) as
        (property, value) pairs the store's rule can read."""
        items = self.item_list()
        if k is None and len(items) > 1:
            return _need_pairs(list(dict.fromkeys(r for j in range(len(items)) for r in self.item_reqs(j))))
        k = 0 if k is None else k
        return _need_pairs(self.item_reqs(k)) if 0 <= k < len(items) else []

    def affordable(self, record: dict[str, Any], k: int | None = None) -> bool:
        """Price times the quantity of the listing's item within the budget (the whole order's: each line alone must fit
        it; the cart check adds the lines up), and not shown sold out."""
        price, cap = self.price_of(record), self.budget_now
        count = self.quantity_of(_rid(record) if isinstance(record, dict) else None, k)
        over = _num(cap) and price is not None and price * count > cap + 1e-9
        return not over and self.stock_of(record) is not False

    def item_sheets(self, k: int) -> Any:
        """Item k's opened listings that could be bought: its own (one item: not on another shelf than the one the opened
        listings point to), within the budget and not shown sold out."""
        several = len(self.item_list()) > 1
        top = "" if several else self.top_shelf()
        for ident, sheet in self.sheets.items():
            mine = self.item_of(ident) == k if several else not (top and self.shelf_of(sheet) and self.shelf_of(sheet) != top)
            if mine and self.affordable(sheet, k):
                yield ident, sheet

    def proven(self, k: int | None = None) -> list[tuple[str, float | None]]:
        """Opened listings of item k that state every current requirement of it by the store's rule, within the budget and
        not shown as sold out, on the item's own category; by price (the v3 line's ranked fits)."""
        k = self.item_k(k)
        if k is None:
            return []
        wants = self.demands(k)
        if not wants:
            return []
        product = self.spare(k)
        found = [(ident, self.latest_price(ident)) for ident, sheet in self.item_sheets(k)
                 if all(_listed_reading(sheet, p, v, product)[0] == "yes" for p, v in wants) and not self.redirect_fails(ident)]
        return sorted(found, key=lambda pair: (pair[1] is None, pair[1] or 0.0))

    def plausible(self, k: int | None = None) -> list[tuple[str, float | None]]:
        """Opened listings of item k none of whose own facts contradicts a current requirement (each read as yes or
        unshown), within the budget and not shown sold out, on the item's own category; the most requirements proven
        first, then price. Used only where the choice is between one of them and a decline: in race 1 of suite 160 no
        decline scored (0 of 381)."""
        k = self.item_k(k)
        if k is None:
            return []
        wants, product = self.demands(k), self.spare(k)
        scored = []
        for ident, sheet in self.item_sheets(k):
            verdicts = [_listed_reading(sheet, p, v, product)[0] for p, v in wants]
            if "no" not in verdicts and not self.redirect_fails(ident):
                scored.append((ident, self.latest_price(ident), verdicts.count("yes")))
        scored.sort(key=lambda row: (-row[2], row[1] is None, row[1] or 0.0))
        return [(ident, price) for ident, price, _ in scored]

    def top_shelf(self) -> str:
        """The shelf the opened listings point to: the one named most like the product, then the most opened (listings read
        on a pointer's chain are no candidates, P4)."""
        product = {_one(w) for w in _words(self.plan.get("product") or "", False)}
        pointers = self.pointer_ids()
        shelves: dict[str, int] = {}
        for ident, sheet in self.sheets.items():
            label = self.shelf_of(sheet) if ident not in pointers else ""
            if label:
                shelves[label] = shelves.get(label, 0) + 1
        if not shelves:
            return ""
        return max(shelves, key=lambda label: (len(product & {_one(w) for w in _words(label, False)}), shelves[label]))

    def rule_fails(self, item: str) -> list[str]:
        """The current requirements of its item that an opened listing's own facts state otherwise (the store's rule; none
        when unopened, or when it belongs to no requested item: the cart check names those), and its redirect failures."""
        sheet = self.sheets.get(item)
        k = self.item_of(item) if sheet is not None else None
        if k is None:
            return []
        product = self.spare(k)
        fails = []
        for prop, value in self.demands(k):
            verdict, shown = _listed_reading(sheet, prop, value, product)
            if verdict == "no":
                fails.append(f"{prop}: {value} (its own fact says {shown})")
        return fails + self.redirect_fails(item)

    def rule_check(self, item: str, adding: bool) -> str:
        """The store's rule on a listing about to be carted or ordered (the v3 line reads the pick's facts first, and a
        fact named for a property that states another value loses whatever the title says)."""
        if item not in self.sheets:
            if adding and self.sheets and self.roles.get("details") and self.steps_left() > 8:
                return f"The details of {item} have not been opened: the store grades a listing by its own facts, which only the details show. Open them first."
            return ""
        fails = self.rule_fails(item)
        if not fails:
            return self.notes_note(item)
        return (f"By the store's own facts {item} does not meet: " + "; ".join(fails[:4])
                + ". The store reads a requirement from the listing's own fact for that property, not from the title or a look-alike word.")

    def cheaper_note(self, item: str) -> str:
        """Cheapest tasks, before an order: a cheapest walk when one is due (its summary goes to the next turn), then the
        proven fits of the same item cheaper than the pick and cheaper rows of its shelf never opened."""
        if self.plan.get("priority") != "cheapest":
            return ""
        owner = self.item_of(item)
        if owner is not None and self.walk_due(owner) and self.can_spend(3, owner):
            self.tell_later = self.ceiling_walk(owner) or self.tell_later
        price = self.latest_price(item)
        if price is None:
            return ""
        k = self.item_of(item)
        found = [self.cheaper_fits(item, k, price), self.cheaper_rows(item, k, price)]
        notes = [note for note in found if note]
        if not notes:
            return ""
        return "The request asks for the cheapest fitting item" + self.of_item(k) + ": " + "; ".join(notes) + ". Order the cheapest one that fits."

    def cheaper_fits(self, item: str, k: int | None, price: float) -> str:
        below = [_priced([(i, p)], 1) for i, p in (self.proven(k) if k is not None else []) if i != item and p is not None and p < price]
        if not below or self.steps_left() <= 4:
            return ""
        return f"by the store's own facts these opened listings meet every current requirement and cost less than {item} ({price:g}): " + ", ".join(below[:4])

    def cheaper_rows(self, item: str, k: int | None, price: float) -> str:
        """Cheaper rows of the pick's shelf never opened, those that carry a required value first (by their own words or
        a word search for the value that returned them), and the unseen pages of searches whose words hold a required
        value; plain rows only when neither exists (E6: a cheap row carrying no required value seldom fits)."""
        shelf = self.shelf_of(self.sheets.get(item) or self.rows.get(item) or {})
        found = []
        for ident, row in self.rows.items():
            if ident in self.sheets or not shelf or self.shelf_of(row) != shelf:
                continue
            cost = self.price_of(row)
            if cost is not None and cost < price and self.affordable(row, k):
                found.append((-(self.carries(k, ident) if k is not None else 0), cost, ident))
        pages = self.unseen_value_searches(k) if k is not None else []
        if not (found or pages) or self.steps_left() <= 9:
            return ""
        carriers = [row for row in found if row[0] < 0]
        parts = []
        if pages:
            parts.append("these searches for a required value have matches never seen: " + ", ".join(pages) + "; read their further pages first, a cheaper fit may be there")
        if carriers or not pages:
            parts.append("cheaper listings on the same shelf were seen in results but never opened" + (" that carry a required value" if carriers else "") + ": "
                         + ", ".join(f"{i} ({p:g})" for _, p, i in sorted(carriers or found)[:5]) + "; open them, cheapest first, before ordering")
        return "; ".join(parts)

    def unseen_value_searches(self, k: int) -> list[str]:
        """Searches whose words hold one of item k's required values and whose matches were not all seen although the
        store shows that many (three at most)."""
        values = self.walk_values(k)
        depth = self.visible_rows() or 60
        out = []
        for entry in self.coverage.values():
            seen, total = len(entry["seen"]), entry["total"]
            if entry["label"] and seen < total <= depth and any(_stated(v, entry["label"]) for v in values):
                out.append(f"'{entry['label']}' ({total} matched, {seen} seen)")
        return out[:3]

    def order_note(self, item: str) -> str:
        """Once per listing and requirement version before an order: the store's rule, then the cheapest note."""
        key = f"{item}|{self.ledger_version}|order"
        fresh = bool(item) and key not in self.rule_told
        if fresh:
            self.rule_told.add(key)
        return (self.rule_check(item, False) or self.cheaper_note(item)) if fresh else ""

    def decline_note(self) -> str:
        """Before a decline (once per requirement version): the proven fits when every item has some, else the unopened
        rows and unseen pages of the items still without one."""
        key = f"decline|{self.ledger_version}"
        if key in self.rule_told or self.steps_left() <= 3 or self.time_left() < WRAP_UP_SECONDS:
            return ""
        fits_by = [self.proven(k) for k in range(len(self.item_list()))]
        note = self.fits_named(fits_by) if all(fits_by) else self.gaps_named(fits_by)
        if note:
            self.rule_told.add(key)
        return note

    def fits_named(self, fits_by: list[list[tuple[str, float | None]]]) -> str:
        if len(fits_by) == 1:
            return ("By the store's own facts these opened listings state every current requirement and are within the budget and not shown out of stock: "
                    + _priced(fits_by[0], 5) + ". Re-read the best one (details, stock, price), cart it and order it; decline only if each one truly fails.")
        per = " | ".join(f"item {k + 1} ({self.item_name(k)}): {_priced(fits, 3)}" for k, fits in enumerate(fits_by))
        return ("By the store's own facts every requested item has opened listings that state all its current requirements and are within the budget "
                "and not shown out of stock: " + per + ". Put the best one of each item in the cart (one line per item), re-read them and order; "
                "decline only if an item truly has no fit.")

    def unseen_searches(self) -> list[str]:
        """Searches of 60 matches or fewer whose matches were not all seen (three at most)."""
        out = []
        for entry in self.coverage.values():
            seen, total = len(entry["seen"]), entry["total"]
            if entry["label"] and seen < total <= 60:
                out.append(f"'{entry['label']}' ({total} matched, {seen} seen)")
        return out[:3]

    def gaps_named(self, fits_by: list[list[tuple[str, float | None]]]) -> str:
        several = len(fits_by) > 1
        lacking = [k for k, fits in enumerate(fits_by) if not fits]
        notes: list[str] = []
        if self.steps_left() > 6:
            for k in lacking:
                unread = self.unread_candidates(k)
                if unread:
                    whose = f"for item {k + 1} ({self.item_name(k)}), " if several else ""
                    notes.append(whose + "these listings seen in results were never opened: " + ", ".join(unread)
                                 + "; open them, since their facts decide and their titles do not")
            unseen = self.unseen_searches()
            if unseen:
                notes.append("these searches have matches you never saw: " + ", ".join(unseen) + "; go through their further pages")
        if not notes:
            return ""
        of = " of " + ", ".join(f"item {k + 1} ({self.item_name(k)})" for k in lacking) if several else ""
        return f"No opened listing states every current requirement{of} yet, but before declining: " + "; ".join(notes) + ". Decline only if each one fails."

    def unread_candidates(self, k: int | None = None) -> list[str]:
        """Listings of item k seen in results, on its category, affordable and never opened: those whose own words carry a
        required value first, then the cheaper."""
        k = self.item_k(k)
        if k is None:
            return []
        several = len(self.item_list()) > 1
        top = "" if several else self.top_shelf()
        wanted = [value for _, value in self.demands(k) if _bound(value) is None]
        scored = []
        for ident, row in self.rows.items():
            if ident in self.sheets or not self.affordable(row, k):
                continue
            mine = self.item_of(ident) == k if several else not (top and self.shelf_of(row) and self.shelf_of(row) != top)
            if mine:
                words = " ".join(v for v in row.values() if isinstance(v, str))
                cost = self.price_of(row)
                scored.append((-len([v for v in wanted if _stated(v, words)]), float("inf") if cost is None else cost, ident))
        scored.sort()
        return [ident if cost == float("inf") else f"{ident} ({cost:g})" for _, cost, ident in scored[:5]]

    def quantity_warning(self, name: str, args: dict[str, Any]) -> str:
        """A cart add whose count differs from the quantity of the listing's item (M3)."""
        if self.cart_removal(name, args):
            return ""
        if self.add_signature is not None and self.mode_signature(name, args) != self.add_signature:
            return ""
        target, _ = self.call_line(name, args)
        items = self.item_list()
        k = 0 if len(items) == 1 else (self.item_of(target) if target else None)
        if k is None:
            return ""
        wanted = items[k]["quantity"]
        for key, spec in (self.schemas[name].get("properties") or {}).items():
            if isinstance(spec, dict) and spec.get("type") == "integer" and "enum" not in spec:
                value = args.get(key, spec.get("default", 1))
                if isinstance(value, int) and value != wanted:
                    return f"the request needs a quantity of {wanted} of one listing{self.of_item(k)}, but this call asks for {value}."
        return ""

    def story_scores(self) -> dict[str, float]:
        """How strongly each seen row's words echo the request's own words, each word weighted by how few of the seen
        rows carry it (a word every row carries says nothing): the tie-break for picks the code makes without a model."""
        texts = {i: {_one(w) for w in _words(" ".join(str(v) for v in row.values() if isinstance(v, str)), False)} for i, row in self.rows.items()}
        if not texts:
            return {}
        asked = {_one(w) for w in _words(self.policy.get("query") or "", False) if len(w) >= 3 and not w.isdigit()}
        df = {w: sum(1 for t in texts.values() if w in t) for w in asked}
        n = len(texts)
        return {i: sum(1.0 - df[w] / n for w in asked if w in t) for i, t in texts.items()}

    def row_picks(self, k: int | None = None, any_shelf: bool = False) -> list[tuple[str, float | None]]:
        """Listings of item k seen in search rows (never failing an opened fact), in stock and within the budget: rows whose
        words carry more of the item's requirement values first, then those that echo more of the request's rarer words,
        then the cheaper. One item: on the opened listings' category (any category for a search by code); several items:
        the rows that belong to item k (a search by code also keeps rows of no known item)."""
        k = self.item_k(k)
        if k is None:
            return []
        several = len(self.item_list()) > 1
        top = "" if any_shelf or several else self.top_shelf()
        wanted = [value for _, value in self.demands(k)]
        story = self.story_scores()
        pool = []
        for ident, row in self.rows.items():
            view = self.flat.get(ident) or row
            if ident in self.dead_ids or self.listing_stock(ident) is False or not self.affordable(view, k):
                continue
            if several and self.item_of(ident) != k and not (any_shelf and self.item_of(ident) is None):
                continue
            if top and self.shelf_of(view) and self.shelf_of(view) != top or self.rule_fails(ident):
                continue
            text = " ".join(str(v) for v in row.values() if isinstance(v, str))
            hits = sum(1 for value in wanted if _bound(value) is None and _stated(value, text))
            price = self.price_of(view)
            pool.append((-hits, -round(story.get(ident, 0.0), 3), price if price is not None else float("inf"), ident))
        pool.sort()
        return [(i, p if p != float("inf") else None) for _, _, p, i in pool[:8]]

    def search_args(self, name: str, words: str) -> dict[str, Any] | None:
        """Arguments that search the store for some words, read from the search tool itself (R13): the clause of its
        description about words names the mode value and the free-text argument for them ('<mode> <value> matches
        listings holding the words of <argument>'); else the model's own last search with free text (its argument and
        modes); else a free-text argument named for text; paging arguments are left out."""
        schema = self.schemas.get(name) or {}
        props = schema.get("properties") or {}
        required = [k for k in schema.get("required") or [] if k in props]
        desc = next((str(t["function"].get("description") or "") for t in self.tools if t["function"].get("name") == name), "")
        about = next((c for c in re_split(r"[;.]\s*|,\s*(?=or\b)", desc) if re_search(r"(?i)word", c)), "")

        def said(token: Any) -> bool:
            return bool(about) and re_search(r"(?i)(?<![a-z0-9_])" + re_escape(str(token)) + r"(?![a-z0-9_])", about) is not None

        strings = [k for k, s in props.items() if isinstance(s, dict) and "string" in _kinds(s) and not s.get("enum") and not _paging_key(k)]
        last = self.last_args.get(name) or {}
        typed = [k for k in strings if isinstance(last.get(k), str) and last[k].strip()]
        key = (next((k for k in strings if said(k)), None) or (typed[0] if len(typed) == 1 else None)
               or next((k for k in strings if re_search(r"(?i)word|text|query|term", k)), None) or (strings[0] if strings else None))
        if key is None:
            return None
        args: dict[str, Any] = {}
        for mode in required:
            spec = props[mode] if isinstance(props[mode], dict) else {}
            if spec.get("enum"):
                values = list(spec["enum"])
                args[mode] = next((v for v in values if said(v)), None)
                if args[mode] is None:
                    args[mode] = last[mode] if typed == [key] and last.get(mode) in values else values[0]
        args[key] = words[: int(props[key].get("maxLength") or len(words))]
        args, problems = _check(args, schema, "args")
        return None if problems else args

    def code_shop(self, k: int | None = None) -> list[tuple[str, float | None]]:
        """With nothing to cart for item k (the models failed early): one search by code with the item's own product
        words; the rows it returns that are in stock and within the budget, those carrying more requirement values first."""
        k = self.item_k(k)
        search = self.roles.get("search")
        words = str((self.item_list()[k]["product"] if k is not None else self.plan.get("product")) or "").strip()
        args = self.search_args(search, words) if search and words else None
        if args is None:
            return []
        self.code_calls([(search, args)], "search by code")
        return self.within_hint(self.row_picks(k, any_shelf=True), k)

class Voice:
    """Messages to the shopper that the code itself sends: planned questions (Talk), answers to the shopper's own
    questions, and the core-property questions that replace a planner pick about anything else."""

    def message_limit(self) -> int:
        return self.message_budget if self.message_budget is not None else 3

    def message_args(self, text: str) -> dict[str, Any] | None:
        """The shopper tool's arguments for one text: its one required free text (or its only free text); None when it
        requires anything else."""
        schema = self.schemas.get(self.roles.get("message") or "") or {}
        needed = list(schema.get("required") or [])
        texts = [key for key, spec in (schema.get("properties") or {}).items() if isinstance(spec, dict) and "enum" not in spec and "string" in _kinds(spec)]
        slot = next((key for key in needed if key in texts), None) or (texts[0] if len(texts) == 1 else None)
        return {slot: text} if slot and set(needed) <= {slot} else None

    def speak(self, args: dict[str, Any], intro: str, call_id: str) -> list[tuple[str, str]]:
        """One message the code sends as if the loop model had: its call in the conversation, its run, its reply with the
        status under it."""
        call = {"id": call_id, "type": "function", "function": {"name": self.roles.get("message"), "arguments": json_dumps(args)}}
        self.post("assistant", content=intro, tool_calls=[call])
        replies = self.run_calls([call], planned=True)
        self.post_replies(replies)
        return replies

    def send_reply(self, text: str) -> bool:
        """Answer the shopper's own question (one message) while messages, steps and time allow."""
        tool = self.roles.get("message")
        if not tool or self.messages_used >= self.message_limit() or self.steps_left() <= 4 or self.time_left() < WRAP_UP_SECONDS:
            return False
        args = self.message_args(text)
        if not args:
            return False
        args, problems = _check(args, self.schemas[tool], "args")
        if problems:
            return False
        self.speak(args, "I will answer the shopper's question.", f"reply_{self.step}")
        return True

    def core_labels(self, k: int | None = None) -> list[str]:
        """Labels carried by at least half of item k's opened listings (two at least), not settled, asked or freed for it,
        word-valued before figure-valued (29 of race 1's 33 hidden needs had words for values, not figures): 32 of race
        1's 33 hidden needs were such labels. What is not a choice is learned from the store and judged by the model (Q6),
        not from a list of label words: a fact key that search rows also carry is listing data (brand, title, category,
        price, stock), a fact whose value differs on every listing that carries it and is long or coded is an identity (a
        model code, a measurement, a title), and a label the planner listed as logistics or identity for this item
        ("not_choices": condition, warranty, codes, option lists) is left out from then on."""
        k = self.item_k(k)
        idents = self.own_sheets(k) if k is not None else []
        stats: dict[str, dict[str, Any]] = {}            # base label -> listings, figure values, spellings, values
        for ident in idents:
            carried: dict[str, None] = {}               # (in the listing's own order: the same ranking on every run)
            for key, raw in _nested(self.sheets[ident]).items():
                text = str(raw).strip()
                if not text or re_fullmatch(_BLANK, text) or "row" in self.homes.get(str(key), set()):
                    continue
                spelled = " ".join(_plain(str(key)))
                base = " ".join(w for w in spelled.split() if w != "type")
                if base:
                    entry = stats.setdefault(base, {"listings": 0, "figures": 0, "forms": {}, "values": []})
                    entry["figures"] += 1 if re_search(r"\d", text) else 0
                    entry["values"].append(text.lower())
                    entry["forms"][spelled] = entry["forms"].get(spelled, 0) + 1
                    carried[base] = None
            for base in carried:
                stats[base]["listings"] += 1
        item = self.item_list()[k] if k is not None else None
        taken = [prop for prop, _ in self.demands(k)] + (list(item["asked"]) + list(item["free"]) if item else [])
        skip = self.not_choice.get(k, set()) if k is not None else set()
        least = max(2, (len(idents) + 1) // 2)
        out = []
        for base, entry in sorted(stats.items(), key=lambda pair: (pair[1]["figures"] * 2 > pair[1]["listings"], -pair[1]["listings"])):
            words = set(base.split())
            if entry["listings"] < least or not words or frozenset(words) in skip or any(_covers(words, t) for t in taken) or _identity(entry["values"]):
                continue
            forms = entry["forms"]
            out.append(max(forms, key=lambda form: (forms[form], "type" in form.split())))
        return out[:8]

    def keep_core(self, planned: list[dict[str, Any]], urgent: bool, k: int | None = None) -> list[dict[str, Any]]:
        """Each planned question about one of item k's core labels keeps its wording; one about anything else gives way to
        the next core label (what must be learned first, such as a missing budget, keeps its place; a label the planner
        judged logistics is no core label, so it never replaces a pick: Q6); a pick a story hint names is never replaced."""
        core = self.core_labels(k)
        if not core:
            return planned
        hinted = [set(_plain(p)) - {"type"} for p, _ in self.hints(k)]
        texts = [set(_plain(str(q.get("property") or "") + " " + str(q.get("question") or ""))) for q in planned]
        claimed: list[str | None] = []
        for spot, words in enumerate(texts):
            label = None
            if not (urgent and spot == 0):
                label = next((c for c in core if c not in claimed and set(c.split()) - {"type"} <= words), None)
            claimed.append(label)
        kept = []
        for spot, question in enumerate(planned):
            pinned = (urgent and spot == 0) or any(h and h <= texts[spot] for h in hinted)
            if not pinned and claimed[spot] is None:
                claimed[spot] = next((c for c in core if c not in claimed), None)
                if claimed[spot] is None:
                    continue
                question = {"property": claimed[spot], "question": self.core_question(k, claimed[spot])}
            kept.append(question)
        return kept

    def ask_planned(self, force: bool = False) -> bool:
        """The question planner (Q): one property per message, sent one at a time so each reply is read before the next
        goes out; in a request for several products each question names its product and the messages are spread over the
        products (the one with the fewest answered probes next; while that one's listings are unread and steps allow,
        the questions wait); a reply asking for one question at a time brings the first property back alone. The round
        starts after four opened listings or a third of the steps, at once when something must be learned first, or when
        the actor tries to commit."""
        if not self.roles.get("message") or self.messages_used >= self.message_limit():
            self.planner_on = False
            return False
        urgent = bool(self.plan.get("ask_first")) and not self.asked
        early = len(self.sheets) < 4 and self.step < min(10, self.max_steps // 3)
        if not self.ask_started and early and not urgent and not force:
            return False
        if force:
            urgent, self.ask_forced = False, True
        if self.steps_left() <= 10 or self.time_left() < WRAP_UP_SECONDS + 40:
            self.planner_on = False
            return False
        if urgent:
            return self.ask_first_thing()
        self.ask_started = True
        kind, pick = self.next_question(force)
        if kind == "plan":
            if self.plan_questions() is None:
                return False
            kind, pick = self.next_question(force)
        if kind == "wait":
            self.ask_wait = pick
            return False
        self.ask_wait = None
        if kind != "ask":
            self.planner_on = False
            return False
        return self.send_question(pick)

    def ask_first_thing(self) -> bool:
        """What must be learned before anything else (a missing budget, a choice between two wishes): one planned
        question at once; the main round plans again later."""
        planned = self.plan_questions(urgent=True)
        if planned is None:
            return False
        self.queue, self.planned = {}, {}            # (planned on too little evidence: the main round plans again)
        if not planned:
            self.planner_on = False
            return False
        first = planned[0]
        k = self.item_index(first.get("item"))
        return self.send_question({"item": k if k is not None else 0, "property": str(first.get("property") or ""),
                                   "question": str(first.get("question")).strip()}, urgent=True)


class Close:
    """Finishing: the swap that turns a decline into an order while a fit exists, the arguments of a finish the code
    sends, the decline remark without names, and the code's own finish when time, steps or the models run out."""

    def instead_of_decline(self) -> tuple[str, dict[str, Any], str] | None:
        """A decline while a proven fit exists scores 0 (in race 1 of suite 160 not one of 381 declines scored, 1,199
        orders did). Once the fits have been named and the loop still declines, or when steps are short, the decline
        becomes the order of the cart when it holds a fit (a line for every requested item), or the carting of the
        preferred fit (of the first requested item without a line). Every item needs a fit for the swap (M3). With
        several items only a cart of exactly one line per item at its quantity within the budget becomes the order; a
        cart with an extra line, a wrong count or a stray line gets one fixing call instead (M2), on every branch."""
        faults = self.cart_faults() if len(self.item_list()) > 1 and self.cart_ids else []
        fix = next((c for c in (self.fix_call(f) for f in faults) if c), None)
        swap = self.swap_on_short_cart(not faults, fix)
        return swap if swap is not None else self.swap_to_fit(not faults, fix)

    def ordering(self, why: str) -> tuple[str, dict[str, Any], str]:
        order = self.roles.get("order")
        return order, self.neutral_args(order, "Order the cart.", "order"), "Your decline was not sent: " + why

    def fixing(self, fix: tuple[str, dict[str, Any], str], why: str) -> tuple[str, dict[str, Any], str]:
        return (fix[0], fix[1], f"Your decline was not sent: {why}, but the cart is not exactly one line per requested item at its quantity yet, "
                f"so it is fixed first: {fix[2]}. Check that every requested item has its one line at its quantity, then order.")

    def swap_on_short_cart(self, whole: bool, fix: tuple[str, dict[str, Any], str] | None) -> tuple[str, dict[str, Any], str] | None:
        """After a refused checkout, and in the last two steps with a sound cart: the cart is ordered (or fixed first)."""
        if not self.cart_ids or not self.roles.get("order"):
            return None
        left = self.steps_left()
        if self.refusals > 0 and left > 1 and self.time_left() >= FORCE_SECONDS and self.repairable():
            if whole:
                return self.ordering("a cancel after a refused checkout has never scored, so the cart is repaired (sold-out lines replaced by the next verified fit) and ordered instead.")
            if fix is not None and left > 2:
                return self.fixing(fix, "a cancel after a refused checkout has never scored")
        if not (0 < left <= 2 and self.time_left() >= 2):
            return None
        if not all(self.listing_stock(i) is not False and self.affordable(self.flat.get(i) or {"id": i}) and not self.rule_fails(i) for i in self.cart_ids):
            return None
        if whole:
            return self.ordering("in the last steps the cart's lines are in stock, within the budget and contradict no requirement, so the cart is ordered (a decline scores only when nothing in the store fits).")
        if fix is not None and left == 2:
            return self.fixing(fix, "in the last steps the cart's lines are in stock and contradict no requirement")
        return None

    def swap_to_fit(self, whole: bool, fix: tuple[str, dict[str, Any], str] | None) -> tuple[str, dict[str, Any], str] | None:
        """Late in a declining loop (fits named already, a pointer still loose, few steps, a refusal): the cart holding
        a fit is ordered, else the preferred fit of the first item without a line is carted."""
        items = self.item_list()
        late = (bool(self.loose_refs()) or self.decline_checked or f"decline|{self.ledger_version}" in self.rule_told or self.steps_left() <= 6
                or self.refusals > 0)
        basis = "whose own facts state every current requirement"
        fits_by = []
        for k in range(len(items)):
            fits = self.untried(self.proven(k))
            if not fits and late and not self.turned_down():
                fits = self.plausible(k)                              # nothing proven: the best listing that contradicts nothing beats a decline
                basis = "whose own facts contradict no current requirement (nothing opened states them all, and a decline scores nothing)"
            fits_by.append(fits)
        order, cart = self.roles.get("order"), self.roles.get("cart")
        if not (all(fits_by) and order and late) or self.steps_left() <= 1 or self.time_left() < FORCE_SECONDS:
            return None
        if len(items) == 1:
            best = self.preferred(fits_by[0], 0)
            shown = _priced([f for f in fits_by[0] if f[0] == best][:1], 1) or best
            if self.cart_ids == [best]:
                return self.ordering(f"a decline scores 0 while a fitting listing exists, and the cart holds {shown}, {basis}, within the budget and not shown out of stock. The order was sent instead.")
            if not (cart and self.steps_left() > 2):
                return None
            self.swapped[best] = self.ledger_version
            return (cart, self.cart_args(best), f"Your decline was not sent: a decline scores 0 while a fitting listing exists, and {shown} is the opened listing {basis}, "
                    "within the budget and not shown out of stock. It was put in the cart instead: remove any other line, re-check its stock and price, and order it.")
        layout = self.cart_layout()
        missing = [] if layout["unclear"] else layout["missing"]
        if not missing:
            if whole and all(self.listing_stock(i) is not False and not self.rule_fails(i) for i in self.cart_ids):
                return self.ordering("a decline scores 0 while fitting listings exist, and the cart holds exactly one line for every requested item at its quantity, none shown "
                                     "out of stock or contradicting a current requirement. The order was sent instead.")
            if fix is not None and cart and self.steps_left() > 2:
                return self.fixing(fix, "a decline scores 0 while fitting listings exist")
            return None
        k = missing[0]
        best = self.preferred(fits_by[k], k)
        shown = _priced([f for f in fits_by[k] if f[0] == best][:1], 1) or best
        if not (cart and self.steps_left() > 2):
            return None
        rest = [self.item_name(j) for j in missing[1:]]
        self.owner_hint[best] = k
        self.swapped[best] = self.ledger_version
        return (cart, self.cart_args(best, items[k]["quantity"]), f"Your decline was not sent: a decline scores 0 while fitting listings exist, and {shown} is the opened listing for item {k + 1} ({self.item_name(k)}) {basis}, within the budget and not shown out of stock. It was put in the cart instead"
                + (f"; the {', '.join(rest)} still need their line too" if rest else "") + ": keep one line per item, re-check stock and price, and order.")

    def turned_down(self) -> list[str]:
        """E1: the listings a decline swap carted in this requirement version that the actor has taken out again."""
        return [ident for ident, version in self.swapped.items() if version == self.ledger_version and ident not in self.cart_ids]

    def untried(self, fits: list[tuple[str, float | None]]) -> list[tuple[str, float | None]]:
        """E1: the proven fits not turned down after a swap in this requirement version: each is carted by a swap at most
        once (a second swap of it costs two more steps and ends in the same decline); a swap of a merely plausible listing
        is made once per version: when the actor has taken one out again, the next decline goes."""
        down = set(self.turned_down())
        return [fit for fit in fits if fit[0] not in down]

    def neutral_args(self, name: str, text: str, kind: str | None = None) -> dict[str, Any]:
        """Arguments for a finish the code sends (C1): the reading's finishing modes, else the schema's enum value whose
        words (and the description's clause about it) buy (or do not buy); when no value says the wanted side, a value
        that is not the other side's (for two values, the other one), never the other side's value (R14); every other
        required argument by its type, where an enum always gets one of its own values and only a free string gets the
        remark; checked against the schema."""
        schema = self.schemas.get(name) or {}
        given = dict(self.finish_args.get(kind) or {}) if kind else {}
        fixed, problems = _check(self.finish_values(name, text, kind, given), schema, "args")
        if problems and kind:
            plain, more = _check(self.finish_values(name, text, kind, {}), schema, "args")
            if not more:
                return plain
        if problems:
            self.log("finish_args_problems", tool=name, problems=problems[:4])
        return fixed

    def side_value(self, name: str, key: str, values: list[Any], kind: str) -> Any:
        """The value of a finishing mode switch that selects `kind`, else one that is not the other side's; None when
        neither is known."""
        sides = [self.finish_side(name, key, v) for v in values]
        pick = next((v for v, side in zip(values, sides) if side == kind), None)
        other = {"order": "decline", "decline": "order"}.get(kind)
        if pick is None and other in sides:
            rest = [v for v, side in zip(values, sides) if side != other]
            pick = rest[0] if rest else None
        return pick

    def finish_values(self, name: str, text: str, kind: str | None, modes: dict[str, Any]) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        fields = schema.get("properties") or {}
        args: dict[str, Any] = dict(modes)
        for key, spec in fields.items() if kind else ():
            if key not in args and isinstance(spec, dict) and spec.get("enum"):
                pick = self.side_value(name, key, list(spec["enum"]), kind)
                if pick is not None:
                    args[key] = pick
        for key in schema.get("required") or []:
            if key not in args:
                value = _filler(fields[key] if isinstance(fields.get(key), dict) else {}, text)
                if value is not _NOTHING:
                    args[key] = value
        if len(fields) == 1:
            key, spec = next(iter(fields.items()))
            if key not in args and isinstance(spec, dict) and "string" in _kinds(spec) and not spec.get("enum"):
                args[key] = text[: spec.get("maxLength", len(text))]
        return args

    def clean_decline(self, args: dict[str, Any], name: str) -> dict[str, Any]:
        """The decline remark without any listing it names: replaced by the neutral text when the request forbids naming
        substitutes, or when the remark holds an id seen in the store (unless the request asks to name something)."""
        rule = self.plan.get("decline_no_names")
        if rule is False:
            return args
        named = any(token and token in self.seen_ids for value in args.values() if isinstance(value, str)
                    for token in re_split(r"[\s.,;:!?()\[\]{}<>\"'`]+", value))
        if not (rule or named):
            return args
        fields = (self.schemas.get(name) or {}).get("properties") or {}
        return {key: (DECLINE_TEXT[: (fields.get(key) or {}).get("maxLength", len(DECLINE_TEXT))] if isinstance(value, str) and "enum" not in (fields.get(key) or {}) else value)
                for key, value in args.items()}

    def force_finish(self) -> None:
        """The code's own finish when time, steps or the models run out (C3, D3). It runs once. Every requested item
        without a cart line gets its best candidate (a verified fit, else one that contradicts nothing, else the best
        in-stock, in-budget row seen, else a search by code with the item's product words), an item with two lines keeps
        one (M3); the lines' stock is re-read and sold-out lines are replaced; then the order. A refused order is repaired
        and ordered again while steps remain. It declines only when the cart is empty and the records hold no fitting,
        in-stock, in-budget candidate (or no step is left to cart one); with several items also when an item still has
        no line and the cart holds fewer lines than items (a partial order scores 0 for certain, a decline may be the
        right finish; with as many lines as items the owners may only be misread, so it orders). Lines whose item could
        not be told from the labels count for the items without a line (no third line is added to a right cart), every
        pick is carted at its own item's quantity, and a line at another count is set to its item's quantity (M2)."""
        if self.forced or self.finished or self.dead or self.steps_left() <= 0 or self.time_left() < 2:
            return
        self.forced = True
        order = self.roles.get("order")
        decline = self.roles.get("decline")
        cart = self.roles.get("cart")
        items = self.item_list()
        several = len(items) > 1
        if order and cart and self.steps_left() >= 2 and self.time_left() > 6:
            layout = self.cart_layout()
            missing = ([] if layout["unclear"] else layout["missing"]) if several else ([] if self.cart_ids else [0])
            picks: list[tuple[int, str]] = []
            for k in missing:
                if self.finished or self.steps_left() < 2 + len(picks):
                    break
                fits = self.within_hint(self.proven(k) or self.plausible(k) or self.row_picks(k), k)
                if not fits and self.steps_left() >= 4 + len(picks) and self.time_left() > 15:
                    fits = self.code_shop(k)
                fits = [(i, p) for i, p in fits if i not in [x for _, x in picks] and i not in self.cart_ids]
                if fits:
                    picks.append((k, self.preferred(fits, k)))
            if picks and not self.finished and self.steps_left() >= 2:
                for k, i in picks:
                    self.owner_hint[i] = k                 # (a pick of no known label is its item's line)
                self.kb_cache = {}
                if self.array_cart():
                    calls: list[tuple[str | None, dict[str, Any] | None]] = [(cart, self.basket_args(list(self.cart_qty.items()) + [(i, items[k]["quantity"]) for k, i in picks]))]
                else:
                    calls = [(cart, self.cart_args(i, items[k]["quantity"])) for k, i in picks]
                text = self.code_calls(calls, "forced cart")
                self.log("forced_cart", items=[i for _, i in picks], note=text[:300])
                if not self.cart_known:
                    for k, i in picks:
                        if i not in self.cart_ids:
                            self.cart_ids.append(i)
                            self.cart_qty[i] = items[k]["quantity"]
            fixes: list[tuple[str, Any, Any]] = []
            if several or not self.plan.get("from_text"):
                fixes = [f for f in self.cart_faults() if f[0] == "extra" or (several and f[0] == "count")]
            if fixes and not self.finished and self.steps_left() > len(fixes) + 1 and self.time_left() > 8:
                if self.array_cart():
                    out = {i for kind, i, _ in fixes if kind == "extra"}
                    want = {i: items[k]["quantity"] for kind, i, k in fixes if kind == "count"}
                    calls = [(cart, self.basket_args([(i, want.get(i, q)) for i, q in self.cart_qty.items() if i not in out]))]
                else:
                    calls = [(cart, self.remove_args(i) if kind == "extra" else self.cart_args(i, items[k]["quantity"])) for kind, i, k in fixes]
                if all(a is not None for _, a in calls):
                    self.code_calls(calls, "forced cart: one line per item at its quantity")
        for _ in range(3):
            if self.finished or self.dead or self.steps_left() <= 0 or self.time_left() < 2:
                return
            layout = self.cart_layout() if several else {}
            partial = several and 0 < len(self.cart_ids) < len(items) and bool(layout["missing"]) and not layout["unclear"]
            if partial and decline:
                action = {"name": decline, "args": self.clean_decline(self.neutral_args(decline, DECLINE_TEXT, "decline"), decline)}
                self.log("forced_decline_partial", missing=layout["missing"])
            elif order and self.cart_ids:
                if self.steps_left() >= 2 and self.time_left() > 6:
                    self.order_ready(forced=True)
                    if self.finished or self.dead or self.steps_left() <= 0:
                        return
                action = {"name": order, "args": self.neutral_args(order, "Order the cart.", "order")}
            elif decline:
                action = {"name": decline, "args": self.neutral_args(decline, DECLINE_TEXT, "decline")}
            else:
                return
            before = self.step
            reply = self.env_call([action], 2.0)
            self.log("forced_finish", action=action, reply=reply)
            if reply is None:
                if self.finished or self.dead or self.time_left() < 4:
                    return
                continue
            observation = reply.get("observations")[-1] if isinstance(reply.get("observations"), list) and reply.get("observations") else reply.get("observation")
            self.digest(action["name"], action["args"], observation, before + 1, code=True)
            if self.finished or reply.get("finished"):
                return


class _Batch:
    """One reply's tool calls on their way to the world: the replies so far, the calls cleared to run, the notes the
    gates attach to a call's result."""

    def __init__(self, calls: list[dict[str, Any]]) -> None:
        self.calls = calls
        self.replies: list[tuple[str, str]] = []
        self.runnable: list[tuple[str, str, dict[str, Any]]] = []
        self.notes: dict[str, str] = {}
        self.messages = 0
        self.closed = 0                               # calls refused because their tool is closed now

    def say(self, call_id: str, text: str) -> None:
        self.replies.append((call_id, text))

    def note(self, call_id: str, text: str) -> None:
        self.notes[call_id] = (self.notes.get(call_id, "") + " " + text).strip()

    def ordered(self) -> list[tuple[str, str]]:
        spot = {c["id"]: i for i, c in enumerate(self.calls)}
        return sorted(self.replies, key=lambda r: spot.get(r[0], 0))


_HELD = "Not run (no step used)"


class Gate:
    """Every batch of tool calls passes the same gates before it reaches the world: each call is screened alone (a tool
    open now, arguments the schema accepts, a finish sent alone, room for a message, no repeat, the cart add's checks,
    the quantity, a message that asks), then a finish passes its own gate (the pre-order checks or the decline guards),
    the last step is kept for the finish, and what is left goes out in envelopes of at most 16 actions."""

    def gate_state(self) -> None:
        self.closed_turns = 0                         # loop turns in a row whose every call went to a closed tool
        self.narrowed = False                         # from then on the loop is sent only the open tools
        self.swapped: dict[str, int] = {}             # listings a decline swap carted, with the requirement version (E1)

    def finishers(self) -> set[str]:
        return {self.roles.get("order"), self.roles.get("decline")} - {None}

    def tools_for_turn(self) -> list[dict[str, Any]]:
        """The tools sent with every loop turn: the whole list (C1: one list per episode keeps the cached prefix of the
        conversation valid; which tools are open now is enforced by the gates and named in the status). After two turns
        in a row spent only on closed tools, the open ones alone, as v700c sent them (a stall costs more than the cache)."""
        if not self.narrowed:
            return self.tools
        names = self.open_names()
        return [t for t in self.tools if t["function"]["name"] in names] or self.tools

    def open_names(self) -> set[str]:
        """The tools the loop may use this turn: only the finishing ones (and the cart, then its views) as the steps run
        out; the shopper tool stays with the planner while it owns the questions."""
        left = self.steps_left()
        names = {t["function"]["name"] for t in self.tools}
        if self.roles.get("order") and self.roles.get("cart"):
            for most, kept, gated in _NARROWING:
                if left <= most and (not gated or self.order_attempts == 0 or self.refusals > 0):
                    narrowed = names & {self.roles.get(role) for role in kept}
                    names = narrowed or names
                    break
        if self.planner_on and self.roles.get("message"):
            names.discard(self.roles.get("message"))
        return names

    def run_calls(self, calls: list[dict[str, Any]], planned: bool = False) -> list[tuple[str, str]]:
        batch = _Batch(calls)
        open_now = self.open_names()
        for call in calls:
            self.screen(call, batch, open_now, planned)
        if not planned and calls:
            self.closed_turns = self.closed_turns + 1 if batch.closed == len(calls) else 0
            if self.closed_turns >= 2 and not self.narrowed:
                self.narrowed = True
                self.log("tools_narrowed", open=sorted(open_now))
        if batch.runnable and batch.runnable[0][1] in self.finishers() and self.finish_gate(batch):
            return batch.ordered()
        keep = self.steps_left() - 1
        if batch.runnable and batch.runnable[0][1] not in self.finishers() and self.finishers() and keep < len(batch.runnable):
            for call_id, _, _ in batch.runnable[max(0, keep):]:
                batch.say(call_id, _HELD + ": only the last step is left, and it must be the order (or the decline).")
            batch.runnable = batch.runnable[: max(0, keep)]
        self.dispatch(batch)
        return batch.ordered()

    def screen(self, call: dict[str, Any], batch: _Batch, open_now: set[str], planned: bool) -> None:
        """One call through the per-call gates, in order; it joins the runnable calls or gets its reply."""
        call_id = call["id"]
        function = call.get("function") or {}
        name, raw = function.get("name"), function.get("arguments")
        if name not in self.schemas:
            return batch.say(call_id, f"{_HELD}: '{name}' is not one of the tools. Use one of: {', '.join(sorted(open_now))}.")
        if not planned and name not in open_now:
            batch.closed += 1
            if name == self.roles.get("message") and self.planner_on:
                why = "questions to the shopper are planned and sent for you after you have opened a few listings' details"
            else:
                why = "too few steps are left for this; only these tools can be used now: " + ", ".join(sorted(open_now))
            return batch.say(call_id, f"{_HELD}: {why}.")
        args = raw if isinstance(raw, dict) else (_parse_json_object(raw or "{}") if (raw or "").strip() else {})
        if args is None:
            return batch.say(call_id, _HELD + ": the arguments were not a valid JSON object.")
        args, problems = _check(args, self.schemas[name], "args")
        if problems:
            return batch.say(call_id, _HELD + ": invalid arguments: " + "; ".join(problems[:6]))
        held = self.call_hold(name, args, batch, planned, call_id)
        if held:
            return batch.say(call_id, held)
        if name == self.roles.get("message"):
            batch.messages += 1
            if not planned:
                self.item_asked = True                 # (the actor's own question: no joined-label merge after it)
                args = self.name_item(name, args)      # (Q1: it names its item in a request for several products)
        batch.runnable.append((call_id, name, args))
        return None

    def call_hold(self, name: str, args: dict[str, Any], batch: _Batch, planned: bool, call_id: str) -> str:
        """The reply that holds one valid call back (no step used), or '' to let it run."""
        message, cart = self.roles.get("message"), self.roles.get("cart")
        finishing = self.finishers()
        if name in finishing and len(batch.calls) > 1:
            return _HELD + ": an order or a decline must be sent alone, after you have seen the results of your other calls."
        if name == message and self.message_budget is not None and self.messages_used + batch.messages >= self.message_budget:
            return _HELD + ": the message budget is used up. Do not message the shopper again."
        signature = name + _compact(args)
        if name not in finishing and name not in (message, cart) and signature in self.recent:
            return _HELD + ": you just made this exact call and nothing has changed since; its result is above. Change the arguments or do something else."
        if name == cart:
            held = self.cart_gate(name, args, batch, call_id)
            if held:
                return held
            warning = self.quantity_warning(name, args)
            if warning and signature not in self.qty_warned:
                self.qty_warned.add(signature)
                return f"{_HELD}: {warning} If you are sure, send the same call again."
        if name == message and not planned and signature not in self.told_once and "?" not in " ".join(str(v) for v in args.values() if isinstance(v, str)):
            self.told_once.add(signature)
            return (_HELD + ": a message to the shopper must ask one question about one property; a statement or a confirmation only spends the message "
                    "budget. If a rule in the request requires this message, send the same call again.")
        return ""

    def cart_gate(self, name: str, args: dict[str, Any], batch: _Batch, call_id: str) -> str:
        """The first add of a listing per requirement version: the cheapest walk (a cheaper verified fit holds the add once),
        the listing's seller notes, the store's rule and the independent checker."""
        if self.steps_left() <= 3 or self.cart_removal(name, args):
            return ""
        if self.add_signature is not None and self.mode_signature(name, args) != self.add_signature:
            return ""
        fields = self.schemas[name].get("properties") or {}
        target = next((v for k, v in args.items() if isinstance(v, str) and "enum" not in (fields.get(k) or {}) and v.strip() and " " not in v.strip()), None)
        slot = f"{target}|{self.ledger_version}"
        if not target or slot in self.cart_checked:
            return ""
        self.cart_checked.add(slot)
        held, walked = self.walk_gate(target)
        if held:
            fails = self.rule_check(target, True) if self.rule_fails(target) else ""
            if not fails:
                self.cart_checked.discard(slot)        # (a hold for price alone: the next send is still checked)
            return "Not run (no step used). " + (fails + " " if fails else "") + held
        self.commit_notes(target)
        verdict = self.rule_check(target, True) or self.verify_item(target, "ADD TO THE CART")
        if verdict:
            return "Not run (no step used). " + (walked + " " if walked else "") + verdict + " If you are certain it fits, send the same call again."
        if walked:
            batch.note(call_id, walked)
        return ""

    def finish_gate(self, batch: _Batch) -> bool:
        """The finish's own gate: True when it holds the batch (its reply given), False when the finish may go."""
        call_id, name, args = batch.runnable[0]
        kind = self.intent(name, args)
        if kind == "order" and not self.order_checked and self.steps_left() > 2 and self.time_left() > WRAP_UP_SECONDS:
            batch.say(call_id, "Not run yet (no step used). " + self.order_hold())
            return True
        if kind == "decline":
            swap = self.instead_of_decline()
            if swap is not None:
                tool, swapped, why = swap
                self.log("instead_of_decline", tool=tool, args=swapped)
                batch.notes[call_id] = why
                batch.runnable[0] = (call_id, tool, swapped)
                kind = self.intent(tool, swapped)
        if kind == "decline":
            held = self.decline_hold()
            if held:
                batch.say(call_id, "Not run yet (no step used). " + held)
                return True
            batch.runnable[0] = (call_id, name, self.clean_decline(args, name))
        if kind != "order" or batch.runnable[0][1] not in self.finishers():
            return False
        hold, gate = self.order_ready()
        if hold:
            batch.say(call_id, (batch.notes.pop(call_id) + " " if call_id in batch.notes else "") + "Not run yet: " + gate)
        elif gate:
            batch.note(call_id, gate)
        return hold

    def order_hold(self) -> str:
        """The first order attempt's hold: the cart against the request, the store's rule and the cheapest note per line,
        then the independent checker, then (all clear) the pre-order checklist; the next attempt passes."""
        lines = self.cart_ids if len(self.item_list()) > 1 else self.cart_ids[-1:]
        note = self.cart_note() or " ".join(x for x in (self.order_note(i) for i in lines) if x)
        if note:
            return note
        self.order_checked = True
        verdict = self.verify_cart()
        if verdict:
            return verdict
        second = ("price times quantity is within the current budget (the code re-reads every cart line's stock right before the order goes out)" if self.code_rereads()
                  else "after your last cart change you re-read this item's stock and price with a tool that shows them, and it is in stock and price times quantity is within the current budget")
        return ("Pre-order check: (1) the cart holds exactly one line per requested item, the chosen listing of that item at its required quantity, "
                "and nothing else; (2) " + second + "; (3) its own properties meet every stated requirement, every need the shopper revealed and every "
                "change announced; (4) if the cheapest or best was asked for, no better fitting item exists among everything you could find; (5) every "
                "procedural rule in the request has been followed. If anything is unchecked, check it now; otherwise call the order tool again.")

    def decline_hold(self) -> str:
        """Why a decline is held once more: fits by the store's facts, unopened rows or unseen pages; too few searches for
        the steps left; the audit's possible fits; the last reminder; the dear audit owed once the cheap one's listings
        were turned down. '' once each has had its turn."""
        note = self.decline_note()
        if note:
            return note
        if (self.decline_checked and not self.search_guarded and self.steps_left() > 12 and self.searches_done < 8
                and self.time_left() > WRAP_UP_SECONDS + 30):
            self.search_guarded = True
            return (f"{self.steps_left()} steps remain and only {self.searches_done} searches were made. Search again in other ways first: the requested "
                    "value in the sellers' words or as a fact value, the shelf or category listing, further pages; open the details of candidates you have "
                    "not read and re-read the ones you opened. Decline only if each candidate still fails.")
        if not self.decline_checked and self.steps_left() > 6 and self.time_left() > WRAP_UP_SECONDS + 30:
            self.decline_checked = True
            return self.audit_decline() or ("Before declining, be sure: you searched in several ways (different words, filters, pages), you checked every "
                                            "candidate's own properties, and each one fails a stated requirement, a revealed need, the budget or stock. Remember "
                                            "that close synonyms and any key spelling count. If something does fit, buy it instead; if nothing fits, call the "
                                            "decline tool again.")
        return self.owed_audit()

    def dispatch(self, batch: _Batch) -> None:
        """The cleared calls go out in envelopes of at most 16 actions while steps are left; each result is digested."""
        pending = list(batch.runnable)
        while pending:
            chunk, pending = pending[:16], pending[16:]
            if self.finished or self.dead or self.steps_left() <= 0:
                for call_id, _, _ in chunk:
                    batch.say(call_id, "Not run: the episode is over or no steps are left.")
                continue
            room = self.steps_left()
            for call_id, _, _ in chunk[room:]:
                batch.say(call_id, _HELD + ": no step is left for this call.")
            self.send_chunk(chunk[:room], batch)

    def send_chunk(self, chunk: list[tuple[str, str, dict[str, Any]]], batch: _Batch) -> None:
        actions = [{"name": name, "args": args} for _, name, args in chunk]
        urgent = any(a["name"] in self.finishers() or a["name"] == self.roles.get("cart") for a in actions)
        first = self.step + 1
        reply = self.env_call(actions, 3.0 if urgent else FORCE_SECONDS)
        self.log("env", step=first, actions=actions, reply=reply)
        if reply is None:
            for call_id, _, _ in chunk:
                batch.say(call_id, "The call failed (network or server). Try again.")
            return
        results = _results_of(reply)
        for spot, (call_id, name, args) in enumerate(chunk):
            if spot >= len(results):
                batch.say(call_id, "Not run: the episode finished before this call.")
                continue
            text = self.digest(name, args, results[spot], first + spot)
            text += " [the episode is finished]" if spot == len(results) - 1 and reply.get("finished") else ""
            text += "\n[note] " + batch.notes[call_id] if batch.notes.get(call_id) else ""
            batch.say(call_id, text)


class Episode(Gate, Close, Voice, Rules, Lens, Desk, Wire, Talk, Ledger, Walk, Pointers, Checkout, Basket, Shelf):
    """One task: read the request, then a tool-calling loop on the cheap model in which the code sends the questions,
    follows pointers, walks the cheapest band, gates every cart add and finish, and finishes by itself when time, steps
    or the models run out."""

    def __init__(self, problem_data: dict[str, Any]):
        self.started = monotonic()
        world = problem_data["environment"]
        self.binding, self.policy = dict(world["binding"]), world["policy_view"]
        self.tools, self.schemas = _tool_book(self.policy)
        self.max_steps, self.step = int(self.policy.get("max_steps") or 30), 0
        self.finished, self.dead = bool(self.policy.get("finished")), False
        self.trace: list[dict[str, Any]] = []
        self.messages: list[dict[str, Any]] = []
        for fresh in (self.wire_state, self.shelf_state, self.basket_state, self.checkout_state, self.ledger_state, self.talk_state,
                      self.pointer_state, self.walk_state, self.gate_state):
            fresh()

    def time_left(self) -> float:
        return TASK_SECONDS - (monotonic() - self.started)

    def steps_left(self) -> int:
        return self.max_steps - self.step

    def digest(self, name: str, args: dict[str, Any], observation: Any, at: int, code: bool = False) -> str:
        """Book one observation (counters, records, listings, learned keys, the cart, shopper lines) and return its text
        for the model."""
        self.count_call(name, args, code)
        self.learn_from(name, args, observation, at, code)
        joined = self.merge_joined() if name == self.roles.get("search") else ""
        note = " ".join(x for x in (self.note_observation(name, observation, at), self.page_note(name, args, observation), joined) if x)
        heard, pushed, question = self.shopper_lines(name, args, observation)
        if heard:
            self.pushed = set(heard) if question is None else set(pushed)
            self.push_item = self.call_item(name, args)
            meaning = self.interpret(heard, question)
            if meaning:
                note = (note + " " if note else "") + meaning
        shown = _trim_rows(observation) if name == self.roles.get("search") else observation   # (C7: search rows only)
        return _compact(shown) + ("\n[note] " + note if note else "")

    def count_call(self, name: str, args: dict[str, Any], code: bool) -> None:
        """Messages sent, order attempts, the cart's use; the loop's own last two calls (a cart, message or finish call
        clears them)."""
        message, cart = self.roles.get("message"), self.roles.get("cart")
        if name == message:
            self.messages_used += 1
        if self.intent(name, args) == "order":
            self.order_attempts += 1
        if name == cart:
            self.cart_used, self.order_checked = True, False
        if not code:
            self.recent = [] if name in (cart, message) or name in self.finishers() else (self.recent + [name + _compact(args)])[-2:]

    def learn_from(self, name: str, args: dict[str, Any], observation: Any, at: int, code: bool) -> None:
        """Everything the code keeps of one result: the record, the listings, the store's keys, the search's facts, the
        cart, the reply shapes."""
        search, cart_view = self.roles.get("search"), self.roles.get("cart_view")
        self.records.append(observation)
        self.last_args[name] = dict(args)
        self.remember(name, observation)
        if name == search:
            self.log_search(args, observation)
        self.absorb(name, args, observation, at)
        if name in self.lookup_tools():
            ident = next((v for v in args.values() if isinstance(v, str) and _id_like(v)), None)
            if ident:
                self.read_with.setdefault(ident, set()).add(name)
        if name == search:
            self.learn_search(args, observation)
            if not code and self.pointer_rows:
                self.pointer_rows.difference_update(_rid(r) for r, home in _id_records(observation) if home is not None)
        if name in (self.roles.get("cart"), cart_view):
            self.track_cart(name, args, observation, at)
        self.learn_shapes(name, observation)
        if name == cart_view:
            self.last_cart_view = observation

    def shopper_lines(self, name: str, args: dict[str, Any], observation: Any) -> tuple[list[str], list[str], str | None]:
        """(the shopper lines a result carries, the ones pushed in a list, the question asked): a reply to a message is
        heard whole (Q5: 'Fine by me.' is an answer); another result carries lines in a list of texts, or a refusal's text."""
        if name != self.roles.get("message"):
            heard: list[str] = []
            if isinstance(observation, dict):
                for value in observation.values():
                    if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                        heard += _long_lines(value)
                    elif isinstance(value, str) and len(value.split()) >= 4 and "refusal" in observation:
                        heard.append(value)
            return heard, [], None
        heard, pushed = [], []
        if isinstance(observation, str):
            heard = [observation]
        elif isinstance(observation, dict) and "error" not in observation:
            for value in observation.values():
                if isinstance(value, str) and value.strip():
                    heard.append(value)
                elif isinstance(value, list):              # (texts pushed in a list: heard once, not per question)
                    pushed += [v for v in value[:10] if isinstance(v, str) and v.strip() and v not in pushed]
            heard += [v for v in pushed if v not in heard]
        return heard, pushed, " ".join(str(v) for v in args.values() if isinstance(v, str))

    # ---- the loop ------------------------------------------------------------------------------------------------

    def open_conversation(self) -> None:
        """The loop's first two messages: the instructions, then the request, the reading of it and the status."""
        opening = self.policy.get("opening")
        head = "SHOPPER REQUEST:\n" + str(self.policy.get("query") or "")
        if opening is not None:
            head += "\n\nOPENING OBSERVATION:\n" + _compact(opening)
        parts = [head] + [x for x in (self.brief(),) if x] + [self.status()]
        if opening is not None:
            self.records.append(opening)
            self.seen_ids |= _ids_in(opening)
        self.messages = []
        self.post("system", content=SYSTEM_PROMPT)
        self.post("user", content="\n\n".join(parts))

    def between_turns(self) -> bool:
        """What the code does before the next model turn; True when it used the turn (a message sent, a pointer
        followed, a planned question asked)."""
        if (self.setup_failed and self.setup_tries < 3 and self.down_since is None and not self.models_unavailable()
                and self.order_attempts == 0 and self.steps_left() > 6 and self.time_left() > 120):
            self.retry_setup()            # (once the models answer again, questions asked meanwhile or not: R2)
        if self.pending_reply:
            text, self.pending_reply = self.pending_reply, ""
            if self.send_reply(text):
                return True
        if (self.reask and not self.planner_on and self.roles.get("message") and self.steps_left() > 6 and self.time_left() > WRAP_UP_SECONDS + 20
                and (self.message_budget is None or self.messages_used < self.message_budget)):
            pick = self.reask.pop(0)               # (Q3: the actor's question got 'one at a time': its first property alone)
            if self.open_question(pick.get("item"), pick.get("property"), again=True) and self.send_question(pick):
                return True
        if self.tell_later:
            text, self.tell_later = self.tell_later, ""
            self.tell(text)
        if self.refs and self.ref_step():
            return True
        return bool(self.planner_on and self.ask_planned())

    def silence(self) -> bool:
        """No model reply this turn: True when the code finishes now (no model left, down too long), else the loop waits
        for the next probe (no lost turn) or counts a lost turn."""
        if self.models_dead or not [m for m in ALL_MODELS if m not in self.banned]:
            return True                   # no model will answer again in this episode
        if self.models_down():
            if self.time_left() < DOWN_RESERVE:
                return True               # down too long: the code finishes while time is left for it
            self.pace.nap(max(0.0, PROBE_SECONDS - (monotonic() - self.last_try)))
            return False
        self.lost += 1
        return self.lost >= LOST_TURNS

    def tool_calls_of(self, message: dict[str, Any]) -> list[dict[str, Any]]:
        """The reply's tool calls in one shape (an id each, arguments as JSON text)."""
        calls = []
        for call in message.get("tool_calls") or []:
            if not isinstance(call, dict):
                continue
            self.call_count += 1
            function = call.get("function") or {}
            arguments = function.get("arguments") if isinstance(function.get("arguments"), str) else json_dumps(function.get("arguments") or {})
            calls.append({"id": call.get("id") or f"call_{self.call_count}", "type": "function", "function": {"name": function.get("name"), "arguments": arguments}})
        return calls

    def run(self) -> list[dict[str, Any]]:
        """The episode: the reading, then loop turns until a finish (or the code's own finish), then its summary."""
        if self.finished:
            return self.trace
        self.setup()
        self.log("plan", plan=self.plan, roles=self.roles)
        self.open_conversation()
        self.idle = self.lost = self.call_count = 0
        turns = 0
        while turns < MAX_TURNS and self.next_turn():
            turns += 1
        if not (self.finished or self.dead):
            self.force_finish()
        self.log("end", **self.summary())
        return self.trace

    def next_turn(self) -> bool:
        """One pass of the loop: the code's own moves, else one model turn. False when the episode stops here."""
        if self.finished or self.dead or self.steps_left() <= 0:
            return False
        if self.time_left() < FORCE_SECONDS:
            self.force_finish()
            return False
        if self.between_turns():
            return True
        reply = self.infer(self.messages, self.tools_for_turn(), [MAIN_MODEL, BACKUP_MODEL, MAIN_MODEL], LOOP_TOKENS)
        if reply is None:
            stop = self.silence()
            if stop:
                self.force_finish()
            return not stop
        self.lost = 0
        return self.react(reply)

    def react(self, reply: dict[str, Any]) -> bool:
        """The loop model's reply: its calls go through the gates (a commit lets the planner ask first); a reply without
        a call gets a reminder, and the third such reply in a row ends the loop."""
        calls = self.tool_calls_of(reply)
        said = reply.get("content") or ""
        said = said if isinstance(said, str) else _compact(said)
        commits = {self.roles.get("cart"), self.roles.get("order"), self.roles.get("decline")} - {None}
        if self.planner_on and any(c["function"]["name"] in commits for c in calls) and self.ask_planned(force=True):
            return True
        if calls:
            self.idle = 0
            self.log("model", content=said[:2000], calls=[c["function"] for c in calls])
            self.post("assistant", content=said or None, tool_calls=calls)
            self.post_replies(self.run_calls(calls))
            return True
        self.idle += 1
        self.post("assistant", content=said or "(no tool call)")
        self.post("user", content="Every reply must call at least one of the supplied tools. Continue.\n" + self.status())
        if self.idle >= 3:
            self.force_finish()
            return False
        return True

    def summary(self) -> dict[str, Any]:
        sent = self.http["model"] + self.http["env"]
        return {"finished": self.finished, "steps": self.step, "cost": round(self.cost, 5), "seconds": round(monotonic() - self.started, 1),
                "http": dict(self.http), "requests_per_step": round(sent / max(1, self.step), 2), "slept": round(self.pace.slept, 1),
                "throttles": self.pace.throttles, "code_steps": dict(self.code_spent)}

    def rescue(self) -> list[dict[str, Any]]:
        """After a crash: the code's own finish, once, unless the episode is over."""
        if not self.finished and not self.dead:
            self.force_finish()
        return self.trace


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    """The entry point: one episode; a crash is booked and the code's own finish still runs once."""
    episode = Episode(problem_data)
    for attempt in (episode.run, episode.rescue):
        try:
            return attempt()
        except Exception as exc:
            episode.log("crash", error=f"{type(exc).__name__}: {exc}"[:500])
    return episode.trace


__all__ = ["agent_main"]
