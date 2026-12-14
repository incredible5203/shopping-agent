"""ORO Bench shopping agent: a guarded LLM tool loop.

The model works the shop through the world's own tools; a deterministic controller owns the protocol,
the step/message/time/money budgets, gates that check tool calls before they cost a step, the procedure
defaults (survey, questions about one product at a time, stock re-check, order-total statement) and a deterministic
finishing sequence that runs whenever a budget runs out or anything fails.
"""

from __future__ import annotations

import json
import math
import re
import time

try:  # present in the validator's sandbox (PYTHONPATH=/app)
    from src.agent.proxy_client import ProxyClient
except Exception:  # pragma: no cover - only when the platform client is missing
    ProxyClient = None

_T0 = time.monotonic()
_CALLS = {"n": 0, "ids": 0}

# ----------------------------------------------------------------------------------------------------------------
# configuration
# ----------------------------------------------------------------------------------------------------------------
TASK_SECONDS = 300.0          # per-task wall limit of the validator (process is killed at this point)
WRAP_AT = 225.0               # elapsed seconds: tell the model to finish (round 6: was 205)
FORCE_AT = 255.0              # elapsed seconds: deterministic finish (round 6: was 240); model calls end by then
COST_CAP = 0.070              # USD of own inference per task (round 9, owner: 0.07; was 0.046)
COST_WRAP = 0.055             # round 12: the requirements reading by Sonnet is spent up front (round 9: 0.049)
COST_FORCE = 0.062            # forced finish: below it one more call at the output floor fits under COST_CAP for prompts (round 9)
                              # up to ~22K est. tokens (every model; Haiku ~30K). Three full results on top of the
                              # compression threshold can make ~37K: the per-call money check then stops the calls
                              # from $0.0385-0.0402 instead (the same forced finish)
MAX_CALLS_PER_TURN = 3
CONTEXT_TOKENS = 26000        # compress the conversation above this estimate (DESIGN §2: cost of the larger results)
DIGEST_CHARS = 20000          # the summary that replaces the conversation (whole replies, notes, details)
RENDER_CHARS = 9000           # one tool result: 12 search rows or 5 full records stay complete
ROW_TEXT = 360                # a text field in a row (titles, seller notes, names)
ROW_DESC = 240                # the row column with the longest texts (descriptions)
ROW_FACTS = 2400              # a detail dict in a row
ONE_TEXT = 1500               # a text field of a single record or reply
ONE_FACTS = 3000              # a detail dict of a single record
LOOP_MAX_TOKENS = 8000        # Haiku thinks by default and thinking counts toward max_tokens
MIN_OUTPUT_TOKENS = 2000      # a call with less output room than this is not made (the finish is forced)
LLM_RESERVE = 45.0            # seconds that must remain after a model call (finishing needs them)
SETUP_MIN_LEFT = 150.0        # the setup reading is skipped when less time is left
VIEW_MIN_LEFT = 30.0          # forced finish re-opens carted items only with this much time left (round 6: was 45)
MSG_MIN_LEFT = 35.0           # the order-total message is sent only with this much time left
ENV_MIN_LEFT = 5.0            # no environment call starts with less time left
CALL_BUDGET = 45.0            # no further model is tried once one turn has spent this long
LLM_TIMEOUT = 40.0            # seconds per model call (the read timeout covers the whole buffered answer)
SECOND_READING_CART = True    # one separate model call reads the cart before it is ordered (advice only)
SECOND_READING_DECLINE = True # one separate model call reads the inspected listings before a decline (advice only)
READING_SECONDS = 25.0        # the whole of one second reading (one model, no long fallback chain)
READING_ROOM = 50.0           # no second reading within this many seconds of the wrap time
LOOP_EFFORT = "high"          # reasoning effort of the main model in the shopping loop (explore mode only; round 7: was "xhigh")
DECLINE_AT_HARD_STOP = True   # round 7: the model's decline calls never run; the forced finish declines at the hard stop if the cart is empty
DECLINE_KEEP = 2              # with an empty cart the hard stop keeps only the decline and one retry after a refused finish
ASK_EARLY = True              # round 8: the first question goes out once the first search and a few opened listings show the product
ASK_AFTER_OPENED = 2          # opened listings (after at least one search) from which the first question is due
CHECKLIST = True              # round 9 (owner): one requirement list from the request, kept up to date with the shopper's
                              # replies and notes, shown every turn and checked line by line before each order
QUESTION_PLAN = True          # round 9: one planning call ranks the properties worth asking about; short questions
CART_CHECKS_MAX = 3           # round 9: distinct carts checked line by line per task
CHECK_ROOM = 30.0             # round 9: a checklist call starts only with this many seconds left before the forced finish
SONNET_REQUIREMENTS = True    # round 12 (owner): Sonnet 5.5 at effort medium writes the requirement list at the start
QUESTIONS_V3 = True           # round 12 (owner): questions name every property that could matter, most likely first
REQ_MODEL = ("anthropic/claude-sonnet-5.5", 2.0, 0.2, 10.0, {})   # id, $/M input, cached, output (brief/models prices)
REQ_EFFORT = "medium"
REQ_MAX_TOKENS = 2000         # thinking included (round 12b: 271 measured calls at medium: no thinking, answers <= 708 tokens)
REQ_SECONDS = 20.0            # round 12b: measured 1.7-4.4 s at medium (was 40)
REQ_PROMPT_V2 = True          # round 12b (owner): Sonnet's reading keeps every stated condition and drops story-made ones
QUESTIONS_V4 = True           # round 12b (owner): every question names the whole property list, from a different end
PLAN_PROPS_MAX = 16           # round 12b: planned properties kept (the planner's ranking, then other detail fields)
Q3_SKIP_HEAD, Q3_SKIP_TAIL = 3, 2   # round 12b: the third question leaves out the list's ends the first two most likely spent
SEARCH_V2 = True              # round 13 (owner): search logic measured on the exact practice shop (department rule, suggested
                              # searches, the department's price ladder when the cheapest is wanted, listings known to match
                              # opened first, the tool that shows details used for opening)
LADDER_SPARE = 16             # round 13: steps that must stay free besides the checkout reserve for the ladder to start
OPEN_SUGGEST = 5              # round 13: listings named in the status line's "open next"
CHECKS_V3 = True              # round 14 (owner): the cart check reports no "does not show it" when the code itself sees the
                              # line (a detail field named for the property holds the value; the category line: the named
                              # department), nor for a quote whose words the listing runs together ("PANTSUNISEX")
CHEAPEST_V2 = True            # round 14 (owner): when the cheapest is wanted, the system also reads the further pages of the
                              # most specific keyword search (fallbacks for a sold-out pick), and the price ladder says
                              # which prices it left unread
PAGES_SPARE = 12              # round 14: steps that must stay free besides the checkout for those pages to be read
PAGES_LISTED = 15             # round 14: rows of those pages named in the system's text, cheapest first
MULTI_VALUES = True           # round 15 (owner): a detail field with several values ("rectangular, square"), or one property
                              # in several detail fields whose names contain its name, meets a requirement when one of them
                              # is the required value (main prompt rule 4, the cart check and the decline reading);
                              # conflicting titles still count; another field name does not stand in (round 15b)
SOLD_OUT_HELPER = True        # round 15b (owner): when the cheapest is wanted, after an order attempt the status line names
                              # the cheapest opened listing whose details show every requirement (the fallback after a sold-out)
OR_PROPERTIES = True          # round 16 (owner, F1): a contradiction quoted only from a description does not count when the
                              # listing's own field names one alternative of an "X or Y" property ("gender" for "gender or
                              # age group"); checked on 1,175 logged cart checks: it removes 2 points, both false
SOLD_OUT_NOTES = True         # round 16 (owner, F2): a note that the picked item is gone marks a one-line cart as sold out
                              # also when it comes with a result other than a refused checkout; checked on the logs: 37
                              # marks, every one an item the shop had in fact taken
DURABLE_SOLD_MARK = True      # round 16 (review): such a mark (either path) stands until the item's stock field is seen
                              # again (a rebuilt record kept the stale "in stock" and the gone item was ordered), and the
                              # pre-order checks re-open a marked line first; on 900 logged flows it changes 5, all for
                              # the better (4 orders of items the shop had taken are no longer sent)
NAMED_FIELD_EVIDENCE = True   # round 17 (owner, G1; kept to type and kind by the review): the cart check's "met" on a bare
                              # "type" or "kind" line that the request names becomes a point when the opened listing has no
                              # type field of its own and the value stands only in fields named for other properties (never
                              # in a type field of any name, any spelling, nor in its title, description or short fields);
                              # logs: 17 such verdicts, every listing wrong (13 of them ordered)
REPLY_TYPES = True            # round 19 (owner, idea 1 stage A): when a question naming two or more properties gets a reply
                              # that states no requirement, one short model call says what kind of reply it is: no
                              # preference, unclear, or a request for one question at a time (races 34-36: a question
                              # naming two subjects the shopper listens for gets "confused" or "one at a time"; the
                              # practice world answers the first one: 0 such replies in 1,053 practice questions)
SHAPE_FOLLOWS_REPLY = True    # round 19 (owner, idea 1 stage A): after such an "unclear" reply the suggested questions name
                              # two properties, after "one at a time" one, for the rest of the task, the most likely first;
                              # a set that failed is not suggested again (races: re-asking the same set in another order
                              # failed again 83-100%)
PER_PRODUCT_QUESTIONS = True  # round 20 (owner, idea 1 stage B): orders of several products get planned questions too: one
                              # planner call gives each product its own property list and orders the products (the one
                              # the shopper most likely holds a wish back about first); one product per message, every
                              # product once before any twice; the first question after about two opened listings per
                              # product (races 34-36: 98 of 172 tasks with a known hidden need had several products)
PRODUCT_STAYS_AFTER_FAILURE = True  # round 20d (owner, after T5): in a multi-product order a question that got "unclear" or
                              # "one at a time" does not count as its product's turn: the next question stays on that
                              # product, shorter (T5, 47 race orders, needs revealed, 2 messages: race rules 4% -> 13% and
                              # 6% -> 13%, practice-style rule 34% -> 36%; 3 messages: 13% -> 19%, 13% -> 13%, 49% -> 49%;
                              # trade-off: one product can take every question, so the need's product is asked in fewer
                              # orders, 40 -> 30 of 47 at 2 messages under the race rules); needs SHAPE_FOLLOWS_REPLY (else
                              # a failed set would be asked again); off = the benched newlogic7, 61fb1be8
SYSTEM_QUESTIONS = True       # round 21 (owner, idea 1 stage C): the system sends planned questions itself. (a) When the
                              # model calls the order tool with questions left (the existing once-per-task point: before
                              # the first order, explore mode, a cart), the remaining planned questions go out one by one
                              # and the order is held once with the replies, instead of a reminder the model answers
                              # itself (practice logs, 900 flows: this point came in 113, and the model then sent the
                              # status line's suggestion as it was in 103, its own question in 10, never the order).
                              # (b) Right after a reply shows that the shopper did not take a question naming several
                              # properties ("unclear" or "one at a time", SHAPE_FOLLOWS_REPLY), the remaining shorter
                              # questions go out at once (the prompt's rule 5 would have the model ask other properties in
                              # a long list; never seen in practice). Off = newlogic7, 59c3a7dd
SYSTEM_QUESTIONS_MAX = 3      # round 21 (review): at most this many system questions per trigger (practice allows 3
                              # messages and races 34-36 used 2-4, so it never binds there; with more the rest stay the
                              # model's)
PLAN_IN_GATE = True           # round 22 (owner): the ask-early reminder plans the questions first for one product too
                              # (round 20 did so only for several products). The plan used to come at the end of the turn,
                              # while the reminder fires within it (the model opens several listings per turn), so in 94%
                              # of 1,140 practice flows the reminder came first and listed the opened listings' raw detail
                              # fields; 10% of first questions copied them (hidden-need tasks: a requirement revealed 24%
                              # vs 59% for the planned question). Off = the benched newlogic8, 8cddfd17
COPY_AFTER_SOLD_OUT = True    # round 23 (owner: "build it as newlogic9"): after an order refused because the only cart line
                              # sold out, the system looks for an identical listing of it (same title and department, no
                              # higher price, in stock) whose details show every requirement where the sold-out one showed
                              # it in a field named after the requirement, and swaps it into the cart. Not when the
                              # cheapest is wanted (the sold-out pick may not have been the cheapest). Copy lab, 31
                              # practice benches: net +13 passes (a blind copy -25). Off = newlogic8, ff0db1a6
COPY_MAX_OPENS = 3            # round 23: at most this many copies opened to read their details
NOTE_BUDGET_V2 = True         # round 24 (owner: "fix the budget parser"), only when the request counts cents or dollars: a
                              # new budget in a shopper note is also read when a country word stands between the number
                              # and the money word ("500 US cents"; suite 160's requests count in "US cents"); a note
                              # in dollars only when the request counts cents (or the other way round) is converted; a
                              # note in another currency only is left alone (it used to be taken as the request's unit);
                              # notes that mix the kinds, and other unit words, read as before. Off = newlogic9, 84f06a90
CART_SHAPES = True            # round 27 (owner, group 1 item A; A3 after two reviews): cart tools are also read from their
                              # argument shapes. A tool whose ONLY argument is a list of lines with exactly two fields, one
                              # listing id (text) and one count (integer), with no enum, anyOf, oneOf or boolean anywhere in
                              # its schema, not mapped as cart_remove and holding no other role, is taken for a basket-setting
                              # tool (race 35 sets the whole basket from such a list): role cart_set (cart_add on it is
                              # re-mapped; compare never takes objects). Anything less clear adapts nothing. Its calls are
                              # tracked as the whole new basket until a cart view (a reply counts only as a cart reply does);
                              # a view after a call that keeps lines the call left out, or shows other counts, proves it is
                              # no setter: the role is dropped for the task. The model's calls pass the addition gates line
                              # by line. The system never sends a basket itself (sold-out lines there are the model's, as
                              # today). Count tools keep today's reading. Practice tools are today's kinds: nothing changes
                              # there. Off = newlogic9, d4cc8539
PAGE_MARKERS = True           # round 27 (owner, group 1 item A): when the search's page argument is not an integer (race 34
                              # passes a text marker), the reply key that carries the next page's value is learned: a
                              # top-level value of the page argument's type that the model passed back for the same query and
                              # that then changed (exactly one such key; a page without rows never names one). Then the
                              # system's paging (the keyword pages of a cheapest task, the price ladder's pages, the suggested
                              # next page) asks for the next page of a query with the marker its last page returned; a new
                              # search starts without one. Integer paging keeps today's code. Off = newlogic9, d4cc8539
ANY_WORD_SEARCH = True        # round 27 (owner, group 1 item B): a shop whose keyword search matches ANY of its words is
                              # recognised from the first-page searches the model and the system make anyway: of two
                              # searches with the same other arguments where one adds words, more listings for more words
                              # vote "any", fewer vote "all" (the count: the reply's one top-level integer never below the
                              # rows it shows). "Any" when any >= ANY_MIN_VOTES and any >= ANY_RATIO x all, re-checked after
                              # every vote (calibration: 0 of 2,970 practice flows; races 34-36: 9-38% of episodes); a later
                              # contrary vote ends it for the task. While it holds: a row counts as carrying only the query
                              # words its own fields show, the system prompt's search rule says so (one change; restored when
                              # it ends), the status line notes it once, and a cheapest task's system pages read the
                              # single-word search naming a requirement value with the fewest results. Not sure (or all
                              # words): today's behaviour. Off = item A4, 011fd702
ANY_MIN_VOTES = 2             # round 27 (item B): "any" votes needed
ANY_RATIO = 3                 # round 27 (item B): "any" votes needed per "all" vote
PROCEDURE_GATE = True         # round 27 (owner, group 1 item C): the request's how-to-shop lines that ask for a step the record
                              # of actions shows become procedure steps. One short label reading (LABEL_PROMPT: main chain,
                              # no reasoning) after the requirement reading, only when its procedures list has a line, marks
                              # each line "handled" (covered anyway, or too vague) or "gate" (a message whose content is
                              # named; opening or comparing at least N listings); a failed reading: all handled (today).
                              # Open/compare steps: counted, shown while exploring; the first order call is held once while
                              # the system opens the best unread candidates. Message steps: one message kept; right before
                              # the order the system writes it (COMPOSE_PROMPT: only facts of the cart's opened details) and
                              # sends it, with the order total when one message is left; a before_cart step holds the first
                              # addition once. Practice requests: every line handled (0 of 411), nothing changes. Off = AB3
LABEL_SECONDS = 10.0          # round 27 (item C): the whole of the label reading (measured: at most 2.1 s)
LABEL_MAX_TOKENS = 2000       # round 27 (item C): its output room
COMPOSE_SECONDS = 10.0        # round 27 (item C): the whole of one compose call (measured: at most 2.7 s)
COMPOSE_MAX_TOKENS = 1500     # round 27 (item C): its output room (as measured)
COMPOSE_ROOM = 30.0           # round 27 (item C): a compose call starts only this many seconds before the forced finish
COMPOSE_MAX = 2               # round 27 (item C): compose calls per task (one per cart)
PROC_OPEN_SPARE = 2           # round 27 (item C): steps kept free besides the checkout's when the system opens listings
PROC_COUNT_MAX = 6            # round 27 (item C; C2: was 12): a stated number of listings above this is read as this
DECLINE_GUARD = True          # round 28 (owner, group 2 option 1): at the hard stop, when the run would decline with an empty
                              # cart after a cart line sold out (the shopper's note marked it) and after a refused order, the
                              # system adds and orders the cheapest opened listing whose detail fields prove every condition
                              # instead: in stock, within the budget, the request's department (or the sold-out line's),
                              # the title naming the product's kind, every "property: value" line held by its detail fields
                              # (exact-named field first), every exclusion readable and its value in no field. One-product
                              # order with a stated quantity, a plain add tool, the hard stop's two steps (add, order),
                              # ENV_MIN_LEFT + 30 s. An add reply unlike the earlier accepted add of the sold-out line, a
                              # refusal or a note with it: the decline goes on. Lab (600 practice flows): +4 fixed
                              # declines, 0 breaks. Off = agent_sonnet_group1 (495eb3a6)
CART_CHECK_FIELDS = True      # round 29 (owner: "add the stricter cart check to group2"): the line-by-line cart check (with
                              # MULTI_VALUES' rules) gets one more rule: detail fields named after a requirement's property
                              # decide it, even over the title, the description or a list of variants (a "Knitting" title
                              # does not meet "material: knits" when the material field says polyester). Paid test (owner,
                              # 275 logged checks, control vs this rule): 40 lines better, 7 worse; wrong "all met" on
                              # rejected items 108 -> 93 of 118, wrong "contradicted" on accepted items 29 -> 19 of 157.
                              # Off = agent_sonnet_group2 2c001d07
OFFSET_PAGING = True          # round 30 (owner: "fix these logic errors"): a search whose page argument is an integer but
                              # not a page number (race 39: RowFirst = row offset 0/8/16, the reply's next_token_key names
                              # the next one) is paged by copying the value the reply names (the marker chain of
                              # PAGE_MARKERS), never by writing 2 or 3: chain paging starts once the argument is seen to
                              # start at 0 (its schema minimum or a 0 sent) or a value passed back is followed by a next
                              # value other than it + 1. An offset of 0 is page 1. Practice (page_no_index from 1, next =
                              # page + 1) never enters it. Off = acc2f4a0
COMPARE_CAP = True            # round 30 (owner: "fix these logic errors"): the compare tool's real capacity is learned from
                              # its replies (race 39: rows for up to 6 ids, {} for 7-12 although 12 are allowed): the largest
                              # size that showed rows and the smallest that came back empty; the system's own comparisons
                              # are cut to fit and a wider comparison by the model is not sent (no step). Practice has no
                              # compare tool. Off = acc2f4a0
FINISH_FILL = True            # round 30 (owner: "fix these logic errors"): the forced finish no longer orders a multi-product
                              # cart that lacks a product as it is when an opened listing is proven for the missing product
                              # (its title naming the product's kind, its fields holding that product's lines, exclusions
                              # readable and absent, the total within the budget): it is added first. Otherwise the order
                              # goes on as today. Practice has one product per task. Off = acc2f4a0
SONNET_PLANNER = True         # round 31 (owner: "I chose the option 2: A Sonnet planner call that also sees the opened
                              # listings and picks the field names itself", then "build it"): the question planner of a
                              # one-product order (one call per task) runs on Sonnet 5.5 through the requirement reading's
                              # call path (effort medium, no cache marks), with the same prompt and content; when that call
                              # fails, times out or gives no usable property list, Haiku plans as before. Paid test on 300
                              # logged practice planner inputs: the first property the shopper listens for was a real hidden
                              # need 210 times against 189 (26 fixed, 5 broken), the same lead in 49-50 of 50 runs in 4 of
                              # 6 tasks; needs revealed over three questions about the same; $0.003 a call (+16% a run),
                              # 1.2 s. The multi-product planner stays on Haiku (untested). Review: Sonnet is not asked
                              # when its requirement reading gave no usable requirement list in this task (so never with
                              # SONNET_REQUIREMENTS off), when the effort setting was switched off for the task, or when
                              # the worst cases a timed-out Sonnet call and the Haiku fallback book could carry the task
                              # into wrap-up; Haiku plans then, as before. Off = group2 d160447f
PLANNER_SONNET_SECONDS = 10.0  # round 31: the Sonnet planner call's time (measured p50 1.2 s, max 3.6 s in 300); the
                              # retry pauses of llm() come on top, so a failing call can take about 16 s before Haiku is
                              # asked (the fallback's own _call_ok keeps the readings' deadline)
PLANNER_SONNET_MAX_TOKENS = 1000  # round 31: its output room (measured max 192 tokens, no thinking at medium); it bounds
                              # the worst case a timed-out call books (review: 2000 could push a task to the cost cap)
REPLY_TYPE_SECONDS = 8.0      # round 19: the whole of one reply-type reading (T3: median 0.7 s, max 3.5 s; review: 15 -> 8)
REPLY_TYPE_MAX_TOKENS = 2000  # round 19 (review): its output room (T3: about 30 tokens; the room also bounds a timed-out
                              # reading's booked worst case)
CHECKS_V2 = True              # round 11 (owner): the four check fixes (structured quotes, carried properties, a cleaner
                              # first reading, firm wishes read as wanted, the cart check also in wrap-up before 175 s)
LIMITS_IN_PROMPT = True       # round 10 (owner): every limit of the task, read at the start, and a step plan derived from
                              # them go into the system prompt; the status line shows the pace against that plan
SETUP_EFFORT = None           # the same for the setup reading (None: no reasoning setting is sent)
READING_EFFORT = None         # the same for the second readings
SETUP_TIMEOUT = 35.0
SETUP_MAX_TOKENS = 6000

# model chain: (id, input $/M, cached input $/M, output $/M, extra request fields)
MODELS = [
    ("anthropic/claude-haiku-5.5", 0.10, 0.01, 0.50, {}),
    ("openai/gpt-6-luna", 0.10, 0.01, 0.50, {"reasoning": {"effort": "low"}}),
    ("deepseek/deepseek-v4.1-flash", 0.14, 0.0042, 0.42, {"reasoning": {"effort": "low"}}),
    ("z-ai/glm-5.3-flash", 0.12, 0.02, 0.38, {}),
]

ROLE_NAMES = ("search", "detail", "compare", "cart_add", "cart_remove", "cart_view", "message", "order", "decline")


class Stop(Exception):
    """The episode cannot continue (finished, key exhausted, session gone)."""


# ----------------------------------------------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------------------------------------------
def _trunc(text, n):
    text = str(text)
    return text if len(text) <= n else text[: max(0, n - 1)] + "…"


def _dump(value):
    try:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return str(value)


def _est_tokens(text):
    return int(len(text) / 3.3) + 1


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _fmt_num(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, float):
        return ("%.2f" % v).rstrip("0").rstrip(".")
    return str(v)


def _parse_json_object(text):
    """First JSON object in a model reply (tolerates code fences and chatter)."""
    if not isinstance(text, str):
        return None
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text)
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except (ValueError, TypeError):
        pass
    start = text.find("{")
    end = text.rfind("}")
    while start != -1 and end > start:
        try:
            value = json.loads(text[start:end + 1])
            return value if isinstance(value, dict) else None
        except (ValueError, TypeError):
            end = text.rfind("}", start, end)
    return None


def _as_int(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str) and re.fullmatch(r"\s*\d{1,4}\s*", v):
        return int(v)
    return None


_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                 "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}


_LIMIT_CONTEXT = r"\b(most|max|maximum|limit|no more|up to|at most|only|inside|within|total|allowed|budget|cap|not more|exceed|over|than|you can|you may|you get|use|send|make)\b"


def _limit_from_text(text, nouns, floor=1):
    """General English parsing of a stated limit such as 'at most 3 messages' (needs a limit word nearby).
    Rates ('one question per message', 'one at a time') and numbers below `floor` are not limits."""
    best = None
    pattern = r"\b(\d{1,3}|" + "|".join(_NUMBER_WORDS) + r")\s+(?:\w+\s+){0,2}?(?:" + nouns + r")\b"
    for sentence in re.split(r"(?<=[.!?;])\s+", text):
        if not re.search(_LIMIT_CONTEXT, sentence, flags=re.I):
            continue
        for m in re.finditer(pattern, sentence, flags=re.I):
            if re.search(r"\b(per|each)\b", m.group(0), flags=re.I) or \
                    re.match(r"\s*(per|each|at a time)\b", sentence[m.end():], flags=re.I):
                continue
            raw = m.group(1).lower()
            n = int(raw) if raw.isdigit() else _NUMBER_WORDS.get(raw)
            if n and n >= floor and (best is None or n < best):
                best = n
    return best


# money markers next to a number in a shopper note: currency signs and currency words (never product words)
_MONEY = r"[$\u20ac\u00a3\u00a2\u00a5]|\b(?:cents?|dollars?|usd|euros?|eur|pence|gbp)\b"


# round 24 (NOTE_BUDGET_V2): money words anywhere in a note, by currency, and a country word before cents or dollars
_CENTS_WORD = r"¢|\bcents?\b"
_DOLLAR_WORD = r"\$|\bdollars?\b|\busd\b"
_OTHER_MONEY = r"[€£¥]|\b(?:euros?|eur|pence|gbp)\b"
_US_FORM = r"\b(?:us|u\.s\.|usd)\s+(?:cents?|dollars?)\b"


def _unit_kind(unit):
    """Round 24: "cents", "dollars" or None for the request's unit word. A country word goes with either ("US cents",
    "USD cents", "cents (USD)", "US dollars"); a unit word that names both dollars and cents ("dollars and cents"),
    or another currency ("euro cents", "cents (EUR)"), is neither."""
    u = str(unit or "").lower()
    if re.search(_OTHER_MONEY, u):
        return None
    cents = re.search(r"\bcents?\b|\bcts?\b|¢", u) is not None
    dollars = re.search(r"\bdollars?\b|\$", u) is not None
    if cents and not dollars:
        return "cents"
    if (dollars or re.search(r"\busd\b", u)) and not cents:
        return "dollars"
    return None


def _note_budget(note, unit=""):
    """A new budget stated in a shopper note: the note holds exactly one number, and a money marker (a currency sign
    or word, or the request's own unit word) stands directly before or after it. Anything else gives None. A comma
    is a thousands separator only when exactly three digits follow it ("2,50" and "1,2,3" are several numbers).
    Round 24 (NOTE_BUDGET_V2), only when the request counts cents or dollars (_unit_kind; any other unit word, or
    none, reads as before), the request's own unit word is not the one next to the number, and the note's money words
    (anywhere in it) are all of one kind: "500 US cents" (or U.S., USD) counts as a money marker too; a note in dollars
    is converted to cents for a cents request, one in cents to dollars for a dollar request; a note in another currency
    gives None. A note that mixes the kinds ("1900 USD cents", "19 US dollars, not a cent over") reads as before."""
    nums = re.findall(r"\d+(?:,\d{3}(?!\d))*(?:\.\d+)?", str(note))
    if len(nums) != 1:
        return None
    n = re.escape(nums[0])

    def near(marker):
        return re.search(r"(?:%s)\s*%s|%s\s*(?:%s)" % (marker, n, n, marker), str(note), flags=re.I) is not None
    own = (r"\b%s\b" % re.escape(unit)) if unit else ""
    marker = _MONEY + (("|" + own) if own else "")
    value = float(nums[0].replace(",", "").rstrip(".") or "0")
    kind = _unit_kind(unit) if NOTE_BUDGET_V2 else None
    if kind and not (own and near(own)):
        text = str(note)
        has_c, has_d, has_o = (re.search(rx, text, flags=re.I) is not None for rx in (_CENTS_WORD, _DOLLAR_WORD, _OTHER_MONEY))
        if has_c + has_d + has_o == 1:             # the note's money words are all of one kind
            if has_o or not near(marker + "|" + _US_FORM):
                return None                        # another currency only (not the request's money), or no marker
            if kind == "cents" and has_d:
                value = round(value * 100.0, 6)    # a note in dollars when the request counts cents
            elif kind == "dollars" and has_c:
                value = round(value / 100.0, 6)    # a note in cents when the request counts dollars
            return (int(value) if value.is_integer() else value) if value > 0 else None
    if not near(marker):                           # as before (newlogic9)
        return None
    return (int(value) if value.is_integer() else value) if value > 0 else None


def _per_item_scope(scope):
    """A budget scope that names single items and nothing about the whole order."""
    scope = str(scope or "")
    return bool(re.search(r"\b(items?|each|apiece|units?|pieces?)\b", scope, flags=re.I)) and \
        not re.search(r"\b(order|total|whole|all|together|combined|basket)\b", scope, flags=re.I)


def _sentence(text):
    """The text as a sentence: stripped, ending with one full stop unless it already ends with a stop."""
    text = str(text).strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _normalise_plan(task):
    """The setup model's task reading with every field in the type the agent uses (bad values are dropped)."""
    task = task if isinstance(task, dict) else {}

    def strs(v):
        if isinstance(v, (list, tuple)):
            return [str(x) for x in v if isinstance(x, (str, int, float)) and not isinstance(x, bool) and str(x).strip()][:20]
        return [v] if isinstance(v, str) and v.strip() else []

    def text(v):
        return v.strip()[:200] if isinstance(v, str) else ""

    prods = task.get("products")
    prods = [prods] if isinstance(prods, dict) else (prods if isinstance(prods, list) else [])
    pre = _as_int(task.get("pre_order_messages"))
    budget = task.get("budget")
    if isinstance(budget, str) and re.fullmatch(r"\s*\d+(\.\d+)?\s*", budget):
        budget = float(budget)
    return {"products": [{"what": text(p.get("what")), "category": text(p.get("category")),
                          "qty": _as_int(p.get("qty")), "must": strs(p.get("must")),
                          "must_not": strs(p.get("must_not"))} for p in prods if isinstance(p, dict)][:8],
            "budget": budget if _is_num(budget) and budget > 0 else None,
            "budget_scope": text(task.get("budget_scope")), "unit": text(task.get("unit")),
            "objective": text(task.get("objective")), "procedures": strs(task.get("procedures")),
            "ignore": strs(task.get("ignore")), "messages_max": _as_int(task.get("messages_max")),
            "steps_max": _as_int(task.get("steps_max")), "pre_order": pre if pre is not None and 0 <= pre <= 4 else None,
            "approval": task.get("approval_before_order") is True}


# ----------------------------------------------------------------------------------------------------------------
# JSON-schema subset validation (the same keywords the environment checks)
# ----------------------------------------------------------------------------------------------------------------
def _type_ok(value, name):
    if name == "null":
        return value is None
    if name == "boolean":
        return isinstance(value, bool)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return _is_num(value)
    if name == "string":
        return isinstance(value, str)
    if name == "array":
        return isinstance(value, list)
    if name == "object":
        return isinstance(value, dict)
    return True


def coerce_args(value, schema):
    """Repair common model slips before validation: integral floats, numeric strings, single id for an array."""
    if not isinstance(schema, dict):
        return value
    types = schema.get("type")
    types = types if isinstance(types, list) else ([types] if types else [])
    if isinstance(value, float) and value.is_integer() and ("integer" in types or not types):
        value = int(value)
    if isinstance(value, str) and ("integer" in types or "number" in types) and "string" not in types:
        s = value.strip()
        if re.fullmatch(r"-?\d+", s):
            value = int(s)
        elif re.fullmatch(r"-?\d+\.\d+", s):
            value = float(s)
    if isinstance(value, str) and "array" in types and "string" not in types:
        value = [value]
    if isinstance(value, (int, float)) and not isinstance(value, bool) and "string" in types and len(types) == 1:
        value = _fmt_num(value)
    if isinstance(value, dict):
        props = schema.get("properties") or {}
        out = {}
        for k, v in value.items():
            out[k] = coerce_args(v, props.get(k)) if k in props else v
        return out
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        return [coerce_args(v, schema["items"]) for v in value]
    return value


def _same(a, b):
    """Equality as the environment checks it: booleans never equal numbers."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if _is_num(a) and _is_num(b):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    return a == b


def validate_args(value, schema, path="$"):
    """Return None when value satisfies schema, else a short reason."""
    if not isinstance(schema, dict):
        return None
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(value, n) for n in names):
            return "%s: expected %s" % (path, "/".join(str(n) for n in names))
    if "const" in schema and not _same(value, schema["const"]):
        return "%s: must equal %s" % (path, _dump(schema["const"]))
    if "enum" in schema and not any(_same(value, v) for v in (schema["enum"] if isinstance(schema["enum"], list) else [])):
        return "%s: must be one of %s" % (path, _dump(schema["enum"]))
    if isinstance(value, dict):
        props = schema.get("properties") or {}
        for name in schema.get("required") or []:
            if name not in value:
                return "%s: missing required %s" % (path, name)
        extra = schema.get("additionalProperties", True)
        for name, item in value.items():
            if name in props:
                err = validate_args(item, props[name], path + "." + name)
                if err:
                    return err
            elif extra is False:
                return "%s: unknown argument %s (allowed: %s)" % (path, name, ", ".join(props))
            elif isinstance(extra, dict):
                err = validate_args(item, extra, path + "." + name)
                if err:
                    return err
    if isinstance(value, list):
        lo, hi = schema.get("minItems", 0), schema.get("maxItems")
        if len(value) < lo or (hi is not None and len(value) > hi):
            return "%s: needs %s to %s items" % (path, lo, hi if hi is not None else "any")
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(value):
                err = validate_args(item, schema["items"], "%s[%d]" % (path, i))
                if err:
                    return err
    if isinstance(value, str):
        lo, hi = schema.get("minLength", 0), schema.get("maxLength")
        if len(value) < lo or (hi is not None and len(value) > hi):
            return "%s: length must be %s to %s characters" % (path, lo, hi if hi is not None else "any")
    if _is_num(value):
        if "minimum" in schema and value < schema["minimum"]:
            return "%s: below minimum %s" % (path, schema["minimum"])
        if "maximum" in schema and value > schema["maximum"]:
            return "%s: above maximum %s" % (path, schema["maximum"])
    return None


def fit_string(value, schema):
    """Trim a string to a schema's maxLength (used for texts the controller writes)."""
    hi = (schema or {}).get("maxLength")
    if isinstance(hi, int) and len(value) > hi:
        value = value[: max(1, hi)]
    return value


def _type_has(spec, name):
    """Round 27: the schema's type is `name` or a list holding it."""
    t = spec.get("type") if isinstance(spec, dict) else None
    return t == name or (isinstance(t, list) and name in t)


def _mode_switch(spec, depth=0):
    """Round 27 (A3): a schema holds an enum, anyOf, oneOf or a boolean type anywhere (a mode the shape reader cannot
    read); a schema nested too deep counts as one."""
    if depth > 8:
        return True
    if isinstance(spec, dict):
        if "enum" in spec or "anyOf" in spec or "oneOf" in spec or _type_has(spec, "boolean"):
            return True
        return any(_mode_switch(v, depth + 1) for v in spec.values())
    if isinstance(spec, list):
        return any(_mode_switch(v, depth + 1) for v in spec)
    return False


def _object_items(spec):
    """Round 27: the item schema of an array argument whose items are objects; None for any other argument."""
    items = spec.get("items") if isinstance(spec, dict) and _type_has(spec, "array") else None
    if not isinstance(items, dict):
        return None
    if _type_has(items, "object") or (items.get("type") is None and isinstance(items.get("properties"), dict)):
        return items
    return None


# ----------------------------------------------------------------------------------------------------------------
# tool roles
# ----------------------------------------------------------------------------------------------------------------
_ROLE_WORDS = {  # generic words about what a tool does (never about products); whole words only
    "search": r"\b(search\w*|find\w*|look\w*|lookup|hunt\w*|browse\w*|quer\w+|keywords?|discover\w*)\b",
    "detail": r"\b(details?|page|pages|view\w*|open\w*|examin\w*|full|single|inspect\w*|info\w*)\b",
    "compare": r"\b(compar\w*|contrast\w*|side by side|line ?up|lineup|match ?up|several|multiple)\b",
    "cart": r"\b(cart|carts|bag|bags|basket|baskets|trolley|hold\w*|stash\w*|keep\w*)\b",
    "message": r"\b(messages?|say|ask\w*|chat\w*|customer|shopper|user|contact\w*|questions?|write|tell)\b",
    "finish": r"\b(checkout|check out|purchase\w*|orders?|ordering|conclud\w*|submit\w*|settle\w*|finish\w*|final\w*|end|ends|ending|close\w*|declin\w*|give up|wrap up|walk away)\b",
}
_ADD_WORDS = r"add|include|hold|place|plus|put|increase|insert|keep|more|stash|in$"
_DECLINE_TOOL = r"declin|give up|without|abandon|nothing|walk away"     # a tool description that reads as declining
# id-free sentences that lengthen the controller's free texts up to a field's minLength
# (true whatever happened before the finish: they only describe the note itself)
_DECLINE_MORE = ("This note closes the request.", "Nothing has been bought.", "No payment has been made.")
APPROVAL_QUESTION = "Is this order right for you?"      # ends the order-total message when the request wants to approve
_ORDER_MORE = ("This note lists the order.", "Each line gives the quantity ordered.", "Prices are those shown by the shop.")
_YES = r"(?i)(yes|y|ok|okay|true|sure|confirm\w*|agree\w*)"            # a confirming enum value
_BUY_TOOL = r"\b(buy\w*|purchas\w*|orders?|ordering|check ?out\w*|pay\w*)\b"  # a tool description that reads as ordering
_REMOVE_WORDS = r"remov|discard|withdraw|minus|delete|take|drop|decreas|out$|less|clear"
_ORDER_WORDS = r"order|buy|purchase|commit|checkout|confirm|yes|place|accept|proceed|complete"
_DECLINE_WORDS = r"declin|no|none|cancel|abort|skip|give|refus|pass|without|nothing|reject"
_QUERY_ARG = r"query|text|keyword|term|search|words|q$|string|phrase|look"
_PAGE_ARG = r"page|cursor|next|token|after|continue|resume|offset|marker|from|further"
_ID_ARG = r"id|sku|ref|code|product|item|listing|article|target|chosen|which"
_QTY_ARG = r"qty|quant|count|many|number|units|amount|pieces|how"
_TEXT_ARG = r"text|note|message|body|words|remark|explan|reason|detail|summary|comment|say|msg|content"


class Roles:
    def __init__(self, tools):
        self.tools = tools  # name -> function spec
        self.map = {}

    # -- helpers ---------------------------------------------------------------------------------------------
    def props(self, tool):
        params = (self.tools.get(tool) or {}).get("parameters") or {}
        return params.get("properties") or {}

    def required(self, tool):
        params = (self.tools.get(tool) or {}).get("parameters") or {}
        return list(params.get("required") or [])

    def get(self, role):
        return self.map.get(role)

    def tool(self, role):
        entry = self.map.get(role)
        return entry.get("tool") if entry else None

    # -- from the setup model, validated ---------------------------------------------------------------------
    _NEEDS = {"detail": "id_arg", "compare": "ids_arg", "cart_add": "id_arg", "cart_remove": "id_arg",
              "message": "text_arg"}

    def load(self, raw):
        if not isinstance(raw, dict):
            return
        for role in ROLE_NAMES:
            entry = raw.get(role)
            if not isinstance(entry, dict):
                continue
            tool = entry.get("tool")
            if not isinstance(tool, str) or tool not in self.tools:
                continue
            props = self.props(tool)
            clean = {"tool": tool, "fixed": {}}
            for key in ("query_arg", "page_arg", "id_arg", "ids_arg", "qty_arg", "text_arg"):
                arg = entry.get(key)
                if isinstance(arg, str) and arg in props:
                    clean[key] = arg
            fixed = entry.get("fixed") if isinstance(entry.get("fixed"), dict) else {}
            for arg, val in fixed.items():
                if arg in props and validate_args(val, props[arg]) is None:
                    clean["fixed"][arg] = val
            need = self._NEEDS.get(role)
            if need and need not in clean:
                continue
            if role == "compare":
                spec = props.get(clean["ids_arg"]) or {}
                if spec.get("type") not in ("array", None):
                    continue
            self.map[role] = clean
        # two roles on one tool need their selecting values; without them the heuristic maps both from the enum
        for a, b in (("order", "decline"), ("cart_add", "cart_remove")):
            ea, eb = self.map.get(a), self.map.get(b)
            if ea and eb and ea["tool"] == eb["tool"] and not ea["fixed"] and not eb["fixed"]:
                del self.map[a], self.map[b]

    # -- structural heuristic -------------------------------------------------------------------------------
    def heuristic(self):
        """Fill missing roles from tool shapes and generic tool verbs (never product words)."""
        info = {}
        for name, spec in self.tools.items():
            words = (re.sub(r"([a-z])([A-Z])", r"\1 \2", name).replace("_", " ") + " " + str(spec.get("description") or "")).lower()
            props = self.props(name)
            req = self.required(name)
            typ = {k: (v.get("type") if isinstance(v, dict) else None) for k, v in props.items()}
            info[name] = {
                "words": words, "props": props, "req": req,
                "arrays": [k for k, t in typ.items() if t == "array" or (isinstance(t, list) and "array" in t)],
                # round 27 (CART_SHAPES): a list of objects is never the compare tool's id list
                "lists": [k for k, t in typ.items() if (t == "array" or (isinstance(t, list) and "array" in t))
                          and not (CART_SHAPES and _object_items(props[k]) is not None)],
                "strings": [k for k, t in typ.items() if (t == "string" or (isinstance(t, list) and "string" in t)) and not (props[k] or {}).get("enum")],
                "ints": [k for k, t in typ.items() if t in ("integer", "number")],
                "enums": [(k, (props[k] or {}).get("enum")) for k in props if isinstance(props[k], dict) and (props[k] or {}).get("enum")],
                "finish": bool(re.search(_ROLE_WORDS["finish"], words)),
            }
        used = {self.tool(r) for r in ROLE_NAMES if self.tool(r)}

        def pick(score):
            ranked = sorted(((score(n, i), n) for n, i in info.items() if n not in used), reverse=True)
            return ranked[0][1] if ranked and ranked[0][0] > 1 else None

        if "cart_view" not in self.map:
            t = pick(lambda n, i: (4 if (not i["req"] and re.search(_ROLE_WORDS["cart"], i["words"]) and not i["finish"]) else -9))
            if t:
                self.map["cart_view"] = {"tool": t, "fixed": {}}
                used.add(t)
        if "search" not in self.map:
            t = pick(lambda n, i: 2 * bool(re.search(_ROLE_WORDS["search"], i["words"]))
                     + (1 if any(re.search(_QUERY_ARG, k, re.I) for k in i["strings"]) else 0) - 3 * i["finish"])
            if t:
                i = info[t]
                entry = {"tool": t, "fixed": {}}
                q = [k for k in i["strings"] if re.search(_QUERY_ARG, k, re.I)] or i["strings"][:1]
                if q:
                    entry["query_arg"] = q[0]
                pg = [k for k in i["props"] if re.search(_PAGE_ARG, k, re.I) and k not in q]
                if pg:
                    entry["page_arg"] = pg[0]
                for k, vals in i["enums"]:  # a required mode: prefer the free-text style value
                    if k in i["req"]:
                        svals = [x for x in vals if isinstance(x, str)]
                        choice = [x for x in svals if re.search(r"typ|text|key|word|free|query|phrase", x, re.I)] or svals
                        if choice:
                            entry["fixed"][k] = choice[0]
                self.map["search"] = entry
                used.add(t)
        if "compare" not in self.map:
            t = pick(lambda n, i: (3 + bool(re.search(_ROLE_WORDS["compare"], i["words"]))) if (i["lists"] and not i["finish"]) else -9)
            if t:
                self.map["compare"] = {"tool": t, "ids_arg": info[t]["lists"][0], "fixed": {}}
                used.add(t)
        if "message" not in self.map:
            t = pick(lambda n, i: (2 * bool(re.search(_ROLE_WORDS["message"], i["words"])) + (1 if len(i["props"]) == 1 else 0)
                                   - 4 * i["finish"]) if i["strings"] else -9)
            if t:
                s = info[t]["strings"]
                choice = [k for k in s if re.search(_TEXT_ARG, k, re.I)] or s
                self.map["message"] = {"tool": t, "text_arg": choice[0], "fixed": {}}
                used.add(t)
        if "cart_add" not in self.map:
            t = pick(lambda n, i: (2 * bool(re.search(_ROLE_WORDS["cart"], i["words"])) + (1 if i["ints"] else 0)
                                   + (1 if i["enums"] else 0) - 4 * i["finish"]) if i["strings"] else -9)
            if t:
                i = info[t]
                ids = [k for k in i["strings"] if re.search(_ID_ARG, k, re.I)] or i["strings"]
                add = {"tool": t, "id_arg": ids[0], "fixed": {}}
                rem = {"tool": t, "id_arg": ids[0], "fixed": {}}
                if i["ints"]:
                    add["qty_arg"] = i["ints"][0]
                    rem["qty_arg"] = i["ints"][0]
                have_remove = False
                for k, vals in i["enums"]:
                    svals = [x for x in vals if isinstance(x, str)]
                    a = [x for x in svals if re.search(_ADD_WORDS, x, re.I) and not re.search(_REMOVE_WORDS, x, re.I)]
                    r = [x for x in svals if re.search(_REMOVE_WORDS, x, re.I) and x not in a]
                    if a:
                        add["fixed"][k] = a[0]
                    if r:
                        rem["fixed"][k] = r[0]
                        have_remove = True
                    if len(svals) == 2 and (a or r) and not (a and r):
                        other = [x for x in svals if x not in a + r][0]
                        (rem if a else add)["fixed"][k] = other
                        have_remove = True
                self.map["cart_add"] = add
                if have_remove:
                    self.map["cart_remove"] = rem
                used.add(t)
        if "detail" not in self.map:
            t = pick(lambda n, i: (2 * bool(re.search(_ROLE_WORDS["detail"], i["words"])) + (1 if len(i["req"]) == 1 else 0)
                                   - 3 * i["finish"]) if (i["strings"] and not i["arrays"]) else -9)
            if t:
                s = info[t]["strings"]
                choice = [k for k in s if re.search(_ID_ARG, k, re.I)] or s
                self.map["detail"] = {"tool": t, "id_arg": choice[0], "fixed": {}}
                used.add(t)
        if "order" not in self.map or "decline" not in self.map:
            finishers = [n for n, i in info.items() if i["finish"] and n not in used]
            for t in finishers:
                i = info[t]
                text_arg = ([k for k in i["strings"] if re.search(_TEXT_ARG, k, re.I)] or i["strings"] or [None])[0]
                o, d = [], []
                if i["enums"]:
                    k, vals = i["enums"][0]
                    svals = [x for x in vals if isinstance(x, str)]
                    o = [x for x in svals if re.search(_ORDER_WORDS, x, re.I) and not re.search(r"^no|_no|non|not", x, re.I)]
                    if o and all(re.fullmatch(_YES, x) for x in o) and re.search(_DECLINE_TOOL, i["words"]) \
                            and (len(finishers) > 1 or self.tool("order") not in (None, t)) \
                            and not re.search(_BUY_TOOL, re.sub(r"\b(without|no|not|never)\s+(?:\w+\s+){0,2}?(buy\w*|purchas\w*|orders?|ordering|pay\w*)\b", " ", i["words"])):
                        # a yes/no confirmation on a tool that only declines (another tool can order) is not an order
                        # mode: confirm the decline
                        if "decline" not in self.map:
                            self.map["decline"] = {"tool": t, "fixed": {k: o[0]}, "text_arg": text_arg}
                        continue
                    # with two values the other one is the decline only when one of them reads as an order
                    d = [x for x in svals if x not in o and (re.search(_DECLINE_WORDS, x, re.I) or (len(svals) == 2 and o))]
                    if o and "order" not in self.map:
                        self.map["order"] = {"tool": t, "fixed": {k: o[0]}, "text_arg": text_arg}
                    if d and "decline" not in self.map:
                        self.map["decline"] = {"tool": t, "fixed": {k: d[0]}, "text_arg": text_arg}
                if o or d:
                    continue
                flags = [x for x in i["req"] if isinstance(i["props"].get(x), dict) and i["props"][x].get("type") == "boolean"]
                if flags and len(finishers) == 1 and self.tool("order") in (None, t):   # the only finishing tool, with a yes/no flag as its mode
                    leave = bool(re.search(r"abandon|cancel|declin|skip|give|refus|reject|drop|without|^no_|_no$", flags[0], re.I))
                    self.map.setdefault("order", {"tool": t, "fixed": {flags[0]: not leave}, "text_arg": text_arg})
                    self.map.setdefault("decline", {"tool": t, "fixed": {flags[0]: leave}, "text_arg": text_arg})
                    continue
                if re.search(_DECLINE_TOOL, i["words"]):   # not a mode enum
                    if "decline" not in self.map:
                        self.map["decline"] = {"tool": t, "fixed": {}, "text_arg": text_arg}
                elif "order" not in self.map:
                    self.map["order"] = {"tool": t, "fixed": {}, "text_arg": text_arg}
        for role in ("order", "decline"):
            if role in self.map and self.map[role].get("text_arg") is None:
                self.map[role].pop("text_arg", None)

    # -- round 27 (CART_SHAPES): the argument shapes of the cart tools ------------------------------------------
    def _schema(self, tool):
        """(properties, required names) of a tool's parameters, type-checked (A2: malformed parts read as empty)."""
        params = (self.tools.get(tool) or {}).get("parameters") if isinstance(self.tools.get(tool), dict) else None
        params = params if isinstance(params, dict) else {}
        props = params.get("properties") if isinstance(params.get("properties"), dict) else {}
        req = params.get("required") if isinstance(params.get("required"), list) else []
        return props, [k for k in req if isinstance(k, str)]

    def _words(self, name):
        """A tool's own words: its name split at case changes and underscores, and its description (lower case)."""
        spec = self.tools.get(name) if isinstance(self.tools.get(name), dict) else {}
        return (re.sub(r"([a-z])([A-Z])", r"\1 \2", str(name)).replace("_", " ") + " "
                + str(spec.get("description") or "")).lower()

    def basket_shape(self, tool, arg):
        """(id field, count field) of a list argument whose items are objects with exactly two fields: one text field (the
        listing id) and one integer field (the count). None for anything else (A3: then nothing is adapted)."""
        props, _ = self._schema(tool)
        items = _object_items(props.get(arg))
        if items is None or not isinstance(items.get("required", []), list):   # a malformed item schema: not clear
            return None
        fields = items.get("properties") if isinstance(items.get("properties"), dict) else {}
        texts = [k for k, v in fields.items() if _type_has(v, "string") and not _type_has(v, "integer") and "const" not in v]
        counts = [k for k, v in fields.items() if _type_has(v, "integer") and not _type_has(v, "string")]
        return (texts[0], counts[0]) if len(fields) == 2 and len(texts) == 1 and len(counts) == 1 else None

    def _setter_tool(self, name):
        """(list argument, id field, count field) when the tool's shape can only set the whole basket (A3): its ONLY
        argument is a list of basket lines with exactly two fields (basket_shape), its schema holds no enum, anyOf, oneOf
        or boolean anywhere (_mode_switch), the setup reading did not map it as cart_remove, and it holds no other role
        (cart_add on it is the evidence for it; compare on it is dropped). Else None."""
        props, _ = self._schema(name)
        if len(props) != 1 or _mode_switch((self.tools.get(name) or {}).get("parameters")):
            return None
        arg = next(iter(props))
        shape = self.basket_shape(name, arg)
        if shape is None or any(e.get("tool") == name for r, e in self.map.items() if r not in ("cart_add", "compare")):
            return None
        return (arg,) + shape

    def read_shapes(self):
        """After the setup reading and the heuristic. The cart_set role {tool, list_arg, id_field, count_field, fixed} goes
        to the one basket-setting tool (_setter_tool) that the cart_add role points at, else to the one whose own words
        read as a cart (the heuristic's cart words) and not as a finish; cart_add on it is removed. With no such tool, or
        two, nothing changes. Compare never takes a list of objects: such a compare role is removed, and nothing takes its
        place (A3). The cart entries the chosen tool had are kept in `shape_backup`, for a view that shows it is no setter
        (A4). Tools of today's kinds change nothing."""
        self.shape_backup = {}
        cands = [(name,) + s for name, s in ((n, self._setter_tool(n)) for n in self.tools) if s is not None]
        strong = [c for c in cands if (self.map.get("cart_add") or {}).get("tool") == c[0]]
        weak = [c for c in cands if re.search(_ROLE_WORDS["cart"], self._words(c[0]))
                and not re.search(_ROLE_WORDS["finish"], self._words(c[0]))]
        chosen = strong[0] if len(strong) == 1 else (weak[0] if not strong and len(weak) == 1 else None)
        if chosen and "cart_set" not in self.map:
            self.shape_backup = {r: json.loads(json.dumps(e)) for r, e in self.map.items()
                                 if r in ("cart_add", "cart_remove") and e.get("tool") == chosen[0]}
        if chosen and (self.map.get("cart_add") or {}).get("tool") == chosen[0]:
            del self.map["cart_add"]
        comp = self.map.get("compare")
        if comp and _object_items(self._schema(comp.get("tool"))[0].get(comp.get("ids_arg"))) is not None:
            del self.map["compare"]
        if chosen and "cart_set" not in self.map:   # a second reading (setup fault path) keeps the first one
            self.map["cart_set"] = {"tool": chosen[0], "list_arg": chosen[1], "id_field": chosen[2],
                                    "count_field": chosen[3], "fixed": {}}

    # -- classification of a call -----------------------------------------------------------------------------
    def _order_choice(self, name, args):
        """True / False when the call picks an order-like / another value of an enum that offers an order-like
        value (one finishing tool with a mode); None when it picks no such value."""
        props = self.props(name)
        for k, v in args.items():
            spec = props.get(k) if isinstance(props.get(k), dict) else {}
            vals = [x for x in (spec.get("enum") or []) if isinstance(x, str)]
            orderish = [x for x in vals if re.search(_ORDER_WORDS, x, re.I) and not re.search(r"^no|_no|non|not", x, re.I)]
            if orderish and isinstance(v, str):
                return v in orderish
        return None

    def classify(self, name, args):
        """Role of a concrete call: the most specific role whose tool and fixed args match; a tie between order and
        decline on one tool goes by the call's own mode value."""
        hits = []
        for role, entry in self.map.items():
            if entry.get("tool") != name:
                continue
            fixed = entry.get("fixed") or {}
            if all(_same(args.get(k), v) for k, v in fixed.items()):
                hits.append((len(fixed), role))
        if hits:
            hits.sort(reverse=True)
            if len(hits) > 1 and hits[0][0] == hits[1][0] and {hits[0][1], hits[1][1]} == {"order", "decline"}:
                return "decline" if self._order_choice(name, args) is False else "order"
            return hits[0][1]
        roles = [r for r, e in self.map.items() if e.get("tool") == name]
        if "order" in roles and "decline" in roles:
            dec = self.map["decline"].get("fixed") or {}
            return "decline" if dec and all(args.get(k) == v for k, v in dec.items()) else "order"
        if "cart_add" in roles and "cart_remove" in roles:
            rem = self.map["cart_remove"].get("fixed") or {}
            return "cart_remove" if rem and all(args.get(k) == v for k, v in rem.items()) else "cart_add"
        return roles[0] if roles else "other"

    def describe(self):
        parts = []
        for role in ROLE_NAMES + (("cart_set",) if CART_SHAPES else ()):   # round 27: the basket-setting role too
            e = self.map.get(role)
            if e:
                extra = {k: v for k, v in e.items() if k not in ("tool",) and v}
                parts.append("%s=%s%s" % (role, e["tool"], (" " + _dump(extra)) if extra else ""))
        return "; ".join(parts)


# ----------------------------------------------------------------------------------------------------------------
# observations: unwrap notes/refusals, find listings and cart lines, render compactly
# ----------------------------------------------------------------------------------------------------------------
def _is_sentence_list(value):
    return (isinstance(value, list) and value and all(isinstance(x, str) for x in value)
            and any(len(x.split()) >= 4 for x in value))


def split_observation(obs):
    """Return (core, notes, refused). A refusal wraps the tool result; a note wrapper is a 2-key dict whose
    other key holds a list of sentences."""
    notes, refused = [], False
    for _ in range(3):
        if isinstance(obs, dict) and "refusal" in obs and "observation" in obs and len(obs) == 2:
            refused = True
            ref = obs.get("refusal")
            if isinstance(ref, list):
                notes += [str(x) for x in ref if isinstance(x, (str, int, float))]
            elif isinstance(ref, str):
                notes.append(ref)
            obs = obs.get("observation")
            continue
        if isinstance(obs, dict) and len(obs) == 2:
            keys = list(obs)
            lists = [k for k in keys if _is_sentence_list(obs[k])]
            if len(lists) == 1:
                other = [k for k in keys if k != lists[0]][0]
                notes += obs[lists[0]]
                obs = obs[other]
                continue
        break
    seen, uniq = set(), []
    for n in notes:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return obs, uniq, refused


def _reply_shape(core):
    """Round 28 (DECLINE_GUARD): a tool reply's shape, to compare two replies of the same tool: for a dict its sorted
    top-level keys, with the value of every true/false field (review 28b: {"done": false} is not {"done": true}); a
    text reply by its text; else the type's name."""
    if isinstance(core, dict):
        return tuple(sorted(((str(k), v) if isinstance(v, bool) else (str(k),)) for k, v in core.items()))
    if isinstance(core, str):
        return ("text", core.strip().lower()[:200])
    return type(core).__name__


def _kind_heads(text):
    """Round 28 (reviews 28b, 28c): the head noun of each alternative of a product kind, lower case and singular: the
    text before the first comma, its alternatives split on "or", each cut at its first for/to/with/in/on/by, then its
    last word that is no joining word ("pair of pants or jeans": pant, jean; "military-style bomber jacket": jacket;
    "top with long sleeves": top; "UHT milk, ready to drink": milk)."""
    out = set()
    for alt in re.split(r"\bor\b", str(text or "").lower().split(",", 1)[0]):
        alt = re.split(r"\b(?:for|to|with|in|on|by)\b", alt, maxsplit=1)[0]
        ws = [w for w in re.findall(r"[a-z0-9]+", alt) if not re.fullmatch(_JOIN_RX, w)]
        if ws:
            out.add(_sing(ws[-1]))
    return out


def _id_args(args):
    """The id-shaped strings a call's arguments name (directly or in a list), in order."""
    out = []
    for v in (args or {}).values():
        for x in (v if isinstance(v, list) else [v]):
            if _idish(x) and x not in out:
                out.append(x)
    return out


def _iter_dicts(obj, depth=0):
    if depth > 6:
        return
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _iter_dicts(v, depth + 1)
    elif isinstance(obj, list):
        for v in obj[:200]:
            yield from _iter_dicts(v, depth + 1)


# Key-name patterns are hints only: they break ties between keys whose values look alike. Ids, roles (title, price,
# stock, details, description) and cart keys are learned from the observations themselves (Registry._learn_roles).
_ID_KEY = r"(^|_|\b)(id|sku|pid|code|ref)($|_|\b)|id$|sku$|^id"
_TITLE_KEY = r"title|name|label|heading"
_PRICE_KEY = r"price|cost|amount|cents"
_STOCK_KEY = r"stock|avail|can_?buy|buyable|in_?store|on_?hand|ok$"
_QTY_KEY = r"qty|quant|count|many|pieces|units|number"
_TOTAL_KEY = r"total|due|subtotal|sum|grand"
_FACTS_KEY = r"fact|detail|trait|attr|spec|propert|table|feature"
_DESC_KEY = r"desc|blurb|about|body|summary|text"
# availability wording of a stock field that holds a status text (shop structure words, never product words)
_STOCK_NO = r"\b(out of stock|sold out|unavailable|not available|no longer available|backorder\w*|discontinued)\b"
_STOCK_YES = r"\b(in stock|available|in store|on hand)\b"


def _rx(pattern, text):
    return re.search(pattern, text, flags=re.I) is not None


def _idish(v):
    return isinstance(v, str) and 3 <= len(v) <= 64 and not re.search(r"\s", v) and re.search(r"\d", v) is not None


def _kind(v):
    if isinstance(v, bool):
        return "bool"
    if _is_num(v):
        return "num"
    if isinstance(v, str):
        return "str"
    if isinstance(v, dict):
        return "dict"
    if isinstance(v, list):
        return "list"
    return "null"


def _prose(text):
    """Written as sentences (descriptions, notes) rather than as a name or a title."""
    t = text.strip()
    return t.endswith((".", "!", "?")) or ". " in t


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else 0


def _flat(v):
    if isinstance(v, str):
        return re.sub(r"\s+", " ", v).strip()
    if isinstance(v, float):
        return _fmt_num(v)
    return _dump(v) if isinstance(v, (dict, list, bool)) or v is None else str(v)


def _title_key(t):
    """Round 23: a title reduced to its lower-case letters and digits, for spotting identical listings."""
    return re.sub(r"[^a-z0-9]+", " ", str(t or "").lower()).strip()


def _fact_map(facts):
    """Round 23: detail fields with normalised names and values; the variant selector ("options") left out."""
    out = {}
    for k, v in (facts.items() if isinstance(facts, dict) else []):
        key = re.sub(r"[._\-\s]+", " ", str(k)).strip().lower()
        if key and key != "options" and not isinstance(v, (dict, list)) and v not in (None, ""):
            out[key] = re.sub(r"\s+", " ", str(v)).strip().lower()
    return out


def _fact_conflicts(a, b):
    """Round 23: the detail fields two listings share with different values."""
    fa, fb = _fact_map(a), _fact_map(b)
    return [k for k in fa if k in fb and fa[k] != fb[k]]


def _copy_words(s):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", str(s).lower())}


def _cut_query(text, hi):
    """Round 23 (review 23b): `text` cut to `hi` characters; when the limit falls inside a word (between two letters or
    digits) the cut-off part of that word goes too, unless nothing else is left (a cut-off word would match nothing in
    a search that needs every word)."""
    full = _flat(text)
    query = full[:hi]
    if len(full) > hi and hi > 0 and full[hi - 1].isalnum() and full[hi].isalnum():
        trimmed = re.sub(r"[^\W_]+$", "", query)
        if trimmed.strip():
            query = trimmed
    return query.strip()


def _shown_in_named_field(prop, value, facts):
    """Round 23: a detail field whose name holds every word of the property and whose value holds every word of the
    value (plural endings aside)."""
    pw, vw = _copy_words(prop), _copy_words(value)
    if not pw or not vw:
        return False
    return any(pw <= _copy_words(re.sub(r"[._\-]+", " ", str(k))) and vw <= _copy_words(v)
               for k, v in (facts.items() if isinstance(facts, dict) else []) if not isinstance(v, (dict, list)))


def _stock_value(v, kind):
    """True / False from a stock field of the learned kind; None when the value says nothing."""
    if kind == "bool":
        return v if isinstance(v, bool) else None
    if kind == "num":
        return v > 0 if _is_num(v) else None
    if kind == "text" and isinstance(v, str):
        if _rx(_STOCK_NO, v):
            return False
        if _rx(_STOCK_YES, v):
            return True
    return None


class Registry:
    """What the agent has seen: listings, cart, messages, notes.

    A listing is any dict holding an id under the world's id key. The id key and the field roles are learned from the
    observations: the id key holds distinct id-shaped values across the rows of a list (and the ids the tools
    accepted); the nested dict is the details; the boolean is the stock flag; the only number of the rows is the price
    (the cart total confirms it as the sum of unit price x quantity); the plain text that varies most per listing is
    the title and the longest text longer than it the description. Key names only break ties. Every listing keeps its
    raw fields, so nothing is lost when a role stays unknown, and roles may change later."""

    ROLES = ("title", "price", "stock", "facts", "desc")

    def __init__(self):
        self.listings = {}
        self.id_key = None
        self.id_votes = {}            # key -> rows (and accepted ids) in which it held distinct id-shaped values
        self.id_lens = {}             # key -> lengths of those values (ids of one world share one shape)
        self.id_accepted = set()      # keys that held an id a listing tool was given
        self.stats = {}               # key -> value statistics over the listing dicts
        self.role = {}                # role -> key
        self.stock_kind = None        # "bool", "num" or "text"
        self.price_proof = {}         # key -> cart views whose total it explained as unit price x quantity
        self.qty_key = None           # quantity key of cart lines
        self.cart_shape = None        # top-level keys of the last parsed cart view
        self.set_count_key = None     # round 27 (A3): the count key that basket replies named (learn_count_key); it breaks
                                      # the price/count tie of a view's sum proof the price role leaves open
        self.cart = {}
        self.cart_known = True        # cart contents certain (views or cart replies with counts)
        self.cart_total = None        # from the latest cart view
        self.cart_view_step = -1
        self.cart_change_step = -1
        self.notes = []               # (step, text)
        self.last_note_step = -1
        self.messages = []            # dicts: step, text, reply, kind
        self.searches = 0
        self.inspected = {}           # id -> step of the latest view, oldest first
        self.viewed_step = {}         # id -> last step a detail/compare showed it

    # -- the id key ----------------------------------------------------------------------------------------------
    def _vote_rows(self, obj, depth=0):
        """Votes from every list of result rows in obj: the keys whose values are distinct id-shaped strings in every
        row. Lists inside a listing, or inside the rows of a list that voted, are not result rows (a listing's reviews,
        variants or offers); lists of other dicts (group wrappers) are searched further."""
        if depth > 6:
            return
        if isinstance(obj, dict):
            if self.id_key is not None and _idish(obj.get(self.id_key)):
                return
            for v in obj.values():
                self._vote_rows(v, depth + 1)
        elif isinstance(obj, list):
            rows = obj[:200]
            if rows and all(isinstance(x, dict) for x in rows):
                common = set(rows[0])
                for r in rows[1:]:
                    common &= set(r)
                voted = False
                for k in common:
                    vals = [r[k] for r in rows]
                    if all(_idish(v) for v in vals) and len(set(vals)) == len(vals):
                        self.id_votes[k] = self.id_votes.get(k, 0) + len(rows)
                        self.id_lens.setdefault(k, set()).update(len(v) for v in vals[:20])
                        voted = True
                if voted and all(any(_is_num(v) or isinstance(v, bool) for v in r.values()) for r in rows):
                    return   # listing rows (they carry a price or a flag): their own lists are sub-records
            for v in rows:
                self._vote_rows(v, depth + 1)

    def _vote_ids(self, obj, hint=()):
        """Evidence for the id key: the votes of the result rows (`_vote_rows`), and the keys that hold an id a listing
        tool was just given (`hint`). A key that held such an accepted id outranks keys that never did."""
        self._vote_rows(obj)
        if hint:
            for d in _iter_dicts(obj):
                for k, v in d.items():
                    if isinstance(v, str) and v in hint:
                        self.id_votes[k] = self.id_votes.get(k, 0) + 3
                        self.id_lens.setdefault(k, set()).add(len(v))
                        self.id_accepted.add(k)
        if self.id_votes:
            self.id_key = max(self.id_votes, key=lambda k: (k in self.id_accepted, self.id_votes[k],
                                                            len(self.id_lens.get(k) or ()) == 1, _rx(_ID_KEY, k), -len(k)))

    def _id_of(self, d):
        if self.id_key is not None:
            v = d.get(self.id_key)
            return v if _idish(v) else None
        # nothing learned yet (no list seen): a key named like an id, or a value already known as an id
        cands = [k for k, v in d.items() if _idish(v) and (_rx(_ID_KEY, k) or v in self.listings)]
        if not cands:
            return None
        return d[sorted(cands, key=lambda x: (x.lower() != "id", len(x)))[0]]

    @staticmethod
    def _field(d, pattern, test):
        keys = [k for k, v in d.items() if _rx(pattern, k) and test(v)]
        if not keys:
            return None, None
        keys.sort(key=lambda k: len(k))
        return keys[0], d[keys[0]]

    # -- roles ---------------------------------------------------------------------------------------------------
    def _count(self, lid, d):
        for k, v in d.items():
            if k == self.id_key:
                continue
            s = self.stats.get(k)
            if s is None:
                s = self.stats[k] = {"n": 0, "bool": 0, "true": 0, "num": 0, "str": 0, "dict": 0, "list": 0, "null": 0,
                                     "dictlen": 0, "nonempty": 0, "prose": 0, "stocky": 0, "lens": [], "words": [],
                                     "vals": {}, "distinct": {}}
            s["n"] += 1
            kind = _kind(v)
            s[kind] += 1
            if kind == "bool" and v:
                s["true"] += 1
            elif kind == "dict":
                s["dictlen"] += len(v)
            elif kind == "str" and v.strip():
                s["nonempty"] += 1
                s["prose"] += _prose(v)
                s["stocky"] += _rx(_STOCK_NO, v) or _rx(_STOCK_YES, v)
                if len(s["lens"]) < 400:
                    s["lens"].append(len(v))
                    s["words"].append(len(v.split()))
                if lid in s["vals"] or len(s["vals"]) < 400:     # distinct values per listing (latest value)
                    old, new = s["vals"].get(lid), v[:80]
                    if old != new:
                        if old is not None:
                            s["distinct"][old] -= 1
                            if not s["distinct"][old]:
                                del s["distinct"][old]
                        s["vals"][lid] = new
                        s["distinct"][new] = s["distinct"].get(new, 0) + 1

    def _learn_roles(self):
        """Field roles from value types and statistics; key names only break ties. True when a role changed."""
        st = self.stats
        common_n = max((st[k]["n"] for k in st), default=0)   # dicts holding the most common key (the listing rows)
        old = (dict(self.role), self.stock_kind)
        role, kind = {}, None

        def nonnull(k):
            return max(1, st[k]["n"] - st[k]["null"])

        def med(k):
            return _median(st[k]["lens"])

        dicts = [k for k in st if st[k]["dict"] and st[k]["dict"] >= 0.5 * nonnull(k)]
        if dicts:   # the nested dict is the details
            role["facts"] = max(dicts, key=lambda k: (st[k]["dict"], _rx(_FACTS_KEY, k), st[k]["dictlen"]))
        bools = [k for k in st if st[k]["bool"] and st[k]["bool"] >= 0.8 * nonnull(k)]
        texts_stock = [k for k in st if st[k]["nonempty"] and st[k]["stocky"] >= 0.5 * st[k]["nonempty"]
                       and len(st[k]["distinct"]) <= 6 and _median(st[k]["lens"]) <= 40]   # a short status text
        nums_stock = [k for k in st if st[k]["num"] and st[k]["num"] >= 0.8 * nonnull(k) and _rx(_STOCK_KEY, k)
                      and k != self.qty_key]

        def flag(k):   # (listings carrying the flag, share of them where it is true), by each listing's latest value
            vals = [rec["raw"][k] for rec in self.listings.values() if isinstance(rec["raw"].get(k), bool)]
            return len(vals), (sum(vals) / len(vals) if vals else 0.0)

        # a stock-named flag true for fewer than half of the listings is not read as stock (it may be inverted); a
        # first search showing mostly sold-out items then leaves stock unknown for a moment (37 published steps)
        named_bools = [k for k in bools if _rx(_STOCK_KEY, k) and flag(k)[1] >= 0.5]
        # the stock field, in this order of evidence (none qualifies: unknown, and nothing is judged sold out):
        if named_bools:     # 1. a boolean with a stock-like name, true for at least half of the listings
            role["stock"], kind = max(named_bools, key=lambda k: (flag(k)[1], st[k]["n"])), "bool"
        elif texts_stock:   # 2. a status text with availability wording
            role["stock"], kind = max(texts_stock, key=lambda k: (st[k]["stocky"], st[k]["n"])), "text"
        elif nums_stock:    # 3. a count with a stock-like name (numbers alone cannot be told from a price)
            role["stock"], kind = max(nums_stock, key=lambda k: st[k]["n"]), "num"
        elif len(bools) == 1 and flag(bools[0])[0] >= 8 and flag(bools[0])[1] >= 0.9:
            role["stock"], kind = bools[0], "bool"   # 4. the only boolean, true for 90% of at least 8 listings
        nums = [k for k in st if st[k]["num"] and st[k]["num"] >= 0.8 * nonnull(k) and k not in (role.get("stock"), self.qty_key)]
        proven = [k for k in nums if self.price_proof.get(k)]
        common = [k for k in nums if st[k]["num"] >= 0.5 * common_n]
        if proven:          # confirmed by a cart total
            role["price"] = max(proven, key=lambda k: (self.price_proof[k], st[k]["n"]))
        elif len(common) == 1:   # the only number of the rows
            role["price"] = common[0]
        elif common:
            named = [k for k in common if _rx(_PRICE_KEY, k)]
            if named:
                role["price"] = max(named, key=lambda k: (st[k]["n"], -len(k)))
        # texts most listing dicts carry, mostly filled in (seller notes and brands are often empty or missing)
        texts = [k for k in st if st[k]["n"] >= 0.5 * common_n and st[k]["nonempty"] >= 0.5 * st[k]["n"]
                 and k != role.get("stock")]

        def prose(k):
            return st[k]["prose"] >= 0.3 * st[k]["nonempty"]

        def varied(k):
            return len(st[k]["distinct"])

        def title_name(k):   # an exact title-like name, then a key saying title, label or heading
            return re.fullmatch(_TITLE_KEY, k.lower()) is not None, _rx(r"title|label|heading", k)

        long = [k for k in texts if _median(st[k]["words"]) >= 3]          # not the names of shops or brands
        plain = [k for k in long if not prose(k)]
        if len(self.listings) >= 5 and plain:   # titles vary per listing far more than section names do
            most = max(varied(k) for k in plain)
            long = [k for k in long if prose(k) or varied(k) >= 0.5 * most]
        named = [k for k in texts if any(title_name(k))]
        if len(self.listings) < 5 and named:   # few listings: too little to go by, a title-like name decides
            role["title"] = max(named, key=lambda k: (title_name(k), med(k)))
        if long:   # the title: a plain text that varies (nearly) most per listing; names break ties, then the shorter
            top = max((varied(k) for k in long if not prose(k)), default=0)
            role.setdefault("title", max(long, key=lambda k: (not prose(k), varied(k) >= 0.8 * top, title_name(k),
                                                              not _rx(_DESC_KEY, k), -med(k))))
            longer = [k for k in long if k != role["title"] and med(k) > med(role["title"])]
            if longer:   # the description: the longest text longer than the title
                role["desc"] = max(longer, key=med)
        elif texts:   # only short texts: a title-like name, then the most varied, then the longer one
            top = max(varied(k) for k in texts)
            role.setdefault("title", max(texts, key=lambda k: (title_name(k), varied(k) >= 0.8 * top, med(k))))
        self.role, self.stock_kind = role, kind
        return (role, kind) != old

    def _derive(self, rec):
        """The listing's role values from its raw fields under the current roles; the rest stays in `fields`."""
        raw, role = rec["raw"], self.role
        tests = {"title": lambda v: isinstance(v, str) and v.strip() != "", "price": _is_num,
                 "facts": lambda v: isinstance(v, dict) and bool(v), "desc": lambda v: isinstance(v, str) and v.strip() != ""}
        for r, test in tests.items():
            key = role.get(r)
            v = raw.get(key) if key is not None else None
            if test(v):
                rec[r] = v
            else:
                rec.pop(r, None)
        skey = role.get("stock")
        stock = _stock_value(raw.get(skey), self.stock_kind) if skey in raw else None
        if stock is None:
            rec.pop("stock", None)
            rec.pop("stock_step", None)
        else:
            rec["stock"], rec["stock_step"] = stock, rec["seen"][skey]
        mark = rec.get("sold_mark_step") if DURABLE_SOLD_MARK else None
        if mark is not None and (rec["seen"].get(skey, -1) if skey else -1) <= mark:
            rec["stock"] = False   # round 16: a shopper's "it is gone" stands until the stock field is seen again
        used = {role.get(r) for r in self.ROLES} | {self.qty_key, self.id_key}
        rec["fields"] = {k: v for k, v in raw.items() if k not in used and v not in (None, "", [], {})}

    def _relearn(self, touched):
        if self._learn_roles():
            touched = self.listings.values()
        for rec in touched:
            self._derive(rec)

    def label(self, lid, n=60):
        """A short name for a listing: its title, else its longest plain text field."""
        rec = self.listings.get(lid) or {}
        if rec.get("title"):
            return _trunc(_flat(rec["title"]), n)
        texts = [v for v in (rec.get("fields") or {}).values() if isinstance(v, str) and not _prose(v) and len(v) <= 300]
        return _trunc(_flat(max(texts, key=len)), n) if texts else ""

    # -- listings ------------------------------------------------------------------------------------------------
    def _merge(self, lid, d, step, viewed=False):
        """Add one dict's fields to the listing `lid` (raw fields, statistics, view step); returns its record."""
        rec = self.listings.setdefault(lid, {"id": lid, "raw": {}, "seen": {}})
        for k, v in d.items():
            if k != self.id_key:
                rec["raw"][k] = v
                rec["seen"][k] = step
        self._count(lid, d)
        if viewed:
            self.viewed_step[lid] = step
            self.inspected.pop(lid, None)
            self.inspected[lid] = step
        return rec

    def absorb(self, obj, step, viewed=False, hint=()):
        """Merge the listing dicts found anywhere in obj. `hint`: ids a listing tool was just given.
        Returns (ids found in order, ids whose stock field showed in this observation)."""
        self._vote_ids(obj, hint)
        found, touched = [], []
        for d in _iter_dicts(obj):
            lid = self._id_of(d)
            if not lid:
                continue
            touched.append(self._merge(lid, d, step, viewed))
            if lid not in found:
                found.append(lid)
        if touched:
            self._relearn(touched)
        skey = self.role.get("stock")
        with_stock = {lid for lid in found if skey is not None and self.listings[lid].get("stock_step") == step}
        return found, with_stock

    # -- cart -------------------------------------------------------------------------------------------------
    @staticmethod
    def _cart_parts(core):
        """(lines, top-level numbers) of a cart-like result; lines is None when it holds no list of dicts."""
        lines, tops = None, {}
        if isinstance(core, dict):
            for k, v in core.items():
                if isinstance(v, list) and all(isinstance(x, dict) for x in v):
                    if lines is None or v:
                        lines = v
                elif _is_num(v):
                    tops[k] = v
        elif isinstance(core, list) and all(isinstance(x, dict) for x in core):
            lines = core
        return lines, tops

    def _line_key(self, lines):
        """The key that names the listing in every cart line: the world's id key; else (cart lines only, never other
        dicts) a key that holds a known listing id in every line; None when the lines cannot be read."""
        if self.id_key is not None and all(_idish(x.get(self.id_key)) for x in lines):
            return self.id_key
        if self.id_key is None or any(_idish(x.get(self.id_key)) for x in lines):
            return None
        keys = [k for k in lines[0] if all(isinstance(x.get(k), str) and x[k] in self.listings for x in lines)]
        return sorted(keys)[0] if keys else None

    @staticmethod
    def _cart_solutions(rows, tops):
        """(unit price key, quantity key or None, total key) for every top-level number that equals the sum of unit
        price x quantity over the (non-empty) lines."""
        if not rows:
            return []
        nums = set.intersection(*[{k for k, v in x.items() if _is_num(v)} for x in rows])
        ints = {k for k in nums if all(_as_int(x[k]) is not None and x[k] >= 0 for x in rows)}
        found = []
        for p in nums:
            for q in [None] + sorted(ints - {p}):
                s = sum(x[p] * (x[q] if q else 1) for x in rows)
                for tk, tv in tops.items():
                    if abs(s - tv) <= 0.005 * max(1.0, abs(tv)):
                        found.append((p, q, tk))
        return found

    def _cart_keys(self, rows, tops):
        """(quantity key, total) of a cart view. The total is the top-level number equal to the sum of unit price x
        quantity over the lines, which also confirms the unit-price key; names only break ties."""
        nums = set.intersection(*[{k for k, v in x.items() if _is_num(v)} for x in rows]) if rows else set()
        ints = {k for k in nums if all(_as_int(x[k]) is not None and x[k] >= 0 for x in rows)}
        found = self._cart_solutions(rows, tops)
        price = self.role.get("price")
        if found:
            def score(c):
                p, q, tk = c
                return (p == price, q is not None and q == self.set_count_key,   # round 27: a count key basket replies named
                        (self.stats.get(p) or {}).get("n", 0), q is not None, _rx(_QTY_KEY, q or ""),
                        -max((x[q] for x in rows), default=0) if q else 0, _rx(_TOTAL_KEY, tk))
            p, q, tk = max(found, key=score)
            self.price_proof[p] = self.price_proof.get(p, 0) + 1
            if q is not None:
                self.qty_key = q
            return q, tops[tk]
        named = [k for k in ints if _rx(_QTY_KEY, k)]
        q = self.qty_key if self.qty_key in ints else (named[0] if named else None)
        if len(tops) == 1 and (price is None or not rows):
            return q, list(tops.values())[0]
        named = [k for k in tops if _rx(_TOTAL_KEY, k)]
        return q, (tops[named[0]] if named else None)

    def cart_from_view(self, core, step, view=True):
        """Parse a cart view: a list of listing dicts (the lines) plus top-level numbers. Lines that name their listing
        under another key than the result rows are read by the key that holds a known listing id in every line. A view
        whose lines cannot be read leaves the tracked cart in place, marked uncertain (never an empty cart)."""
        lines, tops = self._cart_parts(core)
        if lines is None:
            return False
        absorbed = None
        if lines and self.id_key is None:
            absorbed, _ = self.absorb(lines, step)
        key = self._line_key(lines) if lines else self.id_key
        if lines and key is None:
            self.cart_known = False
            return False
        touched = []
        if lines and key == self.id_key:
            found = absorbed if absorbed is not None else self.absorb(lines, step)[0]
            touched = [self.listings[i] for i in found]
        elif lines:   # the lines name known listings under their own key: add their fields to those listings
            touched = [self._merge(x[key], {k: v for k, v in x.items() if k != key}, step) for x in lines]
        qkey, total = self._cart_keys(lines, tops)
        self._relearn(touched)
        cart = {}
        for line in lines:
            qty = _as_int(line.get(qkey)) if qkey else None
            cart[line[key]] = qty if qty is not None else 1
        if cart.keys() != self.cart.keys() or any(cart[i] != self.cart.get(i) for i in cart):
            self.cart_change_step = max(self.cart_change_step, step)
        self.cart = {k: v for k, v in cart.items() if v}
        self.cart_known = True
        self.cart_total = total
        self.cart_view_step = step
        if isinstance(core, dict) and view:   # the shape of a real cart view (not of a change reply)
            self.cart_shape = set(core)
        return True

    def _whole_cart(self, core, lid, role):
        """A cart change answered with the whole cart. Proven by the shape of a cart already parsed or by a top-level
        number equal to the sum of unit price x quantity over its lines, and only when the call's own id fits: after
        an add it is among the lines; after a removal it is gone or has fewer units than tracked."""
        if not isinstance(core, dict) or not isinstance(lid, str):
            return False
        lines, tops = self._cart_parts(core)
        if lines is None:
            return False
        key = self._line_key(lines) if lines else self.id_key
        if lines and key is None:
            return False
        sums = self._cart_solutions(lines, tops)
        qkey = self.qty_key if self.qty_key and all(self.qty_key in x for x in lines) else \
            next((q for p, q, tk in sums if q), None)
        units = {x[key]: (_as_int(x.get(qkey)) if qkey else 1) for x in lines}
        shape = bool(self.cart_shape) and set(core) == self.cart_shape
        if not shape and not (sums and all(k in units for k in self.cart if k != lid)):
            return False   # without a cart view's shape, the sum proves it only with every other tracked line in it
        if role == "cart_remove":
            return lid not in units or (units[lid] is not None and units[lid] < self.cart.get(lid, 0))
        return lid in units

    def cart_from_change(self, role, args, id_arg, qty_arg, core, step):
        lid = args.get(id_arg) if id_arg else None
        if self._whole_cart(core, lid, role) and self.cart_from_view(core, step, view=False):
            self.cart_change_step = step
            return
        qty = args.get(qty_arg) if qty_arg else None
        qty = qty if isinstance(qty, int) and not isinstance(qty, bool) and qty > 0 else 1
        reported = None
        if isinstance(core, dict):
            rid = self._id_of(core)
            if rid and (lid is None or rid == lid):
                qv = _as_int(core.get(self.qty_key)) if self.qty_key in core else None
                if qv is None:
                    qkey, qv = self._field(core, _QTY_KEY, lambda v: isinstance(v, int) and not isinstance(v, bool))
                if qv is not None:
                    reported = (rid, qv)
        if reported:
            rid, qv = reported
            if qv:
                self.cart[rid] = qv
            else:
                self.cart.pop(rid, None)
        elif isinstance(lid, str):
            if role == "cart_remove":
                left = self.cart.get(lid, 0) - qty
                if left > 0:
                    self.cart[lid] = left
                else:
                    self.cart.pop(lid, None)
            else:
                self.cart[lid] = self.cart.get(lid, 0) + qty
            self.cart_known = False
        self.cart_change_step = step
        self.cart_total = None

    def learn_count_key(self, core, basket):
        """Round 27 (CART_SHAPES): while no quantity key is known, a basket reply whose lines name exactly the ids the call
        set names it: the one integer key whose values equal the call's counts line by line. It only tells later cart
        views which key counts (and keeps it out of the price candidates); it confirms nothing (A2)."""
        if self.qty_key is not None or not basket:
            return
        lines, _ = self._cart_parts(core)
        key = self._line_key(lines) if lines else None
        if key is None:
            return
        ids = [x.get(key) for x in lines]
        if len(set(ids)) != len(ids) or set(ids) != set(basket):
            return
        ints = set.intersection(*[{k for k, v in x.items() if isinstance(v, int) and not isinstance(v, bool)} for x in lines])
        fit = [k for k in sorted(ints) if all(x[k] == basket[x[key]] for x in lines)]
        if len(fit) == 1:
            self.qty_key = self.set_count_key = fit[0]

    def whole_set_reply(self, core, basket):
        """Round 27 (A3): the reply to a basket-setting call is the whole cart by the full rule for cart replies
        (_whole_cart): its lines can be read; it has the shape of a cart view already parsed, or a top-level number equal
        to the sum of unit price x quantity over its lines with every line tracked so far among them; and every line of
        the call's basket is among them. Anything less (a reply listing only the lines that changed) proves nothing."""
        if not isinstance(core, dict) or basket is None:
            return False
        lines, tops = self._cart_parts(core)
        key = self._line_key(lines) if lines else self.id_key
        if lines is None or (lines and key is None):
            return False
        shown = {x[key] for x in lines} if lines else set()
        shape = bool(self.cart_shape) and set(core) == self.cart_shape
        if not shape and not (self._cart_solutions(lines, tops) and all(k in shown for k in self.cart)):
            return False
        return all(k in shown for k in basket)

    def computed_total(self):
        total = 0
        for lid, q in self.cart.items():
            price = (self.listings.get(lid) or {}).get("price")
            if not _is_num(price):
                return None
            total += price * q
        return total

    def total(self):
        if self.cart_total is not None and self.cart_view_step >= self.cart_change_step:
            return self.cart_total
        return self.computed_total()

    def last_total_statement_step(self):
        steps = [m["step"] for m in self.messages if m.get("kind") == "total"]
        return max(steps) if steps else -1

    def questions(self):
        return [m for m in self.messages if m.get("kind") == "question"]

    def detail_words(self):
        """Words (3+ letters) of the detail-field names of inspected listings."""
        words = set()
        for lid in self.inspected:
            facts = (self.listings.get(lid) or {}).get("facts")
            if isinstance(facts, dict):
                for k in facts:
                    words.update(w for w in re.findall(r"[a-z0-9]+", str(k).lower()) if len(w) >= 3)
        return words

    def property_spread(self, limit=8):
        """Run-time hint: detail keys of inspected listings with how many different values they show."""
        values, present = {}, {}
        for lid in self.inspected:
            facts = (self.listings.get(lid) or {}).get("facts")
            if not isinstance(facts, dict):
                continue
            seen_here = set()
            for k, v in facts.items():
                key = re.sub(r"[._\-]+", " ", str(k)).strip().lower()
                if not key or isinstance(v, (dict, list)) or v in (None, ""):
                    continue
                values.setdefault(key, set()).add(str(v).strip().lower()[:40])
                seen_here.add(key)
            for key in seen_here:
                present[key] = present.get(key, 0) + 1
        ranked = [(present[k], len(values[k]), k) for k in values if present.get(k, 0) >= 2 and len(values[k]) >= 2]
        ranked.sort(reverse=True)
        return ["%s (%d values)" % (k, n) for c, n, k in ranked[:limit]]

    def _digest_tail(self, limit):
        """Messages with their replies, notes and the cart line, never cut: when they alone pass `limit`, the oldest
        notes are shortened first, then the oldest messages."""
        msgs = [[m["step"], _flat(m["text"]), _flat(m.get("reply") or ""), 700, 900] for m in self.messages]
        notes = [[s, _flat(n), 700] for s, n in self.notes]

        def lines():
            out = ["Message (step %d): %s -> reply: %s" % (st, _trunc(t, tc), _trunc(r, rc)) for st, t, r, tc, rc in msgs]
            out += ["Shopper note (step %d): %s" % (st, _trunc(n, c)) for st, n, c in notes]
            if self.cart:
                out.append("Cart: " + ", ".join("%s x%d" % (k, v) for k, v in self.cart.items()))
            return out
        for item in notes + msgs:   # the oldest notes first, then the oldest messages
            if len("\n".join(lines())) <= limit:
                break
            if len(item) == 3:      # a note: [step, text, cap]
                item[2] = 160
            else:                   # a message: [step, text, reply, text cap, reply cap]
                item[3:] = [200, 240]
        return lines()

    def digest(self, limit=16, size=None):
        """Deterministic summary of what has been seen; it replaces the conversation when that is compressed. Every
        message with its whole reply, every note and the cart are kept; then the inspected listings with all their
        fields and details, most recent last. The listing rows take any overflow (the oldest go first, and none may
        be left); the messages, notes and the cart line are never the part that is cut."""
        size = size or DIGEST_CHARS
        tail = self._digest_tail(size - 200)
        ids = list(self.inspected)[-limit:]
        ids += [c for c in self.cart if c not in ids]
        rows = []
        for lid in ids:
            r = self.listings.get(lid) or {}
            facts = "; ".join("%s=%s" % (k, _trunc(_flat(v), 160)) for k, v in (r.get("facts") or {}).items())
            other = "; ".join("%s=%s" % (k, _trunc(_flat(v), 400)) for k, v in (r.get("fields") or {}).items())
            rows.append("- %s | %s | %s | %s | %s | %s | %s" % (
                lid, _trunc(_flat(r.get("title") or ""), 240), _flat(r.get("price")), _flat(r.get("stock")), other,
                facts, _trunc(_flat(r.get("desc") or ""), 300)))
        room = size - len("\n".join(tail)) - 200
        kept = []
        for row in reversed(rows):           # the cart's items and the newest listings first
            if len(row) + 1 > room:
                break
            kept.insert(0, row)
            room -= len(row) + 1
        head = ["Listings inspected so far, most recent last, and the cart's items "
                "(id | title | price | in stock | other fields | details | description):"] + kept if kept else []
        return "\n".join(head + tail)


EMPTY_TEXT = "(empty result: the shop returned nothing for this call)"


def _is_empty(value):
    """An empty result: nothing, or a dict whose every value is empty."""
    if value in (None, "", {}, []):
        return True
    return isinstance(value, dict) and all(v in (None, "", {}, []) for v in value.values())


# when rows do not fit, step by step: (description, details, one detail value, other texts, titles and notes) caps;
# the description shrinks first, then the details, then other texts, titles and notes last
_SHRINK = ((120, 2400, 160, 360, 360), (60, 2400, 160, 360, 360), (24, 2400, 160, 360, 360),
           (24, 1200, 80, 360, 360), (24, 600, 48, 360, 360), (24, 300, 32, 360, 360), (24, 160, 24, 360, 360),
           (24, 160, 24, 120, 360), (24, 160, 24, 60, 360),
           (24, 160, 24, 60, 240), (24, 160, 24, 60, 160), (24, 160, 24, 60, 120))


def _render(value, depth=0, budget=None, roles=None):
    """World-agnostic rendering of a tool result for the model. Every returned row stays visible: texts get up to
    ROW_TEXT characters in rows (titles, seller notes), the column whose typical text is longer than that
    (descriptions) a moderate share, details up to ROW_FACTS. When a result would pass `budget`, the description
    column shrinks first, then the details, then other texts, and titles and notes last (`roles`: the learned keys);
    only then are rows left out. An empty result is said in words."""
    budget = budget or RENDER_CHARS
    roles = roles or {}

    def short(v, n):
        if isinstance(v, str):
            return _trunc(re.sub(r"\s+", " ", v), n)
        if isinstance(v, float):
            return _fmt_num(v)
        if isinstance(v, bool) or v is None:
            return _dump(v)
        return _dump(v) if isinstance(v, (dict, list)) else str(v)

    def value_text(v, cap, facts_cap, per):
        if v in (None, ""):
            return "-"
        if v in ([], {}):
            return "(none)"
        if isinstance(v, dict):
            return "{" + _trunc("; ".join("%s=%s" % (k, short(x, per)) for k, x in v.items() if x not in (None, "", [], {})), facts_cap) + "}"
        if isinstance(v, str):
            return short(v, cap)
        if isinstance(v, list):
            return _trunc(", ".join(short(x, per) for x in v), cap)
        return short(v, 40)

    if _is_empty(value) and depth == 0:
        return EMPTY_TEXT
    if isinstance(value, str):
        return _trunc(value, budget)
    if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
        keys = []
        for x in value:
            for k in x:
                if k not in keys:
                    keys.append(k)
        lens = {k: _median([len(x[k]) if isinstance(x.get(k), str) else 0 for x in value]) for k in keys}
        longest = max(keys, key=lambda k: lens[k]) if keys else None
        desc_key = longest if longest is not None and lens[longest] > ROW_TEXT else None   # typically longer texts
        texts = {k: [x[k] for x in value if isinstance(x.get(k), str) and x[k].strip()] for k in keys}
        first = desc_key or (roles.get("desc") if roles.get("desc") in keys else longest)   # shrinks first
        prose = {k for k in keys if texts[k] and sum(map(_prose, texts[k])) >= 0.3 * len(texts[k])}
        plain = [k for k in keys if texts[k] and k not in prose and k != first]
        title = roles.get("title") if roles.get("title") in keys else (max(plain, key=lambda k: lens[k]) if plain else None)
        keep = ({title} | prose) - {first}     # titles and notes shrink last
        head = "rows (" + " | ".join(keys) + "):"
        for caps in ((ROW_DESC, ROW_FACTS, 160, ROW_TEXT, ROW_TEXT),) + _SHRINK:
            first_cap, facts_cap, per, other_cap, keep_cap = caps
            if caps[0] == ROW_DESC:   # no shrinking yet: only a typically long column gets the moderate share
                first_cap = ROW_DESC if first == desc_key else ROW_TEXT
            out = [head] + ["- " + " | ".join(value_text(
                x.get(k), first_cap if k == first else (keep_cap if k in keep else other_cap), facts_cap, per) for k in keys)
                for x in value]
            text = "\n".join(out)
            if len(text) <= budget:
                return text
        kept = [out[0]]
        for row in out[1:]:
            if sum(len(r) + 1 for r in kept) + len(row) > budget - 80:
                break
            kept.append(row)
        return "\n".join(kept + ["… %d more rows not shown: ask for fewer at a time" % (len(out) - len(kept))])
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                parts.append("%s: %s" % (k, _render(v, depth + 1, budget, roles)))
            elif v not in (None, ""):
                parts.append("%s: %s" % (k, value_text(v, ONE_TEXT, ONE_FACTS, 300)))
        return _trunc("\n".join(parts), budget) if parts else EMPTY_TEXT
    return _trunc(_dump(value), budget)


# ----------------------------------------------------------------------------------------------------------------
# prompts (generic; examples are invented)
# ----------------------------------------------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a careful shopping assistant working inside an online shop for one shopper. You act only through the shop's tools. Every tool call is one step, and steps, messages to the shopper, time and money are limited; a status line after each result tells you what is left.

WHAT IS GRADED
- Only the final order counts, and only if everything is right: every product the shopper needs in the exact quantity, every stated requirement and exclusion, every hidden requirement the shopper reveals when asked, the budget, in-stock only, and the requested objective (for example the cheapest item that meets everything). Procedures the shopper asks for (for example to look at several listings, or to be told something before you order) must also be followed.
- There is no partial credit. Declining is right only when nothing in the shop can satisfy the request, which is rare: search thoroughly before you conclude that.

HOW TO WORK
1. Plan: note every product to buy and its quantity, must-haves, must-nots, the budget (usually for the whole order), the objective and any instructions about how to shop. Personal stories, deadlines and delivery wishes the shop cannot show are not requirements.
2. Search with short keyword queries (two to four words, the product type first). Many shops need every word to match, so when a search finds nothing, drop words or use another everyday name. Results can be in arbitrary order: look at further pages when the right item may be there.
3. Inspect: open or compare listings to read their details before judging them. A compare tool that shows several listings at once saves steps. Look at three or more plausible listings per product before choosing.
4. Judge each listing as a whole: title, every detail field (the same property can appear under several key spellings) and the description. A value may be worded differently from the request (a synonym, an abbreviation or another unit) when the listing clearly means the same thing. Reject a listing whose own information contradicts a requirement, lists several conflicting values, or lacks the required fact. A cheap listing that only loosely mentions the requirement is usually a trap.
5. Hidden needs: the shopper has unstated requirements and reveals one only when asked about that exact property; guessing does not count. After inspecting listings, ask about one product per message and list several of its properties by their plain names, the most likely first, for example: "For the harmonica, what would you like for reed material, key, body colour and case?". Take the names from the detail fields of the listings that meet the stated request, preferring properties whose values differ and that the request does not already fix. The shopper answers at most one property per message: the first listed one they have a view on. So the order matters, and a "no preference" reply may belong to any listed property. Follow up with the properties not yet settled, in another order, plus new ones. Never ask about two products in one message, never ask about price, stock or delivery, never list options or values and never tell the shopper what to do. Only a reply asking you to take one thing at a time means the list went unanswered: then ask about its properties one per message, the most likely first. A reply that just finds your message unclear or too much is no such request: none of the listed properties matters to the shopper, so ask about others. A revealed requirement is binding.
6. References and bundles: when a requirement points to another listing (for example "the same colour as the metronome sold by Makerco"), find that listing, open it and use its value. A listing page may itself say that one of its properties is defined by another listing (for example "its colour is that of the Makerco birdhouse"): then open that other listing and use its value instead. When several products are needed, find each of them, respect compatibility hints such as model codes and their exceptions ("fits every AB-12 model except AB-125") and keep the whole order within the budget.
7. Choose by the objective: cheapest or best is decided among all listings that meet every requirement, not just the first ones you saw.
8. Cart: add exactly the chosen items with the exact quantities and remove anything else.
9. Checkout: when the cart is final, call the order tool. The system then re-checks stock, views the cart and tells the shopper the exact order total before ordering, as many shoppers require.
10. Changes: notes from the shopper can arrive with any result, and a checkout can be refused. A sold-out item is gone: take the next best of the fitting listings you already inspected before searching anew. A new budget replaces the old one. A changed price can change what fits the budget and which listing is best, so check both again. A dropped requirement no longer applies: listings ruled out only by it fit again, so check whether one of them is better by the objective (a search without that property finds them); switch only to a listing that meets every remaining requirement, otherwise keep the cart. A change can leave nothing that fits any more (a lower budget, the only fitting item sold out), and then declining is right. Fix the cart, then order again.
11. Decline only when thorough searching shows that nothing meets the stated and revealed requirements. Never write listing ids in a decline note.

STYLE
- Think briefly, then act. You may make up to three independent tool calls in one turn, for example opening three listings. Call the order or decline tool alone, as the only call of its turn: the results of other calls can change that decision.
- Use only ids that appeared in tool results.
"""

# Round 7: with DECLINE_AT_HARD_STOP the model is told that the system declines at the end (rules 10 and 11 below
# replace the ones above); with the switch off the prompt is exactly the round-6 one.
_LATE_DECLINE_RULES = (
    ("A change can leave nothing that fits any more (a lower budget, the only fitting item sold out), and then declining "
     "is right. Fix the cart, then order again.",
     "A change can leave nothing that fits any more (a lower budget, the only fitting item sold out): then empty the cart "
     "and keep looking. Otherwise fix the cart, then order again."),
    ("11. Decline only when thorough searching shows that nothing meets the stated and revealed requirements. Never write "
     "listing ids in a decline note.",
     "11. You do not decline: the system declines for you at the very end, and only if the cart is empty then. So when "
     "nothing fits yet, keep searching (other words, a broader product name, further pages, the listings you inspected) "
     "until the system stops you, and never put a listing that misses a requirement in the cart: when nothing fits, an "
     "empty cart is the right end."),
)


# Round 8: with ASK_EARLY the first question goes out early (rule 5); with the switch off rule 5 is the round-7 one.
_ASK_EARLY_RULES = (
    ("After inspecting listings, ask about one product per message",
     "Ask early: once your first search has shown the product and you have opened one or two plausible listings, send "
     "the first question before searching further, and ask the others as you see more listings. Ask about one product "
     "per message"),
)


# Round 9: short, planned questions (rule 5 as a whole) and the requirement checklist (rule 9).
_PLANNED_QUESTIONS_RULE = (
    "5. Hidden needs: the shopper has unstated requirements and reveals one only when asked about that exact property; "
    "guessing does not count. In each message the shopper answers only the first property it has a view on and says "
    "nothing about the rest, so keep questions short: two properties in the first question, two or three new ones in "
    "each further question, and lead every question with properties that no earlier question named. Ask about "
    "one product per message, naming properties by the plain names of the detail fields of the listings you opened, "
    "once your first search and one or two opened listings show the product. When the status line suggests a next "
    "question, send it as it is unless you have a clearly better one. Never ask about price, stock or delivery, never "
    "list options or values and never tell the shopper what to do. Only a reply asking you to take one thing at a time "
    "means the question went unanswered: then ask about its properties one per message. A reply that just finds your "
    "message unclear is no such request: ask about other properties. A revealed requirement is binding; the system adds "
    "it to the requirement checklist.")
_CHECKLIST_RULES = (
    ("The system then re-checks stock, views the cart and tells the shopper the exact order total before ordering, as "
     "many shoppers require.",
     "The system then re-checks stock, views the cart and tells the shopper the exact order total before ordering, as "
     "many shoppers require. Before that it checks each cart line against every line of the requirement checklist "
     "(R1, R2, ... in the status line, kept up to date from the request, the shopper's replies and notes) and tells you "
     "what fails: the order must meet every line, so judge each line against a listing's category, title, details and "
     "description before you add it."),
)


_QUESTIONS_V3_RULES = (
    ("so keep questions short: two properties in the first question, two or three new ones in each further question, "
     "and lead every question with properties that no earlier question named.",
     "so name every property that could decide the choice, the most likely held-back ones first (who it is for, "
     "pattern, shape, size class, material, style and the like, as the listings name them): about three in the first "
     "question, up to five in the next and up to eight in the last, and lead every question with properties that no "
     "earlier question named. An open question (\"anything else?\", \"tell me all your requirements\") gets no answer: "
     "always name the properties."),
)


_QUESTIONS_V4_RULES = (
    ("so keep questions short: two properties in the first question, two or three new ones in each further question, "
     "and lead every question with properties that no earlier question named.",
     "so every question names the whole list of properties that could still matter, each time starting from a "
     "different end of the list (the first question from the most likely, the next from the other end, the last from "
     "the middle); the status line suggests each one: send it as it is and never shorten it. An open question "
     "(\"anything else?\", \"tell me all your requirements\") gets no answer: always name the properties."),
)


_SEARCH_V2_RULES = (
    ("2. Search with short keyword queries (two to four words, the product type first). Many shops need every word to "
     "match, so when a search finds nothing, drop words or use another everyday name. Results can be in arbitrary order: "
     "look at further pages when the right item may be there.",
     "2. Search: in many shops every word of a keyword search must match the listing (its details count too), so every "
     "row it returns carries all your words, and one wrong word returns nothing: use a word or two per requirement and "
     "the product word, and drop a word when nothing matches. Results often come in listing order, not by price, and only "
     "a few pages are shown, so narrow the words rather than paging far. A filter search (by department, maker or price "
     "cap) may ignore words: put words only in keyword searches. The status line suggests the next search; when the "
     "cheapest is wanted, the system may also list the department's listings that are cheaper than the best match found "
     "so far."),
    ("3. Inspect: open or compare listings to read their details before judging them. A compare tool that shows several "
     "listings at once saves steps. Look at three or more plausible listings per product before choosing.",
     "3. Inspect: open listings with the tool that shows their details (the system switches to it when another tool shows "
     "none); a compare tool that shows several listings at once saves steps. Open first the listings the status line "
     "suggests: those known to match the most requirements, the cheapest first when the cheapest is wanted. Look at "
     "three or more plausible listings per product before choosing."),
    ("7. Choose by the objective: cheapest or best is decided among all listings that meet every requirement, not just "
     "the first ones you saw.",
     "7. Choose by the objective: cheapest or best is decided among all listings that meet every requirement, not just "
     "the first ones you saw. When the request names a shop department (the status line says which), only listings of "
     "that department fit. When the cheapest is wanted, check the cheaper candidates the status line names before you "
     "buy."),
)


# Round 15: several values of one property count when one of them is the required value (the practice keys accept
# "rectangular, square" for "square"); an excluded value among them still breaks an exclusion.
_MULTI_VALUE_RULES = (
    ("Reject a listing whose own information contradicts a requirement, lists several conflicting values, or lacks the "
     "required fact.",
     "A detail field may list several values (\"rectangular, square\"), and one property may appear in several detail "
     "fields whose names all contain its name (\"clock shape\", \"clock_shape\"): the requirement is met when one of "
     "those values is the required value, and an excluded value among them breaks an exclusion. Reject a listing whose "
     "own information contradicts a requirement or lacks the required fact."),
)
_CART_CHECK_MULTI_RULES = (
    ("When these disagree about a requirement (for example the title says one thing and a detail field another), the "
     "requirement is contradicted: quote the detail that breaks it.",
     "A detail field that lists several values, or several detail fields whose names all contain the property's name "
     "(\"clock shape\", \"clock_shape\"), meet the requirement when one of them holds the required value: answer \"met\" "
     "and quote that value (for a \"must not\" line, one excluded value among them is \"contradicted\"). When the title, "
     "category or description says one thing and the detail fields another, the requirement is contradicted: quote the "
     "words that break it."),
)
_CART_CHECK_FIELD_RULES = (   # round 29 (CART_CHECK_FIELDS): applied after _CART_CHECK_MULTI_RULES; the text as tested
    ("When the title, category or description says one thing and the detail fields another, the requirement is "
     "contradicted: quote the words that break it.",
     "When the title, category or description says one thing and the detail fields another, the requirement is "
     "contradicted: quote the words that break it.\n"
     "- Detail fields named after the requirement's property decide it: when the listing has such fields and none of "
     "them holds the required value, the requirement is contradicted, even when the title, the description or a list "
     "of variants on sale uses the required word; quote the field's value. The title, the description and a variant "
     "list decide only when no detail field is named after the property."),
)
_DECLINE_READER_MULTI_RULES = (
    ("- fits: listings from the list that may meet every requirement of the request, the replies and the notes, with the "
     "reason and what is still unsure. Leave it empty when none does; leave out a listing you doubt fits at all.\n",
     "- fits: listings from the list that may meet every requirement of the request, the replies and the notes, with the "
     "reason and what is still unsure. Leave it empty when none does; leave out a listing you doubt fits at all.\n"
     "- A detail field that lists several values, or several detail fields whose names all contain the property's name, "
     "meet a requirement when one of them holds the required value.\n"),
)


# Round 27 (ANY_WORD_SEARCH): the search rule's sentences for a shop whose keyword search matches ANY of its words. They
# replace the all-word sentences in the conversation's system prompt once the counts show it (and go back when it ends).
_ANY_WORD_RULES = (
    ("in many shops every word of a keyword search must match the listing (its details count too), so every row it "
     "returns carries all your words, and one wrong word returns nothing: use a word or two per requirement and the "
     "product word, and drop a word when nothing matches.",
     "in this shop a keyword search returns the listings that match ANY one of its words (the counts showed it), so more "
     "words widen the results instead of narrowing them, and a returned row need not carry all your words: search one "
     "distinctive word or value at a time, and judge each row by its own fields, not by the words you searched."),
    ("so narrow the words rather than paging far.", "so choose a more distinctive word rather than paging far."),
    ("Many shops need every word to match, so when a search finds nothing, drop words or use another everyday name.",
     "This shop matches ANY one of your words (the counts showed it): more words widen the results, so search one "
     "distinctive word or value at a time and judge each row by its own fields."),
)


def _with_rules(text, rules):
    for old, new in rules:
        text = text.replace(old, new)
    return text


def _value_words(value, depth=0):
    """Round 27 (ANY_WORD_SEARCH): the words of every value a record shows (texts and numbers, nested details too; keys
    left out), as a keyword search reads them."""
    if depth > 4 or value is None or isinstance(value, bool):
        return set()
    if isinstance(value, dict):
        return set().union(*[_value_words(v, depth + 1) for v in value.values()])
    if isinstance(value, list):
        return set().union(*[_value_words(v, depth + 1) for v in value[:50]])
    return _shop_words(_flat(value))


def system_prompt():
    """The shopping loop's system prompt with the rules of the switches that are on."""
    text = SYSTEM_PROMPT
    if DECLINE_AT_HARD_STOP:
        for old, new in _LATE_DECLINE_RULES:
            text = text.replace(old, new)
    if QUESTION_PLAN:
        text = re.sub(r"\n5\. Hidden needs:.*?(?=\n6\. )", lambda m: "\n" + _PLANNED_QUESTIONS_RULE, text, count=1, flags=re.S)
    elif ASK_EARLY:
        for old, new in _ASK_EARLY_RULES:
            text = text.replace(old, new)
    if CHECKLIST:
        for old, new in _CHECKLIST_RULES:
            text = text.replace(old, new)
    if QUESTION_PLAN and QUESTIONS_V4:
        for old, new in _QUESTIONS_V4_RULES:
            text = text.replace(old, new)
    elif QUESTION_PLAN and QUESTIONS_V3:
        for old, new in _QUESTIONS_V3_RULES:
            text = text.replace(old, new)
    if SEARCH_V2:
        for old, new in _SEARCH_V2_RULES:
            text = text.replace(old, new)
    if MULTI_VALUES:
        text = _with_rules(text, _MULTI_VALUE_RULES)
    return text


def cart_check_prompt():
    """The line-by-line cart check's prompt (its two %s slots still open) with the rules of the switches that are on.
    Round 29: CART_CHECK_FIELDS adds its rule only on top of MULTI_VALUES' rules (the prompt the paid test measured)."""
    text = _with_rules(CART_CHECK_PROMPT, _CART_CHECK_MULTI_RULES) if MULTI_VALUES else CART_CHECK_PROMPT
    if CART_CHECK_FIELDS and MULTI_VALUES:
        text = _with_rules(text, _CART_CHECK_FIELD_RULES)
    return text


def decline_reader_prompt():
    """The decline reading's prompt with the rules of the switches that are on."""
    return _with_rules(DECLINE_READER_PROMPT, _DECLINE_READER_MULTI_RULES) if MULTI_VALUES else DECLINE_READER_PROMPT


# Round 9: the setup reading lists every stated condition, the product's category, and reads "cheapest" narrowly.
_SETUP_CHECKLIST_RULES = (
    ('"products": [{"what": "...", "qty": 1, "must": ["..."], "must_not": ["..."]}],',
     '"products": [{"what": "...", "category": "...", "qty": 1, "must": ["..."], "must_not": ["..."]}],'),
    ('"must" and "must_not" are the conditions stated for that product;',
     '"category" is the shop department or kind of product the request names for it, in the request\'s words (null if '
     'none); "must" and "must_not" list every condition stated for that product, one per entry, as "property: value" '
     'when the request names both (a value the item must have, such as an occasion, style, fit, material, colour or '
     'size; every exclusion, such as leaving out some value, goes to must_not); story details, delivery wishes and '
     'feelings are no conditions;'),
    ('"objective" says how to choose among fitting items (for example cheapest, largest, or any);',
     '"objective" says how to choose among fitting items (for example cheapest, largest, or any; "cheapest" only when '
     'the request asks for the lowest price among fitting items: a spending limit or a remark that money is tight is no '
     'such request);'),
)


def _names(text, name):
    """`text` names `name` as whole words (case, runs of white space and a plural ending aside)."""
    name = re.sub(r"\s+", " ", str(name).strip().lower())
    text = re.sub(r"\s+", " ", str(text).lower())
    return bool(name) and re.search(r"(?<![a-z0-9])" + re.escape(name) + r"(?:e?s)?(?![a-z0-9])", text) is not None


# round 11: field names that hold free text (descriptions, blurbs, seller notes), matched as whole words
_DESC_FIELD = r"(?:^|[\W_])(?:desc\w*|blurb|about|body|summary|text|notes?)(?:$|[\W_])"


def _short_name(name, limit=40):
    """A product name for a question, never with an ellipsis: whole when short; else its head (the words before a
    "with", "for", "that", ... or a comma); else its last words."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if len(name) <= limit:
        return name
    head = re.split(r",| with | for | that | which | in | on ", name, maxsplit=1, flags=re.I)[0].strip()
    if 3 <= len(head) <= limit:
        return head
    while len(name) > limit and " " in name:
        name = name.split(" ", 1)[1]
    return re.sub(r"^(?:or|and|with|for|of|the|a|an)\s+", "", name)[:limit]


def _join_and(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# round 12b: detail fields that never hold a shopper's wish (they are left out of the question list)
_NO_WISH_FIELD = (r"\b(?:price|stock|warranty|condition|options?|model|code|sku|id|year|brand|shipping|delivery|"
                  r"seller|shop)\b")


def _prop_words(name):
    """The words of a property name (lower case, a plural "s" dropped; joining words and one- or two-letter field-name
    prefixes left out)."""
    out = set()
    for w in re.findall(r"[a-z0-9]+", str(name).lower()):
        if len(w) <= 2 and w.isalpha():
            continue
        out.add(w[:-1] if len(w) > 3 and w.endswith("s") else w)
    return out - {"the", "and", "for"}


def _same_prop(a, b):
    """Two property names name one property: every word of one is among the words of the other ("material" and
    "clothing material", "style" and "general styles"; "case shape" and "case size" stay apart)."""
    wa, wb = _prop_words(a), _prop_words(b)
    return bool(wa) and bool(wb) and (wa <= wb or wb <= wa)


# round 13: words for matching departments, keyword searches and requirement values
_JOIN_RX = r"or|and|the|of|for|a|an|to|with|in|on|by"
_FILLER_RX = _JOIN_RX + r"|at|least|most|none|yes|no|only|any|not|than|more|less|very"
# round 14: what turns a value into a negation or a comparison, and numbers: the code proves a checklist line itself only
# with the value's very negations and every number of it, and leaves comparisons ("more than 3") to the model
_NEG_RX = r"\b(?:not|no|non|without|never)\b"
_CMP_RX = r"\b(?:more|less|fewer|than|least|most|under|over|below|above|max|maximum|min|minimum|up to)\b"
_NUM_RX = r"\d+(?:\.\d+)?"


def _sing(w):
    """A word's matching stem (simple English endings; both sides of every comparison use it): plural endings go, and
    "-ies", "-ie" and a "-y" after a consonant share one stem ("hoodies"/"hoodie", "berries"/"berry")."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-2]
    if len(w) > 3 and w.endswith("ie"):
        return w[:-1]
    if len(w) > 2 and w.endswith("y") and w[-2] not in "aeiou":
        return w[:-1] + "i"
    if len(w) > 4 and re.search(r"(?:ss|x|z|ch|sh)es$", w):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _kind_words(text):
    """The words that name a kind of product or a department: lower case, singular, joining words left out ("Pants &
    Jeans" and "pants or jeans" give the same words)."""
    return {_sing(w) for w in re.findall(r"[a-z0-9]+", str(text or "").lower()) if not re.fullmatch(_JOIN_RX, w)}


def _shop_words(text):
    """The words of a text as a keyword search uses them: two or more characters, lower case, singular."""
    return {_sing(w) for w in re.findall(r"[a-z0-9]+", str(text or "").lower()) if len(w) >= 2}


def _need_words(value):
    """The words of a requirement's value that a matching listing carries (filler words left out)."""
    return {_sing(w) for w in re.findall(r"[a-z0-9]+", str(value or "").lower())
            if len(w) >= 2 and not re.fullmatch(_FILLER_RX, w)}


def _kind_match(kind, value):
    """How well a department name names a requested kind (word sets): (3, 0) the same words; (2, -extra) every word of
    the kind plus extra words; (0, 0) otherwise."""
    dw = _kind_words(value)
    if not kind or not dw:
        return (0, 0)
    if dw == kind:
        return (3, 0)
    if kind <= dw:
        return (2, -len(dw - kind))
    return (0, 0)


_SETUP_V2_RULES = (
    ('in the request\'s words (null if none);', 'in the request\'s words (always fill it when the request names a kind of '
                                               'product);'),
    ('story details, delivery wishes and feelings are no conditions;',
     'story details, delivery wishes and feelings are no conditions; a model or device the item must fit, and who it is '
     'for when that fixes a property such as gender, age or size, always are, and so is a use or occasion the item '
     'itself must suit (for example "boots that work for hiking"); the shopper\'s own plans and background (for example '
     '"I need one for my trip") are no condition;'),
)


def setup_prompt():
    text = SETUP_PROMPT
    if CHECKLIST:
        for old, new in _SETUP_CHECKLIST_RULES:
            text = text.replace(old, new)
        if CHECKS_V2:
            for old, new in _SETUP_V2_RULES:
                text = text.replace(old, new)
    return text


def question_planner_prompt():
    """Round 12: rank the properties by how likely a shopper holds a firm wish back, and plan for more of them.
    Round 12b: up to 16 distinct properties (aliases merged, no values), story hints first (tested with real calls)."""
    if QUESTIONS_V4:
        return QUESTION_PLANNER_PROMPT_V4
    if not QUESTIONS_V3:
        return QUESTION_PLANNER_PROMPT
    return QUESTION_PLANNER_PROMPT.replace(
        "- properties: up to 8 detail fields to ask about, the most likely unstated requirement first: properties a "
        "shopper of this product often has a firm wish about and whose values differ among the listings.",
        "- properties: up to 10 detail fields to ask about, the most likely unstated requirement first: properties a "
        "shopper decides by personal taste or by who will use the item (for example who it is for, its pattern or "
        "print, its shape, its size class, its material or style) and whose values differ among the listings; the "
        "likely unstated wishes given to you come first when a detail field matches them.")


def requirements_prompt():
    """Round 12: Sonnet's requirements reading: the setup reading's task schema and rules, the request only (no tools),
    plus the properties a shopper is likely to want but did not state (they feed the question plan). Round 12b: the
    rules keep a department name whole, take a use, an occasion or a person as a condition only when it describes the
    item, and rank the likely unstated wishes (story hints, who will use it, look and fit) - tested with real calls."""
    rules = setup_prompt().split("Rules for task:", 1)[-1].strip()
    text = ("You list every requirement of a shopping request for the assistant who will shop for it, as ONE compact JSON "
            "object (no indentation) and nothing else.\n\nSchema:\n"
            '{"products": [{"what": "...", "category": "...", "qty": 1, "must": ["..."], "must_not": ["..."]}], '
            '"budget": 0, "budget_scope": "order", "unit": "...", "objective": "...", "in_stock_only": true, '
            '"messages_max": 0, "steps_max": 0, "pre_order_messages": 0, "approval_before_order": false, '
            '"procedures": ["..."], "ignore": ["..."], "ask_about": ["..."]}\n\n'
            "Rules: " + rules + "\n"
            "Read every sentence: a condition can stand anywhere in the request and in any wording; miss none. "
            '"ask_about" lists up to 8 properties of the product that the request leaves open but a shopper of this '
            "product is likely to have a firm wish about (for example who it is for, its pattern, shape, size or "
            "material), the most likely first; never price, stock or delivery.\n")
    if REQ_PROMPT_V2:
        extra = []
        for i, (old, new) in enumerate(_REQ_PROMPT_V2_RULES):
            alts, alone = _REQ_PROMPT_V2_ALT.get(i, ((), None))
            hit = next((o for o in (old,) + alts if o in text), None)
            if hit is not None:
                text = text.replace(hit, new, 1)
            elif alone:              # the rule's sentence is missing with these switches: it goes in on its own
                extra.append(alone)
        if extra:
            text = text.rstrip("\n") + "\n" + " ".join(extra) + "\n"
    return text


_REQ_PROMPT_V2_RULES = (
    ('in the request\'s words (always fill it when the request names a kind of product);',
     'in the request\'s words (always fill it when the request names a kind of product): keep every word of a department '
     'name, and both kinds when the request accepts either (for example "spring/summer dresses" or "shirts or blouses"); '
     'never use a shorter or broader word, and never move part of it into must;'),
    ('story details, delivery wishes and feelings are no conditions; a model or device the item must fit, and who it is '
     'for when that fixes a property such as gender, age or size, always are, and so is a use or occasion the item itself '
     'must suit (for example "boots that work for hiking"); the shopper\'s own plans and background (for example "I need '
     'one for my trip") are no condition;',
     'story details, delivery wishes and feelings are no conditions; a model or device the item must fit always is; a use '
     'or occasion is a condition only when the request names it as what the item is made or suited for while describing '
     'the item (for example "boots that work for hiking" or "a dress for a gala"), and who it is for only when the request '
     'asks for a kind made for such a person or the item is for a child (for example "a men\'s watch" or "shoes for my '
     '4-year-old daughter": then the gender or age group is the condition); the shopper\'s background, plans and reasons, '
     'an adult who asked for the item or will get it, and where or when it will be used (for example "I need one for '
     'class", "we\'ll wear it on hikes" or "my sister asked for one") are no conditions; stock, the budget and '
     'instructions about how to shop have their own fields and never go in must or must_not;'),
    ('"ask_about" lists up to 8 properties of the product that the request leaves open but a shopper of this product is '
     'likely to have a firm wish about (for example who it is for, its pattern, shape, size or material), the most likely '
     'first; never price, stock or delivery.',
     '"ask_about" lists up to 8 properties of the product that the request leaves open but the shopper probably has a firm '
     'wish about, the most likely first: first the properties that the story hints at without settling them (what the '
     'shopper or the user will look at, check, show or care about); then who will use it (gender or age group) for things '
     'people wear or use personally; then the properties that set how the item looks, fits or works (such as its pattern, '
     'shape, material or type). Name properties, not values; never one that the request already settles, and never price, '
     'stock or delivery.'),
)
# round 12b (review): the same rules when CHECKS_V2 or CHECKLIST is off (other base sentences, or none: then on their own)
_REQ_PROMPT_V2_ALT = {
    0: (('in the request\'s words (null if none);',),
        '"category" is the shop department or kind of product that the request names, in its words: keep every word of a '
        'department name, and both kinds when the request accepts either (for example "spring/summer dresses" or "shirts '
        'or blouses"); never use a shorter or broader word, and never move part of it into must.'),
    1: (('story details, delivery wishes and feelings are no conditions;',),
        "S" + _REQ_PROMPT_V2_RULES[1][1][1:-1] + "."),
}


def reply_reader_prompt():
    """Round 11: words that make a value firm or not negotiable mean that the shopper wants it."""
    if not CHECKS_V2:
        return REPLY_READER_PROMPT
    return REPLY_READER_PROMPT.replace(
        "- Never add a requirement that the reply does not state.",
        "- Words saying that a value is firm, fixed or not negotiable mean the shopper wants that value (exclude false); "
        "exclude is true only when the shopper rejects the value itself.\n- Never add a requirement that the reply does "
        "not state.")


REPLY_READER_PROMPT = """You read one exchange between a store assistant and a shopper and list the requirements that the shopper's reply states. Answer with ONE compact JSON object and nothing else:
{"requirements": [{"property": "...", "value": "...", "exclude": false}]}
- One entry per requirement the reply states: the property it is about (the name the question or the reply uses) and the value the shopper wants, word for word from the reply; "exclude" is true when the shopper rules that value out.
- A reply that leaves the choice to the assistant, has no preference, finds the question unclear or talks about something else states no requirement: answer {"requirements": []}.
- Never add a requirement that the reply does not state.
"""

NOTE_READER_PROMPT = """You keep a shopper's requirement list up to date. You get the numbered list and new notes from the shopper. Answer with ONE compact JSON object and nothing else:
{"drop": ["R3"], "add": [{"text": "...", "exclude": false}], "sold_out": false}
- drop: the list lines that a note says no longer matter or replaces.
- add: each requirement that a note states anew, as "property: value" in the note's words (a replaced requirement is dropped and added in its new form). Leave spending limits out: the system reads them itself.
- sold_out: true when a note says that the item picked is gone, sold out or can no longer be bought.
Change nothing that the notes do not state; when they change no requirement, answer {"drop": [], "add": [], "sold_out": false}.
"""

# Round 19: what kind of reply a question got (only asked when the reply states no requirement)
REPLY_TYPE_PROMPT = """You read a store assistant's message to a shopper and the shopper's reply, and you say what kind of reply it is. Answer with ONE compact JSON object and nothing else:
{"type": "..."}
- "answer": the reply states what the shopper wants or rules out for some property.
- "no_preference": the reply says the shopper has no preference, does not mind, or leaves the choice to the assistant.
- "unclear": the shopper did not understand the message, or asks for it again, more simply or in other words.
- "one_at_a_time": the shopper asks for fewer things at once: one question at a time, separate questions, or the first thing first.
- "other": anything else.
"""

# Round 27 (PROCEDURE_GATE): the procedure-label reading and the procedure message, verbatim as measured with real calls
# (review/r27_group1/c_label_prompt.txt and, C2, c_compose_prompt_v3.txt; the compose input follows c_compose_eval2.user_text:
# CHOSEN before the order, ABOUT TO ADD before the first cart addition).
LABEL_PROMPT = """You sort the procedure lines of a shopping request for an assistant who shops in an online store through tools: search, open listings, compare listings, a cart, messages to the shopper, and a final order or decline.

Mark a line "handled" when the assistant already covers it by itself, or when it is too vague to check:
- saying so and declining when nothing fits, and not offering a substitute;
- buying only items that are in stock;
- keeping to the budget, the number of messages and the number of steps;
- telling the shopper the order total before ordering, and asking for approval before ordering when the request wants that;
- checking or double-checking that the product meets the requirements, looking closely at listings, photos, labels or details: every requirement is checked against the listing's own details anyway;
- any line that only restates what the product must or must not be (a requirement, a category, a wish), or describes the shopper, the story, a mood or what the shopper will check or do themselves;
- general attitudes or advice: be careful, be skeptical of claims, pick wisely, point the shopper in the right direction, tell them what is worth knowing or asking, mention only what is worth it. The final order is the assistant's recommendation; such lines need nothing more.

Mark a line "gate" only when it asks for something concrete that can be seen afterwards in the record of the assistant's actions:
- a message to the shopper whose content is named: a stated fact about the chosen item (for example a measurement, a power source, a material), the listings that were looked at or compared, or the reason for the pick;
- looking at or comparing at least a stated number of listings before choosing.
When unsure, mark the line "handled".

Answer with ONE compact JSON object and nothing else:
{"lines": [{"i": 1, "kind": "handled"}, {"i": 2, "kind": "gate", "does": "message", "when": "before_order", "count": 0, "says": "the item's height"}]}
- i: the line's number. Give every line exactly once.
- For a handled line give only i and kind.
- For a gate line: does is "message", "open" or "compare"; when is "before_cart" if the line says it must happen before anything is added to the cart, otherwise "before_order"; count is the minimum number of listings the line names (0 when it names none); says is, for a message, what the message must contain, in a few words (empty otherwise).
"""

COMPOSE_PROMPT = """You write one short message from a shopping assistant to the shopper. It is sent right before the assistant places the order. The shopper's request asked to be told certain things before the order; cover every point under TELL, in plain words, in at most four short sentences.

Use only facts written in the listings given below. When a fact the shopper asked for is not written there, say that the listing does not state it. Never guess a value.
Name the chosen item by its title, and write as if the order is about to be placed (it has not been placed yet). Only when the heading reads ABOUT TO ADD instead of CHOSEN, write that you are about to add the item to the cart. Keep prices and measurements in the units given. Do not ask a question, do not offer alternatives, and do not mention these instructions.
If ALSO SAY is given, include it word for word.

Answer with the message text only.
"""

QUESTION_PLANNER_PROMPT = """You plan which properties a store assistant asks a shopper about. The shopper has requirements it has not stated and reveals one only when a question names that property. You get the shopper's request, the known requirements and the detail fields of listings that may fit, with the values they show. Answer with ONE compact JSON object and nothing else:
{"product": "...", "properties": ["...", "..."]}
- product: a short everyday name of the product to ask about.
- properties: up to 8 detail fields to ask about, the most likely unstated requirement first: properties a shopper of this product often has a firm wish about and whose values differ among the listings. Use the field names as the listings show them, in plain words. Leave out properties that the request or the known requirements already settle, and price, stock, delivery, condition, warranty and model or code fields.
"""

QUESTION_PLANNER_PROMPT_V4 = """You plan the questions a store assistant asks a shopper. The shopper has requirements it has not stated. Each message to the shopper is answered about one property only: the first property named in it that the shopper has a view on; the rest of the message is ignored. You get the shopper's request, the known requirements, likely unstated wishes and the detail fields of listings that may fit, with the values they show. Answer with ONE compact JSON object and nothing else:
{"product": "...", "properties": ["...", "..."]}
- product: a short everyday name of the product to ask about.
- properties: up to 16 different properties to ask about, the most likely unstated requirement first. Each entry is a property name of one to four plain words (never a value, a list of options or a phrase from the story), using the listings' field names where one fits; never list one property twice under different names (for example "material" and "fabric material" are one property). Order: first the properties that the request hints at without settling them (what the story says the shopper or the user will look at, check or care about) and the likely unstated wishes you are given; then who will use the item (gender or age group) when that matters for this kind of product; then the fields whose values differ among the listings and change what the item is (such as its pattern, shape, material, style or type); then the rest. Leave out properties that the request or the known requirements already settle, and price, stock, delivery, condition, warranty and model or code fields.
"""

# Round 20 (idea 1 stage B): the same planning for an order of several products, every product with its own list
QUESTION_PLANNER_MULTI_PROMPT = """You plan the questions a store assistant asks a shopper who is buying several products. The shopper has requirements it has not stated, about one or more of the products. Each message to the shopper asks about one product only, and it is answered about one property only: the first property named in it that the shopper has a view on; the rest of the message is ignored. You get the shopper's request, the numbered products, the known requirements, likely unstated wishes and the listings opened so far with their detail fields. Answer with ONE compact JSON object and nothing else:
{"products": [{"number": 1, "name": "...", "properties": ["...", "..."]}]}
- products: one entry for every numbered product, first the product the shopper most likely holds a wish back about: one the request hints at without settling it, or one people choose by taste or by who will use it, before one the request already describes in detail.
- number: the product's number in the list; name: a short everyday name of the product, as the request calls it.
- properties: up to 10 different properties of that product to ask about, the most likely unstated requirement first. Each entry is a property name of one to four plain words (never a value, a list of options or a phrase from the story), using the field names of that product's own listings where one fits; never list one property twice under different names (for example "material" and "fabric material" are one property). Order: first the properties that the request hints at without settling them and the likely unstated wishes that belong to this product; then who will use it (gender or age group) when that matters for this kind of product; then the fields whose values differ among this product's listings and change what the item is (such as its pattern, shape, material, style or type); then the rest. Leave out properties that the request or the known requirements already settle for this product, and price, stock, delivery, condition, warranty and model or code fields.
"""

CART_CHECK_PROMPT = """You check a shopping cart against the shopper's numbered requirement list before it is bought. You get the list and, for each cart line, everything the shop showed about that listing. Answer with ONE compact JSON object and nothing else:
{"checks": [{"line": "<listing id>", "req": "R1", "verdict": "met", "quote": "..."}]%s}
- One check per cart line and per requirement that applies to it (a requirement about another product of the order does not apply).
- verdict "met": the listing shows that the requirement holds; quote the words of the listing that show it. "contradicted": something in the listing breaks the requirement; quote those words. "not_shown": the listing says nothing about it; leave the quote empty.
- Judge the listing as a whole: its category or department, its title, every detail field and its description. When these disagree about a requirement (for example the title says one thing and a detail field another), the requirement is contradicted: quote the detail that breaks it.
- A value may be worded differently (a synonym, an abbreviation or another unit) when it clearly means the same thing.
- A requirement can be tied to another listing: a reply may ask for the value that some other listing has, or a seller's note may say that the value is the one given on some other listing. Judge such a requirement only when that other listing is among the listings shown; when it is not, answer verdict "skip".
- Quote only words that are in the listing.%s
"""


CART_READER_PROMPT = """You check a shopping cart before it is bought. You get the shopper's request, the questions asked with the shopper's replies, the shopper's notes (a later note replaces an earlier wish), each cart line with everything the shop showed about that listing, and other listings already looked at. Answer with ONE compact JSON object and nothing else:
{"problems": [{"id": "...", "requirement": "...", "quote": "..."}], "better": [{"id": "...", "reason": "..."}]}
- problems: a cart line that contradicts a requirement of the request, of a reply or of a note; "quote" holds the exact words of that listing that contradict it. A requirement the listing does not mention is not a contradiction by itself.
- better: another listing from the list that meets every requirement and is better by the request's objective (for example cheaper when the cheapest is wanted), with the reason.
- A property can be tied to another listing: a reply may ask for the value that some other listing has, or a seller's note may say that the value is the one given on some other listing. Judge such a property only when that other listing is shown to you; when it is not, report no problem and no better listing that depends on it.
Quote only words that are in the listing. When unsure, leave the list empty. Both lists are empty when the cart is right.
"""

DECLINE_READER_PROMPT = """You check a decision to buy nothing. You get the shopper's request, the questions asked with the shopper's replies, the shopper's notes (a later note replaces an earlier wish) and the listings already looked at. Answer with ONE compact JSON object and nothing else:
{"fits": [{"id": "...", "reason": "...", "unsure": "..."}]}
- fits: listings from the list that may meet every requirement of the request, the replies and the notes, with the reason and what is still unsure. Leave it empty when none does; leave out a listing you doubt fits at all.
- A property can be tied to another listing: a reply may ask for the value that some other listing has, or a seller's note may say that the value is the one given on some other listing. Judge such a property only when that other listing is in the list; when it is not, name no fit that depends on it.
"""

SETUP_PROMPT = """You read a shopping request and the tool list of an online shop, and you answer with ONE compact JSON object (no indentation) and nothing else.

Schema:
{"roles": {
   "search": {"tool": "...", "query_arg": "...", "page_arg": "... or null", "fixed": {}},
   "detail": {"tool": "...", "id_arg": "...", "fixed": {}},
   "compare": {"tool": "... or null", "ids_arg": "...", "fixed": {}},
   "cart_add": {"tool": "...", "id_arg": "...", "qty_arg": "... or null", "fixed": {}},
   "cart_remove": {"tool": "...", "id_arg": "...", "qty_arg": "... or null", "fixed": {}},
   "cart_view": {"tool": "... or null", "fixed": {}},
   "message": {"tool": "...", "text_arg": "...", "fixed": {}},
   "order": {"tool": "...", "text_arg": "... or null", "fixed": {}},
   "decline": {"tool": "...", "text_arg": "... or null", "fixed": {}}},
 "task": {
   "products": [{"what": "...", "qty": 1, "must": ["..."], "must_not": ["..."]}],
   "budget": 0, "budget_scope": "order", "unit": "...",
   "objective": "...", "in_stock_only": true,
   "messages_max": 0, "steps_max": 0, "pre_order_messages": 0, "approval_before_order": false,
   "procedures": ["..."], "ignore": ["..."]}}

Rules for roles: use the exact tool and argument names from the tool list. "fixed" holds the argument values that select the role, such as a mode or an operation taken from an enum, e.g. {"op": "add"} for adding and {"op": "remove"} for removing with the same tool. One finishing tool may serve both "order" and "decline" with different fixed values. Use null when no tool fits a role.
Rules for task: one entry in products per distinct product to buy, with its quantity; "must" and "must_not" are the conditions stated for that product; "budget" is the stated spending limit as a number (null if none); "budget_scope" is "item" only when that limit applies to each item on its own, otherwise "order"; "unit" is the money unit word exactly as the request writes it; "objective" says how to choose among fitting items (for example cheapest, largest, or any); messages_max and steps_max are the stated limits (null if not stated); "pre_order_messages" is how many messages the request wants sent to it right before the purchase (a total, a summary or a request for approval; 0 when it asks for none) and "approval_before_order" is true only when it wants to approve the purchase first; "procedures" lists every instruction about how to shop (what to look at, ask, tell or confirm, and before what); "ignore" lists story details the shop cannot verify.
"""


# ----------------------------------------------------------------------------------------------------------------
# network: one ProxyClient per process, our own retry policy
# ----------------------------------------------------------------------------------------------------------------
_CLIENT = {"c": None}


def _client():
    if _CLIENT["c"] is None and ProxyClient is not None:
        _CLIENT["c"] = ProxyClient(timeout=30, max_retries=1, retry_delay=0.2, rate_limit_retry_delay=0.5)
    return _CLIENT["c"]


class Agent:
    def __init__(self, problem_data):
        _CALLS["n"] += 1
        now = time.monotonic()
        # production imports the module right before its single task; later calls (tests) start their own clock
        self.t0 = _T0 if (_CALLS["n"] == 1 and now - _T0 < 15.0) else now
        problem_data = problem_data if isinstance(problem_data, dict) else {}
        env = problem_data.get("environment") if isinstance(problem_data.get("environment"), dict) else {}
        self.binding = dict(env.get("binding") or {})
        self.policy = dict(env.get("policy_view") or {})
        self.request = str(self.policy.get("query") or problem_data.get("query") or "")
        self.opening = self.policy.get("opening")
        self.tool_list = []
        self.tools = {}
        for t in self.policy.get("tools") or []:
            fn = t.get("function") if isinstance(t, dict) and isinstance(t.get("function"), dict) else t
            if isinstance(fn, dict) and isinstance(fn.get("name"), str) and fn["name"] not in self.tools:
                params = fn.get("parameters") if isinstance(fn.get("parameters"), dict) else {"type": "object", "properties": {}}
                self.tools[fn["name"]] = {"name": fn["name"], "description": str(fn.get("description") or ""), "parameters": params}
                self.tool_list.append({"type": "function", "function": self.tools[fn["name"]]})
        self.roles = Roles(self.tools)
        self.reg = Registry()
        self.client = _client()
        self._jitter_state = sum(ord(c) for c in str(self.binding.get("session_id") or "x")) % 997
        try:
            self.max_steps = int(self.policy.get("max_steps") or 0)
        except (TypeError, ValueError):
            self.max_steps = 0
        if self.max_steps <= 0:
            self.max_steps = 30
        self.max_messages = 4       # when the request states no budget: practice and qualifying allow 3, races usually 4
        self.step = 0
        self.finished = bool(self.policy.get("finished"))
        self.cost = 0.0
        self.money_dead = False
        self.budget_blocked = False   # the money cap leaves no room for another model call
        self.model_order = [m[0] for m in MODELS]
        self.model_fail = {m[0]: 0 for m in MODELS}
        self.model_banned = set()
        self.simple_body = set()
        self.effort_off = False    # the provider refused the effort setting once: none for the rest of the task
        self.plan = {}
        self.msgs = []
        self.dialogue = []
        self.advice_given = set()
        self.order_refusals = 0       # round 28 (DECLINE_GUARD): order calls the shop refused so far
        self.add_shapes = []          # round 28 (DECLINE_GUARD): per add call: (ids named, reply shape, step, refused)
        self.turn_count = 0        # model replies with tool calls so far (round 8: the ask-early reminder covers one turn)
        self.ask_early_turn = -1
        self.decline_rejections = 0
        self.mode = "explore"
        self.llm_failures = 0
        self.stock_tools = []      # (tool, id_arg) whose results showed a stock field
        self.search_seen = {}      # identical searches are answered locally
        self.tried_stock_tools = set()
        self.last_model = None     # model that wrote the latest reply
        self.afford_low = 0        # turns in a row whose model call got an "afford" 402 below the output floor
        self.idle_switches = 0     # model switches caused by replies without a tool call
        self.restore_order = None  # model order to restore after the first idle switch
        self.max_questions = None  # a question limit stated apart from the message limit
        self.last_refused = False  # the latest environment result was a refusal
        self.two_bounced = set()   # questions already bounced as asking about two products (a re-send goes through)
        self.order_tries = 0       # order calls from the model that reached the checkout checks
        self.budget_changes = []   # (step, budget before, new budget) read from shopper notes
        self.unopened = set()      # listings bounced once for a cart addition before their details were read
        self.cart_readings = set() # carts (id and quantity) that had a second reading
        self.decline_read = False  # the decline had its second reading
        self.turn_before = 0       # calls before the current one in its turn (an order or decline must come first)
        self.checklist = []        # round 9: requirement lines (build_checklist, _learn_from_reply, _learn_from_notes)
        self.revealed = set()      # round 9: properties that the shopper's replies settled (lower case)
        self.v4_shown = []         # round 12b: suggested questions shown: (order, first property, normalised text)
        self.question_fields = {}  # round 12b: detail fields of the opened listings when the questions were planned
        self.row_words = {}        # round 13: listing id -> words known in it (every word of a keyword search that showed it)
        self.query_log = []        # round 13: keyword searches run: words, text, page, matches, rows, more pages
        self.dept_locked = {}      # round 13: product index -> the department whose name has the request's very words
        self.filter_cache = None   # round 13: the shop's filter search ({} when it has none)
        self.count_key = None      # round 13: the search result's key holding the number of matches
        self.page_size = 0         # round 13: the most rows one search page showed
        self.ladder_done = False   # round 13: the department's price ladder ran (once per task)
        self.pages_done = False    # round 14: the keyword search's further pages were read (once per task)
        self.detail_tools = {}     # round 13: opening tool -> its results showed details (a nested field dict)
        self.dept_bounced = set()  # round 13: listings already bounced once for their department
        self.dept_order_bounces = 0
        self.last_search = {}      # round 13: the latest search's number of matches and listing ids
        self._dept_cache = None    # round 13: (listings, step, checklist size, products) -> department facts
        self.question_plan = None  # round 9: {"product", "properties"} from the planning call ({} after a failed one)
        self.cart_checks = set()   # round 9: carts (ids and quantities) checked line by line
        self.in_forced_finish = False  # round 9: no checklist call inside the deterministic finish
        self.order_by = None       # round 10: the step by which the plan wants the first order (set by limits_section)
        self.ask_about = []        # round 12: properties Sonnet's reading expects the shopper to have a firm wish about
        self.requirements_by = None  # round 12: the model whose reading made the requirement list (None: setup reading)
        self.order_time = None     # round 10: the same as elapsed seconds
        self.last_turn_bounced = False  # round 10: a call of the latest turn was not executed (the pace line waits)
        self.ask_shape = "list"    # round 19: "list" (the V4 questions), "pairs" after an unclear reply to a question naming
                                   # several properties, "single" after a request for one question at a time
        self.shape_step = None     # round 19: the step of the message whose reply set the shape
        self.shape_bounced = set() # round 19: questions bounced once for naming more properties than the shape allows
        self.v4_shown_by_product = {}  # round 20: per product of a multi-product plan, the suggested questions shown
        self.product_shown = {}    # round 20 (review): every suggestion of a multi-product plan (normalised text) -> product
        self.revealed_by_product = {}  # round 20 (review): product index (or None) -> properties its replies settled
        self.set_check = None      # round 27 (A3): the basket of the last cart_set call, to check at the next cart view
        self.marker_key = None     # round 27 (PAGE_MARKERS): the search reply's key carrying the next page's marker
        self.marker_seen = []      # round 27: the searches of a marker-paged shop: query key, marker passed, reply values
        self.page_marks = {}       # round 27: query key -> its latest page: number, the marker it returned, tool, arguments
        self.zero_based = False    # round 30 (OFFSET_PAGING): the integer page argument was sent as 0 (it starts at 0)
        self.offsets_seen = False  # round 30: a value passed back was followed by a next value other than it + 1
        self.compare_ok = 0        # round 30 (COMPARE_CAP): the most ids a comparison showed rows for
        self.compare_fail = None   # round 30: the fewest ids (2 or more) a comparison came back empty for
        self.word_keys = {}        # round 27 (ANY_WORD_SEARCH): reply key -> never below the rows shown so far (the count)
        self.word_seen = []        # round 27: first-page searches with a count: (words, other arguments, count)
        self.word_votes = {"any": 0, "all": 0}   # round 27: votes of nested searches (more words, more/fewer results)
        self.any_word = None       # round 27: None (not sure: today's behaviour), "any" (the shop matches any word), "ended"
        self.any_word_note = ""    # round 27: the status line's one-time note about the search rule
        self.proc_steps = []       # round 27 (PROCEDURE_GATE): procedure lines the label reading marked "gate" (dicts)
        self.proc_said = {}        # round 27: procedure step number -> step of the system message that covered it
        self.proc_composed = []    # round 27: what a compose call was made for (a cart's lines or a listing; COMPOSE_MAX)
        self.proc_kind = None      # round 27: the kind of the system's own procedure message while it is sent
        self.compared = set()      # round 27: listings that compare calls showed
        self.proc_gone = set()     # round 27 (C2): before_cart message steps a failed compose or send ended

    # ------------------------------------------------------------------------------------------------------
    # clocks and budgets
    # ------------------------------------------------------------------------------------------------------
    def elapsed(self):
        return time.monotonic() - self.t0

    def time_left(self):
        return TASK_SECONDS - self.elapsed()

    def steps_left(self):
        return self.max_steps - self.step

    def order_reserve(self):
        """Steps an order needs at the end: cart view, stock re-checks, the order-total message, the order, a retry.
        Round 9: only lines that can still be bought count (a known sold-out line is removed, not checked)."""
        buyable = [k for k in self.reg.cart if not (CHECKLIST and (self.reg.listings.get(k) or {}).get("stock") is False)]
        lines = len(buyable) if buyable else 1
        return max(5, min(9, 4 + min(lines, 4)))

    def reserve(self):
        """Steps kept for the deterministic finish (the hard stop): an order's checkout, or with an empty cart and the
        late decline only the decline and one retry after a refused finish."""
        if DECLINE_AT_HARD_STOP and (not self.reg.cart or (CHECKLIST and all(
                (self.reg.listings.get(k) or {}).get("stock") is False for k in self.reg.cart))):
            return DECLINE_KEEP   # round 9: also when every carted line is known to be sold out (nothing to order)
        return self.order_reserve()

    def messages_used(self):
        return len(self.reg.messages)

    def messages_left(self):
        return max(0, self.max_messages - self.messages_used())

    def questions_left(self):
        left = max(0, self.messages_left() - self.kept_messages())
        if self.max_questions is not None:
            left = min(left, max(0, self.max_questions - len(self.reg.questions())))
        return left

    def kept_messages(self):
        """Messages kept back for what the request wants said right before ordering: the setup plan's number, at most
        one (0 when the request asks for nothing), and at least one when the limit is 4 or more; without a plan, one
        when the limit is 4 or more. Where a message is kept at all, a one-product order with 4+ messages keeps one
        more (a swap after a refused checkout needs the total again)."""
        keep = self.plan.get("pre_order")
        if not isinstance(keep, int) or isinstance(keep, bool):
            keep = 1 if self.max_messages >= 4 else 0
        keep = min(keep, 1)       # the controller sends at most one message before each order attempt
        if self.max_messages >= 4 or self.plan.get("approval") is True:
            keep = max(keep, 1)   # 4+ messages: the order total is kept (race 33); the approval question goes with it
        prods = self.plan.get("products") if isinstance(self.plan.get("products"), list) else []
        if keep >= 1 and self.max_messages >= 4 and len(prods) == 1:
            keep += 1
        if PROCEDURE_GATE and self.proc_steps and self._proc_due():
            keep = max(keep, 1)   # round 27 (item C): one message for the procedure (limit 1: it takes it; else questions too)
        return max(0, min(keep, self.max_messages))

    def current_mode(self):
        if self.finished:
            return "done"
        if (self.steps_left() <= self.reserve() or self.elapsed() >= FORCE_AT or self.cost >= COST_FORCE
                or self.money_dead or self.budget_blocked):
            return "forced"
        if self.steps_left() <= self.order_reserve() + 6 or self.elapsed() >= WRAP_AT or self.cost >= COST_WRAP:
            return "wrap"
        return "explore"

    def _sleep(self, seconds):
        seconds = max(0.0, min(seconds, self.time_left() - ENV_MIN_LEFT * 4))
        if seconds > 0:
            time.sleep(seconds)

    def _jitter(self):
        self._jitter_state = (self._jitter_state * 31 + 17) % 997
        return self._jitter_state / 997.0

    # ------------------------------------------------------------------------------------------------------
    # environment calls
    # ------------------------------------------------------------------------------------------------------
    def _post(self, path, body, timeout):
        if self.client is None:
            return None, None, "no proxy client"
        self.client.timeout = max(2.0, float(timeout))
        try:
            res = self.client.post_verbose(path, json_data=body)
        except Exception as exc:  # the client should not raise, but never trust it
            return None, None, "%s: %s" % (type(exc).__name__, exc)
        if res.data is not None:
            return 200, res.data, ""
        err = res.error or {}
        return err.get("status"), None, str(err.get("body") or err.get("kind") or "")

    def env(self, name, args, slow=False):
        """Run one tool call as the next step. Returns (observation, finished)."""
        if self.finished:
            raise Stop("episode already finished")
        step = self.step + 1
        action = {"name": name, "args": args}
        resyncs = 0
        attempts = 0
        while True:
            left = self.time_left()
            if left < ENV_MIN_LEFT:
                raise Stop("no time left for the environment")
            timeout = max(2.0, min(100.0 if slow else 30.0, left - ENV_MIN_LEFT + 1.0))
            body = dict(self.binding)
            body["step"] = step
            body["action"] = action
            attempts += 1
            status, data, err = self._post("/environment/call", body, timeout)
            if status == 200 and isinstance(data, dict):
                srv = data.get("step")
                self.step = srv if isinstance(srv, int) and srv >= step else step
                self.finished = bool(data.get("finished"))
                self.dialogue.append({"step": step, "tool": name, "args": _trunc(_dump(args), 300),
                                      "finished": self.finished})
                return data.get("observation"), self.finished
            text = str(err or "")
            if status == 402:
                self.money_dead = True
                raise Stop("run key exhausted (402)")
            if status == 409:
                low = text.lower()
                if "finished" in low:
                    self.finished = True
                    raise Stop("episode finished")
                m = re.search(r"expected\s+(\d+)", low)
                if m and resyncs < 3:
                    resyncs += 1
                    step = int(m.group(1))
                    self.step = step - 1
                    continue
                if "different action" in low and resyncs < 3:
                    resyncs += 1
                    step += 1
                    self.step = step - 1
                    continue
                raise Stop("session refused the call: " + _trunc(text, 160))
            if status in (400, 401, 403, 404, 422):
                raise Stop("environment rejected the envelope (%s): %s" % (status, _trunc(text, 160)))
            # 429, 5xx, 504 (the step may have run: replaying the same action is safe), network errors
            if self.time_left() < ENV_MIN_LEFT * 2.4:  # nothing else can make progress: retry while time allows
                raise Stop("environment unavailable: %s %s" % (status, _trunc(text, 120)))
            base = 1.5 if status == 429 else 1.0
            pause = min(8.0, base * (2 ** min(attempts - 1, 3))) * (0.6 + 0.8 * self._jitter())
            pause = min(pause, max(0.0, self.time_left() - ENV_MIN_LEFT * 2))
            if pause > 0:
                time.sleep(pause)

    # ------------------------------------------------------------------------------------------------------
    # model calls
    # ------------------------------------------------------------------------------------------------------
    def _model_info(self, model):
        for m in MODELS + [REQ_MODEL]:
            if m[0] == model:
                return m
        return (model, 0.5, 0.05, 2.0, {})

    @staticmethod
    def _with_cache_marks(messages):
        out = []
        last_user = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1)
        for i, m in enumerate(messages):
            m = dict(m)
            if (m.get("role") == "system" or (i == 1 and m.get("role") == "user") or i == last_user) \
                    and isinstance(m.get("content"), str) and m["content"]:
                m["content"] = [{"type": "text", "text": m["content"], "cache_control": {"type": "ephemeral"}}]
            out.append(m)
        return out

    def llm(self, messages, tools=None, max_tokens=LOOP_MAX_TOKENS, timeout_cap=None, budget=None, max_models=None,
            effort=None, models=None):
        """One model call through the chain (no further model once `budget` seconds, default CALL_BUDGET, are spent;
        at most `max_models` models; `effort`: the main model's reasoning effort, None for none). Returns the message
        dict or None."""
        if self.money_dead:
            return None
        prompt_tokens = sum(_est_tokens(_dump(m)) for m in messages) + (_est_tokens(_dump(tools)) if tools else 0)
        started = time.monotonic()
        cap_tokens = max_tokens
        call_cap = None   # an "afford" number seen in this call; it is not kept: other calls' reservations come and go
        for model in (list(models) if models else list(self.model_order))[:max_models]:
            if time.monotonic() - started > (budget or CALL_BUDGET):
                break
            if model in self.model_banned:
                continue
            info = self._model_info(model)
            # worst case of this call: uncached input with a margin for token-estimate error and cache writes;
            # the output room (thinking included) is what the money left allows, never below the floor
            prompt_cost = prompt_tokens * info[1] * 1.3 / 1e6
            room = int((COST_CAP - self.cost - prompt_cost) / (info[3] / 1e6))
            if room < MIN_OUTPUT_TOKENS:
                self.budget_blocked = True
                return None
            max_tokens = min(cap_tokens if call_cap is None else min(cap_tokens, call_cap), room)
            retried = False   # a 400 on a request with the effort setting earns one more attempt without it
            for attempt in range(3):
                if attempt == 2 and not retried:
                    break
                worst = prompt_cost + max_tokens * info[3] / 1e6
                left = self.time_left()
                cap = timeout_cap or LLM_TIMEOUT
                timeout = min(cap, left - LLM_RESERVE)
                if budget is not None:   # a call with its own total time (second readings): no attempt runs past it
                    timeout = min(timeout, budget - (time.monotonic() - started))
                if timeout < min(4.0, cap):
                    return None
                body = {"model": model, "messages": messages, "max_tokens": max_tokens}
                simple = model in self.simple_body
                if model.startswith("anthropic/") and not simple and not (REQ_PROMPT_V2 and model == REQ_MODEL[0]):
                    body["messages"] = self._with_cache_marks(messages)   # round 12b: Sonnet's one call writes no cache
                if tools:
                    body["tools"] = tools
                    if not simple:
                        body["tool_choice"] = "auto"
                if not simple:
                    body.update(info[4])
                with_effort = (effort is not None and (model == MODELS[0][0] or bool(models)) and not simple
                               and not self.effort_off)
                if with_effort:   # the main model only; the reasoning text stays out of the answer
                    body["reasoning"] = {"effort": effort, "exclude": True}
                sent = time.monotonic()
                status, data, err = self._post("/inference/chat/completions", body, timeout)
                if status is None and time.monotonic() - sent >= 0.8 * timeout:
                    self.cost += worst  # a timed-out call may still be billed: count its worst case
                if status == 200 and isinstance(data, dict):
                    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
                    cost = usage.get("cost")
                    if not _is_num(cost):
                        pt = usage.get("prompt_tokens") if isinstance(usage.get("prompt_tokens"), int) else prompt_tokens
                        ct = usage.get("completion_tokens") if isinstance(usage.get("completion_tokens"), int) else max_tokens
                        cost = pt * info[1] / 1e6 + ct * info[3] / 1e6
                    self.cost += float(cost)
                    choices = data.get("choices")
                    msg = choices[0].get("message") if isinstance(choices, list) and choices and isinstance(choices[0], dict) else None
                    if isinstance(msg, dict):
                        self.last_model = model
                        self.afford_low = 0
                        self.model_fail[model] = 0
                        self.llm_failures = 0
                        if model in self.model_order and self.model_order[0] != model:  # keep using the model that works
                            self.model_order.remove(model)
                            self.model_order.insert(0, model)
                        return msg
                    break  # malformed answer: next model
                text = str(err or "").lower()
                if status == 403 and "allowed" in text:
                    self.model_banned.add(model)
                    break
                if status in (402, 403) and ("afford" in text or "fewer max_tokens" in text):
                    # other calls' in-flight reservations hold the key for now: ask for what it can afford, in this
                    # call only; below the floor let the loop pause and retry, and force the finish only when that
                    # happens on three turns in a row
                    found = re.search(r"can only afford (\d+)", text)
                    afford = int(found.group(1)) if found is not None else max_tokens // 2
                    if afford < MIN_OUTPUT_TOKENS:
                        self.afford_low += 1
                        if self.afford_low >= 3:
                            self.budget_blocked = True
                        return None
                    if afford < max_tokens:
                        call_cap = afford if call_cap is None else min(call_cap, afford)
                        max_tokens = afford
                        continue
                    break
                if status in (402, 403) and ("insufficient credits" in text or "key limit exceeded" in text
                                             or "requires more credits" in text):
                    self.money_dead = True
                    return None
                if status == 400 and with_effort:   # perhaps the effort setting: once more without it (cache marks and
                    self.effort_off = True          # tool_choice kept), and no effort for the rest of the task
                    retried = True
                    continue
                if status == 400 and not simple:
                    self.simple_body.add(model)
                    continue
                if status in (400, 401, 404, 413) or status is None:
                    break  # bad request or timeout/network: try the next model at once
                base = (1.0 + 2.0 * self._jitter()) if status == 429 else (0.4 + 0.8 * self._jitter())
                pause = min(base * (attempt + 1), max(0.0, self.time_left() - LLM_RESERVE - 15.0))
                if pause > 0:
                    time.sleep(pause)
            self.model_fail[model] = self.model_fail.get(model, 0) + 1
            if self.model_fail[model] >= 2 and model in self.model_order and self.model_order[-1] != model:
                self.model_order.remove(model)
                self.model_order.append(model)
        self.llm_failures += 1
        return None

    # ------------------------------------------------------------------------------------------------------
    # setup: roles + plan
    # ------------------------------------------------------------------------------------------------------
    def setup(self):
        tools_brief = []
        for name, fn in self.tools.items():
            tools_brief.append({"name": name, "description": _trunc(fn.get("description") or "", 400),
                                "parameters": fn.get("parameters") or {}})
        user = ("SHOPPING REQUEST:\n%s\n\nTOOLS:\n%s\n\nThe environment allows at most %d tool calls."
                % (self.request, _dump(tools_brief), self.max_steps))
        plan = None
        if self.time_left() > SETUP_MIN_LEFT:
            msg = self.llm([{"role": "system", "content": setup_prompt()}, {"role": "user", "content": user}],
                           max_tokens=SETUP_MAX_TOKENS, timeout_cap=SETUP_TIMEOUT, effort=SETUP_EFFORT)
            if isinstance(msg, dict):
                plan = _parse_json_object(msg.get("content") or "")
        if isinstance(plan, dict):
            self.roles.load(plan.get("roles"))
            self.plan = _normalise_plan(plan.get("task"))
        self.roles.heuristic()
        if CART_SHAPES:   # round 27: cart roles that do not fit their tools' argument shapes are re-mapped
            self._read_shapes()
        if SONNET_REQUIREMENTS and self.time_left() > SETUP_MIN_LEFT:
            self._sonnet_requirements()
        # limits: the smaller of the environment's and the request's own
        text_steps = _limit_from_text(self.request, r"steps?|moves?|actions?|tool calls?|turns?", floor=5)
        model_steps = _as_int(self.plan.get("steps_max"))
        stated = text_steps if text_steps is not None else (model_steps if model_steps and model_steps >= 10 else None)
        if isinstance(stated, int) and 5 <= stated < self.max_steps:
            self.max_steps = stated
        text_msgs = _limit_from_text(self.request, r"messages?|texts?|chats?")      # "messages" before "questions"
        text_questions = _limit_from_text(self.request, r"questions?")
        if text_msgs is None:
            text_msgs = text_questions
        elif text_questions is not None and text_questions < text_msgs:
            self.max_questions = text_questions                                   # stated apart from the messages
        model_msgs = _as_int(self.plan.get("messages_max"))
        stated = text_msgs if text_msgs is not None else (model_msgs if model_msgs is not None and model_msgs >= 2 else None)
        if isinstance(stated, int) and 0 <= stated <= 20:
            self.max_messages = stated
        if self.roles.tool("message") is None:
            self.max_messages = 0
        if PROCEDURE_GATE:   # round 27 (item C): which procedure lines ask for a step the record shows
            self._read_procedures()

    def _read_shapes(self):
        """Round 27 (CART_SHAPES): Roles.read_shapes, never fatal (A2): on any fault the roles stay exactly as the setup
        reading and the heuristic made them, and the fault is recorded as other setup faults are."""
        try:
            before = json.loads(json.dumps(self.roles.map))
        except (TypeError, ValueError):
            return
        try:
            self.roles.read_shapes()
        except Exception as exc:  # a malformed schema: nothing is adapted
            self.roles.map = before
            self.dialogue.append({"error": _trunc("read_shapes: %s: %s" % (type(exc).__name__, exc), 300)})

    # ------------------------------------------------------------------------------------------------------
    # conversation
    # ------------------------------------------------------------------------------------------------------
    def task_message(self):
        lines = ["SHOPPER REQUEST:", self.request]
        if self.opening is not None:
            lines += ["", "SHOP OPENING:", _trunc(_dump(self.opening), 1500)]
        lines += ["", "LIMITS: at most %d tool calls in total (including the final order or decline); at most %d messages to the shopper."
                  % (self.max_steps, self.max_messages)]
        prods = self.plan.get("products") if isinstance(self.plan.get("products"), list) else []
        if prods:
            lines += ["", "FIRST READING OF THE REQUEST (verify it yourself):"]
            for p in prods[:8]:
                if isinstance(p, dict):
                    lines.append("- product: %s; quantity %s; must: %s; must not: %s%s" % (
                        _trunc(p.get("what"), 80), p.get("qty"), _trunc("; ".join(map(str, p.get("must") or [])), 300),
                        _trunc("; ".join(map(str, p.get("must_not") or [])), 200),
                        ("; category: %s" % _trunc(p.get("category"), 80)) if CHECKLIST and p.get("category") else ""))
        for key, label in (("budget", "budget"), ("objective", "objective"), ("procedures", "how-to-shop instructions"),
                           ("ignore", "not checkable in the shop")):
            val = self.plan.get(key)
            if val not in (None, "", [], {}):
                lines.append("- %s: %s" % (label, _trunc(val if isinstance(val, str) else _dump(val), 400)))
                if key == "budget" and self.budget_changes:
                    step, old, new = self.budget_changes[-1]
                    lines[-1] += " (from the shopper's note at step %d; was %s)" % (
                        step, _fmt_num(old) if _is_num(old) else "none")
        if CHECKLIST and self.checklist:   # rebuilt at every compression with the current state of the list
            lines += ["", "REQUIREMENT CHECKLIST (kept up to date by the system from the request, the shopper's replies "
                          "and notes; the order must meet every active line):"]
            lines += ["- " + x for x in self.checklist_lines()]
        notes = self._distinct_notes()
        if notes:   # rebuilt at every compression: the changes stay next to the first reading
            lines += ["", "SHOPPER NOTES SO FAR (they replace what the first reading says where they differ), newest last:"]
            lines += ["- step %d: %s" % (st, _trunc(_flat(t), 350)) for st, t in notes[-8:]]
        desc = self.roles.describe()
        if desc:
            lines += ["", "TOOL ROLES (as understood by the system): " + desc]
        return "\n".join(lines)

    def status_line(self, extra=""):
        r = self.reg
        cart = ", ".join("%s x%d" % (r.label(k, 40) or k, v) for k, v in r.cart.items()) or "empty"
        total = r.total()
        keep = self.kept_messages()
        q_left = self.questions_left()
        steps = "[status] step %d of %d used, %d left (the last %d are kept for checkout" % (
            self.step, self.max_steps, self.steps_left(), self.order_reserve())
        if DECLINE_AT_HARD_STOP and not r.cart:
            steps += "; with an empty cart the system declines when %d are left" % self.reserve()
        elif DECLINE_AT_HARD_STOP and CHECKLIST and self.reserve() == DECLINE_KEEP:
            steps += "; nothing in the cart can be bought: the system declines when %d are left" % DECLINE_KEEP
        parts = [steps + ")",
            "messages %d of %d used (questions still allowed: %d%s)" % (
                self.messages_used(), self.max_messages, q_left,
                ("; %d kept for the message before ordering" % keep) if keep else ""),
            "time left about %ds" % max(0, int(FORCE_AT - self.elapsed())),
            "cart: %s%s" % (cart, (" (total %s)" % _fmt_num(total)) if total is not None and r.cart else "")]
        prods = self.plan.get("products") if isinstance(self.plan.get("products"), list) else []
        if len(prods) >= 2:
            parts.append("plan: %d products (quantities %s); cart lines: %d" % (
                len(prods), ", ".join(str(p.get("qty")) for p in prods if isinstance(p, dict)), len(r.cart)))
        if q_left > 0 and len(r.inspected) >= (ASK_AFTER_OPENED if ASK_EARLY else 3):
            spread = r.property_spread()
            if spread:
                parts.append("details that differ among inspected listings: " + ", ".join(spread))
        if CHECKLIST and self.checklist:
            parts.append("requirement checklist: " + _trunc("; ".join(self.checklist_lines(compact=True)), 900))
        nq = self.next_question() if (QUESTION_PLAN and q_left > 0) else None
        if SHAPE_FOLLOWS_REPLY and self.ask_shape != "list" and q_left > 0:
            parts.append(self._shape_note(bool(nq)))   # round 19: the shopper asked for shorter questions
        if nq:
            parts.append("suggested next question: " + nq)
        if ANY_WORD_SEARCH and self.any_word_note:   # round 27 (item B): once, when the search rule changes
            parts.append(self.any_word_note)
            self.any_word_note = ""
        if SEARCH_V2:   # round 13
            if self._departments():      # every product's department is known: the rule is active
                parts.append("shop department%s the request names: %s (listings of other departments do not fit)"
                             % ("s" if len(self._dept_names().split(" / ")) > 1 else "", self._dept_names()))
            if self.current_mode() == "explore":
                sug = self._suggest_search()
                if sug:
                    parts.append("suggested next search: %s %s" % (sug[0], _dump(sug[1])))
                nxt = self._open_next()
                if nxt:
                    n = len(self._needs())
                    parts.append("open next (with the tool that shows details): " + ", ".join(
                        "%s (%s%s)" % (lid, _fmt_num(p) if p != float("inf") else "?",
                                       ("; matches %d of %d" % (k, n)) if n else "") for lid, k, p, _ in nxt))
            if (SOLD_OUT_HELPER and self.order_tries >= 1 and self._wants_cheapest()
                    and len([p for p in prods if isinstance(p, dict)]) == 1):   # round 15b: the fallback after a sold-out
                fit = self._cheapest_known_fit()
                if fit:
                    parts.append("cheapest opened listing whose details show every requirement: %s (%s)%s" % (
                        fit[1], _fmt_num(fit[0]), "" if fit[1] in r.cart else ", not in the cart"))
        notes = self._distinct_notes()
        if notes:
            parts.append("changes from the shopper: %d (latest, step %d: %s)" % (len(notes), notes[-1][0], _trunc(_flat(notes[-1][1]), 200)))
        if self.budget_changes:
            step, old, new = self.budget_changes[-1]
            parts.append("budget now %s (from the shopper's note at step %d; was %s)" % (
                _fmt_num(new), step, _fmt_num(old) if _is_num(old) else "none"))
        procs = self.plan.get("procedures") if isinstance(self.plan.get("procedures"), list) else []
        if r.cart and procs:
            parts.append("shopper's instructions to follow: " + _trunc("; ".join(str(p) for p in procs), 240))
        if PROCEDURE_GATE and self.proc_steps:   # round 27 (item C)
            note = self._proc_status()
            if note:
                parts.append(note)
        if self.current_mode() == "wrap" and DECLINE_AT_HARD_STOP and not r.cart:
            parts.append("WRAP UP NOW: if a listing meets every requirement, add it and call the order tool within the next "
                         "few steps; if none does, leave the cart empty (the system then declines at the hard stop)")
        elif self.current_mode() == "wrap":
            parts.append("WRAP UP NOW: put the best fitting items in the cart and call the order tool within the next few steps")
        if LIMITS_IN_PROMPT and self.order_by and not self.order_tries and self.current_mode() == "explore":
            many = len(self.plan.get("products") or []) > 1
            if self.step >= self.order_by or (self.order_time and self.elapsed() >= self.order_time):
                if not self.last_turn_bounced:   # a gate's own advice comes first
                    parts.append("PAST THE PLANNED ORDER POINT (step %d or %ds left): if listings meet every requirement, "
                                 "put the best fitting %s in the cart and call the order tool now; if none does yet, keep "
                                 "looking" % (self.order_by, int(FORCE_AT - (self.order_time or 0)), "items" if many else "item"))
            else:
                parts.append("plan: first order by about step %d or when about %ds are left"
                             % (self.order_by, int(FORCE_AT - (self.order_time or 0))))
        if extra:
            parts.append(extra)
        return " | ".join(parts)

    def _distinct_notes(self):
        """(step, text) of every distinct shopper note so far, at its first step, in order of first arrival."""
        first = {}
        for st, t in self.reg.notes:
            first.setdefault(t, st)
        return [(st, t) for t, st in first.items()]

    def compress_if_needed(self):
        total = sum(_est_tokens(_dump(m)) for m in self.msgs)
        if total <= CONTEXT_TOKENS or len(self.msgs) < 12:
            return
        tail_start = len(self.msgs) - 8
        while tail_start < len(self.msgs) and self.msgs[tail_start].get("role") != "assistant":
            tail_start += 1
        tail = self.msgs[tail_start:]
        head = {"role": "user", "content": self.task_message() + "\n\nEARLIER WORK (summarised by the system):\n"
                + _trunc(self.reg.digest(), DIGEST_CHARS + 2000) + "\n\n" + (self.status_line() if not tail else "")}
        self.msgs = [self.msgs[0], head] + tail
        self.search_seen.clear()   # the earlier search results are no longer in the conversation

    # ------------------------------------------------------------------------------------------------------
    # main loop
    # ------------------------------------------------------------------------------------------------------
    def run(self):
        try:
            if self.finished:
                return self.dialogue
            try:
                self.setup()
            except Stop:
                raise
            except Exception as exc:  # continue with the heuristic roles and no plan
                self.dialogue.append({"error": _trunc("setup: %s: %s" % (type(exc).__name__, exc), 300)})
                self.plan = {}
                self.roles.heuristic()
                if CART_SHAPES:   # round 27
                    self._read_shapes()
            if CHECKLIST:
                try:
                    self.build_checklist()
                except Exception:
                    self.checklist = []
            self.msgs = [{"role": "system", "content": system_prompt() + (
                ("\n\n" + self.limits_section()) if LIMITS_IN_PROMPT else "")},
                         {"role": "user", "content": self.task_message() + "\n\n" + self.status_line()}]
            self.loop()
        except Stop:
            pass
        except Exception as exc:  # never crash: fall through to the deterministic finish
            self.dialogue.append({"error": _trunc("%s: %s" % (type(exc).__name__, exc), 300)})
        finally:
            try:
                if not self.finished:
                    self.forced_finish()
            except Stop:
                pass
            except Exception as exc:
                self.dialogue.append({"error": _trunc("finish: %s: %s" % (type(exc).__name__, exc), 300)})
        return self.dialogue

    def loop(self):
        idle = 0       # replies without a tool call from the current model since its last step or the last switch
        empty = 0
        stalled = 0    # turns in a row without a step (idle replies and turns whose calls all ran no step)
        while not self.finished:
            if self.current_mode() == "forced":
                return
            self.compress_if_needed()
            # the loop's effort only while exploring: the last turns before the finish stay fast
            msg = self.llm(self.msgs, tools=self.tool_list,
                           effort=LOOP_EFFORT if self.current_mode() == "explore" else None)
            if msg is None:
                if self.money_dead or self.budget_blocked or all(m in self.model_banned for m in self.model_order):
                    return
                # every model failed this turn (rate limits, outage, timeouts): keep trying while time allows,
                # since stopping now would end in a decline or an unchecked cart
                empty += 1
                pause = min(3.0 * empty, 15.0)
                if self.time_left() - pause < LLM_RESERVE + 20.0:
                    return  # no room for another attempt: finish deterministically
                time.sleep(pause)
                continue
            empty = 0
            calls = msg.get("tool_calls") if isinstance(msg.get("tool_calls"), list) else []
            content = msg.get("content") if isinstance(msg.get("content"), str) else ""
            calls = [c for c in calls if isinstance(c, dict) and isinstance(c.get("function"), dict)]
            if not calls:
                # no tool call (a text reply, or the token cap reached while thinking): that model gets one more
                # try with a short note, then the next model takes the following turns
                idle += 1
                stalled += 1
                self.msgs.append({"role": "assistant", "content": _trunc(content, 1500) or "(no action)"})
                if idle >= 2 and self.last_model in self.model_order and self.model_order[-1] != self.last_model:
                    if not self.idle_switches:   # the first switch lasts one fallback turn that runs a step
                        self.restore_order = list(self.model_order)
                    self.idle_switches += 1
                    self.model_order.remove(self.last_model)
                    self.model_order.append(self.last_model)
                    idle = 0
                if stalled >= 8:   # money, time and step limits bound everything else
                    return
                self.msgs.append({"role": "user", "content": "Act now with one of the shop's tools (tool calls only). " + self.status_line()})
                continue
            assistant = {"role": "assistant", "content": _trunc(content, 1500) if content else None, "tool_calls": []}
            for i, c in enumerate(calls):
                fn = c["function"]
                _CALLS["ids"] += 1
                cid = c.get("id") if isinstance(c.get("id"), str) and c.get("id") else "call_gen_%d" % _CALLS["ids"]
                arguments = fn.get("arguments")
                if not isinstance(arguments, str):
                    arguments = _dump(arguments if arguments is not None else {})
                assistant["tool_calls"].append({"id": cid, "type": "function",
                                                "function": {"name": str(fn.get("name") or ""), "arguments": arguments}})
            self.msgs.append(assistant)
            self.turn_count += 1
            executed = 0
            step_before = self.step
            bounced = False
            for i, c in enumerate(assistant["tool_calls"]):
                if self.finished:
                    text = "NOT EXECUTED: the episode has finished."
                elif executed >= MAX_CALLS_PER_TURN:
                    text = "NOT EXECUTED: at most %d tool calls per turn; repeat it if still needed." % MAX_CALLS_PER_TURN
                elif self.current_mode() == "forced":
                    text = "NOT EXECUTED: stopped by the system (limits reached)."
                else:
                    self.turn_before = i            # calls that came before this one in the turn (ran or not)
                    text, ran = self.handle_call(c["function"]["name"], c["function"]["arguments"])
                    executed += 1 if ran else 0
                self.msgs.append({"role": "tool", "tool_call_id": c["id"], "content": text})
                bounced = bounced or (isinstance(text, str) and text.startswith("NOT EXECUTED"))
            self.last_turn_bounced = bounced
            if self.step == step_before:
                stalled += 1   # an idle reply and a turn of rejected calls may alternate: both count, neither clears
            else:
                stalled = idle = 0
                if self.restore_order:   # the fallback ran a step: back to the order before the first idle switch
                    self.model_order = [m for m in self.restore_order if m in self.model_order] + \
                        [m for m in self.model_order if m not in self.restore_order]
                    self.restore_order = None
            if stalled >= 8:
                return
            if not self.finished:
                if QUESTION_PLAN:
                    self._maybe_plan_questions()
                extra = self._system_searches()   # rounds 13-14: the department's cheapest listings, the keyword pages
                self.msgs.append({"role": "user", "content": ((extra + "\n\n") if extra and not self.finished else "")
                                  + self.status_line()})

    # ------------------------------------------------------------------------------------------------------
    # one tool call from the model: checks, gates, execution, rendering
    # ------------------------------------------------------------------------------------------------------
    def handle_call(self, name, raw_args):
        if name not in self.tools:
            return "NOT EXECUTED: unknown tool %r. Available tools: %s." % (name, ", ".join(self.tools)), False
        if isinstance(raw_args, dict):
            args = raw_args
        else:
            args = _parse_json_object((raw_args or "").strip() or "{}")
            if args is None:
                return "NOT EXECUTED: the arguments were not a JSON object; send valid JSON arguments.", False
        schema = self.tools[name].get("parameters") or {}
        args = coerce_args(args, schema)
        err = validate_args(args, schema)
        try:
            json.dumps(args, allow_nan=False)
        except (ValueError, TypeError):
            err = err or "numbers must be finite (no NaN or Infinity)"
        if err:
            return "NOT EXECUTED: invalid arguments (%s). Fix them and call again." % err, False
        role = self.roles.classify(name, args)
        if role in ("order", "decline") and self.turn_before:   # a result of this turn may change the decision
            return ("NOT EXECUTED: the results above may change the %s; send it alone, as the only call of a turn."
                    % ("order" if role == "order" else "decline")), False
        if role in ("search", "detail", "compare"):
            gate = self.gate_ask_early()
            if gate:
                return gate, False
        if role == "search":
            key = name + _dump(args)
            if key in self.search_seen:
                return ("NOT EXECUTED: exactly this search already ran at step %d (its result is above). Use other "
                        "words, fewer words or the next page." % self.search_seen[key]), False
        if SEARCH_V2 and role in ("detail", "other"):
            red = self._detail_redirect(name, args)
            if red:   # round 13: the same listing through the tool that shows details
                other, new = red
                return ("(The system opened it with %s: %s shows no details in this shop.)\n" % (other, name)
                        + self.execute(other, new, self.roles.classify(other, new))), True
        if role == "message":
            gate = self.gate_message(args)
            if gate:
                return gate, False
        elif role == "cart_add":
            step_before = self.step
            gate = self.gate_cart(args)
            if gate:   # round 27 (item C): a held first addition may have sent the procedure message (a step)
                return gate, self.step != step_before
        elif role == "cart_set":   # round 27 (CART_SHAPES): every line it adds or increases passes the addition's gates
            step_before = self.step
            gate = self._gate_set(args)
            if gate:
                return gate, self.step != step_before
        elif role == "order":
            return self.do_order(name, args)
        elif role == "decline":
            if DECLINE_AT_HARD_STOP:   # round 7: declines run only in the forced finish at the hard stop
                return self._decline_reading() or self.late_decline_gate(), False
            gate = self.gate_decline() or self._decline_reading()
            if gate:
                return gate, False
            args = self.decline_args(name, args)
            if args is None:   # the model's own text is never sent (it may name listing ids)
                return ("NOT EXECUTED: the system could not write a valid remark for this decline tool; check the "
                        "tool's required fields."), False
        if COMPARE_CAP and role == "compare":   # round 30: a comparison wider than the learned capacity is not sent
            cap = self._compare_cap()
            ids_arg = (self.roles.get("compare") or {}).get("ids_arg")
            ids = args.get(ids_arg) if ids_arg else None
            if cap and isinstance(ids, list) and len(ids) > cap:
                return ("NOT EXECUTED: the compare tool showed nothing for %d listings at once earlier (%s); send at most "
                        "%d ids per call." % (self.compare_fail, ("it showed rows for up to %d" % self.compare_ok)
                                              if self.compare_ok >= 2 else "no comparison of several listings has shown "
                                              "rows yet", cap)), False
        before = len(self.reg.messages)
        out = self.execute(name, args, role)
        if role == "message" and SYSTEM_QUESTIONS and len(self.reg.messages) > before:
            out += self._follow_failed_question()   # round 21 (stage C, b)
        return out, True

    def execute(self, name, args, role):
        """Send one call to the environment and turn the result into text for the model."""
        obs, finished = self.env(name, args, slow=(role == "message"))
        step = self.step
        core, notes, refused = split_observation(obs)
        self.last_refused = refused
        if DECLINE_GUARD:   # round 28: what the decline guard needs to know about earlier calls (no effect elsewhere)
            if refused and role == "order":
                self.order_refusals += 1
            if role == "cart_add":
                self.add_shapes.append((tuple(_id_args(args)), _reply_shape(core), step, refused))
        viewed = role in ("detail", "compare", "other")
        named = [] if role in ("search", "message") else _id_args(args)   # ids the call named
        found, with_stock = self.reg.absorb(core, step, viewed=viewed, hint=set(named) if viewed else ())
        if COMPARE_CAP and role == "compare" and named:   # round 30: the compare tool's real capacity
            if found:
                self.compare_ok = max(self.compare_ok, len(named))
            elif (_is_empty(core) and not notes and not refused and len(named) >= 2
                  and all(i in self.reg.listings for i in named)):   # review 30 D1: not an empty reply to a bad id
                self.compare_fail = len(named) if self.compare_fail is None else min(self.compare_fail, len(named))
        if PROCEDURE_GATE and role == "compare":   # round 27 (item C): the listings a comparison showed
            self.compared.update(x for x in found if not named or x in named)
        if SEARCH_V2:   # round 13: what searches prove about rows; which opening tool shows details
            if role == "search":
                self._note_search(name, args, core, found)
            elif role in ("detail", "other") and self._single_id_arg(name):
                self._note_detail(name, core)
        if viewed and with_stock and role != "compare":
            id_arg = self._single_id_arg(name)
            if id_arg and (name, id_arg) not in self.stock_tools:
                self.stock_tools.append((name, id_arg))
        if role == "search":
            self.reg.searches += 1
            self.search_seen[name + _dump(args)] = step
        if role in ("cart_add", "cart_remove"):
            entry = self.roles.get(role) or {}
            self.reg.cart_from_change(role, args, entry.get("id_arg"), entry.get("qty_arg"), core, step)
            self.set_check = None   # round 27 (A4): another cart call before the view: no verdict on the basket call
        if role == "cart_set":   # round 27 (CART_SHAPES): the call's list is the whole new basket
            self._track_set(args, core, step)
        if role == "cart_view":
            known = (self.reg.set_count_key or self.reg.qty_key) if CART_SHAPES else None
            viewed_ok = self.reg.cart_from_view(core, step)
            if CART_SHAPES and viewed_ok and self.set_check is not None:   # round 27 (A3): is the tool really a setter?
                self._check_setter(core, known)
        if role == "message":
            entry = self.roles.get("message") or {}
            text = str(args.get(entry.get("text_arg")) or "")
            if isinstance(core, dict) and core.get("error") == "budget_exceeded":
                self.max_messages = self.messages_used()
            else:
                reply = core if isinstance(core, str) else None
                if reply is None and isinstance(core, dict):
                    strs = [v for v in core.values() if isinstance(v, str)]
                    reply = strs[0] if strs else _dump(core)
                self.reg.messages.append({"step": step, "text": text, "reply": reply, "kind": self._message_kind(text)})
                if self.reg.messages[-1]["kind"] == "question":
                    learned = None
                    if CHECKLIST and reply:
                        learned = self._learn_from_reply(text, reply, step)
                    if REPLY_TYPES and reply:   # round 19
                        self._read_reply_type(self.reg.messages[-1], learned)
        fresh = []
        for n in notes:
            known = any(t == n for _, t in self.reg.notes)
            if not known and n not in fresh:
                fresh.append(n)
            self.reg.notes.append((step, n))
            value = None if known else _note_budget(n, self.unit_word())
            if value is not None and value != self.plan.get("budget"):   # a new budget replaces the old one
                if self.plan.get("budget") is None:
                    self.plan["budget_scope"] = "order"                  # no budget before: one for the whole order
                self.budget_changes.append((step, self.plan.get("budget"), value))
                self.plan["budget"] = value
        if notes:
            self.reg.last_note_step = step
            self.search_seen.clear()   # a note can change what fits: earlier searches may be worth running again
        if CHECKLIST and fresh:
            self._learn_from_notes(fresh, step, refused)
        out = []
        if refused:
            out.append("CHECKOUT REFUSED. Shopper notes: " + " / ".join(notes))
        elif notes:
            out.append("SHOPPER NOTE (act on it): " + " / ".join(notes))
        if role == "message" and isinstance(core, dict) and core.get("error") == "budget_exceeded":
            out.append("No messages left: the shop refused this message.")
        out.append(_render(core, roles=self.reg.role))
        if _is_empty(core) and not notes and len(named) >= 2:
            cap = self._compare_cap() if role == "compare" else None
            if cap:   # round 30 (COMPARE_CAP): today's sentence, plus the capacity learned
                out.append("The call named %d ids; the shop may limit how many listings it shows at once, so send fewer "
                           "ids per call: the compare tool showed nothing for %d at once (%s), so compare at most %d per call."
                           % (len(named), len(named), ("it showed rows for up to %d" % self.compare_ok)
                              if self.compare_ok >= 2 else "no comparison of several listings has shown rows yet", cap))
            else:
                out.append("The call named %d ids; the shop may limit how many listings it shows at once, so send fewer "
                           "ids per call." % len(named))
        if finished:
            out.append("[the episode has finished]")
        return "\n".join(out)

    def _single_id_arg(self, name):
        props = self.roles.props(name)
        req = self.roles.required(name)
        strs = [k for k in req if (props.get(k) or {}).get("type") == "string" and not (props.get(k) or {}).get("enum")]
        return strs[0] if len(strs) == 1 and len(req) == 1 else None

    def _message_kind(self, text):
        if self.proc_kind:   # round 27 (item C): the system's own procedure message
            return self.proc_kind
        total = self.reg.total()
        if total is not None and self.reg.cart:
            if _fmt_num(total) in re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")):
                return "total"
        return "question" if "?" in text else "statement"

    @staticmethod
    def _two_products(text):
        """The message asks about two products: two question clauses that each name their own product. A clause starts
        at a question word; its product is the first "for the ..." phrase of its lead-in (since the previous sentence
        end, as in "For the X, what ...") or else of the clause itself. Further "for the ..." phrases inside the same
        clause name its properties, not more products."""
        target = (r"\bfor\s+(?:the|your|this|these|that|those|my|a|an)\s+([a-z][\w'\u2019-]*"
                  r"(?:\s+(?!(?:and|or|with|in|of|to|you|would)\b)[a-z][\w'\u2019-]*)?)")
        starts = [m.start() for m in re.finditer(r"\b(?:what|which|how|any)\b", text, flags=re.I)]
        products, lead = set(), text[:starts[0]] if starts else ""
        for s, e in zip(starts, starts[1:] + [len(text)]):
            piece = text[s:e]
            cut = max([piece.rfind(c) for c in "?;."] +   # a sentence end, or ", and for the Y, what ..."
                      [m.start() for m in re.finditer(r",\s*(?:and\s+)?(?=for\s)|\band\s+(?=for\s)", piece)])
            body, tail = (piece[:cut + 1], piece[cut + 1:]) if cut >= 0 else (piece, "")
            found = re.findall(target, lead, flags=re.I) or re.findall(target, body, flags=re.I)
            products.update(x.lower() for x in found[:1])
            lead = tail
        return len(products) >= 2

    # ------------------------------------------------------------------------------------------------------
    # gates
    # ------------------------------------------------------------------------------------------------------
    def gate_message(self, args):
        entry = self.roles.get("message") or {}
        text_arg = entry.get("text_arg")
        text = str(args.get(text_arg) or "") if text_arg else ""
        if self.messages_left() <= 0:
            return "NOT EXECUTED: no messages to the shopper are left."
        if len(text.strip()) < 3:
            return "NOT EXECUTED: the message is empty."
        kind = self._message_kind(text)
        if kind != "total" and self.messages_left() <= self.kept_messages():
            return ("NOT EXECUTED: the remaining messages are kept for what the request wants said right before "
                    "ordering (the system sends %s). Continue without asking." % (
                        "the message the request asks for, with the order total" if PROCEDURE_GATE and self.proc_steps
                        and self._proc_due() else "the order total"))
        if kind == "total" and PROCEDURE_GATE and self.proc_steps and self.messages_left() <= 1 and self._proc_due():
            return ("NOT EXECUTED: the last message is kept for the message the request asks for: the system sends it "
                    "together with the order total right before ordering. Continue without it.")   # round 27 (C2, CF1)
        if kind == "question" and self.max_questions is not None and len(self.reg.questions()) >= self.max_questions:
            return ("NOT EXECUTED: the shopper allows at most %d question%s; continue without asking."
                    % (self.max_questions, "" if self.max_questions == 1 else "s"))
        if kind == "question":
            if self._two_products(text) and text not in self.two_bounced:
                self.two_bounced.add(text)     # an identical re-send goes through: the gate never stalls the loop
                return ("NOT EXECUTED: ask about one product per message (a message about two products gets a confused "
                        "reply); list that product's properties in one question. If it is about one product, send it "
                        "again as it is.")
            if SHAPE_FOLLOWS_REPLY and self.ask_shape != "list" and text not in self.shape_bounced:   # round 19
                limit = 1 if self.ask_shape == "single" else 2
                nq = self.next_question() if QUESTION_PLAN else None
                own = bool(nq) and re.sub(r"\s+", " ", nq).strip().lower() == re.sub(r"\s+", " ", text).strip().lower()
                if not own and self._question_size(text) > limit:   # the system's own suggestion always goes through
                    self.shape_bounced.add(text)   # an identical re-send goes through: the gate never stalls the loop
                    return ("NOT EXECUTED: the shopper asked for shorter questions (see the status line): name at most %s "
                            "in one message%s. If this message already does, send it again as it is."
                            % ("one property" if limit == 1 else "two properties",
                               (", for example: \"%s\"" % nq) if nq else ""))
            own_multi = False
            if PER_PRODUCT_QUESTIONS and (self.question_plan or {}).get("multi"):   # round 20 (review)
                nq_m = self.next_question()
                own_multi = bool(nq_m) and re.sub(r"\s+", " ", nq_m).strip().lower() == re.sub(r"\s+", " ", text).strip().lower()
            known = self.reg.detail_words()
            if (known and not own_multi and not (known & set(re.findall(r"[a-z0-9]+", text.lower())))
                    and "keys" not in self.advice_given):
                self.advice_given.add("keys")   # once: the model may be right to ask about something else
                spread = self.reg.property_spread()
                return ("NOT EXECUTED: shoppers understand questions about properties that the listings show. Name one "
                        "of the detail fields of the inspected listings%s, or send the same question again if you are "
                        "sure." % ((" (for example " + ", ".join(spread[:8]) + ")") if spread else ""))
        return None

    def gate_cart(self, args=None, lid=None):
        if lid is None:   # round 27: a basket-setting call passes each line it adds (_gate_set)
            lid = (args or {}).get((self.roles.get("cart_add") or {}).get("id_arg"))
        if SEARCH_V2 and isinstance(lid, str) and self._dept_ok(lid) is False and lid not in self.dept_bounced:
            self.dept_bounced.add(lid)   # round 13: once per listing; the same addition sent again goes through
            return ("NOT EXECUTED: %s is in the shop department \"%s\", but the request names \"%s\": only listings of "
                    "that department fit. Add one of those instead." % (lid, self._listing_dept(lid),
                                                                       self._dept_names()))
        if self.current_mode() != "explore":
            return self._proc_before_cart(lid) if PROCEDURE_GATE and self.proc_steps else None   # round 27 (item C)
        if (SEARCH_V2 and isinstance(lid, str) and not self.reg.cart and self.reg.cart_change_step < 0
                and self._wants_cheapest() and "undercut" not in self.advice_given and self._needs()):
            price = (self.reg.listings.get(lid) or {}).get("price")
            cheaper = self._open_next(limit=3, below=price, require_all=True) if _is_num(price) else []
            if cheaper:   # round 13: once per task, before the first addition
                self.advice_given.add("undercut")
                return ("NOT EXECUTED: cheaper listings known to match every requirement are still unopened: %s. Open "
                        "them first: the cheapest fitting listing is wanted." % ", ".join(
                            "%s (%s)" % (c[0], _fmt_num(c[2])) for c in cheaper))
        if (isinstance(lid, str) and lid not in self.reg.viewed_step and lid not in self.unopened and len(self.unopened) < 2
                and (self.roles.tool("detail") or self.roles.tool("compare"))):
            self.unopened.add(lid)   # once per listing, twice per task; the same addition sent again goes through
            return ("NOT EXECUTED: the details of %s were never read: open it first, then add it." % lid)
        first = not self.reg.cart and self.reg.cart_change_step < 0
        if not first:
            return None
        if len(self.reg.inspected) < 3 and len(self.reg.listings) >= 3 and "survey" not in self.advice_given:
            self.advice_given.add("survey")
            return ("NOT EXECUTED: before the first cart addition, open or compare at least three different plausible "
                    "listings (shoppers often require it). Then add the best one.")
        if (not self.reg.questions() and self.questions_left() > 0 and self.roles.tool("message")
                and "ask" not in self.advice_given):
            self.advice_given.add("ask")
            nq = None
            if PER_PRODUCT_QUESTIONS and QUESTION_PLAN and len(self.plan.get("products") or []) > 1:
                self._maybe_plan_questions(force=True)   # round 20 (review): the plan before the first cart addition
                nq = self.next_question()
            return ("NOT EXECUTED: before choosing, ask the shopper about the product's likely hidden needs: one product "
                    "per message, several of its properties by name, the most likely first. Then choose."
                    + (" Suggested question: \"%s\"" % nq if nq else ""))
        if PROCEDURE_GATE and self.proc_steps:   # round 27 (item C): a message the request wants before the first addition
            return self._proc_before_cart(lid)
        return None

    # ------------------------------------------------------------------------------------------------------
    # round 27 (CART_SHAPES): a basket-setting tool (the cart_set role: one list of id and count lines)
    # ------------------------------------------------------------------------------------------------------
    def _set_lines(self, args):
        """{listing id: count} of a cart_set call's list (the counts of a repeated id added up, a line without a count is
        one unit, lines of count 0 left out), or None when the lines cannot be read. Both fields come from the schema."""
        entry = self.roles.get("cart_set") or {}
        lines = args.get(entry.get("list_arg")) if isinstance(args, dict) and entry.get("list_arg") else None
        if not isinstance(lines, list) or not all(isinstance(x, dict) for x in lines):
            return None
        out = {}
        for x in lines:
            lid, q = x.get(entry.get("id_field")), x.get(entry.get("count_field"), 1)
            if not isinstance(lid, str) or not isinstance(q, int) or isinstance(q, bool) or q < 0:
                return None
            out[lid] = out.get(lid, 0) + q
        return {k: v for k, v in out.items() if v > 0}

    def _gate_set(self, args):
        """The model's cart_set call: each line it adds or increases passes the gates of an addition (gate_cart), in the
        call's order; a removed or decreased line passes as a removal does (no gate). Lines that cannot be read meet the
        gates of an addition whose id cannot be read."""
        basket = self._set_lines(args)
        if basket is None:
            return self.gate_cart({})
        for lid, q in basket.items():
            if q > self.reg.cart.get(lid, 0):
                gate = self.gate_cart(lid=lid)
                if gate:
                    return gate
        return None

    def _track_set(self, args, core, step):
        """Cart tracking after a cart_set call (A3): a reply proven to be the whole cart (whole_set_reply, the full rule for
        cart replies) gives the cart, but it is no cart view (the checkout still views the cart: the view step is kept);
        otherwise the call's own list stands, unconfirmed, until a cart view. The next cart view checks the call
        (_check_setter)."""
        r = self.reg
        basket = self._set_lines(args)
        r.learn_count_key(core, basket)
        # A4: a call whose reply lists no cart lines (an error, a refusal) arms no check
        self.set_check = basket if r._cart_parts(core)[0] is not None else None
        if r.whole_set_reply(core, basket):
            seen_step = r.cart_view_step
            if r.cart_from_view(core, step, view=False):
                r.cart_view_step, r.cart_total, r.cart_change_step = seen_step, None, step
                return
        if basket is not None:
            r.cart = dict(basket)
        r.cart_known = False
        r.cart_change_step = step
        r.cart_total = None

    def _check_setter(self, core, known):
        """A3/A4: the first cart view after a cart_set call shows what the tool does. A verdict needs the call's reply to
        have listed cart lines (no error), no other cart call in between (both arm or clear `set_check`), and the view's
        counts read with a count key known before it (`known`: the one basket replies named, else the learned quantity
        key); otherwise there is none and the role stays. Lines the call left out still in the cart, or other counts for
        the call's lines, mean it is no basket setter: cart_set is dropped for the task and the tool's cart entries from
        the setup reading and the heuristic come back (shape_backup), so it is handled as in the base. A line the call
        named that the view lacks (refused by the shop) says nothing."""
        basket, self.set_check = self.set_check, None
        lines, _ = self.reg._cart_parts(core)
        key = self.reg._line_key(lines) if lines else None
        if not known or (lines and (key is None or not all(isinstance(x.get(known), int) and not isinstance(x.get(known), bool)
                                                          for x in lines))):
            return
        view = {x[key]: x[known] for x in lines or [] if x[known]}
        if view != self.reg.cart:   # the view was read with another key: no verdict
            return
        if any(lid not in basket or view[lid] != basket[lid] for lid in view):
            self.roles.map.pop("cart_set", None)
            for role, entry in (getattr(self.roles, "shape_backup", None) or {}).items():
                self.roles.map.setdefault(role, entry)

    # ------------------------------------------------------------------------------------------------------
    # round 9: the requirement checklist and planned questions
    # ------------------------------------------------------------------------------------------------------
    def _add_item(self, text, kind, product=None, src="request"):
        """One checklist line (an active line with the same text is not added twice); returns it, or None."""
        text = _trunc(_flat(text), 200).strip()
        if not text:
            return None
        for it in self.checklist:
            if it["active"] and it["text"].lower() == text.lower():
                return it
        it = {"id": len(self.checklist) + 1, "text": text, "kind": kind, "product": product, "src": src,
              "active": True, "dropped": None}
        self.checklist.append(it)
        return it

    def build_checklist(self):
        """The requirement list from the setup reading: per product its kind, quantity and category, every stated
        condition and exclusion, and the how-to-shop instructions (budget and stock lines are rendered live)."""
        self.checklist = []
        prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        many = len(prods) > 1
        for i, p in enumerate(prods):
            tag = ("[%s] " % _trunc(p.get("what") or "product %d" % (i + 1), 40)) if many else ""
            self._add_item("%sproduct: %s%s" % (tag, p.get("what") or "the requested product",
                                                (", quantity %s" % p["qty"]) if p.get("qty") else ""), "product", i)
            if p.get("category"):
                self._add_item("%sshop category or kind: %s" % (tag, p["category"]), "category", i)
            for m in p.get("must") or []:
                self._add_item(tag + str(m), "must", i)
            for m in p.get("must_not") or []:
                self._add_item(tag + "must not: " + str(m), "must_not", i)
        for pr in self.plan.get("procedures") or []:
            self._add_item("instruction: " + str(pr), "procedure")

    def checklist_lines(self, compact=False):
        out = []
        for it in self.checklist:
            if not it["active"]:
                if not compact:
                    out.append("R%d (dropped at step %s): %s" % (it["id"], it["dropped"], it["text"]))
                continue
            out.append("R%d %s%s" % (it["id"], it["text"], "" if it["src"] == "request" else " (%s)" % it["src"]))
        budget = self.plan.get("budget")
        if _is_num(budget):
            out.append("budget: at most %s %s" % (self._money(budget), "per item" if _per_item_scope(
                self.plan.get("budget_scope")) else "for the whole order"))
        out.append("in stock now")
        return out

    def _call_ok(self, content, late=False):
        """A checklist call fits. Plan, reply and cart calls (late False): explore mode and no later than
        WRAP_AT - READING_ROOM, like the round-5 readings, so they never eat the time a late order needs. The note
        reader (late True): up to CHECK_ROOM seconds before the forced finish's time, also when the step count alone
        forced the mode, so a sold-out note on a refused order at the last steps can free the steps that the swap
        needs. Never inside the deterministic finish; the worst cost stays below the forced-finish cost."""
        if self.in_forced_finish or self.money_dead:
            return False
        if late:
            if self.elapsed() > FORCE_AT - CHECK_ROOM:
                return False
        elif (self.current_mode() != "explore" and not (CHECKS_V2 and self.current_mode() == "wrap")) \
                or self.elapsed() > WRAP_AT - READING_ROOM:
            return False
        info = self._model_info(self.model_order[0] if self.model_order else MODELS[0][0])
        worst = (_est_tokens(content) + 800) * info[1] * 1.3 / 1e6 + LOOP_MAX_TOKENS * info[3] / 1e6
        return self.cost + worst < COST_FORCE

    def _learn_from_reply(self, question, reply, step):
        """The requirements a shopper's reply states become checklist lines (one short model call). A value must
        occur in the reply word for word, so nothing is invented; any failure adds nothing.
        Round 19: returns True when a requirement line was recorded, False when the reading gave a list but nothing was
        recorded from it, None when no reading was made or it gave no list (the reply-type reading runs only after
        False)."""
        try:
            content = "QUESTION: %s\nREPLY: %s" % (_flat(question), _flat(reply))
            if not self._call_ok(content):
                return None
            ans = self._second_reading(reply_reader_prompt(), content)
            reqs = ans.get("requirements") if isinstance(ans, dict) else None
            stated = None if not isinstance(reqs, list) else False   # round 19: True once a line is recorded
            words = set(re.findall(r"[a-z0-9]+", _flat(reply).lower()))
            prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
            product, tag = (0 if len(prods) == 1 else None), ""
            if len(prods) > 1 and PER_PRODUCT_QUESTIONS:   # round 20: the same reading of names as the questions use
                i = self._question_product(question)
                if i is not None and i < len(prods):
                    product, tag = i, "[%s] " % _trunc(prods[i].get("what") or "product %d" % (i + 1), 40)
            elif len(prods) > 1:   # the product the question names, by the setup reading's names (or their last word)
                q = _flat(question).lower()
                hits = []
                for i, p in enumerate(prods):
                    what = str(p.get("what") or "").strip().lower()
                    last = what.split()[-1] if what.split() else ""
                    if what and _names(q, what):
                        hits.append((len(what) + 100, i))
                    elif len(last) >= 3 and _names(q, last):
                        hits.append((len(last), i))
                hits.sort(reverse=True)
                if hits and (len(hits) == 1 or hits[0][0] > hits[1][0]):
                    product, tag = hits[0][1], "[%s] " % _trunc(prods[hits[0][1]]["what"], 40)
            for r in (reqs if isinstance(reqs, list) else [])[:4]:
                if not isinstance(r, dict):
                    continue
                prop = _flat(r.get("property") or "").strip() if isinstance(r.get("property"), str) else ""
                val = _flat(r.get("value") or "").strip() if isinstance(r.get("value"), (str, int, float)) else ""
                vw = re.findall(r"[a-z0-9]+", val.lower())      # every word of the value, short sizes too ("M", "9")
                if not prop or not vw or not all(w in words for w in vw):
                    continue
                excl = r.get("exclude") is True
                it = self._add_item(tag + ("must not: %s: %s" if excl else "%s: %s") % (prop, val),
                                    "must_not" if excl else "must", product, "shopper's reply at step %d" % step)
                if it is not None:
                    self.revealed.add(prop.lower())
                    self.revealed_by_product.setdefault(product, set()).add(prop.lower())   # round 20 (review)
                    stated = True
            return stated
        except Exception:
            return None

    def _learn_from_notes(self, notes, step, refused):
        """New shopper notes: lines they drop or replace leave the checklist, requirements they add join it (in the
        notes' own words), and a note that the picked item is gone marks the only line of a refused cart as sold out
        (round 16: of a one-line cart also when the note came with another result, as when the item sold out the moment
        it entered the cart).
        One short model call; any failure changes nothing."""
        try:
            active = {it["id"]: it for it in self.checklist if it["active"]}
            content = "REQUIREMENT LIST:\n%s\n\nNEW NOTES FROM THE SHOPPER:\n%s" % (
                "\n".join("R%d %s" % (n, it["text"]) for n, it in active.items()) or "(empty)",
                "\n".join("- " + _flat(n) for n in notes))
            late = self.elapsed() > WRAP_AT - READING_ROOM
            if late and not (refused and len(self.reg.cart) == 1 and self.steps_left() <= self.order_reserve() + 6):
                return   # after 175 s a note is read only for its use at the step limit: a refused one-line cart
            if not self._call_ok(content, late=True):
                return
            ans = self._second_reading(NOTE_READER_PROMPT, content, seconds=12.0 if late else READING_SECONDS)
            if not isinstance(ans, dict):
                return
            for d in (ans.get("drop") if isinstance(ans.get("drop"), list) else [])[:6]:
                m = re.search(r"\d+", str(d)) if isinstance(d, (str, int)) and not isinstance(d, bool) else None
                it = active.get(int(m.group())) if m else None
                if it is not None and it["kind"] in ("must", "must_not", "category", "procedure"):
                    it["active"], it["dropped"] = False, step
            words = set(re.findall(r"[a-z0-9]+", " ".join(_flat(n) for n in notes).lower()))
            for a in (ans.get("add") if isinstance(ans.get("add"), list) else [])[:3]:
                raw = a.get("text") if isinstance(a, dict) else a
                text = _flat(raw).strip() if isinstance(raw, str) else ""
                tw = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 3]
                if not tw or sum(w in words for w in tw) * 2 < len(tw):
                    continue
                excl = isinstance(a, dict) and a.get("exclude") is True
                self._add_item(("must not: " if excl else "") + text, "must_not" if excl else "must",
                               0 if len(self.plan.get("products") or []) == 1 else None, "shopper's note at step %d" % step)
            if ans.get("sold_out") is True and (refused or SOLD_OUT_NOTES) and len(self.reg.cart) == 1:
                rec = self.reg.listings.get(next(iter(self.reg.cart)))
                if isinstance(rec, dict):
                    rec["stock"] = False
                    if DURABLE_SOLD_MARK:
                        rec["sold_mark_step"] = step   # round 16: kept until the stock field is seen again
        except Exception:
            pass

    def _sonnet_requirements(self):
        """Round 12: Sonnet 5.5 at effort medium writes the requirement list from the request. Fields it fills replace
        the setup reading's; empty ones keep the setup reading's value. Any failure keeps the setup reading's list."""
        try:
            ans = self._second_reading(requirements_prompt(), "SHOPPING REQUEST:\n" + self.request,
                                       seconds=REQ_SECONDS, models=[REQ_MODEL[0]], effort=REQ_EFFORT,
                                       max_tokens=REQ_MAX_TOKENS)
            if not isinstance(ans, dict) or not isinstance(ans.get("products"), (list, dict)) or not ans["products"]:
                return
            new = _normalise_plan(ans)
            if not new.get("products"):
                return
            for k, v in new.items():
                if v in (None, "", [], {}) and self.plan.get(k) not in (None, "", [], {}):
                    new[k] = self.plan[k]     # a field Sonnet left empty keeps the setup reading's value
            if REQ_PROMPT_V2:
                # round 12b (review): an approval flag Sonnet leaves out keeps the setup reading's; so do a product's
                # kind, category and quantity, taken from the setup product of the same name (the only one when both
                # readings list one product), never by position
                if not isinstance(ans.get("approval_before_order"), bool):
                    new["approval"] = self.plan.get("approval") is True
                old = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
                if len(old) == len(new["products"]):
                    for p in new["products"]:
                        match = old[0] if len(old) == 1 else None
                        if match is None and p.get("what"):
                            same = [o for o in old if o.get("what") and _prop_words(o["what"]) == _prop_words(p["what"])]
                            near = [o for o in old if o.get("what") and _same_prop(o["what"], p["what"])]
                            match = same[0] if len(same) == 1 else (near[0] if not same and len(near) == 1 else None)
                        for key in (("what", "category", "qty") if match else ()):
                            if p.get(key) in (None, "") and match.get(key) not in (None, ""):
                                p[key] = match[key]
            self.plan = new
            asks = ans.get("ask_about") if isinstance(ans.get("ask_about"), list) else []
            self.ask_about = [_flat(a).strip() for a in asks if isinstance(a, str) and 2 <= len(a.strip()) <= 40][:8]
            self.requirements_by = REQ_MODEL[0]
        except Exception:
            pass

    def _maybe_plan_questions(self, force=False):
        """Once per task, when the first question is due (a search and ASK_AFTER_OPENED opened listings, questions
        left, explore mode): one short model call ranks the properties worth asking about. Round 20: for several
        products see _question_due; `force` plans as soon as ASK_AFTER_OPENED listings are open."""
        multi = len(self.plan.get("products") or []) > 1
        if (not QUESTION_PLAN or self.question_plan is not None or self.current_mode() != "explore"
                or self.questions_left() <= 0 or not self.roles.tool("message") or self.reg.searches < 1
                or not self._question_due(force) or (multi and not PER_PRODUCT_QUESTIONS)):
            return
        self.question_plan = {}            # one attempt per task, whatever happens
        try:
            values = {}
            for lid in list(self.reg.inspected)[-12:]:
                facts = (self.reg.listings.get(lid) or {}).get("facts")
                for k, v in (facts.items() if isinstance(facts, dict) else []):
                    if isinstance(v, (dict, list)) or v in (None, ""):
                        continue
                    key = re.sub(r"[._\-]+", " ", str(k)).strip().lower()
                    seen = values.setdefault(key, [])
                    val = _trunc(_flat(v), 40)
                    if val not in seen:
                        seen.append(val)
            if multi:                      # round 20: one plan per product of the order
                self._plan_product_questions(values)
                return
            lines = ["SHOPPER REQUEST:", self.request, "", "KNOWN REQUIREMENTS:"] + self.checklist_lines()
            if QUESTIONS_V3 and self.ask_about:
                lines += ["", "LIKELY UNSTATED WISHES (from a first reading of the request; rank the matching detail "
                              "fields first): " + ", ".join(self.ask_about)]
            lines += ["", "DETAIL FIELDS OF THE OPENED LISTINGS (field: values seen):"]
            lines += ["- %s: %s" % (k, " | ".join(v[:6])) for k, v in list(values.items())[:40]]
            if not values:
                lines.append("(no detail fields shown yet: use the properties this kind of product is usually chosen by)")
            content = "\n".join(lines)
            if not self._call_ok(content):
                return
            ans = self._sonnet_plan(content, values) if SONNET_PLANNER else None
            if ans is None:
                if SONNET_PLANNER and not self._call_ok(content):     # round 31: the fallback fits the time too
                    return
                ans = self._second_reading(question_planner_prompt(), content)
            if not isinstance(ans, dict):
                return
            props = []
            keep = PLAN_PROPS_MAX if QUESTIONS_V4 else 8
            for p in (ans.get("properties") if isinstance(ans.get("properties"), list) else [])[:keep]:
                p = _flat(p).strip(" .") if isinstance(p, str) else ""
                if 2 <= len(p) <= 40 and p.lower() not in [x.lower() for x in props]:
                    props.append(p)
            if QUESTIONS_V4:
                self.question_fields = values
                props = self._full_property_list(props, list(values))
            product = _flat(ans.get("product")).strip() if isinstance(ans.get("product"), str) else ""
            self.question_plan = {"product": _short_name(product) if CHECKS_V2 else _trunc(product, 40), "properties": props}
        except Exception:
            pass

    def _sonnet_plan(self, content, values):
        """Round 31 (owner, option 2): the one-product planner call on Sonnet 5.5 through the requirement reading's call
        path (effort medium, no cache marks, its own short time and output room). Returns the answer when the plan would
        keep at least one of its property names (the plan's own cleaning and, with QUESTIONS_V4, its settled / no-wish /
        alias filter over these `values`), else None: the caller then asks Haiku as before.
        Review: Sonnet is not asked (None at once) when its requirement reading gave no usable requirement list in this
        task (an outage would cost the wait twice; never with SONNET_REQUIREMENTS off), when the effort setting is off
        for the task (an unmeasured setup), or when the worst cases that a timed-out Sonnet call and then the Haiku
        fallback book (prompt at 1.3x and the whole output room each, as llm() books them) could carry the task into
        wrap-up. Any fault in the acceptance check also returns None (Haiku plans)."""
        if self.requirements_by != REQ_MODEL[0] or self.effort_off:
            return None
        info = self._model_info(REQ_MODEL[0])
        fall = self._model_info(self.model_order[0] if self.model_order else MODELS[0][0])
        messages = [{"role": "system", "content": question_planner_prompt()}, {"role": "user", "content": content}]
        tokens = sum(_est_tokens(_dump(m)) for m in messages)          # llm()'s own estimate of this prompt
        worst = (tokens * info[1] * 1.3 + PLANNER_SONNET_MAX_TOKENS * info[3]     # the Sonnet call
                 + tokens * fall[1] * 1.3 + LOOP_MAX_TOKENS * fall[3]) / 1e6      # and the Haiku fallback after it
        if self.cost + worst >= COST_WRAP:
            return None
        try:
            ans = self._second_reading(question_planner_prompt(), content, seconds=PLANNER_SONNET_SECONDS,
                                       models=[REQ_MODEL[0]], effort=REQ_EFFORT, max_tokens=PLANNER_SONNET_MAX_TOKENS)
        except Exception:
            return None
        try:
            props = ans.get("properties") if isinstance(ans, dict) else None
            if not isinstance(props, list):
                return None
            names = []
            for p in props[:PLAN_PROPS_MAX if QUESTIONS_V4 else 8]:
                p = _flat(p).strip(" .") if isinstance(p, str) else ""
                if 2 <= len(p) <= 40 and p.lower() not in [x.lower() for x in names]:
                    names.append(p)
            if names and QUESTIONS_V4:
                saved = self.question_fields
                self.question_fields = values        # as the plan sets it before filtering; restored (no side effect)
                try:
                    names = self._full_property_list(names, [])
                finally:
                    self.question_fields = saved
        except Exception:
            return None
        return ans if names else None

    def _settled_props(self, product=None):
        """Round 12b: (property, value, stated) for what the requirement list already settles: stated conditions
        (stated True), conditions from replies and notes, and the properties a reply revealed (value unknown). An
        exclusion settles nothing: the shopper may still want some value of that property.
        Round 20: for one product of a multi-product order (`product` = its index), only the lines of that product (a
        line tied to no product, such as the reply to a question that named none, settles nothing there), and the
        properties its replies revealed, exclusions included (review)."""
        out = []
        for it in self.checklist:
            if it.get("active") and it.get("kind") == "must" and (product is None or it.get("product") == product):
                t = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
                if ":" in t:
                    p, v = t.split(":", 1)
                    if 2 <= len(p.strip()) <= 40:
                        out.append((p.strip(), v.strip(), it.get("src") == "request"))
        if product is not None:
            return out + [(p, "", False) for p in sorted(self.revealed_by_product.get(product) or ())]
        return out + [(p, "", False) for p in sorted(self.revealed)]

    def _settles(self, name, settled):
        """Round 12b: the settled (property, value, stated) entry already covers the property `name`. The same words
        always; a name whose words contain the other's (or are contained in them) when a reply or note settled it (the
        shopper answered that property: its aliases would spend a message again); for a stated condition only when
        `name` is a detail field whose values seen include the stated value ("general styles" for "style: wrap",
        "skirt length" for "length: midi"; "waist type" for "type: wrap" and "sleeve length" for "length: midi" stay)."""
        prop, value, stated = settled
        wn, wp = _prop_words(name), _prop_words(prop)
        if not wn or not wp or not (wn <= wp or wp <= wn):
            return False
        if wn == wp or not stated:
            return True

        def words(v):              # value words keep short ones too ("M", "XL")
            return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", str(v).lower())}
        seen = (self.question_fields or {}).get(re.sub(r"\s+", " ", str(name)).strip().lower()) or []
        for split in (words, _prop_words):     # all words ("M"), or without short qualifiers ("9 uk" against "9")
            vw = split(value)
            if vw and any(vw <= split(v) for v in seen):
                return True
        return False

    def _full_property_list(self, planned, fields):
        """Round 12b: the planner's properties (it merges its own aliases), then every other detail field of the opened
        listings that names a new property, up to PLAN_PROPS_MAX; a field that is an alias of a listed property, a
        field name longer than 40 characters, settled properties and fields that never hold a wish (price, stock,
        codes, ...) are left out. A longer list reaches more of the properties a shopper may hold back; the planner's
        order stays in front."""
        settled = self._settled_props()
        out = []
        for p in planned:              # the planner merged its own aliases: only exact repeats are dropped here
            if len(out) >= PLAN_PROPS_MAX:
                break
            if (not _prop_words(p) or re.search(_NO_WISH_FIELD, p.lower()) or p.lower() in [q.lower() for q in out]
                    or any(self._settles(p, s) for s in settled)):
                continue
            out.append(p)
        for f in [re.sub(r"\s+", " ", str(f)).strip() for f in fields]:
            if len(out) >= PLAN_PROPS_MAX:
                break
            if not 2 <= len(f) <= 40 or not _prop_words(f) or re.search(_NO_WISH_FIELD, f.lower()):
                continue
            if any(_same_prop(f, q) for q in out) or any(self._settles(f, s) for s in settled):
                continue
            out.append(f)
        return out

    def _message_room(self):
        """Round 12b: characters a message may hold (the message tool's text limit with a small margin), else None."""
        entry = self.roles.get("message") or {}
        spec = self.roles.props(entry.get("tool")).get(entry.get("text_arg")) if entry.get("tool") else None
        hi = spec.get("maxLength") if isinstance(spec, dict) else None
        if not isinstance(hi, int) or isinstance(hi, bool) or hi < 1:
            return None
        return hi - 10 if hi > 60 else hi - 2

    @staticmethod
    def _fit_question(what, names, room, keep_name=False):
        """Round 12b: the question naming `names` (the first ones kept) within `room` characters when given: a name that
        does not fit even alone is left out; then as many names as fit, with the longest product name that still fits
        them (the properties matter more than the product's name); None when nothing fits."""
        form = "For the %s, what would you like for %s?"
        if room:
            names = [n for n in names if len(form % ("item", n)) <= room]
        if keep_name:   # round 20 (review): a question of a multi-product order keeps its product's name, fewer properties
            for n in range(len(names), 0, -1):
                for w in (what, _short_name(what, 20)):
                    text = form % (w, _join_and(names[:n]))
                    if not room or len(text) <= room:
                        return text
        for n in range(len(names), 0, -1):
            for w in (what, _short_name(what, 20), "item"):
                text = form % (w, _join_and(names[:n]))
                if not room or len(text) <= room:
                    return text
        return None

    def _question_lead(self, text, names):
        """Round 12b: the name (lower case) that a question names first among `names` (whole words, plural endings
        aside; the product's own name does not count), or None."""
        low = re.sub(r"\s+", " ", str(text or "").lower())
        products = [str((self.question_plan or {}).get("product") or "")] + [
            str(p.get("what") or "") for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        products += [str(x.get("product") or "") for x in (self.question_plan or {}).get("multi") or []]   # round 20
        for name in sorted({x.strip().lower() for x in products if x and x.strip()}, key=len, reverse=True):
            # only the phrase that names the product goes ("For the light bulb, ..."): a property such as "light bulb
            # colour" keeps its words
            low = re.sub(r"\bfor (?:the|your|this|that|these|those|my|a|an) " + re.escape(name) +
                         r"(?:e?s)?(?=\s*(?:[,:;?.!]|$))", " ", low)
        best = None
        for n in names:
            key = re.sub(r"\s+", " ", str(n)).strip().lower()
            m = re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?:e?s)?(?![a-z0-9])", low) if key else None
            if m and (best is None or m.start() < best[0] or (m.start() == best[0] and len(key) > len(best[1]))):
                best = (m.start(), key)
        return best[1] if best else None

    _V4_ORDERS = ("forward", "backward", "middle", "middle backward")

    @staticmethod
    def _v4_order(props, direction):
        if direction == "forward":
            return list(props)
        if direction == "backward":
            return list(reversed(props))
        mid = props[Q3_SKIP_HEAD:len(props) - Q3_SKIP_TAIL] or props[min(Q3_SKIP_HEAD, len(props) - 1):] or list(props)
        return list(mid) if direction == "middle" else list(reversed(mid))

    def _next_question_v4(self, plan, product=None):
        """Round 12b: each reply spends the first property the shopper listens for and says nothing about the rest, so
        every question names the whole list that is still open, starting from a different end: the first from the most
        likely, the second from the other end, the third over the middle (without the ends the first two most likely
        spent), a fourth over the middle backward. An order counts as asked once a sent question equals its shown
        suggestion or leads with its first property (questions the model writes itself shift nothing), and an order
        whose first property already led a question is skipped (it would spend the same property again). Measured
        against the world's real shopper models: far more held-back needs revealed than short questions.
        Round 20: with `product` (a product index of a multi-product plan) only the questions about that product count,
        with its own shown suggestions and its own settled lines."""
        settled = self._settled_props() if product is None else self._settled_props(product)
        allp = [str(p) for p in plan.get("properties") or []]
        props = [p for p in allp if not any(self._settles(p, s) for s in settled)]
        if not props:
            return None
        shown_list = self.v4_shown if product is None else self.v4_shown_by_product.setdefault(product, [])
        asked, leads = set(), set()
        for m in self.reg.questions():
            if product is not None and self._question_product(m.get("text")) != product:
                continue
            sent = re.sub(r"\s+", " ", str(m.get("text") or "")).strip().lower()
            lead = self._question_lead(m.get("text"), allp)
            if lead:
                leads.add(lead)
            for direction, first, shown in shown_list:
                if sent == shown or (lead is not None and lead == first):
                    asked.add(direction)
        if product is None:
            prods = self.plan.get("products") or [{}]
            what = plan.get("product") or _short_name((prods[0] if isinstance(prods[0], dict) else {}).get("what") or "item")
        else:
            what = plan.get("product") or "item"
        room = self._message_room()
        for direction in self._V4_ORDERS:
            order = self._v4_order(props, direction)
            if direction.startswith("middle") and direction not in asked and (not order or order[0].lower() in leads):
                fresh = [p for p in props if p.lower() not in leads]   # a short list: start in the middle of the
                order = fresh[len(fresh) // 2:] + fresh[:len(fresh) // 2]  # properties that led no question yet
                order = order if direction == "middle" else list(reversed(order))
            if direction in asked or not order or order[0].lower() in leads:
                continue
            text = self._fit_question(what, order[:PLAN_PROPS_MAX], room, keep_name=product is not None)
            if text:
                entry = (direction, order[0].lower(), re.sub(r"\s+", " ", text).strip().lower())
                if entry not in shown_list:
                    shown_list.append(entry)
                return text
        return None

    def next_question(self):
        """The suggested next question: two planned properties first, then three, the last question up to five. A
        reply answers only the first property it has a view on and does not say which, so every question leads with
        planned properties that no sent question named yet; properties named before (but not settled) follow at the
        end. Properties that a reply settled are left out. Round 12b: see _next_question_v4."""
        plan = self.question_plan or {}
        left = self.questions_left()
        if PER_PRODUCT_QUESTIONS and plan.get("multi"):          # round 20: an order of several products
            return self._next_product_question(plan["multi"]) if left > 0 else None
        if not plan.get("properties") or left <= 0:
            return None
        if SHAPE_FOLLOWS_REPLY and self.ask_shape != "list":   # round 19: the shopper asked for shorter questions
            return self._next_short_question(plan)
        if QUESTIONS_V4:
            return self._next_question_v4(plan)
        props = [p for p in plan["properties"] if p.lower() not in self.revealed]
        if not props:
            return None
        products = [plan.get("product")] + [p.get("what") for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        sent = []
        for m in self.reg.messages:
            if m.get("kind") == "question":
                text = re.sub(r"\s+", " ", m["text"].lower())
                for name in sorted({str(x).lower() for x in products if x}, key=len, reverse=True):
                    text = text.replace(name, " ")       # the product's own name does not name a property
                sent.append(text)
        named = [p for p in props if any(_names(q, p) for q in sent)]
        fresh = [p for p in props if p not in named]
        if not fresh:
            return None             # every planned property was named already: the model asks on its own
        size = (8 if left == 1 else (3 if not sent else 5)) if QUESTIONS_V3 else (5 if left == 1 else (2 if not sent else 3))
        prods = self.plan.get("products") or [{}]
        first = (prods[0] if isinstance(prods[0], dict) else {}).get("what") or "item"
        what = plan.get("product") or (_short_name(first) if CHECKS_V2 else _trunc(first, 40))
        return "For the %s, what would you like for %s?" % (what, _join_and((fresh + named)[:size]))

    # ------------------------------------------------------------------------------------------------------
    # round 19 (idea 1 stage A): questions that follow the shopper's replies. Races 34-36: a question naming two subjects
    # the shopper listens for fails ("confused" in races 34/36, "one at a time" in race 35) and the same set asked again in
    # another order fails again; the practice world answers the first such subject (0 such replies in 1,053 questions).
    # ------------------------------------------------------------------------------------------------------
    @staticmethod
    def _list_size(text):
        """How many items a question's property list names: in each sentence that ends with a question mark (every
        sentence when none does), from its first "what" or "which" on, the parts split at commas, semicolons, slashes,
        "and" and "or", the largest count; a bulleted or numbered list on lines of their own counts its lines when that
        is more; at least 1."""
        raw = str(text or "")
        parts = re.findall(r"[^.!?\n]*[.!?\n]?", raw.lower())
        asks = [p for p in parts if p.endswith("?")] or [p for p in parts if p.strip()]
        best = 1
        for sent in asks:
            m = re.search(r"\b(?:what|which)\b", sent)
            body = (sent[m.end():] if m else sent).rstrip("?.!\n")
            best = max(best, len([x for x in re.split(r",|;|/|\band\b|\bor\b", body) if x.strip()]))
        return max(best, len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+\S", raw)))

    def _name_spans(self, text, names):
        """The question in lower case with single spaces (line breaks kept, for lists on lines of their own) and the
        product's own name phrase blanked (as in _question_lead), and the spans (start, end, name) of the names among
        `names` it names, in the order they appear: whole words, plural endings aside; for each name its first place that
        is not inside a longer name's."""
        low = re.sub(r"[^\S\n]+", " ", str(text or "").lower())
        products = [str((self.question_plan or {}).get("product") or "")] + [
            str(p.get("what") or "") for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        products += [str(x.get("product") or "") for x in (self.question_plan or {}).get("multi") or []]   # round 20
        for name in sorted({x.strip().lower() for x in products if x and x.strip()}, key=len, reverse=True):
            low = re.sub(r"\bfor (?:the|your|this|that|these|those|my|a|an) " + re.escape(name) +
                         r"(?:e?s)?(?=\s*(?:[,:;?.!]|$))", " ", low)
        found = []
        for n in names:
            key = re.sub(r"\s+", " ", str(n)).strip().lower()
            if key:
                found += [(m.start(), m.start() - m.end(), m.end(), key)
                          for m in re.finditer(r"(?<![a-z0-9])" + re.escape(key) + r"(?:e?s)?(?![a-z0-9])", low)]
        spans = []
        for start, _, end, key in sorted(found):
            if any(s <= start and end <= e for s, e, _ in spans) or any(k == key for _, _, k in spans):
                continue
            spans.append((start, end, key))
        return low, spans

    def _named_props(self, text, names):
        """The names among `names` (lower case) that a question names, in the order they appear (see _name_spans)."""
        return [key for _, _, key in self._name_spans(text, names)[1]]

    def _question_size(self, text):
        """How many properties a question names: the planned ones it names, or the items of its list if more, counted
        with each planned name taken as one item (a name such as "gender or age group" is one property) and the
        product's own name phrase left out."""
        names = self._planned_names()
        low, spans = self._name_spans(text, names)
        for start, end, _ in sorted(spans, reverse=True):
            low = low[:start] + "property" + low[end:]
        return max(len(spans), self._list_size(low))

    def _read_reply_type(self, rec, learned):
        """After a question naming two or more properties whose reply states no requirement (the reply reading listed
        none), one short model call says what kind of reply it is; the kind is kept on the message record and, with
        SHAPE_FOLLOWS_REPLY, an "unclear" reply makes the later questions name two properties and a "one_at_a_time" reply
        one (for the rest of the task; a short question that is not followed either goes down to one). No reading, a
        failed one or any other answer changes nothing. A reply in which the reply reading found a requirement is marked
        "answer" and "stated" without a call (a short question answered that way names no other subject the shopper
        listens for). Review: no reading once no question is left (its label could change nothing); a question of two
        properties that is not followed goes straight down to one."""
        try:
            if learned is True:
                rec["reply_type"], rec["stated"] = "answer", True
                return
            if learned is not False or self.questions_left() <= 0:
                return
            size = self._question_size(rec.get("text"))
            if size < 2:
                return
            content = "MESSAGE TO THE SHOPPER: %s\nSHOPPER'S REPLY: %s" % (_flat(rec.get("text") or ""),
                                                                         _flat(rec.get("reply") or ""))
            if not self._call_ok(content):
                return
            ans = self._second_reading(REPLY_TYPE_PROMPT, content, seconds=REPLY_TYPE_SECONDS,
                                       max_tokens=REPLY_TYPE_MAX_TOKENS)
            kind = ans.get("type") if isinstance(ans, dict) else None
            kind = kind.strip().lower() if isinstance(kind, str) else None
            if kind not in ("answer", "no_preference", "unclear", "one_at_a_time", "other"):
                return
            rec["reply_type"] = kind
            if SHAPE_FOLLOWS_REPLY and kind in ("unclear", "one_at_a_time"):
                new = "single" if (kind == "one_at_a_time" or self.ask_shape != "list" or size <= 2) else "pairs"
                if new != self.ask_shape:
                    self.ask_shape, self.shape_step = new, rec.get("step")
        except Exception:
            pass

    def _next_short_question(self, plan, product=None):
        """Once the shopper asked for shorter questions: one property ("single") or two ("pairs"), the most likely open
        ones in the planner's order, first those of the questions that got such a reply (they name two subjects the
        shopper listens for, one of which may be the hidden need). Never a settled property, one already asked alone,
        the two of a short question answered with no preference (neither is then the need: alone it would have been
        revealed, with another listened subject the reply would not be "no preference") or with a requirement the reply
        reading recorded (the other one is then no subject the shopper listens for), nor a pair already asked.
        Round 20: with `product` (a product index of a multi-product plan) only the questions about that product count."""
        settled = self._settled_props() if product is None else self._settled_props(product)
        allp = [str(p) for p in plan.get("properties") or []]
        props = [p for p in allp if not any(self._settles(p, s) for s in settled)]
        sent, cleared, suspects = set(), set(), set()
        for m in self.reg.questions():
            if product is not None and self._question_product(m.get("text")) != product:
                continue
            named = self._named_props(m.get("text"), allp)
            if not named:
                continue
            size = self._question_size(m.get("text"))
            kind = m.get("reply_type")
            sent.add(frozenset(named))
            if size == 1 or (size == 2 and (kind == "no_preference" or m.get("stated") is True)):
                cleared.update(named)
            if kind in ("unclear", "one_at_a_time"):
                suspects.update(named)
        order = [p for p in props if p.lower() in suspects] + [p for p in props if p.lower() not in suspects]
        avail = [p for p in order if p.lower() not in cleared]
        if not avail:
            return None
        pick = [avail[0]]
        if self.ask_shape == "pairs":
            second = next((p for p in avail[1:] if frozenset((avail[0].lower(), p.lower())) not in sent), None)
            if second is not None:
                pick.append(second)
        if product is None:
            prods = self.plan.get("products") or [{}]
            what = plan.get("product") or _short_name((prods[0] if isinstance(prods[0], dict) else {}).get("what") or "item")
        else:
            what = plan.get("product") or "item"
        return self._fit_question(what, pick, self._message_room(), keep_name=product is not None)

    def _shape_note(self, suggested):
        """The status line's note once the shopper asked for shorter questions."""
        if self.ask_shape == "single":
            text = ("SHORTER QUESTIONS: the shopper's reply at step %s asked for one thing at a time, so from now on ask about "
                    "one property per message, the most likely first" % self.shape_step)
        else:
            text = ("SHORTER QUESTIONS: the shopper did not follow the question at step %s, which named several properties, "
                    "so from now on name at most two properties per message, the most likely first" % self.shape_step)
        return text + ("; the suggested question does this: send it as it is" if suggested else "")

    # ------------------------------------------------------------------------------------------------------
    # round 20 (idea 1 stage B): planned questions for an order of several products. Races 34-36: 98 of 172 tasks
    # with a known hidden need had several products; the top agents asked the need's product first in only 38-62% of
    # runs; a message about two products got "confused" or refused about 90% of the time.
    # ------------------------------------------------------------------------------------------------------
    def _ask_after(self):
        """Opened listings from which the first question is due: ASK_AFTER_OPENED, and for an order of several products
        (PER_PRODUCT_QUESTIONS) about two per product, at most 6, so the plan sees listings of more than one product."""
        n = len(self.plan.get("products") or [])
        if PER_PRODUCT_QUESTIONS and n > 1:
            return min(6, max(ASK_AFTER_OPENED, 2 * n))
        return ASK_AFTER_OPENED

    def _question_due(self, force=False):
        """The first question is due: ASK_AFTER_OPENED opened listings for one product (as before); for several products
        about two opened listings per product (_ask_after), or ASK_AFTER_OPENED once a quarter of the steps is used (review:
        a step mark), or at once when forced (the first cart addition comes before either)."""
        opened, need = len(self.reg.inspected), self._ask_after()
        if opened >= need or not (PER_PRODUCT_QUESTIONS and len(self.plan.get("products") or []) > 1):
            return opened >= need
        return opened >= ASK_AFTER_OPENED and (force or self.step >= max(4, int(round(0.25 * self.max_steps))))

    def _planned_names(self):
        """Every planned property name: the plan's list, or for a multi-product plan every product's list in turn."""
        plan = self.question_plan or {}
        if plan.get("multi"):
            out = []
            for pp in plan["multi"]:
                out += [str(x) for x in pp.get("properties") or [] if str(x) not in out]
            return out
        return [str(p) for p in plan.get("properties") or []]

    def _question_product(self, text):
        """The index of the plan's product a message names. A suggestion the system showed for a product belongs to it
        (review: a property may hold another product's name, as "bulb type" for the lamp of a lamp-and-bulb order); else
        the product phrase that opens or closes the question ("For the X, ..." or "... for the X?") decides when it names
        one product; else the whole text: the longest name of a product it holds as whole words (the request's name for
        it, its short form or the planner's name), else a product's last word (three letters or more). None when no
        product, or two equally, are named."""
        q = re.sub(r"\s+", " ", str(text or "").lower()).strip()
        if q in self.product_shown:
            return self.product_shown[q]
        prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        planned = (self.question_plan or {}).get("multi") or []

        def score(where, i, p):
            what = str(p.get("what") or "").strip()
            names = [what, _short_name(what, 20)] + [str(x.get("product") or "") for x in planned if x.get("index") == i]
            best = max((len(n.strip()) for n in names if n.strip() and _names(where, n)), default=0)
            last = what.lower().split()[-1] if what.split() else ""
            if not best and len(last) >= 3 and _names(where, last):
                best = len(last) - 100      # weaker than any whole name
            return best

        def pick(where):
            hits = sorted(((score(where, i, p), i) for i, p in enumerate(prods)), reverse=True)
            hits = [h for h in hits if h[0]]
            return hits[0][1] if hits and (len(hits) == 1 or hits[0][0] > hits[1][0]) else None
        det = r"(?:the|your|this|that|these|those|my|a|an)"
        for rx in (r"(?:^|[.!?]\s+)(?:for|about) " + det + r" ([^,?:;.!]+?)\s*(?:[,?:;.!]|\s[\u2014\u2013-]\s|\u2014)",
                   r"\bfor " + det + r" ([^,?:;.!]+?)(?:,\s*(?:please|thanks|thank you))?\s*\?$"):
            m = re.search(rx, q)       # the phrase that opens a sentence, then the one that closes the question
            if m:
                i = pick(m.group(1))
                if i is not None:
                    return i
        return pick(q)

    def _plan_product_questions(self, values):
        """One planner call for an order of several products: per product a short name and up to 10 properties (the
        settled ones left out), the products ordered by how likely the shopper holds a wish back about each. The
        planner sees every opened listing with its title and detail fields and tells the products' listings apart
        itself. Any failure leaves no plan: the model then asks on its own, after the ask-early reminder (which comes
        after about two opened listings per product or at the step mark, see _question_due)."""
        prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        lines = ["SHOPPER REQUEST:", self.request, "", "PRODUCTS:"]
        for i, p in enumerate(prods):
            lines.append("%d. %s%s" % (i + 1, _trunc(_flat(p.get("what") or "product"), 80),
                                       (" (shop category: %s)" % _trunc(_flat(p["category"]), 60)) if p.get("category") else ""))
        lines += ["", "KNOWN REQUIREMENTS:"] + self.checklist_lines()
        if self.ask_about:
            lines += ["", "LIKELY UNSTATED WISHES (from a first reading of the request; rank the matching detail fields "
                          "first): " + ", ".join(self.ask_about)]
        lines += ["", "LISTINGS OPENED SO FAR (title: detail fields):"]
        for lid in list(self.reg.inspected)[-12:]:
            rec = self.reg.listings.get(lid) or {}
            facts = rec.get("facts") if isinstance(rec.get("facts"), dict) else {}
            pairs = ["%s: %s" % (re.sub(r"[._\-]+", " ", str(k)).strip().lower(), _trunc(_flat(v), 40))
                     for k, v in facts.items() if not isinstance(v, (dict, list)) and v not in (None, "")][:16]
            dept = self._listing_dept(lid) if SEARCH_V2 else None
            lines.append("- %s%s: %s" % (self.reg.label(lid, 80) or lid, (" (%s)" % _trunc(dept, 40)) if dept else "",
                                         "; ".join(pairs) or "(no detail fields)"))
        content = "\n".join(lines)
        if not self._call_ok(content):
            return
        ans = self._second_reading(QUESTION_PLANNER_MULTI_PROMPT, content)
        entries = ans.get("products") if isinstance(ans, dict) and isinstance(ans.get("products"), list) else []
        self.question_fields = values
        plans, used = [], set()
        for e in entries[:8]:
            i = _as_int(e.get("number")) if isinstance(e, dict) else None
            if i is None or not 1 <= i <= len(prods) or i - 1 in used:
                continue
            used.add(i - 1)
            settled = self._settled_props(i - 1)
            props = []
            for x in (e.get("properties") if isinstance(e.get("properties"), list) else [])[:10]:
                x = _flat(x).strip(" .") if isinstance(x, str) else ""
                if (2 <= len(x) <= 40 and _prop_words(x) and not re.search(_NO_WISH_FIELD, x.lower())
                        and x.lower() not in [y.lower() for y in props] and not any(self._settles(x, s) for s in settled)):
                    props.append(x)
            name = _flat(e.get("name")).strip() if isinstance(e.get("name"), str) else ""
            if props:
                plans.append({"index": i - 1, "product": _short_name(name or prods[i - 1].get("what") or "item"),
                              "properties": props})
        names = [pp["product"].lower() for pp in plans]
        for pp in plans:                   # review: two products the planner names alike keep the request's names
            if names.count(pp["product"].lower()) > 1:
                pp["product"] = _short_name(prods[pp["index"]].get("what") or pp["product"])
        names = [pp["product"].lower() for pp in plans]
        for pp in plans:                   # review 20b: still alike: the product's first stated condition tells them apart
            if names.count(pp["product"].lower()) > 1:
                cond = next((_flat(m) for m in prods[pp["index"]].get("must") or [] if _flat(m)), "")
                if cond:
                    pp["product"] = "%s (%s)" % (pp["product"], _trunc(cond, 30))
        self.question_plan = {"multi": plans}

    def _next_product_question(self, plans):
        """The next question of a multi-product plan: about the product asked least so far (ties: the planner's order),
        whose own next question there is (its list from a different end, as for one product, or the shorter questions
        once the shopper asked for them); one product per message.
        Round 20d (PRODUCT_STAYS_AFTER_FAILURE): a question that got "unclear" or "one at a time" is no turn of its
        product, and when the latest question failed so, its product comes first again (its shorter question next): a
        failed list may hold that product's hidden need. A question of one property gets no such label, so for the
        system's own suggestions the stay ends at the latest with the product's first one-property question (the model's
        own two-property questions can fail too; the message limit bounds that). Only with SHAPE_FOLLOWS_REPLY: without
        the shorter questions the stayed product would get its failed set again (review)."""
        stays = PRODUCT_STAYS_AFTER_FAILURE and SHAPE_FOLLOWS_REPLY
        counts = {pp["index"]: 0 for pp in plans}
        sent = set()
        questions = self.reg.questions()
        for m in questions:
            sent.add(re.sub(r"\s+", " ", str(m.get("text") or "").lower()).strip())
            i = self._question_product(m.get("text"))
            if i in counts and not (stays and m.get("reply_type") in ("unclear", "one_at_a_time")):
                counts[i] += 1
        order = sorted(plans, key=lambda x: (counts[x["index"]], plans.index(x)))
        if stays and questions and questions[-1].get("reply_type") in ("unclear", "one_at_a_time"):
            last = self._question_product(questions[-1].get("text"))
            if last in counts:
                order = [pp for pp in plans if pp["index"] == last] + [pp for pp in order if pp["index"] != last]
        for pp in order:
            q = (self._next_short_question(pp, pp["index"]) if (SHAPE_FOLLOWS_REPLY and self.ask_shape != "list")
                 else self._next_question_v4(pp, product=pp["index"]))
            key = re.sub(r"\s+", " ", str(q or "").lower()).strip()
            if q and key not in sent:          # review: a text already sent is never suggested again
                self.product_shown[key] = pp["index"]
                return q
        return None

    # ------------------------------------------------------------------------------------------------------
    # round 21 (idea 1 stage C): the system sends the planned questions itself where the model is most likely to skip or
    # rewrite them: at an order with questions left, and after a reply that asks for shorter questions.
    # ------------------------------------------------------------------------------------------------------
    def _send_planned_questions(self):
        """The system sends planned questions one by one, each worked out after the replies before it (next_question:
        settled properties drop out, the shape follows the replies, the products rotate), at most SYSTEM_QUESTIONS_MAX,
        while questions are left (the kept messages and a stated question limit count), the mode is explore and the plan
        has one that was never sent. Each goes through execute (the reply reading and the reply-type reading included);
        the model's message gates are not needed for the system's own suggestions (questions_left keeps the kept messages
        and a question limit; a suggestion names one product, detail fields and the shape's number of properties).
        Returns [(question, result text, how)]: how is "sent", "refused" (the shop refused it: no message left) or
        "unread" (the shop took it, but a fault kept its answer from being read)."""
        out = []
        msg = self.roles.get("message") or {}
        if not (SYSTEM_QUESTIONS and QUESTION_PLAN and msg.get("tool") in self.tools and msg.get("text_arg")):
            return out
        pending = None
        try:
            for _ in range(min(self.questions_left(), SYSTEM_QUESTIONS_MAX)):
                if self.finished or self.questions_left() <= 0 or self.current_mode() != "explore":
                    break
                q = self.next_question()
                if not q:
                    break
                key = re.sub(r"\s+", " ", q).strip().lower()
                if any(re.sub(r"\s+", " ", str(m.get("text") or "")).strip().lower() == key for m in self.reg.messages):
                    break
                args = dict(msg.get("fixed") or {})
                args[msg["text_arg"]] = fit_string(q, self.roles.props(msg["tool"]).get(msg["text_arg"]) or {})
                args = self.controller_args(msg["tool"], args)
                if args is None:
                    break
                before = len(self.reg.messages)
                pending = (str(args.get(msg["text_arg"]) or q), self.step, before)
                text = self.execute(msg["tool"], args, "message")
                if len(self.reg.messages) == before:     # not recorded: the shop refused it, nothing more is sent
                    out.append((pending[0], text, "refused"))
                    pending = None
                    break
                out.append((pending[0], text, "sent"))
                pending = None
                self.reg.messages[-1]["by_system"] = True
        except Stop:
            raise
        except Exception:   # a fault never ends the task: what went out is reported, the rest is left to the model
            if pending is not None and self.step != pending[1]:
                if len(self.reg.messages) > pending[2]:      # recorded before the fault (review 21b): its reply is known
                    self.reg.messages[-1]["by_system"] = True
                    out.append((pending[0], str(self.reg.messages[-1].get("reply") or ""), "sent"))
                else:                                         # the shop took it: it counts, its reply is unknown
                    self.reg.messages.append({"step": self.step, "text": pending[0], "reply": None, "kind": "question",
                                              "by_system": True})
                    out.append((pending[0], "", "unread"))
        return out

    @staticmethod
    def _asked_text(sent):
        parts = []
        for q, t, how in sent:
            if how == "refused":
                parts.append("Not delivered (the shop refused the message): \"%s\"\nResult: %s" % (q, t))
            elif how == "unread":
                parts.append("Asked: \"%s\"\nResult: unknown (the shop took the message, but the system could not read "
                             "its answer)" % q)
            else:
                parts.append("Asked: \"%s\"\nResult: %s" % (q, t))
        return "\n".join(parts)

    def _more_allowed(self):
        """The sentence on questions still allowed after the system's questions ('' when none is)."""
        more = self.questions_left()
        return ("%d more question message%s still allowed (see the status line). " % (more, "" if more == 1 else "s")
                if more > 0 else "")

    def _follow_failed_question(self):
        """(b) Right after the latest message, a question, got a reply that shows the shopper did not take a question
        naming several properties ("unclear" or "one at a time": SHAPE_FOLLOWS_REPLY has set the shorter shape), the system
        sends the remaining planned shorter questions itself; the text for the model, or ''."""
        rec = self.reg.messages[-1] if self.reg.messages else {}
        if (not (SYSTEM_QUESTIONS and SHAPE_FOLLOWS_REPLY) or self.ask_shape == "list" or rec.get("kind") != "question"
                or rec.get("reply_type") not in ("unclear", "one_at_a_time")):
            return ""
        sent = self._send_planned_questions()
        if not sent:
            return ""
        more = self._more_allowed()
        return ("\n\nThe shopper did not take a question naming several properties, so the system %s the planned shorter "
                "question%s itself:\n%s%s" % ("tried to send" if any(h == "refused" for _, _, h in sent) else "sent",
                                             "" if len(sent) == 1 else "s", self._asked_text(sent),
                                             ("\n" + more.strip()) if more else ""))

    # ------------------------------------------------------------------------------------------------------
    # round 13: search logic (SEARCH_V2), measured on an exact copy of the practice shop's search
    # ------------------------------------------------------------------------------------------------------
    def _wants_cheapest(self):
        obj = (self.plan.get("objective") or "").strip().lower()
        return re.search(r"cheap|lowest|least|minim", obj) is not None

    def _item_cap(self):
        """The most one item may cost: the budget (per item, or for a one-product order divided by its quantity)."""
        budget = self.plan.get("budget")
        if not _is_num(budget) or budget <= 0:
            return None
        if _per_item_scope(self.plan.get("budget_scope")):
            return budget
        prods = [p for p in self.plan.get("products") or [] if isinstance(p, dict)]
        q = prods[0].get("qty") if len(prods) == 1 else None
        return budget / q if isinstance(q, int) and not isinstance(q, bool) and q > 1 else budget

    def _dept_state(self):
        """The department facts for the current listings (cached until new listings, a new step or a checklist change):
        the department field, the department names seen, and per product its kind, the best department and every
        department whose name holds all the words of the kind."""
        key = (len(self.reg.listings), self.step, len(self.checklist), len(self.plan.get("products") or []))
        if self._dept_cache is not None and self._dept_cache[0] == key:
            return self._dept_cache[1]
        state = {"key": None, "names": {}, "kinds": [], "best": [], "allowed": []}
        reg = self.reg
        prods = [p for p in self.plan.get("products") or [] if isinstance(p, dict)]
        kinds = [_kind_words(p.get("category") or p.get("what") or "") for p in prods]
        state["kinds"] = kinds
        if len(reg.listings) >= 2 and any(kinds):
            # a short field learned as the description (rows without one) may still be the department: long prose is
            # left out by the length and prose tests below
            used = {reg.role.get(r) for r in reg.ROLES if r != "desc"} | {reg.id_key, reg.qty_key}
            best, score = None, None
            for k, st in reg.stats.items():
                if k in used or not st.get("n") or st["str"] < 0.6 * st["n"] or not st["lens"]:
                    continue
                if _median(st["lens"]) > 60 or _median(st["words"]) > 8 or st["prose"] > 0.3 * max(1, st["nonempty"]):
                    continue
                vals = list(st["distinct"])
                match = max((_kind_match(kw, v) for kw in kinds if kw for v in vals), default=(0, 0))
                named = bool(_rx(r"categor|depart|aisle|group|section|collection", k))
                if match[0] == 0 or not (named or match[0] == 3):
                    continue        # a field named like a brand or a shop counts only with a value equal to the kind
                sc = (match[0], named, -len(vals) / max(1, st["n"]))
                if score is None or sc > score:
                    best, score = k, sc
            state["key"] = best
        if state["key"] is not None:
            for rec in reg.listings.values():
                v = (rec.get("raw") or {}).get(state["key"])
                if isinstance(v, str) and v.strip():
                    state["names"].setdefault(frozenset(_kind_words(v)), v.strip())
        for i, kind in enumerate(kinds):
            if i in self.dept_locked:
                pick = self.dept_locked[i]
            else:
                scored = sorted(((_kind_match(kind, v), v) for v in state["names"].values()), reverse=True)
                pick = None
                if scored and scored[0][0][0] > 0 and not (len(scored) > 1 and scored[1][0] == scored[0][0]):
                    pick = scored[0][1]
                    if scored[0][0][0] == 3:
                        self.dept_locked[i] = pick
            state["best"].append(pick)
            exact = bool(kind) and any(set(w) == kind for w in state["names"])
            state["allowed"].append(sorted(v for w, v in state["names"].items() if kind <= set(w)) if exact else [])
        self._dept_cache = (key, state)
        return state

    def _dept_key(self):
        """The rows' department field: a short text field that most listings carry (not the title, description, price,
        stock or id) whose values name the requested kind; a field not named like a category (a brand, a shop) only
        when a value has the very words of the kind."""
        return self._dept_state()["key"] if SEARCH_V2 else None

    def _listing_dept(self, lid):
        key = self._dept_key()
        v = ((self.reg.listings.get(lid) or {}).get("raw") or {}).get(key) if key else None
        return v.strip() if isinstance(v, str) and v.strip() else None

    def department_for(self, i=0):
        """The shop department that product i of the plan names best, among the departments seen in result rows: the
        one whose name has the very words of the requested kind ("Pants & Jeans" for "pants or jeans"), else the only
        one holding every word of it with the fewest extra words; None when there is none or two fit equally. Used for
        the searches; the department rule itself accepts every department holding all the words (_dept_ok)."""
        if not SEARCH_V2:
            return None
        best = self._dept_state()["best"]
        return best[i] if i < len(best) else None

    def _departments(self):
        """Per product, the departments whose names hold every word of its requested kind, once a department with the
        very words of the kind was seen (the request names a shop department); [] when any product has none yet (then no
        department rule at all)."""
        if not SEARCH_V2:
            return []
        allowed = self._dept_state()["allowed"]
        return allowed if allowed and all(allowed) else []

    def _dept_names(self):
        """The department names the rule accepts, for messages."""
        return " / ".join(sorted({d for ds in self._departments() for d in ds}))

    def _dept_ok(self, lid):
        """Whether the listing's department holds every word of a requested kind ("Jeans" lacks "pants" of "pants or
        jeans"; "Ottomans and Benches" holds "ottomans"); None when the rule is not active or the department unknown."""
        st = self._dept_state() if SEARCH_V2 else None
        if not st or not st["allowed"] or not all(st["allowed"]):
            return None
        v = self._listing_dept(lid)
        if v is None:
            return None
        w = _kind_words(v)
        return any(kind and kind <= w for kind in st["kinds"])

    def _filter_role(self):
        """The shop's filter search, read from the tool list once: a tool with a text argument naming a department
        (category, aisle, group, ...), optionally a number argument capping the price, the value of a mode argument that
        selects filtering (the keyword search keeps its own) and an integer page argument. None when the shop has none."""
        if self.filter_cache is not None:
            return self.filter_cache or None
        self.filter_cache = {}
        search = self.roles.get("search") or {}
        for name in self.tools:
            props = self.roles.props(name)
            dept = [k for k, v in props.items() if isinstance(v, dict) and v.get("type") == "string" and not v.get("enum")
                    and _rx(r"depart|categor|aisle|group|section|collection", k)]
            if not dept:
                continue
            cap = [k for k, v in props.items() if isinstance(v, dict) and v.get("type") in ("number", "integer")
                   and _rx(r"cap|max|price|budget|spend|fee|cost", k)
                   and not _rx(r"page|index|offset|count|limit|qty|quantit", k)]
            fixed, ok = {}, True
            for k, v in props.items():
                enum = v.get("enum") if isinstance(v, dict) else None
                if not (isinstance(enum, list) and len(enum) >= 2 and all(isinstance(x, str) for x in enum)):
                    continue
                keep = (search.get("fixed") or {}).get(k) if search.get("tool") == name else None
                pick = [x for x in enum if x != keep and _rx(r"field|filter|aisle|depart|categor|browse|facet", x)]
                if pick:
                    fixed[k] = pick[0]
                elif k in self.roles.required(name):
                    ok = False          # a mode must be chosen and none of its values reads as filtering
            if not ok:
                continue
            page = search.get("page_arg") if search.get("tool") == name else None
            if page is None:
                pages = [k for k, v in props.items() if isinstance(v, dict) and v.get("type") == "integer" and _rx(r"page", k)]
                page = pages[0] if pages else None
            spec = props.get(page) if page else None
            int_page = isinstance(spec, dict) and spec.get("type") == "integer"
            maxp = spec.get("maximum") if int_page and isinstance(spec.get("maximum"), int) else 3
            self.filter_cache = {"tool": name, "dept_arg": dept[0], "cap_arg": cap[0] if cap else None, "fixed": fixed,
                                 "page_arg": page if int_page else None, "pages": max(1, min(maxp, 5))}
            break
        return self.filter_cache or None

    def _result_count(self, core):
        """The number of matches a search result states (its key learned from the first result that names one)."""
        if not isinstance(core, dict):
            return None
        if self.count_key is None:
            cands = [k for k, v in core.items() if isinstance(v, int) and not isinstance(v, bool) and v >= 0
                     and _rx(r"match|found|count|total|hits|number|results", k) and not _rx(r"page|next|continue", k)]
            if len(cands) == 1:
                self.count_key = cands[0]
        v = core.get(self.count_key) if self.count_key else None
        return v if isinstance(v, int) and not isinstance(v, bool) else None

    @staticmethod
    def _has_more(core):
        return isinstance(core, dict) and any(
            _rx(r"next|continue|more|onward|marker|cursor", k) and v not in (None, False, 0, "", [], {}) for k, v in core.items())

    def _note_search(self, name, args, core, found):
        """After a search: page size, number of matches, and for a keyword search the words it proved in each row."""
        self.page_size = max(self.page_size, len(found))
        count = self._result_count(core)
        self.last_search = {"count": count, "found": list(found)}
        search = self.roles.get("search") or {}
        chain_before = self._chain_paging()
        sent = args.get(search.get("page_arg")) if search.get("page_arg") and name == search.get("tool") else None
        if self._int_paging() and isinstance(sent, int) and not isinstance(sent, bool) and sent == 0:
            self.zero_based = True     # round 30: the integer page argument starts at 0
        obs = (self._marker_obs(name, args, core, found)
               if (self._marker_world() or self._int_paging()) and name == search.get("tool") else None)
        if self._chain_paging() and not chain_before:
            self._rechain()             # round 30: chain paging starts now: earlier searches get their page numbers
        if ANY_WORD_SEARCH:   # round 27 (item B): this search's vote on how the shop matches words
            self._vote_words(name, args, core)
        qarg = search.get("query_arg")
        text = args.get(qarg) if qarg and name == search.get("tool") else None
        fr = self._filter_role()
        filtering = bool(fr and fr["tool"] == name and fr["fixed"] and all(args.get(k) == v for k, v in fr["fixed"].items()))
        if not isinstance(text, str) or not text.strip() or filtering:
            return
        words = _shop_words(text)
        page = args.get(search.get("page_arg")) if search.get("page_arg") else None
        if OFFSET_PAGING and isinstance(page, int) and not isinstance(page, bool) and page == 0:
            page = 1                    # round 30: an offset (or a page index) of 0 is the first page
        entry = {"words": frozenset(words), "text": text, "page": page if isinstance(page, int) else 1,
                 "count": count, "rows": len(found), "more": self._has_more(core), "ids": list(found)}
        if obs is not None:   # round 27 (PAGE_MARKERS): with a learned marker key, the page from the marker chain
            obs["log"], entry["qkey"] = entry, obs["qkey"]
            if self.marker_key is not None and self._marker_world():
                entry["page"], entry["more"] = obs["page"] or 1, obs["more"]
            elif self._chain_paging():  # round 30: chain paging: the chain's page (a later page before the key: 0)
                entry["more"] = obs["more"] if self.marker_key is not None else entry["more"]
                entry["page"] = obs["page"] if obs["page"] is not None else (1 if self._first_mark(obs["passed"]) else 0)
        self.query_log.append(entry)
        if ANY_WORD_SEARCH and self.any_word == "any":   # round 27 (item B): only the query words the row itself shows
            for lid in found:
                shown = _value_words((self.reg.listings.get(lid) or {}).get("raw"))
                self.row_words.setdefault(lid, set()).update(words & shown)
            return
        for lid in found:
            self.row_words.setdefault(lid, set()).update(words)

    # -- round 27 (ANY_WORD_SEARCH): does the shop's keyword search need every word, or any? --------------------
    def _vote_words(self, name, args, core):
        """One search's vote. Only first-page keyword searches of the search tool count (a page or marker argument other
        than the first page: none). The count is the reply's one top-level integer that has never been below the number
        of rows a reply showed (learned from the replies, never from key names). B2 (review): a reply counting 0 gives no
        vote and is not kept (a failed or cut search answers with nothing), nor is a search repeated with the same words
        and other arguments; each later search casts at most ONE vote, against the earlier kept search with the same other
        arguments whose words nest with its own and overlap them most (the most recent on a tie): more words and more
        results, or fewer words and fewer results, vote "any"; the other way round "all"; equal counts no vote. So two
        "any" votes come from two different later searches. The rule is re-checked after the vote (_word_rule)."""
        search = self.roles.get("search") or {}
        qarg, pa = search.get("query_arg"), search.get("page_arg")
        if name != search.get("tool") or not isinstance(core, dict) or (pa and args.get(pa) not in (None, 0, 1, "")):
            return
        rows = max((len(v) for v in core.values() if isinstance(v, list)), default=0)
        ints = [k for k, v in core.items() if isinstance(v, int) and not isinstance(v, bool)]
        for k in ints:
            self.word_keys[k] = self.word_keys.get(k, True) and core[k] >= rows
        good = [k for k in ints if self.word_keys[k]]
        text = args.get(qarg) if qarg else None
        words = frozenset(re.findall(r"[a-z0-9]+", text.lower())) if isinstance(text, str) else frozenset()
        if len(good) != 1 or not words:
            return
        count = core[good[0]]
        rest = json.dumps({k: v for k, v in args.items() if k not in (qarg, pa)}, sort_keys=True, ensure_ascii=False)
        if count <= 0 or any(w0 == words and r0 == rest for w0, r0, _ in self.word_seen):
            return                                 # B2: no vote from a 0 reply or a repeated search; neither is kept
        best = None
        for w0, r0, c0 in self.word_seen:          # oldest first: the most recent wins a tie
            if r0 == rest and (w0 < words or words < w0) and (best is None or len(w0 & words) >= len(best[0] & words)):
                best = (w0, c0)
        self.word_seen.append((words, rest, count))
        if best is not None and count != best[1]:
            self.word_votes["any" if (count > best[1]) == (best[0] < words) else "all"] += 1
            self._word_rule()

    def _word_rule(self):
        """"Any" once any >= ANY_MIN_VOTES and any >= ANY_RATIO x all (one vote per search: two different later searches at
        least). B2 (review): it ends only when the "all" votes reach the "any" votes (all >= any), not at the first
        contrary vote; ended is final for the task (back to today's behaviour). Each change rewrites the system prompt's
        search rule once and leaves one note for the status line; the decision also rebuilds the rows' known words once
        (_rebuild_row_words)."""
        a, b = self.word_votes["any"], self.word_votes["all"]
        evidence = ("a search with more words found more listings, or one with fewer words found fewer: %d time%s; the "
                    "other way round: %d time%s" % (a, "" if a == 1 else "s", b, "" if b == 1 else "s"))
        if self.any_word is None and a >= ANY_MIN_VOTES and a >= ANY_RATIO * b:
            self.any_word = "any"
            self.any_word_note = ("search rule: this shop's keyword search matches ANY of its words (%s): search one "
                                  "distinctive word or value at a time; a row need not carry the words you searched"
                                  % evidence)
            self._search_rule_text(True)
            self._rebuild_row_words()
        elif self.any_word == "any" and b >= a:
            self.any_word = "ended"
            self.any_word_note = ("search rule: later searches did not confirm that this shop matches any of the words "
                                  "(%s): read its search as needing every word again" % evidence)
            self._search_rule_text(False)

    def _rebuild_row_words(self):
        """B2 (review): at the "any" decision every row seen so far keeps only the searched words its own values show (the
        searches before it credited every query word to every row they returned, false in an any-word shop), so open-next
        and the ladder's anchor read the rebuilt words. Once only: when the rule ends they stay as they are."""
        for lid in list(self.row_words):
            self.row_words[lid] = set(self.row_words[lid]) & _value_words((self.reg.listings.get(lid) or {}).get("raw"))

    def _search_rule_text(self, any_word):
        """The conversation's system prompt with the any-word search sentences (or back to the all-word ones)."""
        first = self.msgs[0] if self.msgs else None
        if not isinstance(first, dict) or first.get("role") != "system" or not isinstance(first.get("content"), str):
            return
        text = first["content"]
        for old, new in _ANY_WORD_RULES:
            text = text.replace(old, new) if any_word else text.replace(new, old)
        self.msgs[0] = dict(first, content=text)

    # -- round 27 (PAGE_MARKERS): paging by a marker the shop returns -----------------------------------------
    def _page_spec(self):
        """(search role, its page argument, that argument's schema)."""
        search = self.roles.get("search") or {}
        pa = search.get("page_arg")
        spec = self.roles.props(search.get("tool")).get(pa) if pa else None
        return search, pa, (spec if isinstance(spec, dict) else {})

    def _marker_world(self):
        """The search pages with an argument that is not an integer (a marker); integer paging keeps today's code."""
        if not PAGE_MARKERS:
            return False
        search, pa, spec = self._page_spec()
        return bool(pa) and bool(search.get("tool")) and not _type_has(spec, "integer")

    def _int_paging(self):
        """Round 30 (OFFSET_PAGING): the search has an integer page argument (its searches are watched for the chain)."""
        if not (OFFSET_PAGING and PAGE_MARKERS):
            return False
        search, pa, spec = self._page_spec()
        return bool(pa) and bool(search.get("tool")) and _type_has(spec, "integer")

    def _chain_paging(self):
        """Round 30 (OFFSET_PAGING): the integer page argument is paged by the marker chain (the value the reply names),
        not by page numbers: it starts at 0 (schema minimum 0, or a 0 the model or system sent), or a value passed back
        was followed by a reply naming a next value other than that value + 1 (a row offset or a token)."""
        if not self._int_paging():
            return False
        search, pa, spec = self._page_spec()
        return bool(self.zero_based or self.offsets_seen or spec.get("minimum") == 0)

    def _names_page(self, qkey, page):
        """Round 30 (review R1): the latest reply of the query `qkey` named the integer `page` in a top-level field, so
        the system may write that page number (the practice shop always names it: continue_with_key); an offset shop
        names the next offset instead, so no page number is written before chain paging starts. True when OFFSET_PAGING
        is off or the search's page argument is not an integer (today's behaviour)."""
        if not OFFSET_PAGING or not self._int_paging():
            return True
        for o in reversed(self.marker_seen):
            if o["qkey"] == qkey:
                return any(isinstance(v, int) and not isinstance(v, bool) and v == page for v in o["scalars"].values())
        return False

    def _paged_by_chain(self):
        """Round 30: the system's own paging follows the marker chain (a marker argument, or chain paging)."""
        return self._marker_world() or self._chain_paging()

    def _first_mark(self, passed):
        """Round 30: a page argument value that asks for the first page: none, or with chain paging 0 or the schema's
        minimum."""
        if passed in (None, ""):
            return True
        if isinstance(passed, int) and not isinstance(passed, bool) and self._chain_paging():
            search, pa, spec = self._page_spec()
            low = spec.get("minimum") if isinstance(spec.get("minimum"), int) else 0
            return passed <= max(0, low)
        return False

    def _rechain(self):
        """Round 30: chain paging just started: every search so far is read again with the marker key (earlier entries
        get their page numbers), as PAGE_MARKERS does when the key is learned."""
        if self.marker_key is None:
            return
        self.page_marks = {}
        for o in self.marker_seen:
            self._marker_chain(o)
            if o["log"] is not None:
                o["log"]["page"], o["log"]["more"] = (o["page"] if o["page"] is not None
                                                      else (1 if self._first_mark(o["passed"]) else 0)), o["more"]

    def _marker_obs(self, name, args, core, found):
        """One search of a marker-paged shop: its query key (the arguments besides the page argument), the marker it
        passed, the reply's top-level values and its rows. The marker key is learned from these (_learn_marker_key);
        once it is known, the search gets its page number and whether more pages follow (_marker_chain)."""
        search, pa, spec = self._page_spec()
        rest = {k: v for k, v in args.items() if k != pa}
        scalars = {k: v for k, v in core.items() if v is None or (isinstance(v, (str, int, float)) and not isinstance(v, bool))} \
            if isinstance(core, dict) else {}
        obs = {"tool": name, "qkey": name + json.dumps(rest, sort_keys=True, ensure_ascii=False), "args": rest,
               "passed": args.get(pa), "scalars": scalars, "rows": len(found), "page": None, "more": False, "log": None}
        self.marker_seen.append(obs)
        if self.marker_key is not None:
            self._marker_chain(obs)
            self._note_offset(obs)
            return obs
        key = self._learn_marker_key()
        if key is not None:   # every search so far, read again with the key (earlier entries get their page numbers)
            self.marker_key, self.page_marks = key, {}
            for o in self.marker_seen:
                self._marker_chain(o)
                self._note_offset(o)
                if o["log"] is not None and self._marker_world():
                    o["log"]["page"], o["log"]["more"] = o["page"] or 1, o["more"]
            if self._chain_paging():
                self._rechain()        # round 30: integer chain paging: earlier entries get their chain page numbers
        return obs

    def _note_offset(self, obs):
        """Round 30 (OFFSET_PAGING): an integer value passed back for the same query (the chain gave it a page) whose
        reply names a next integer value other than it + 1: the argument is not a page number."""
        if not self._int_paging() or self.offsets_seen:
            return
        passed, nxt = obs["passed"], obs["scalars"].get(self.marker_key) if self.marker_key else None
        if (obs["page"] is not None and obs["page"] >= 2 and isinstance(passed, int) and not isinstance(passed, bool)
                and isinstance(nxt, int) and not isinstance(nxt, bool) and nxt != passed + 1):
            before = self._chain_paging()
            self.offsets_seen = True
            if not before:
                self._rechain()

    def _learn_marker_key(self):
        """The reply key carrying the next page's marker: a top-level value of the page argument's type that the model (or
        the system) passed back for the same query, after which the reply named another value or none; never a key that
        names a value on a page without rows. Exactly one such key, else None (no system paging: today's behaviour)."""
        search, pa, spec = self._page_spec()
        kinds = (str,) * _type_has(spec, "string") + (int, float) * _type_has(spec, "number") + (int,) * _type_has(spec, "integer")
        kinds = kinds or (str, int)
        keys = []
        for o in self.marker_seen:
            keys += [k for k in o["scalars"] if k not in keys]
        good = []
        for k in keys:
            vals = [o["scalars"][k] for o in self.marker_seen if o["scalars"].get(k) is not None]
            if not vals or not all(isinstance(v, kinds) and not isinstance(v, bool) for v in vals):
                continue
            if any(not o["rows"] and o["scalars"].get(k) not in (None, "") for o in self.marker_seen):
                continue
            last, moved = {}, False
            for o in self.marker_seen:
                prev = last.get(o["qkey"])
                if (o["passed"] not in (None, "") and prev is not None and prev.get(k) is not None
                        and _same(prev.get(k), o["passed"]) and not _same(o["scalars"].get(k), o["passed"])):
                    moved = True
                last[o["qkey"]] = o["scalars"]
            if moved:
                good.append(k)
        return good[0] if len(good) == 1 else None

    def _marker_chain(self, obs):
        """With the marker key known: a search without a marker is page 1; one passing the marker its query's latest
        page returned is the next page; any other marker gives no page number (no system paging from it)."""
        prev = self.page_marks.get(obs["qkey"])
        passed = obs["passed"]
        if passed in (None, "") or (self._chain_paging() and self._first_mark(passed)):
            page = 1
        elif prev and prev["page"] and prev["marker"] not in (None, "") and _same(prev["marker"], passed):
            page = prev["page"] + 1
        else:
            page = None
        mark = obs["scalars"].get(self.marker_key)
        obs["page"], obs["more"] = page, mark not in (None, "")
        self.page_marks[obs["qkey"]] = {"page": page, "marker": mark, "tool": obs["tool"], "args": obs["args"]}

    def _marker_args(self, qkey, page):
        """Arguments for page `page` of the query `qkey`: its latest call's arguments with the marker that call returned,
        only when that call was page `page` - 1 and named a marker; None otherwise."""
        search, pa, spec = self._page_spec()
        mark = self.page_marks.get(qkey) if (self.marker_key is not None and qkey) else None
        if not mark or not pa or page < 2 or mark["page"] != page - 1 or mark["marker"] in (None, ""):
            return None
        args = dict(mark["args"])
        args[pa] = mark["marker"]
        return self.controller_args(mark["tool"], args)

    def _note_detail(self, name, core):
        """After opening one listing: whether this tool shows details (a nested field dict; once seen, it stays)."""
        if _is_empty(core):
            return
        nested = any(isinstance(v, dict) and len(v) >= 1 for d in _iter_dicts(core) for v in d.values())
        self.detail_tools[name] = self.detail_tools.get(name, False) or nested

    def _detail_redirect(self, name, args):
        """(tool, args) to open the same listing with another opening tool, when this one proved it shows no details:
        a tool proven to show details, else (once per tool) one not tried yet, which the call then tests. Only for a
        listing id; the other tool must be a detail or unmapped tool taking one id."""
        if self.detail_tools.get(name) is not False:
            return None
        id_arg = self._single_id_arg(name)
        lid = args.get(id_arg) if id_arg else None
        if not (isinstance(lid, str) and _idish(lid)):
            return None
        def opener(t):           # reads like opening a listing, and not like writing to someone
            text = "%s %s" % (t, (self.tools.get(t) or {}).get("description") or "")
            return (_rx(r"detail|sheet|spec|propert|attribut|feature|listing|article|item|product|view|open|info",
                        text) and not _rx(r"messag|note|customer|shopper|buyer|chat|reply|tell|contact|remark|review", text))
        tried = [t for t, shows in self.detail_tools.items() if shows] + [
            t for t in self.tools if t not in self.detail_tools and self.roles.classify(t, {}) in ("detail", "other")
            and opener(t)]
        for other in tried:
            oid = self._single_id_arg(other) if other != name and other in self.tools else None
            new = self.controller_args(other, {oid: lid}) if oid else None
            if new is not None:
                return other, new
        return None

    def _needs(self):
        """(line, words) of every active condition of the requirement list (stated, replies, notes)."""
        out = []
        for it in self.checklist:
            if it.get("active") and it.get("kind") == "must":
                t = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
                w = _need_words(t.split(":", 1)[1] if ":" in t else t)
                if w:
                    out.append((t, w))
        return out

    def _known_words(self, lid, opened=False):
        """Words known to be in a listing: those of every keyword search that showed it, its title and description, and
        (opened) its details."""
        rec = self.reg.listings.get(lid) or {}
        text = " ".join(str(rec.get(k) or "") for k in ("title", "desc"))
        if opened:
            text += " " + _flat(rec.get("facts") or "")
        return set(self.row_words.get(lid) or ()) | _shop_words(text)

    def _shows_need(self, lid, line, words):
        """An opened listing shows a condition: a detail field whose key names the condition's property holds every
        word of its value ("style: military" needs a style field saying military; the title alone does not count); a
        condition without a property name, by the listing's words anywhere."""
        rec = self.reg.listings.get(lid) or {}
        prop = line.split(":", 1)[0].strip() if ":" in line else ""
        if not prop:
            return words <= self._known_words(lid, opened=True)
        pw = _prop_words(prop)
        facts = rec.get("facts") if isinstance(rec.get("facts"), dict) else {}
        vals = [v for k, v in facts.items() if pw and pw <= _prop_words(re.sub(r"[._\-]+", " ", str(k)))]
        return any(words <= _shop_words(_flat(v)) for v in vals)

    def _anchor_price(self, needs):
        """The lowest price of an opened listing (in stock, in the named department) that shows every condition in its
        details (see _shows_need): cheaper listings could undercut it, dearer ones cannot."""
        best = None
        kinds = self._kind_filter()   # round 27 (C2, CF6): an any-word shop's rows need not be the product
        for lid in self.reg.inspected:
            rec = self.reg.listings.get(lid) or {}
            p = rec.get("price")
            if not _is_num(p) or rec.get("stock") is False or self._dept_ok(lid) is False:
                continue
            if kinds and not kinds & _value_words(rec.get("raw")):
                continue
            if all(self._shows_need(lid, t, w) for t, w in needs) and (best is None or p < best):
                best = p
        return best

    def _open_next(self, limit=OPEN_SUGGEST, below=None, require_all=False):
        """Listings worth opening next: not opened, not in the cart, not known sold out, within the item's price cap and
        in the department the request names (when known); those known to match the most conditions first. When the
        cheapest is wanted: cheapest first, and the listings cheaper than the cheapest opened one that shows every
        condition come before the rest (any of them could undercut it); else in the order they were seen. Returns
        (id, conditions known, price, order seen)."""
        needs = self._needs()
        cap = self._item_cap()
        kinds = self._kind_filter()   # round 27 (B3): an any-word shop's rows need not be the product
        cands = []
        for order, (lid, rec) in enumerate(self.reg.listings.items()):
            if lid in self.reg.inspected or lid in self.reg.cart or rec.get("stock") is False:
                continue
            price = rec.get("price")
            if cap is not None and _is_num(price) and price > cap:
                continue
            if self._dept_ok(lid) is False or (kinds and not kinds & _value_words(rec.get("raw"))):
                continue
            kw = self._known_words(lid)
            k = sum(1 for _, w in needs if w <= kw)
            if require_all and k < len(needs):
                continue
            if below is not None and not (_is_num(price) and price < below):
                continue
            cands.append((lid, k, price if _is_num(price) else float("inf"), order))
        if self._wants_cheapest():
            anchor = self._anchor_price(needs) if below is None else None
            if anchor is not None:
                cands.sort(key=lambda c: (c[2] >= anchor, -c[1], c[2]))
            else:
                cands.sort(key=lambda c: (-c[1], c[2]))
        else:
            cands.sort(key=lambda c: (-c[1], c[3]))
        return cands[:limit]

    def _product_word(self, p):
        """The word for a product in searches: the last word of the requested kind (of its first alternative when the
        kind offers two, "pants or jeans" -> pants)."""
        kind = str(p.get("category") or p.get("what") or "").lower()
        first = re.split(r"\bor\b", kind)[0]
        ws = [w for w in re.findall(r"[a-z0-9]+", first) if len(w) >= 2 and not re.fullmatch(_JOIN_RX, w)]
        return ws[-1] if ws else ""

    def _search_plan(self):
        """The keyword searches worth running, in order, per product: one with the first word of every condition and the
        product word (two or more conditions), one per condition (up to two of its words and the product word), then the
        product word alone."""
        out = []
        prods = [p for p in self.plan.get("products") or [] if isinstance(p, dict)]
        for i, p in enumerate(prods):
            pw = self._product_word(p)
            if not pw:
                continue
            mine = []
            for it in self.checklist:
                if it.get("active") and it.get("kind") == "must" and it.get("product") in (None, i):
                    t = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
                    v = t.split(":", 1)[1] if ":" in t else t
                    ws = []
                    for w in re.findall(r"[a-z0-9]+", v.lower()):
                        if len(w) >= 2 and not re.fullmatch(_FILLER_RX, w) and w not in ws and _sing(w) != _sing(pw):
                            ws.append(w)
                    if ws:
                        mine.append(ws)
            if len(mine) >= 2:
                out.append(" ".join([ws[0] for ws in mine[:3]] + [pw]))
            for ws in mine:
                out.append(" ".join(ws[:2] + [pw]))
            out.append(pw)
        seen, uniq = set(), []
        for q in out:
            key = frozenset(_shop_words(q))
            if key and key not in seen:
                seen.add(key)
                uniq.append(q)
        return uniq

    def _product_words(self, p):
        """Round 27 (B2, review): the product's words for an any-word shop's system pages: the product word of its name
        and of its category (the setup and requirement readings), singular; empty when neither gives one."""
        return {_sing(w) for w in (self._product_word({"what": p.get(k)}) for k in ("what", "category") if p.get(k)) if w}

    def _kind_filter(self):
        """Round 27 (B3, re-review): while "any" holds, the product words of the plan's products (_product_words); a row
        whose own values show none of them is not the product. Empty (no filter) otherwise or without a product word."""
        if not (ANY_WORD_SEARCH and self.any_word == "any"):
            return set()
        return set().union(*[self._product_words(p) for p in self.plan.get("products") or [] if isinstance(p, dict)])

    def _single_word_plan(self):
        """Round 27 (B2, review): an any-word shop's searches worth running, one word each, per product: the value words of
        each stated requirement (the first two, as the search plan takes them), then the product word. A word already
        searched alone is skipped by _suggest_search; with none left it suggests nothing new."""
        out = []
        prods = [p for p in self.plan.get("products") or [] if isinstance(p, dict)]
        for i, p in enumerate(prods):
            pw = self._product_word(p)
            if not pw:
                continue
            for it in self.checklist:
                if it.get("active") and it.get("kind") == "must" and it.get("product") in (None, i):
                    t = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
                    v = t.split(":", 1)[1] if ":" in t else t
                    ws = []
                    for w in re.findall(r"[a-z0-9]+", v.lower()):
                        if len(w) >= 2 and not re.fullmatch(_FILLER_RX, w) and w not in ws and _sing(w) != _sing(pw):
                            ws.append(w)
                    out.extend(ws[:2])
            out.append(pw)
        seen, uniq = set(), []
        for q in out:
            key = frozenset(_shop_words(q))
            if key and key not in seen:
                seen.add(key)
                uniq.append(q)
        return uniq

    def _keyword_args(self, search, text, page=1):
        args = dict(search.get("fixed") or {})
        spec = self.roles.props(search["tool"]).get(search["query_arg"]) or {}
        hi = spec.get("maxLength") if isinstance(spec.get("maxLength"), int) else None
        args[search["query_arg"]] = text[:hi] if hi else text
        if page > 1 and search.get("page_arg"):
            args[search["page_arg"]] = page
        return self.controller_args(search["tool"], args)

    def _suggest_search(self):
        """The next search worth running, as (tool, args), or None: the planned keyword searches in order (a search that
        matched nothing is followed by the same words without the first one; further pages while a search has more
        rows in the named department), then, when any fitting item will do, one page of the department the request
        names within the item's price cap."""
        search = self.roles.get("search") or {}
        if not search.get("tool") or not search.get("query_arg"):
            return None
        spec = self.roles.props(search["tool"]).get(search.get("page_arg")) or {} if search.get("page_arg") else {}
        int_page = spec.get("type") == "integer"
        marker = not int_page and self.marker_key is not None and self._marker_world()   # round 27 (PAGE_MARKERS)
        if int_page and self._chain_paging():   # round 30 (OFFSET_PAGING): pages follow the chain, never page numbers
            int_page, marker = False, self.marker_key is not None
        maxp = spec.get("maximum") if int_page and isinstance(spec.get("maximum"), int) else 3
        ran = {}
        for q in self.query_log:
            ran.setdefault(q["words"], []).append(q)
        # round 27 (B2, review): an any-word shop gets single-word searches only (more words widen its results)
        plan = self._single_word_plan() if ANY_WORD_SEARCH and self.any_word == "any" else self._search_plan()
        if ANY_WORD_SEARCH and self.any_word == "any":   # B3 (re-review): every plan word alone before any next page
            for text in plan:
                args = None if ran.get(frozenset(_shop_words(text))) else self._keyword_args(search, text, 1)
                if args is not None and search["tool"] + _dump(args) not in self.search_seen:
                    return search["tool"], args
        i = 0
        while i < len(plan) and i < 40:
            text = plan[i]
            done = ran.get(frozenset(_shop_words(text)))
            if not done:
                args = self._keyword_args(search, text, 1)
                if args is not None and search["tool"] + _dump(args) not in self.search_seen:
                    return search["tool"], args
            else:
                first = [q for q in done if q["page"] == 1]
                last = max(done, key=lambda q: q["page"])
                if first and not first[-1]["rows"] and len(text.split()) > 1:
                    plan.insert(i + 1, " ".join(text.split()[1:]))    # nothing matched: the same without its first word
                elif (last["more"] and (int_page or marker) and last["page"] < maxp
                      and (not self._departments() or any(self._dept_ok(x) for x in last["ids"]))):
                    args = (((self._keyword_args(search, text, last["page"] + 1)
                              if self._names_page(last.get("qkey"), last["page"] + 1) else None)   # review 30 R1
                             if int_page else self._marker_args(last.get("qkey"), last["page"] + 1)))   # round 27: its marker
                    if args is not None and search["tool"] + _dump(args) not in self.search_seen:
                        return search["tool"], args
            i += 1
        fr, d = self._filter_role(), self.department_for(0)
        if (not self._wants_cheapest() and fr and d
                and len([p for p in self.plan.get("products") or [] if isinstance(p, dict)]) == 1):
            args = dict(fr["fixed"])
            args[fr["dept_arg"]] = d
            cap = self._item_cap()
            if fr.get("cap_arg") and cap is not None:
                integer = (self.roles.props(fr["tool"]).get(fr["cap_arg"]) or {}).get("type") == "integer"
                args[fr["cap_arg"]] = int(cap) if integer else cap
            args = self.controller_args(fr["tool"], args)
            if args is not None and fr["tool"] + _dump(args) not in self.search_seen:
                return fr["tool"], args
        return None

    def _best_known_price(self):
        """The lowest price of a listing (in stock, within the item's cap, not in another department) known to match every
        condition: from the searches and its own title and description, or once opened from its details (_shows_need)."""
        needs = self._needs()
        if not needs:
            return None
        cap = self._item_cap()
        kinds = self._kind_filter()   # round 27 (B3): an any-word shop's rows need not be the product
        best = None
        for lid, rec in self.reg.listings.items():
            p = rec.get("price")
            if not _is_num(p) or rec.get("stock") is False or (cap is not None and p > cap) or self._dept_ok(lid) is False:
                continue
            if kinds and not kinds & _value_words(rec.get("raw")):
                continue
            if lid in self.reg.inspected:
                ok = all(self._shows_need(lid, t, w) for t, w in needs)
            else:
                kw = self._known_words(lid)
                ok = all(w <= kw for _, w in needs)
            if ok and (best is None or p < best):
                best = p
        return best

    def _ladder_room(self):
        return (not self.finished and self.current_mode() == "explore"
                and self.steps_left() - self.order_reserve() >= 8 and self.time_left() > 100)

    def _condition_count(self):
        """Listings the shop matched for the most specific keyword search that held the words of a condition: the one
        covering the most conditions, the smallest count among those (None when no such search ran).
        Round 27 (B2, review): in an any-word shop a search of several words counts every listing that carries any of
        them, so only single-word searches count there: a condition's count is the smallest among the single-word
        searches of its words, and the result the smallest such count (None when none ran: no early stop)."""
        needs = self._needs()
        if ANY_WORD_SEARCH and self.any_word == "any":
            singles = [q["count"] for _, w in needs for q in self.query_log if q.get("page") == 1
                       and isinstance(q.get("count"), int) and len(q["words"]) == 1 and q["words"] <= w]
            return min(singles) if singles else None
        best = None
        for q in self.query_log:
            if q.get("page") != 1 or not isinstance(q.get("count"), int):
                continue
            covered = sum(1 for _, w in needs if w <= q["words"])
            if covered and (best is None or (covered, -q["count"]) > (best[0], -best[1])):
                best = (covered, q["count"])
        return best[1] if best else None

    def _maybe_ladder(self):
        """When the cheapest fitting item is wanted and the request names a shop department, the system lists once the
        department's cheapest listings that undercut the best match found so far (the item's price cap when none is
        known): one filter search at the price cap counts the department; when the keyword searches show the
        requirements so rare that its cheapest listings hold less than one match on average, it stops there; otherwise
        it halves the price range (at most five more probes) to the largest cap with no more listings under it than the
        shop's pages show, then reads those pages. It starts once a match is known or three keyword searches ran, with
        LADDER_SPARE steps free besides the checkout. Returns the text for the model ("" when it does not run)."""
        if (not SEARCH_V2 or self.ladder_done or not self._wants_cheapest() or self.current_mode() != "explore"
                or len([p for p in self.plan.get("products") or [] if isinstance(p, dict)]) != 1):
            return ""
        d, fr, cap = self.department_for(0), self._filter_role(), self._item_cap()
        if not d or not fr or not fr.get("cap_arg") or cap is None or self.page_size < 1 or self.count_key is None:
            return ""
        known = self._best_known_price()
        if known is None and sum(1 for q in self.query_log if q.get("page") == 1) < 3:
            return ""                          # the keyword searches first find a match to undercut
        if self.steps_left() - self.order_reserve() < LADDER_SPARE or self.time_left() < 120:
            return ""
        self.ladder_done = True
        integer = (self.roles.props(fr["tool"]).get(fr["cap_arg"]) or {}).get("type") == "integer"
        as_cap = (lambda c: int(c)) if integer else (lambda c: round(c, 2))
        visible = self.page_size * fr["pages"]
        notes, start = [], self.step
        why = ("cheaper than the best match found so far (%s)" % _fmt_num(known)) if known is not None else "within the price cap"

        fchain = bool(fr.get("page_arg") and fr["tool"] == (self.roles.get("search") or {}).get("tool")
                      and self._chain_paging())   # round 30 (OFFSET_PAGING): the filter search pages by the chain

        def probe(c, page=1):
            if not self._ladder_room():
                return None, 0
            args = dict(fr["fixed"])
            args[fr["dept_arg"]] = d
            args[fr["cap_arg"]] = c
            if page > 1 and fr.get("page_arg") and not fchain:
                args[fr["page_arg"]] = page
            args = self.controller_args(fr["tool"], args)
            if (args is not None and page > 1 and fr.get("page_arg") and not fchain
                    and fr["tool"] == (self.roles.get("search") or {}).get("tool") and not self._names_page(
                        fr["tool"] + json.dumps({k: v for k, v in args.items() if k != fr["page_arg"]}, sort_keys=True,
                                                ensure_ascii=False), page)):
                return None, 0                 # review 30 R1: the shop did not name this page (search tool only)
            if args is not None and page > 1 and (not fr.get("page_arg") or fchain):   # round 27: the page's marker
                args = self._marker_args(fr["tool"] + json.dumps(args, sort_keys=True, ensure_ascii=False), page)
            if args is None:
                return None, 0
            self.last_search = {}
            text = self.execute(fr["tool"], args, "search")
            notes.extend(ln for ln in text.split("\n") if ln.startswith(("SHOPPER NOTE", "CHECKOUT REFUSED")))
            ls = self.last_search or {}
            return ls.get("count"), len(ls.get("found") or [])

        def done(text):
            used = self.step - start
            return (text % ("%d step%s" % (used, "" if used == 1 else "s"))) + ("\n" + "\n".join(notes) if notes else "")

        total, rows = probe(as_cap(cap))
        if total is None or total < rows:      # no usable count: the filter did not answer as expected
            return done("SYSTEM SEARCH: the shop's price filter on the department \"%s\" gave no usable count (%%s); "
                        "search on with keywords." % d)
        top = min(cap, known) if known is not None else cap
        hi = as_cap(top - (1 if integer else 0.01)) if known is not None else as_cap(top)
        chosen, n = None, None
        if total <= visible and known is None:
            chosen, n = as_cap(cap), total
        else:
            cond = self._condition_count()
            if total > visible and cond is not None and visible * cond / max(1, total) < 1.0:
                return done("SYSTEM SEARCH: the department \"%s\" has %d listings within the price cap and the requirements "
                            "are rare among them (keyword searches matched %d), so its cheapest listings are unlikely to fit "
                            "(%%s): keyword searches with the requirements' words are the way to find a cheaper match."
                            % (d, total, cond))
            lo = 0.0
            m, _ = probe(hi) if hi < as_cap(cap) else (total, rows)
            if m is not None and m <= visible:
                chosen, n = hi, m
            elif m is not None:
                hi_c = float(hi)
                for _ in range(5):
                    mid = as_cap((lo + hi_c) / 2.0)
                    if mid <= lo or mid >= hi_c:
                        break
                    m, _ = probe(mid)
                    if m is None:
                        break
                    if m <= visible:
                        lo, chosen, n = float(mid), mid, m
                        if m >= 0.6 * visible:
                            break
                    else:
                        hi_c = float(mid)
            if chosen is None:
                return done("SYSTEM SEARCH: the shop's price filter on the department \"%s\" did not narrow the listings "
                            "%s (%%s); search on with keywords." % (d, why))
        if n == 0:
            if CHEAPEST_V2 and float(chosen) < float(hi):   # round 14: the narrowing stopped below the price it aimed at
                return done("SYSTEM SEARCH: no listing of the department \"%s\" is priced up to %s (%%s); listings priced "
                            "above %s and %s were not read: the shop holds more of them than its pages show." % (
                                d, _fmt_num(chosen), _fmt_num(chosen),
                                ("below %s" % _fmt_num(known)) if known is not None else ("up to %s" % _fmt_num(cap))))
            return done("SYSTEM SEARCH: no listing of the department \"%s\" is %s (%%s)." % (d, why))
        if fr.get("page_arg") or (self.marker_key is not None and self._marker_world()
                                  and fr["tool"] == (self.roles.get("search") or {}).get("tool")):
            for page in range(2, fr["pages"] + 1):
                if n <= self.page_size * (page - 1) or probe(chosen, page)[0] is None:
                    break
        listed = sorted((rec["price"], lid) for lid, rec in self.reg.listings.items()
                        if _is_num(rec.get("price")) and rec["price"] <= chosen
                        and self._listing_dept(lid) and _kind_words(self._listing_dept(lid)) == _kind_words(d))
        whole = len(listed) >= n
        gap = ""
        if CHEAPEST_V2 and float(chosen) < float(hi):   # round 14: the narrowing stopped below the price it aimed at
            gap = ". Listings priced above %s and %s were not listed: the shop holds more of them than its pages show" % (
                _fmt_num(chosen), ("below %s" % _fmt_num(known)) if known is not None else ("up to %s" % _fmt_num(cap)))
        lines = [done("SYSTEM SEARCH: the department \"%s\"'s listings up to %s (%s), cheapest first (%%s): %s%s" % (
            d, _fmt_num(chosen), why, ("all %d" % n) if whole else
            ("%d of the %d under that price; the rest were not read and may be cheaper" % (len(listed), n)), gap))]
        notes_text = lines[0].split("\n", 1)
        lines = [notes_text[0]]
        for p, lid in listed[:visible]:
            rec = self.reg.listings[lid]
            lines.append("- %s | %s | %s%s" % (lid, _trunc(_flat(rec.get("title") or ""), 90), _fmt_num(p),
                                               " | sold out" if rec.get("stock") is False else ""))
        lines.append("Open those that may fit, cheapest first, with the tool that shows details: a cheaper fitting listing "
                     "beats any dearer one.")
        return "\n".join(lines + ([notes_text[1]] if len(notes_text) > 1 else []))

    def _system_searches(self):
        """Rounds 13-14: the searches the system runs itself after a turn, as one text for the model: the department's
        price ladder, then the keyword search's further pages ("" when neither runs)."""
        ladder = self._maybe_ladder() if SEARCH_V2 else ""
        pages = self._maybe_keyword_pages() if SEARCH_V2 else ""
        return "\n\n".join(t for t in (ladder, pages) if t)

    def _maybe_keyword_pages(self):
        """Round 14: when the cheapest fitting item is wanted, the system reads once the further pages (at most two) of
        the most specific keyword search that held the requirements' words and the product's word, so the cheapest
        listings carrying them are known before the first order and a sold-out pick has its fallback at hand. It runs
        after the price ladder; when the shop has no price filter, once a match is known; and in any case once three
        keyword searches ran; with PAGES_SPARE steps free besides the checkout. Returns the text for the model ("" when
        it does not run)."""
        prods = [p for p in self.plan.get("products") or [] if isinstance(p, dict)]
        if (not (SEARCH_V2 and CHEAPEST_V2) or self.pages_done or self.finished or not self._wants_cheapest()
                or self.current_mode() != "explore" or len(prods) != 1):
            return ""
        search = self.roles.get("search") or {}
        if not search.get("tool") or not search.get("query_arg") or not search.get("page_arg"):
            return ""
        spec = self.roles.props(search["tool"]).get(search["page_arg"]) or {}
        marker = self.marker_key is not None and self._marker_world()   # round 27 (PAGE_MARKERS)
        chain = spec.get("type") == "integer" and self._chain_paging()   # round 30 (OFFSET_PAGING)
        if chain and self.marker_key is None:
            return ""                          # round 30: the shop's next value is not learned yet: no system paging
        if spec.get("type") != "integer" and not marker:
            return ""                          # token paging: the next page needs the last result's token
        maxp = min(3, spec.get("maximum") if isinstance(spec.get("maximum"), int) else 3)
        needs = self._needs()
        pw = _sing(self._product_word(prods[0]))
        if not needs or not pw:
            return ""
        firsts = sum(1 for q in self.query_log if q.get("page") == 1)
        fr = self._filter_role()
        if not self.ladder_done and firsts < 3 and (
                (fr and fr.get("cap_arg")) or self._best_known_price() is None):
            return ""                          # the ladder first: these rows must not lower the price it starts from
        best = None
        if ANY_WORD_SEARCH and self.any_word == "any":   # round 27 (item B): more words widen an any-word search, so the
            for q in self.query_log:                     # single-word search naming a requirement value, fewest results
                if (q.get("page") == 1 and isinstance(q.get("count"), int) and q.get("rows") and len(q["words"]) == 1
                        and any(q["words"] <= w for _, w in needs) and (best is None or q["count"] < best[1]["count"])):
                    best = (1, q)
        for q in (self.query_log if best is None else ()):
            if (q.get("page") != 1 or not isinstance(q.get("count"), int) or not q.get("rows")
                    or pw not in q["words"]):
                continue
            covered = sum(1 for _, w in needs if w <= q["words"])
            if covered and (best is None or (covered, -q["count"]) > (best[0], -best[1]["count"])):
                best = (covered, q)
        if best is None:
            return ""
        q = best[1]
        size = q["rows"] if q.get("more") else self.page_size     # a first page with more after it is a full page
        read = {e["page"]: e for e in self.query_log if e["words"] == q["words"]}
        todo = [p for p in range(2, maxp + 1) if p not in read and q["count"] > size * (p - 1)]
        if (not todo or size < 1 or self.steps_left() - self.order_reserve() < PAGES_SPARE
                or self.time_left() < 120):
            return ""
        start, notes, got, pages = self.step, [], [], []
        for p in todo:
            prev = read.get(p - 1)
            if prev is None or not prev.get("more") or (self._departments()
                                                         and not any(self._dept_ok(x) for x in prev["ids"])):
                break                          # no further page, or the last one left the department
            if not self._ladder_room() or self.finished:
                break
            args = (self._marker_args(prev.get("qkey"), p) if (marker and spec.get("type") != "integer") or chain
                    else (self._keyword_args(search, q["text"], p) if self._names_page(prev.get("qkey"), p)
                          else None))   # round 27: the marker of the page before; review 30 R1: a page the shop named
            if args is None or search["tool"] + _dump(args) in self.search_seen:
                break
            self.pages_done = True             # spent only by a page actually read
            text = self.execute(search["tool"], args, "search")
            notes.extend(ln for ln in text.split("\n") if ln.startswith(("SHOPPER NOTE", "CHECKOUT REFUSED")))
            entry = self.query_log[-1] if self.query_log else None
            if entry is None or entry["words"] != q["words"] or entry["page"] != p:
                break
            read[p] = entry
            pages.append(p)
            got.extend(entry["ids"])
        used = self.step - start
        if not pages:
            return ""
        cap = self._item_cap()
        # round 27 (B2, review): an any-word search's rows need not name the product: list those whose own values do
        kinds = self._product_words(prods[0]) if ANY_WORD_SEARCH and self.any_word == "any" else set()
        rows = []
        for lid in dict.fromkeys(got):
            rec = self.reg.listings.get(lid) or {}
            price = rec.get("price")
            if (rec.get("stock") is False or self._dept_ok(lid) is False or not _is_num(price)
                    or (cap is not None and price > cap)):
                continue
            if kinds and not kinds & _value_words(rec.get("raw")):
                continue
            rows.append((price, lid))
        rows.sort()
        head = "SYSTEM SEARCH: page%s %s of the keyword search \"%s\" (%d step%s) list " % (
            "s" if len(pages) > 1 else "", " and ".join(str(p) for p in pages), q["text"], used, "" if used == 1 else "s")
        if not rows:
            lines = [head + "no further listing that could fit (each is sold out, above the price cap%s)."
                     % (", in another department or does not name the product" if kinds else " or in another department")]
        else:
            lines = [head + "%d listing%s that carry its words%s:" % (
                len(rows), "" if len(rows) == 1 else "s",
                ", cheapest first" if len(rows) <= PAGES_LISTED else (", the %d cheapest" % PAGES_LISTED))]
            for price, lid in rows[:PAGES_LISTED]:
                rec = self.reg.listings[lid]
                lines.append("- %s | %s | %s%s" % (lid, _trunc(_flat(rec.get("title") or ""), 90), _fmt_num(price),
                                                   " | opened" if lid in self.reg.inspected else ""))
            lines.append("Open the cheapest that may fit, with the tool that shows details: the cheapest fitting listing is "
                         "wanted, and the next cheapest fitting one is the fallback if it sells out.")
        return "\n".join(lines + notes)

    def _objective_ranks(self):
        """The objective ranks fitting items (cheapest, best, largest, ...), as opposed to any fitting item."""
        obj = (self.plan.get("objective") or "").strip().lower()
        return re.search(r"\b(cheap\w*|lowest|least|smallest|best|largest|biggest|most|highest|max\w*|min\w*|top)\b",
                         obj) is not None

    def _structured_text(self, lid):
        """Round 11: the listing's title, short fields (category, maker, ...) and detail fields, without the free-text
        description: a contradiction must be quoted from these."""
        rec = self.reg.listings.get(lid) or {}
        parts = [_flat(rec.get("title") or "")]
        for k, v in (rec.get("fields") or {}).items():
            t = _flat(v)
            if len(t) <= 300 and not _prose(t) and not re.search(_DESC_FIELD, str(k), flags=re.I):
                parts += [str(k), t]
        for k, v in (rec.get("facts") or {}).items():
            parts += [str(k), _flat(v)]
        return " ".join(parts)

    def _quoted_structured(self, lid, quote):
        if isinstance(quote, bool) or not isinstance(quote, (str, int, float)):
            return False
        q = re.sub(r"[\W_]+", " ", str(quote)).strip().lower()
        text = re.sub(r"[\W_]+", " ", self._structured_text(lid)).lower()
        return len(q) >= 3 and re.search(r"(?<!\w)" + re.escape(q) + r"(?!\w)", text) is not None

    @staticmethod
    def _line_property(it):
        """The property of a "property: value" checklist line (product tag and "must not:" taken off), or ""."""
        text = re.sub(r"^\[[^\]]*\]\s*", "", it["text"])
        text = re.sub(r"^must not:\s*", "", text, flags=re.I)
        if ":" not in text:
            return ""
        prop = re.sub(r"[\W_]+", " ", text.split(":", 1)[0]).strip().lower()
        return "" if len(prop) < 3 or prop in ("type", "kind") else prop   # a generic word alone names no property

    @staticmethod
    def _key_names(key, prop):
        """A field key names the whole property (plural aside); a key word inside a longer property is no match, so a
        "model" key does not speak for a "compatible model" line."""
        return _names(re.sub(r"[\W_]+", " ", str(key)).strip().lower(), prop)

    def _own_fields_name(self, lid, prop):
        """The listing's own details or short fields (not a description) have a key naming the property."""
        rec = self.reg.listings.get(lid) or {}
        keys = list((rec.get("facts") or {}).keys()) + [k for k in (rec.get("fields") or {})
                                                       if not re.search(_DESC_FIELD, str(k), flags=re.I)]
        return any(self._key_names(k, prop) for k in keys)

    def _contradiction_holds(self, lid, it, quote):
        """Round 11: a contradiction quoted from the title, short fields or details always counts. One quoted from the
        description counts only when the listing's own fields say nothing about that property (compatibility codes
        often stand in descriptions only); when they do, the fields win (a stray description fragment is no fault)."""
        if self._quoted_structured(lid, quote):
            return True
        if not self._quoted(lid, quote):
            return False
        prop = self._line_property(it)
        if not prop:
            return True
        if self._own_fields_name(lid, prop):
            return False                                   # round 11, unchanged
        if not OR_PROPERTIES or it.get("kind") != "must":
            return True
        # round 16 (review-tightened): for an "X or Y" property, a field named for one alternative outweighs the
        # description only when it holds the required value itself (words, numbers, negations): "gender: female" for
        # "gender or age group: female"; a field silent on the value (or naming the other alternative) changes nothing
        text = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
        value = text.split(":", 1)[1] if ":" in text else ""
        words, low = _need_words(value), value.lower()
        if not words:
            return True
        nums, negs = set(re.findall(_NUM_RX, low)), set(re.findall(_NEG_RX, low))
        rec = self.reg.listings.get(lid) or {}
        fields = dict(rec.get("facts") or {})
        fields.update({k: v for k, v in (rec.get("fields") or {}).items() if not re.search(_DESC_FIELD, str(k), flags=re.I)})
        for alt in [p.strip() for p in re.split(r"\bor\b", prop)]:
            if len(alt) < 3 or alt == prop or alt in ("type", "kind"):
                continue
            for k, v in fields.items():
                if self._key_names(k, alt):
                    flat = _flat(v).lower()
                    if (words <= _shop_words(flat) and nums <= set(re.findall(_NUM_RX, flat))
                            and set(re.findall(_NEG_RX, flat)) == negs):
                        return False                       # the listing's own field affirms the required value
        return True

    def _property_carried(self, it, lid):
        """Round 11: a "not shown" counts only for a category line, or for a "property: value" line whose property is a
        detail or field of another opened listing (so the shop shows that property and this listing lacks it). The
        product line never counts."""
        if it["kind"] == "category":
            return True
        if it["kind"] != "must":
            return False
        prop = self._line_property(it)
        return bool(prop) and any(self._own_fields_name(other, prop) for other in self.reg.inspected if other != lid)

    def _shows(self, lid, quote):
        """A "met" quote occurs in the listing: as for contradictions, and short values (a size "M", "XL") as whole words;
        round 14: also a quote whose words the listing runs together (_quoted_glued)."""
        if self._quoted(lid, quote):
            return True
        q = re.sub(r"[\W_]+", " ", str(quote)).strip().lower() if isinstance(quote, (str, int, float)) and not isinstance(quote, bool) else ""
        if 0 < len(q) < 3 and re.search(r"(?<!\w)" + re.escape(q) + r"(?!\w)",
                                        re.sub(r"[\W_]+", " ", self._stored_text(lid)).lower()) is not None:
            return True
        return bool(CHECKS_V3) and self._quoted_glued(lid, quote)

    def _quoted_glued(self, lid, quote):
        """Round 14: the quote occurs in the listing's stored text once every space and punctuation mark is taken out of
        both (shops often run words together: "KIDS BAGGY PANTSUNISEXLENGTH" holds the quote "KIDS BAGGY PANTS"); only for
        quotes of ten or more letters and digits; the match starts at a word of the listing or at least three letters
        into a word that runs into it ("Heelfor Lady Wedding" holds "for Lady Wedding"; "Women's" never holds "Men's"),
        and a quote ending in a digit does not run on into another digit ("Galaxy S24" does not hold "Galaxy S2")."""
        if isinstance(quote, bool) or not isinstance(quote, (str, int, float)):
            return False
        q = re.sub(r"[\W_]+", "", str(quote)).lower()
        if len(q) < 10:
            return False
        glued, starts = "", []
        for token in re.findall(r"[^\W_]+", self._stored_text(lid).lower()):
            starts.append(len(glued))
            glued += token
        i, k = glued.find(q), 0
        while i >= 0:
            while k + 1 < len(starts) and starts[k + 1] <= i:
                k += 1                         # the listing's word in which the match starts
            head = i - starts[k]
            after = glued[i + len(q):i + len(q) + 1]
            if (head == 0 or head >= 3) and not (q[-1].isdigit() and after.isdigit()):
                return True
            i = glued.find(q, i + 1)
        return False

    def _code_shows(self, lid, it):
        """Round 14: the code itself sees a checklist line in a cart listing, so neither a "not_shown" nor a "met" whose
        quote was not found is a point. A "property: value" line: the listing was opened and a detail field named for
        the property (only fields named exactly so when there are any: "sole color" does not speak for "color") holds
        every word and every number of the value, with the same negations ("not baggy" proves no "baggy", "high heel"
        no "no heel", "6 years" no "4 years"); a value that compares ("more than 3") is left to the model. The category
        line: the listing's shop department has the very words of that product's kind (round 13's department rule,
        active only once the request named a shop department; "Shoe Care & Accessories" does not show "shoes")."""
        if it.get("kind") == "category":
            if not SEARCH_V2 or self._dept_ok(lid) is not True:
                return False
            kinds, i = self._dept_state()["kinds"], it.get("product")
            i = i if isinstance(i, int) else 0
            return 0 <= i < len(kinds) and bool(kinds[i]) and kinds[i] == _kind_words(self._listing_dept(lid))
        if it.get("kind") != "must" or lid not in self.reg.inspected:
            return False
        return self._detail_holds(lid, it.get("text"), exact_first=True) is True

    def _detail_holds(self, lid, line, exact_first=True):
        """Rounds 14-15: whether a listing's detail fields named for the property of a "property: value" line hold the
        value: every word and every number of it in one field (a field that lists several values holds each of them),
        with the same negations. None when the line has no property and value, or the value compares ("more than 3").
        exact_first (round 14's cart check): when fields named exactly like the property exist, only they count; else
        (round 15) every field whose name contains the property's name counts, as the shop's own keys do ("shape" and
        "clock_shape" for shape), never a field with another name ("muslim_top_style" is not "type")."""
        text = re.sub(r"^\[[^\]]*\]\s*", "", str(line or ""))
        text = re.sub(r"^must not:\s*", "", text, flags=re.I)
        if ":" not in text:
            return None
        prop, value = text.split(":", 1)
        pw, words, low = _prop_words(prop), _need_words(value), value.lower()
        facts = (self.reg.listings.get(lid) or {}).get("facts")
        if not pw or not words or not isinstance(facts, dict) or re.search(_CMP_RX, low):
            return None
        named = {k: _prop_words(re.sub(r"[._\-]+", " ", str(k))) for k in facts}
        keys = ([k for k, w in named.items() if w == pw] if exact_first else []) or [
            k for k, w in named.items() if pw <= w]
        nums, negs = set(re.findall(_NUM_RX, low)), set(re.findall(_NEG_RX, low))
        for k in keys:
            flat = _flat(facts[k]).lower()
            if (words <= _shop_words(flat) and nums <= set(re.findall(_NUM_RX, flat))
                    and set(re.findall(_NEG_RX, flat)) == negs):
                return True
        return False

    def _other_property_only(self, lid, it):
        """Round 17 (G1, kept to type and kind by the review): the point that replaces the cart check's "met" on this must
        line, or "". Only a line whose property is a bare "type" or "kind" (the product's and its category's words left
        out: "top type" -> type) that the request itself names, on an opened listing that has no type field of its own
        ("type", "top type"; "collar type" is another part's), when all of: the value stands in detail fields, but only
        in plain fields named for other properties (no word in common with "type"/"kind", nor its first four letters);
        no field with "type"/"kind" in its name holds the value or a spelling of it ("clothing type: tunic" for
        "tunik"); neither the title, the description nor a short field carries it (a word sharing the first four
        letters of each value word counts); and another opened listing has a type field of its own, so the shop does
        show it. Review 17: for other properties the rule flagged right listings whose value stands only in a variant
        or feature field ("options: black / int:xl" for a colour), so it is kept to type and kind. A value with a
        negation or a comparison, a nested detail, or a line of no known product is left to the model."""
        if lid not in self.reg.inspected:
            return ""
        text = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
        if ":" not in text:
            return ""
        prop, value = text.split(":", 1)
        low = value.lower()
        words = _need_words(value)
        if not words or re.search(_CMP_RX, low) or re.search(_NEG_RX, low):
            return ""
        prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        i = it.get("product")
        if not isinstance(i, int):
            i = 0 if len(prods) == 1 else -1
        if not 0 <= i < len(prods):
            return ""
        items = _prop_words("%s %s" % (prods[i].get("what") or "", prods[i].get("category") or ""))
        pw = _prop_words(prop)
        core = (pw - items) or pw
        if not core or not core <= {"type", "kind"} or not core <= _prop_words(self.request):
            return ""

        def key_words(k):
            return _prop_words(re.sub(r"[._\-]+", " ", str(k)))

        def named(facts):     # the item's own type field: "type", "top type"; never "collar type"
            return [k for k in facts if core <= key_words(k) and key_words(k) - core <= items]

        def near(a, b):
            return a == b or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4])

        def spelled(text):    # every word of the value, or a word sharing its first four letters
            tw = _shop_words(text)
            return all(any(near(w, t) for t in tw) for w in words)

        rec = self.reg.listings.get(lid) or {}
        facts = rec.get("facts")
        if not isinstance(facts, dict) or not facts or named(facts):
            return ""
        if any(core & key_words(k) and spelled(_flat(v)) for k, v in facts.items()):
            return ""        # a type field of any name holds the value or a spelling of it
        nums = set(re.findall(_NUM_RX, low))
        holders = []
        for k, v in facts.items():
            flat = _flat(v).lower()
            if words <= _shop_words(flat) and nums <= set(re.findall(_NUM_RX, flat)) and not re.search(_NEG_RX, flat):
                holders.append(k)
        if (not holders or any(isinstance(facts[k], (dict, list)) for k in holders)
                or any(near(a, b) for k in holders for a in key_words(k) - items for b in core)):
            return ""
        if spelled(" ".join([_flat(rec.get("title") or ""), _flat(rec.get("desc") or "")]
                            + [_flat(v) for v in (rec.get("fields") or {}).values()])):
            return ""
        if not any(isinstance((self.reg.listings.get(o) or {}).get("facts"), dict) and named(self.reg.listings[o]["facts"])
                   for o in self.reg.inspected if o != lid):
            return ""
        shown = holders[:2]
        name, val = _trunc(prop.strip(), 40), _trunc(value.strip(), 60)
        return ('has no "%s" detail that says "%s" (it stands only in its %s %s); prefer a listing whose own "%s" detail or '
                'title says "%s" or another spelling of it' % (
                    name, val, " and ".join('"%s"' % k for k in shown), "detail" if len(shown) == 1 else "details", name, val))

    def _fits_by_details(self, lid):
        """Round 15b: the code itself sees an opened listing meet every active condition: in stock, within the budget,
        not in another shop department, every "property: value" condition held by a detail field whose name contains the
        property's name (_detail_holds, any such field) and no excluded value held. A condition the code cannot read
        (no "property: value" form, a comparison) makes it no known fit."""
        rec = self.reg.listings.get(lid) or {}
        if (lid not in self.reg.inspected or rec.get("stock") is False or not _is_num(rec.get("price"))
                or self._over_budget(lid) or self._dept_ok(lid) is False):
            return False
        musts = [it for it in self.checklist if it.get("active") and it.get("kind") == "must"]
        if not musts or any(self._detail_holds(lid, it.get("text"), exact_first=False) is not True for it in musts):
            return False
        return not any(self._detail_holds(lid, it.get("text"), exact_first=False) is True
                       for it in self.checklist if it.get("active") and it.get("kind") == "must_not")

    def _cheapest_known_fit(self):
        """Round 15b: (price, id) of the cheapest opened listing that _fits_by_details, or None."""
        best = None
        for lid in self.reg.inspected:
            if self._fits_by_details(lid):
                price = self.reg.listings[lid]["price"]
                if best is None or price < best[0]:
                    best = (price, lid)
        return best

    def _cart_check(self):
        """The line-by-line cart check as a whole: any failure in building, calling or parsing it lets the order through."""
        try:
            return self._check_cart()
        except Exception:
            return []

    def _check_cart(self):
        """Each cart line against every applicable checklist line (one model call, advice only). Kept: "contradicted"
        with a quote that is in that listing's text (round 11: from the title, short fields or details, or from the
        description when the listing's own fields say nothing about that property); "not_shown" and a "met" whose quote
        is not in the listing (round 11: only for a category line or a property that other opened listings carry;
        never the product line; round 14: never when the code itself sees the line, _code_shows, and a quote the
        listing runs together counts as found, _quoted_glued). Round 17: a "met" whose quote was found is a point too
        when a type or kind stands only in another property's detail field (_other_property_only). "skip" is ignored. Better
        listings only when the objective ranks fitting items. Each cart once, CART_CHECKS_MAX carts per task."""
        cart = tuple(sorted(self.reg.cart.items()))
        if not cart or cart in self.cart_checks or len(self.cart_checks) >= CART_CHECKS_MAX:
            return []
        reqs = {it["id"]: it for it in self.checklist
                if it["active"] and it["kind"] in ("product", "category", "must", "must_not")}
        if not reqs:
            return []
        ranks = self._objective_ranks()
        lines = ["SHOPPER REQUEST:", self.request, "", "REQUIREMENT LIST:"] + ["R%d %s" % (n, it["text"]) for n, it in reqs.items()]
        lines += ["", "CART (quantity x listing, with everything the shop showed about it):"]
        for lid, q in self.reg.cart.items():
            lines += ["- %d x %s:" % (q, lid)] + self._field_lines(lid)
        others = [i for i in self.reg.inspected if i not in self.reg.cart
                  and (self.reg.listings.get(i) or {}).get("stock") is not False and not self._over_budget(i)]
        if others:   # for requirements tied to another listing, and for better listings when the objective ranks
            lines += ["", "OTHER LISTINGS ALREADY LOOKED AT (in stock, within the budget):"] + [self._row_text(i) for i in others[-12:]]
        content = "\n".join(lines)
        if not self._call_ok(content):
            return []
        self.cart_checks.add(cart)
        prompt = cart_check_prompt() % ((', "better": [{"id": "...", "reason": "..."}]',
                                       "\n- better: another listing from the other listings that meets every requirement "
                                       "and is better by the request's objective (%s), with the reason; empty otherwise."
                                       % _trunc(self.plan.get("objective"), 60)) if ranks else ("", ""))
        ans = self._second_reading(prompt, content)
        checks = ans.get("checks") if isinstance(ans, dict) and isinstance(ans.get("checks"), list) else []
        points, seen = [], set()
        for c in checks:
            if not isinstance(c, dict):
                continue
            lid = c.get("line")
            m = re.search(r"\d+", str(c.get("req") or ""))
            n = int(m.group()) if m else None
            it = reqs.get(n)
            if not isinstance(lid, str) or lid not in self.reg.cart or it is None or (lid, n) in seen:
                continue
            seen.add((lid, n))
            verdict, quote = str(c.get("verdict") or "").strip().lower(), c.get("quote")
            if verdict == "skip":
                continue
            if verdict == "contradicted" and (self._contradiction_holds(lid, it, quote) if CHECKS_V2 else self._quoted(lid, quote)):
                points.append("R%d (%s): %s (%s) says \"%s\"" % (n, it["text"], lid, self.reg.label(lid, 50),
                                                                 _trunc(_flat(quote), 160)))
            elif it["kind"] != "must_not" and (verdict == "not_shown" or (verdict == "met" and not self._shows(lid, quote))):
                if (not CHECKS_V2 or self._property_carried(it, lid)) and not (CHECKS_V3 and self._code_shows(lid, it)):
                    points.append("R%d (%s): %s (%s) does not show it" % (n, it["text"], lid, self.reg.label(lid, 50)))
            elif NAMED_FIELD_EVIDENCE and verdict == "met" and it["kind"] == "must":
                try:      # round 17 (G1): a found quote from another property's field; a fault never costs the other points
                    why = "" if self._code_shows(lid, it) else self._other_property_only(lid, it)
                except Exception:
                    why = ""
                if why:
                    points.append("R%d (%s): %s (%s) %s" % (n, it["text"], lid, self.reg.label(lid, 50), why))
        for b in (ans.get("better") if ranks and isinstance(ans, dict) and isinstance(ans.get("better"), list) else [])[:2]:
            lid = b.get("id") if isinstance(b, dict) else None
            if (isinstance(lid, str) and lid in self.reg.inspected and lid not in self.reg.cart
                    and (self.reg.listings.get(lid) or {}).get("stock") is not False and not self._over_budget(lid)):
                points.append("%s (%s) may be better: %s" % (lid, self.reg.label(lid), _trunc(_flat(b.get("reason") or ""), 200)))
        return points[:8]

    def gate_ask_early(self):
        """Round 8 (owner: ask about the shopper's needs before searching on): once at least one search and
        ASK_AFTER_OPENED opened listings show the product, a further search or open is not run until the first question
        has gone out. One reminder; it covers every search or open of that same turn, and afterwards the model decides."""
        if not ASK_EARLY or self.current_mode() != "explore":
            return None
        if "ask_early" in self.advice_given:
            if self.ask_early_turn == self.turn_count and not self.reg.questions():
                return "NOT EXECUTED: ask the shopper first (see the note above), then continue."
            return None
        if (self.reg.questions() or self.questions_left() <= 0 or not self.roles.tool("message")
                or self.reg.searches < 1 or not self._question_due()):
            return None
        self.advice_given.add("ask_early")
        self.ask_early_turn = self.turn_count
        if QUESTION_PLAN and (PLAN_IN_GATE or (PER_PRODUCT_QUESTIONS and len(self.plan.get("products") or []) > 1)):
            self._maybe_plan_questions()     # round 20 (review): due within this turn, before the end-of-turn planning;
                                             # round 22: for one product too (PLAN_IN_GATE)
        nq = self.next_question() if QUESTION_PLAN else None
        if nq:   # round 9: the planned, short question
            return ("NOT EXECUTED: ask the shopper about the product's hidden needs now, before searching further. "
                    "Suggested question: \"%s\" The replies tell you what to look for; ask the remaining questions as "
                    "you see more listings." % nq)
        names = self._seen_fields()
        return ("NOT EXECUTED: ask the shopper about the product's hidden needs now, before searching further: one product "
                "per message, several of its properties by their plain names, the most likely first%s. The replies tell "
                "you what to look for; ask the remaining questions as you see more listings."
                % ((" (detail fields of the listings you opened: " + ", ".join(names) + ")") if names
                   else " (the properties this kind of product is usually chosen by)"))

    def _seen_fields(self, limit=10):
        """Detail keys of the opened listings: those whose values differ among them first, then the others."""
        spread = [s.rsplit(" (", 1)[0] for s in self.reg.property_spread(limit)]
        seen = []
        for lid in self.reg.inspected:
            facts = (self.reg.listings.get(lid) or {}).get("facts")
            if not isinstance(facts, dict):
                continue
            for k, v in facts.items():
                key = re.sub(r"[._\-]+", " ", str(k)).strip().lower()
                if key and key not in spread and key not in seen and not isinstance(v, (dict, list)) and v not in (None, ""):
                    seen.append(key)
        return (spread + seen)[:limit]

    def limits_section(self):
        """Round 10: every limit that applies to this task, read at the start (the shop's step limit and the request's
        own, the message and question limits, the messages kept for the order, the calls per turn, the working time,
        the steps kept for the checkout, the shopper's price limit), and a step plan derived from them, for the system
        prompt. Sets self.order_by, the step by which the first order is due."""
        S = self.max_steps
        prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
        n = max(1, len(prods))
        R = max(5, min(9, 4 + min(n, 4)))        # the checkout reserve once every product has its cart line
        latest = S - R - (n + 3) - 3              # an order attempt (view, re-checks, message, order) and a fix still fit
        self.order_by = max(4, min(int(round(S * (0.45 + 0.08 * (n - 1)))), latest))
        if SEARCH_V2 and self._wants_cheapest():   # round 13: the department's price ladder takes a few steps first
            self.order_by = max(4, min(self.order_by + 2, latest))
        self.order_time = int(FORCE_AT * 0.55)
        short = latest < 8
        keep = self.kept_messages()
        q = self.questions_left()
        first_q, last_q = max(3, int(round(S * 0.1))), max(5, int(round(S * 0.35)))
        if self.max_messages <= 0:
            msgs = "- Messages to the shopper: none are allowed in this task."
        else:
            msgs = "- Messages to the shopper: at most %d in total; up to %d of them can be questions%s." % (
                self.max_messages, q, ("; %d kept for what the request wants said right before ordering (the system "
                                        "sends it)" % keep) if keep else "")
        lines = ["THIS TASK'S LIMITS (read from the shop and the request at the start; the system enforces them):",
                 "- Tool calls: at most %d in total, including the final order or decline. Every call to a shop tool is "
                 "one step, questions and cart views included; at most %d calls run per turn." % (S, MAX_CALLS_PER_TURN),
                 msgs,
                 "- Time: about %d seconds in all (the status line counts down the time left); wrap-up starts with about "
                 "%d seconds left, and the system finishes the task when the time is up." % (int(FORCE_AT), int(FORCE_AT - WRAP_AT)),
                 "- Checkout: the last steps are kept for the system's checkout: 5 with one cart line, one more for each "
                 "further line (at most 8), and only 2 while nothing in the cart can be bought. When only those are left, "
                 "your turns end and the system finishes: it orders the cart if it holds something buyable, otherwise it "
                 "declines."]
        budget = self.plan.get("budget")
        if _is_num(budget):
            lines.append("- Price: at most %s %s (a note from the shopper can change it)." % (
                self._money(budget), "per item" if _per_item_scope(self.plan.get("budget_scope")) else "for the whole order"))
        if short:
            self.order_by = None   # no step target, so no pace line
            lines += ["", "STEP PLAN FOR THIS TASK: it allows few steps. Search once, open the most plausible listings, "
                          "ask at most one short question if questions are allowed, and order early; never plan work into "
                          "the steps kept for the checkout."]
            return "\n".join(lines)
        lines += ["", "STEP PLAN FOR THIS TASK (pace yourself by the step count and the time in the status line):",
                  ("1. From step 1: run the suggested searches and open five or more listings%s with the tool that shows "
                   "details, the suggested ones first." if SEARCH_V2 else
                   "1. From step 1: search with short keywords and open three or more plausible listings%s.") % (
                      " of each product" if n > 1 else "")]
        left_at = lambda sec: int(FORCE_AT - sec)       # the time point as the status line shows it (time left)
        if q > 0:
            lines.append("2. Ask your first question once the first search and one or two opened listings show the "
                         "product (about step %d); ask the remaining questions as you see more listings, all by about step "
                         "%d or when the status line shows about %d seconds left, whichever comes first."
                         % (first_q, last_q, left_at(int(self.order_time * 0.7))))
        lines.append("%d. By about step %d or when the status line shows about %d seconds left, whichever comes first: "
                     "put the best fitting item%s in the cart and call the order tool. A change from the shopper (an item "
                     "sold out, a new budget, a dropped requirement) can refuse the first order once; ordering by then "
                     "leaves the steps to fix the cart and order again."
                     % (3 if q > 0 else 2, self.order_by, left_at(self.order_time), "s" if n > 1 else ""))
        lines.append("%d. Never plan work into the steps kept for the checkout." % (4 if q > 0 else 3))
        return "\n".join(lines)

    def late_decline_gate(self):
        """Round 7: the model's decline never runs. The forced finish declines at the hard stop, and only if the cart
        holds nothing that can be bought then; until then the model is sent back to look, with the inspected listings
        still in stock and within the budget."""
        r = self.reg
        open_lines = {k: q for k, q in r.cart.items() if (r.listings.get(k) or {}).get("stock") is not False}
        if open_lines:
            items = "; ".join("%d x %s" % (q, r.label(k) or k) for k, q in open_lines.items())
            return ("NOT EXECUTED: the system declines only at the hard stop, and only if the cart is empty then. Your "
                    "cart holds %s: if it meets every requirement, call the order tool; if not, remove what does not "
                    "fit and keep looking." % items)
        gone = [k for k in r.cart if k not in open_lines]
        cands = [i for i in list(r.inspected) if i not in r.cart and (r.listings.get(i) or {}).get("stock") is not False
                 and not self._over_budget(i)][-8:]
        brief = "; ".join("%s (%s)" % (c, r.label(c, 50)) for c in cands)
        return ("NOT EXECUTED: %sthe system declines only at the hard stop (when %d steps are left or the time is up), "
                "and only if the cart is empty then. Until then keep looking for a listing that meets every stated and "
                "revealed requirement%s, and search with other words, a broader product name or further pages. When "
                "one fits, add it and call the order tool. Never put a listing that misses a requirement in the cart: "
                "when nothing fits, an empty cart at the hard stop is the right end."
                % (("remove the sold-out item%s %s from the cart; " % ("s" if len(gone) > 1 else "", ", ".join(gone)))
                   if gone else "", DECLINE_KEEP,
                   (": check again the inspected listings still in stock (" + brief + ")") if brief else ""))

    def gate_decline(self):
        if self.current_mode() == "forced":
            return None
        open_lines = {k: q for k, q in self.reg.cart.items() if (self.reg.listings.get(k) or {}).get("stock") is not False}
        if open_lines and "decline_cart" not in self.advice_given:
            self.advice_given.add("decline_cart")   # once; race 33: 187 of 552 wrong declines had a full cart
            items = "; ".join("%d x %s" % (q, self.reg.label(k) or k)
                              for k, q in open_lines.items())
            return ("NOT EXECUTED: your cart holds %s. If it meets every requirement, order it instead; decline only "
                    "if nothing in the shop fits." % items)
        if self.current_mode() != "explore" or self.decline_rejections >= 1:
            return None
        effort_low = self.reg.searches < 4 or len(self.reg.inspected) < 5
        if effort_low and self.steps_left() > self.reserve() + 8:
            self.decline_rejections += 1
            cands = list(self.reg.inspected)[-8:]
            brief = "; ".join("%s (%s)" % (c, self.reg.label(c, 50)) for c in cands)
            return ("NOT EXECUTED: declining is rarely right. Search more first: other wordings, further result pages "
                    "and every product of the request, and re-check the listings you inspected against each requirement"
                    + ((": " + brief) if brief else "") + ". Decline only if nothing fits after that.")
        return None

    # ------------------------------------------------------------------------------------------------------
    # texts the controller writes
    # ------------------------------------------------------------------------------------------------------
    def unit_word(self):
        unit = self.plan.get("unit") if isinstance(self.plan.get("unit"), str) else ""
        unit = re.sub(r"\s+", " ", unit).strip()
        return unit if 0 < len(unit) <= 20 else ""

    def _money(self, value):
        unit = self.unit_word()
        return ("%s %s" % (_fmt_num(value), unit)) if unit else _fmt_num(value)

    def total_statement(self):
        r = self.reg
        total = r.total()
        if total is None or not r.cart:
            return None
        parts = []
        for lid, q in r.cart.items():
            rec = r.listings.get(lid) or {}
            title = r.label(lid, 60) or "item"
            price = rec.get("price")
            parts.append("%d x %s%s" % (q, title, (" (%s per item)" % self._money(price)) if _is_num(price) else ""))
        return "Checking out now with %s. The order total is %s." % ("; ".join(parts), self._money(total))

    @staticmethod
    def decline_remark():
        return "No listing here satisfies everything you asked for, so I am closing this request without a purchase."

    @staticmethod
    def _padded(text, spec, more):
        """`text` extended with the sentences in `more` (repeated as needed) up to the field's minLength, then trimmed
        to its maxLength."""
        lo = spec.get("minLength") if isinstance(spec.get("minLength"), int) else 0
        i = 0
        while len(text) < lo and more and i < 1000:
            text += " " + more[i % len(more)]
            i += 1
        return fit_string(text, spec)

    def controller_args(self, tool, args, kind=None):
        """Arguments for a call the controller sends: the given values, then every missing required property filled
        by its type; None when they still fail the tool's schema (such a call is never sent)."""
        if tool not in self.tools:
            return None
        schema = self.tools[tool].get("parameters") or {}
        props = self.roles.props(tool)
        out = dict(args or {})
        for k in self.roles.required(tool):
            if k not in out:
                value = self._filler(tool, k, props.get(k) if isinstance(props.get(k), dict) else {}, kind)
                if value is not None:
                    out[k] = value
        out = coerce_args(out, schema)
        return out if validate_args(out, schema) is None else None

    def _filler(self, tool, key, spec, kind):
        """A value for a required property the caller left out: the constant; an order- or decline-like enum value
        (else one the other finishing role does not use); true; the minimum or 1; the summary or the remark."""
        if "const" in spec:
            return spec["const"]
        vals = spec.get("enum") if isinstance(spec.get("enum"), list) else []
        if vals:
            svals = [v for v in vals if isinstance(v, str)]
            pick = []
            if kind == "order":
                pick = [v for v in svals if re.search(_ORDER_WORDS, v, re.I) and not re.search(r"^no|_no|non|not", v, re.I)]
            elif kind == "decline":
                yes = [v for v in svals if re.fullmatch(_YES, v)]
                other = self.roles.get("order") or {}
                if yes and other.get("tool") != tool:   # a confirmation on a tool that only declines: confirm it
                    pick = yes
                else:
                    pick = [v for v in svals if re.search(_DECLINE_WORDS, v, re.I)]
            if not pick and kind in ("order", "decline"):
                other = self.roles.get("decline" if kind == "order" else "order") or {}
                used = (other.get("fixed") or {}).get(key) if other.get("tool") == tool else None
                pick = [v for v in vals if used is None or not _same(v, used)]
            return (pick or vals)[0]
        types = spec.get("type") if isinstance(spec.get("type"), list) else [spec.get("type")]
        if "boolean" in types:
            other = self.roles.get("order") or {}
            used = (other.get("fixed") or {}).get(key) if kind == "decline" and other.get("tool") == tool else None
            return (not used) if isinstance(used, bool) else True   # a decline never sends the order's own flag
        if "integer" in types or "number" in types:
            lo, hi = spec.get("minimum"), spec.get("maximum")
            value = lo if _is_num(lo) and lo > 1 else 1
            return hi if _is_num(hi) and hi < value else value
        if "string" in types:
            if kind == "order":
                return self._padded(self.order_summary(), spec, _ORDER_MORE) if self.reg.cart else None
            return self._padded(self.decline_remark(), spec, _DECLINE_MORE) if kind == "decline" else None
        return None

    def decline_args(self, name, args):
        """Decline arguments: the role's mode values, the caller's values, an id-free remark in every free-text field
        (constants kept), missing required properties filled; None when the schema still refuses them."""
        entry = self.roles.get("decline") or {}
        out = dict(entry.get("fixed") or {}) if entry.get("tool") == name else {}
        out.update(args or {})
        props = self.roles.props(name)
        text_arg = entry.get("text_arg")
        for k, spec in props.items():
            kinds = spec.get("type") if isinstance(spec, dict) else None
            text = kinds == "string" or (isinstance(kinds, list) and "string" in kinds)   # also a nullable text field
            if text and not spec.get("enum") and "const" not in spec:
                if k == text_arg or k in out:
                    out[k] = self._padded(self.decline_remark(), spec, _DECLINE_MORE)
        return self.controller_args(name, out, "decline")

    def order_args(self, name, args):
        """Order arguments: the role's mode values, the caller's values, the order summary in an empty free-text
        field, missing required properties filled; None when the schema still refuses them."""
        entry = self.roles.get("order") or {}
        out = dict(entry.get("fixed") or {}) if entry.get("tool") == name else {}
        out.update(args or {})
        text_arg = entry.get("text_arg")
        props = self.roles.props(name)
        if text_arg and text_arg in props and not out.get(text_arg):
            summary = self.order_summary()
            if summary:
                out[text_arg] = self._padded(summary, props[text_arg], _ORDER_MORE)
        return self.controller_args(name, out, "order")

    def order_summary(self):
        r = self.reg
        if not r.cart:
            return ""
        parts = []
        for lid, q in r.cart.items():
            rec = r.listings.get(lid) or {}
            price = rec.get("price")
            parts.append("%d x %s%s" % (q, r.label(lid, 70) or "item",
                                        (" (%s per item)" % self._money(price)) if _is_num(price) else ""))
        total = r.total()
        return "Order: %s%s." % ("; ".join(parts), ("; order total %s" % self._money(total)) if total is not None else "")

    # ------------------------------------------------------------------------------------------------------
    # second readings: one separate model call each, advice only; the controller never changes the cart
    # ------------------------------------------------------------------------------------------------------
    def _reading_ok(self, content):
        """Explore mode, and time and money leave comfortable room for one more model call."""
        if self.current_mode() != "explore" or self.elapsed() > WRAP_AT - READING_ROOM or self.money_dead:
            return False
        info = self._model_info(self.model_order[0] if self.model_order else MODELS[0][0])
        worst = (_est_tokens(content) + 800) * info[1] * 1.3 / 1e6 + LOOP_MAX_TOKENS * info[3] / 1e6
        return self.cost + worst < COST_WRAP

    def _second_reading(self, prompt, content, seconds=READING_SECONDS, models=None, effort=READING_EFFORT, max_tokens=LOOP_MAX_TOKENS,
                        raw=False):
        """One separate model call with its own short time limit, through the main model chain; the main loop's
        model order, failure counts and simple-body marks stay as they were. Returns the answer's JSON object, or None.
        Round 27 (`raw`, the procedure message): the answer's text instead (None without one)."""
        saved = (list(self.model_order), dict(self.model_fail), self.llm_failures, self.last_model, self.afford_low,
                 self.budget_blocked, self.restore_order, set(self.simple_body), self.effort_off)
        try:
            msg = self.llm([{"role": "system", "content": prompt}, {"role": "user", "content": content}],
                           timeout_cap=seconds, budget=seconds, max_models=1, effort=effort, models=models,
                           max_tokens=max_tokens)
        except Exception:
            msg = None
        finally:
            (self.model_order, self.model_fail, self.llm_failures, self.last_model, self.afford_low,
             self.budget_blocked, self.restore_order, self.simple_body, self.effort_off) = saved
        if raw:
            return msg.get("content") if isinstance(msg, dict) and isinstance(msg.get("content"), str) else None
        return _parse_json_object(msg.get("content") or "") if isinstance(msg, dict) else None

    def _stored_text(self, lid):
        """Everything the registry holds about a listing, as one text."""
        out = []

        def walk(v):
            if isinstance(v, dict):
                for k, x in v.items():
                    out.append(str(k))
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)
            elif v is not None:
                out.append(_flat(v))
        walk((self.reg.listings.get(lid) or {}).get("raw") or {})
        return " ".join(out)

    def _field_lines(self, lid):
        """What the cart reader is shown of a listing: each stored field as a "field: value" line, empty ones too;
        a dict of details as "key=value; ..."."""
        raw = (self.reg.listings.get(lid) or {}).get("raw")
        out = []
        for k, v in (raw.items() if isinstance(raw, dict) else []):
            text = "; ".join("%s=%s" % (kk, _flat(vv)) for kk, vv in v.items()) if isinstance(v, dict) else _flat(v)
            out.append(("  %s: %s" % (k, text)).rstrip())
        return out

    def _quoted(self, lid, quote):
        """The quote occurs in the listing's stored text, whole words, after every run of non-word characters became
        one space on both sides and both were lower-cased (punctuation, spacing and case aside)."""
        if isinstance(quote, bool) or not isinstance(quote, (str, int, float)):
            return False
        q = re.sub(r"[\W_]+", " ", str(quote)).strip().lower()
        text = re.sub(r"[\W_]+", " ", self._stored_text(lid)).lower()
        return len(q) >= 3 and re.search(r"(?<!\w)" + re.escape(q) + r"(?!\w)", text) is not None

    def _over_budget(self, lid):
        """The listing's known price is above the current budget: times the planned quantity when the plan has one
        product, alone for a budget per item or a plan of several products. Unknown price or no budget: False."""
        budget, price = self.plan.get("budget"), (self.reg.listings.get(lid) or {}).get("price")
        if not _is_num(budget) or not _is_num(price):
            return False
        prods = self.plan.get("products") if isinstance(self.plan.get("products"), list) else []
        qty = prods[0].get("qty") if len(prods) == 1 and isinstance(prods[0], dict) else None
        if _per_item_scope(self.plan.get("budget_scope")) or not isinstance(qty, int) or qty < 1:
            qty = 1
        return price * qty > budget + 1e-9

    def _reading_head(self):
        lines = ["SHOPPER REQUEST:", self.request]
        if self.reg.messages:
            lines += ["", "QUESTIONS ASKED AND THE SHOPPER'S REPLIES, in order:"]
            lines += ["- %s -> %s" % (_flat(m["text"]), _flat(m.get("reply") or "")) for m in self.reg.messages]
        notes = self._distinct_notes()
        if notes:
            lines += ["", "SHOPPER NOTES, in order (a later note replaces an earlier wish):"]
            lines += ["- %s" % _flat(t) for st, t in notes]
        if self.budget_changes and _is_num(self.plan.get("budget")):
            lines += ["", "CURRENT BUDGET (changed by a note): %s" % self._money(self.plan["budget"])]
        return lines

    def _row_text(self, lid):
        r = self.reg.listings.get(lid) or {}
        facts = "; ".join("%s=%s" % (k, _trunc(_flat(v), 160)) for k, v in (r.get("facts") or {}).items())
        other = "; ".join("%s=%s" % (k, _trunc(_flat(v), 400)) for k, v in (r.get("fields") or {}).items())
        return "- %s | %s | price %s | in stock %s | %s | details: %s | %s" % (
            lid, _trunc(self.reg.label(lid, 240), 240), _flat(r.get("price")), _flat(r.get("stock")), other, facts,
            _trunc(_flat(r.get("desc") or ""), 300))

    def _cart_reading(self):
        """The cart reading as a whole: any failure in building, calling or parsing it lets the order through."""
        try:
            return self._read_cart()
        except Exception:
            return []

    def _decline_reading(self):
        """The decline reading as a whole: any failure in building, calling or parsing it lets the decline through."""
        try:
            return self._read_decline()
        except Exception:
            return None

    def _read_cart(self):
        """A second reading of the cart before it is ordered: kept are only problems whose quote is really in that cart
        line's stored text and better listings that are known, inspected, not in the cart, not sold out and not above
        the current budget. Each cart (ids and quantities) is read once, at most two carts per task."""
        cart = tuple(sorted(self.reg.cart.items()))
        if not SECOND_READING_CART or not cart or cart in self.cart_readings or len(self.cart_readings) >= 2:
            return []
        lines = self._reading_head() + ["", "CART (quantity x listing, with everything the shop showed about it):"]
        for lid, q in self.reg.cart.items():
            lines += ["- %d x %s:" % (q, lid)] + self._field_lines(lid)
        others = [i for i in self.reg.inspected if i not in self.reg.cart and (self.reg.listings.get(i) or {}).get("stock") is not False]
        if others:
            lines += ["", "OTHER LISTINGS ALREADY LOOKED AT (in stock, newest last):"] + [self._row_text(i) for i in others[-12:]]
        content = "\n".join(lines)
        if not self._reading_ok(content):
            return []
        self.cart_readings.add(cart)
        ans = self._second_reading(CART_READER_PROMPT, content)
        points = []
        for p in (ans.get("problems") if isinstance(ans, dict) and isinstance(ans.get("problems"), list) else []):
            lid = p.get("id") if isinstance(p, dict) else None
            if isinstance(lid, str) and lid in self.reg.cart and self._quoted(lid, p.get("quote")):
                points.append("%s (%s) says \"%s\", which may contradict: %s" % (
                    lid, self.reg.label(lid), _trunc(_flat(p.get("quote")), 200), _trunc(_flat(p.get("requirement") or ""), 200)))
        for b in (ans.get("better") if isinstance(ans, dict) and isinstance(ans.get("better"), list) else []):
            lid = b.get("id") if isinstance(b, dict) else None
            if (isinstance(lid, str) and lid in self.reg.inspected and lid not in self.reg.cart
                    and (self.reg.listings.get(lid) or {}).get("stock") is not False and not self._over_budget(lid)):
                points.append("%s (%s) may be better: %s" % (lid, self.reg.label(lid), _trunc(_flat(b.get("reason") or ""), 200)))
        return points

    def _read_decline(self):
        """A second reading of the inspected listings before a decline (once per task): listings it names that are
        known, inspected, not sold out and not above the current budget send the model back to judge them; otherwise
        the decline runs at once."""
        if not SECOND_READING_DECLINE or self.decline_read or not self.reg.inspected:
            return None
        ids = list(self.reg.inspected)[-24:]
        ids = [i for i in ids if (self.reg.listings.get(i) or {}).get("stock") is not False] + \
            [i for i in ids if (self.reg.listings.get(i) or {}).get("stock") is False]
        content = "\n".join(self._reading_head() + ["", "LISTINGS ALREADY LOOKED AT (in stock first):"] + [self._row_text(i) for i in ids])
        if not self._reading_ok(content):
            return None
        self.decline_read = True
        ans = self._second_reading(decline_reader_prompt(), content)
        fits = []
        for f in (ans.get("fits") if isinstance(ans, dict) and isinstance(ans.get("fits"), list) else []):
            lid = f.get("id") if isinstance(f, dict) else None
            if (isinstance(lid, str) and lid in self.reg.inspected and (self.reg.listings.get(lid) or {}).get("stock") is not False
                    and not self._over_budget(lid) and not any(x.startswith(lid + " ") for x in fits)):
                fits.append("%s (%s): %s%s" % (lid, self.reg.label(lid), _trunc(_flat(f.get("reason") or ""), 200),
                                               ("; still unsure: " + _trunc(_flat(f["unsure"]), 160)) if f.get("unsure") else ""))
        if not fits:
            return None
        tail = ("order one if it fits; otherwise keep looking (the system declines at the hard stop if the cart is "
                "empty then)" if DECLINE_AT_HARD_STOP else "order one if it fits, otherwise decline again")
        return ("NOT EXECUTED: a second reading of the inspected listings names some that may fit: %s. Open them again "
                "and judge each by its own details: %s." % ("; ".join(fits), tail))

    # ------------------------------------------------------------------------------------------------------
    # checkout
    # ------------------------------------------------------------------------------------------------------
    def _view_for_stock(self, lid, log, allowed=1, texts=None):
        """Open one listing with a tool that shows stock (learned), else the detail tool, else try others once.
        At most `allowed` environment calls are made (one when the world's stock field is unknown); the texts the
        re-opens returned are added to `texts`."""
        blind = self.reg.role.get("stock") is None
        options = list(self.stock_tools)
        detail = self.roles.get("detail")
        if detail and (detail["tool"], detail["id_arg"]) not in options:
            options.append((detail["tool"], detail["id_arg"]))
        calls = 0
        for tool, id_arg in options:
            if self.steps_left() <= 2 or calls >= allowed:
                return
            args = {id_arg: lid}
            entry = self.roles.get("detail") or {}
            if entry.get("tool") == tool:
                args.update(entry.get("fixed") or {})
            args = self.controller_args(tool, args)
            if args is None:
                continue
            text = self.execute(tool, args, "detail")
            if texts is not None:
                texts.append(text)
            calls += 1
            log.append("re-opened %s" % lid)
            rec = self.reg.listings.get(lid) or {}
            if rec.get("stock_step") == self.step or blind:
                return
        # no tool showed stock yet: try another single-id tool once
        for tool in self.tools:
            if tool in self.tried_stock_tools or any(tool == t for t, _ in options):
                continue
            if self.roles.classify(tool, {}) in ("message", "search", "cart_add", "cart_remove", "order", "decline", "cart_view",
                                                 "cart_set"):   # round 27 (A2): never the basket-setting tool
                continue
            id_arg = self._single_id_arg(tool)
            if not id_arg or self.steps_left() <= 3 or calls >= allowed:
                continue
            args = self.controller_args(tool, {id_arg: lid})
            if args is None:
                continue
            calls += 1
            self.tried_stock_tools.add(tool)
            text = self.execute(tool, args, "other")
            if texts is not None:
                texts.append(text)
            log.append("re-opened %s" % lid)
            rec = self.reg.listings.get(lid) or {}
            if rec.get("stock_step") == self.step or blind:
                return

    def _compare_cap(self):
        """Round 30 (COMPARE_CAP): the most ids the compare tool showed rows for, learned when it came back empty for more:
        the smallest size that came back empty minus one, while that size is above the largest size that showed rows
        (a later wider success lifts the cap); None when nothing is learned."""
        if not COMPARE_CAP or self.compare_fail is None or self.compare_fail <= self.compare_ok:
            return None
        return max(1, self.compare_fail - 1)

    def _compare_chunks(self, compare, ids):
        """Argument sets for the compare tool covering `ids`, each within the tool's item limits; [] if none fit."""
        ids_arg = compare.get("ids_arg")
        spec = self.roles.props(compare["tool"]).get(ids_arg) or {}
        hi = spec.get("maxItems") if isinstance(spec.get("maxItems"), int) and spec.get("maxItems") > 0 else 4
        if self._compare_cap():   # round 30: never wider than the learned capacity
            hi = min(hi, self._compare_cap())
        lo = spec.get("minItems") if isinstance(spec.get("minItems"), int) and spec.get("minItems") > 0 else 1
        if len(ids) < lo or lo > hi:
            return []
        groups = [ids[i:i + hi] for i in range(0, len(ids), hi)]
        if len(groups[-1]) < lo:
            groups[-1] = ids[-lo:]          # a short last group repeats a few ids of the group before
        out = []
        for g in groups:
            args = self.controller_args(compare["tool"], dict(compare.get("fixed") or {}, **{ids_arg: list(g)}))
            if args is None:
                return []
            out.append(args)
        return out

    # ------------------------------------------------------------------------------------------------------
    # round 27 (PROCEDURE_GATE): the request's procedure steps (a message whose content is named; a number of listings
    # to open or compare before choosing)
    # ------------------------------------------------------------------------------------------------------
    def _read_procedures(self):
        """One short label reading (LABEL_PROMPT through the main chain, no reasoning, LABEL_SECONDS) sorts the requirement
        reading's procedure lines into "handled" (the agent covers it anyway, or it is too vague to check) and "gate" (a
        step the record of actions shows). Only "gate" lines with a valid `does` become procedure steps (an open or
        compare step needs a count of at least 1); a failed or unparsable answer, or a line it leaves out, is handled
        (today's behaviour). Once per task, only when the procedures list has a line."""
        self.proc_steps = []
        try:
            procs = [_flat(p) for p in self.plan.get("procedures") or [] if isinstance(p, str) and _flat(p)]
            if not procs:
                return
            content = "REQUEST:\n%s\n\nPROCEDURE LINES:\n%s" % (self.request, "\n".join(
                "%d. %s" % (i, p) for i, p in enumerate(procs, 1)))
            if not self._call_ok(content):
                return
            ans = self._second_reading(LABEL_PROMPT, content, seconds=LABEL_SECONDS, max_tokens=LABEL_MAX_TOKENS)
            rows = ans.get("lines") if isinstance(ans, dict) else None
            steps, seen = [], set()
            for x in rows if isinstance(rows, list) else []:
                if not isinstance(x, dict) or str(x.get("kind") or "").strip().lower() != "gate":
                    continue
                i, does, count = x.get("i"), str(x.get("does") or "").strip().lower(), x.get("count")
                count = count if isinstance(count, int) and not isinstance(count, bool) else 0
                if (not isinstance(i, int) or isinstance(i, bool) or not 1 <= i <= len(procs) or i in seen
                        or does not in ("message", "open", "compare") or (does != "message" and count < 1)):
                    continue
                seen.add(i)
                says = _flat(x.get("says")) if isinstance(x.get("says"), str) else ""
                steps.append({"i": i, "line": procs[i - 1], "does": does, "count": min(max(count, 0), PROC_COUNT_MAX),
                              "when": "before_cart" if str(x.get("when") or "").strip().lower() == "before_cart"
                              else "before_order", "says": _trunc(says or procs[i - 1], 200)})
            self.proc_steps = steps
        except Exception:
            self.proc_steps = []

    def _proc_due(self):
        """The message steps the next procedure message must cover: a before_order step not covered since the last cart
        change, a before_cart step never covered (late beats never). C2 (CF5): what nothing can serve any more is not
        due, so no message stays kept for it and the status line promises nothing: none once no message is left or
        COMPOSE_MAX compose calls were made; no before_order step once the current cart had its compose call (a failed
        one ends it for that cart); no before_cart step after a failed compose or send that covered it."""
        if not self.proc_steps or self.messages_left() < 1 or len(self.proc_composed) >= COMPOSE_MAX:
            return []
        tried = tuple(sorted(self.reg.cart.items())) in self.proc_composed
        return [s for s in self.proc_steps if s["does"] == "message" and s["i"] not in self.proc_gone and (
            s["i"] not in self.proc_said or (s["when"] == "before_order" and self.proc_said[s["i"]] < self.reg.cart_change_step))
            and not (tried and s["when"] == "before_order")]

    def _proc_count(self, s):
        """Listings opened so far (an open step; a compare step in a shop without a compare tool), or shown by comparisons
        (a compare step)."""
        compare = self.roles.get("compare")
        if s["does"] == "compare" and compare and compare.get("ids_arg"):
            return len(self.compared)
        return len(self.reg.inspected)

    def _proc_status(self):
        """The status line's procedure part: the open and compare steps with their counts while exploring, and the message
        steps still due (the system sends that message itself)."""
        out = []
        if self.current_mode() == "explore":
            out += ["%s at least %d listing%s before choosing (%d so far)" % (
                s["does"], s["count"], "" if s["count"] == 1 else "s", self._proc_count(s))
                for s in self.proc_steps if s["does"] in ("open", "compare")]
        due = self._proc_due()
        if due:
            first = not self.reg.cart and self.reg.cart_change_step < 0
            out.append("the system itself tells the shopper " + "; ".join("%s (%s)" % (s["says"], (
                "before the first cart addition" if s["when"] == "before_cart" and first else "right before the order"))
                for s in due))
        return ("shopper's procedure steps: " + "; ".join(out)) if out else ""

    def _compose_details(self, lid):
        """A listing's facts for the compose call: its detail fields, its other short fields and its description, as the
        registry holds them (long texts cut; about 2,500 characters at most)."""
        rec = self.reg.listings.get(lid) or {}
        items = list((rec.get("facts") or {}).items()) if isinstance(rec.get("facts"), dict) else []
        items += [(k, v) for k, v in (rec.get("fields") or {}).items() if isinstance(v, (str, int, float, bool))
                  or (isinstance(v, list) and all(isinstance(x, (str, int, float)) for x in v))]
        if rec.get("desc"):
            items.append(("description", _trunc(_flat(rec["desc"]), 600)))
        out = {}
        for k, v in items:
            k = str(k)
            if k in out:
                continue
            v = _trunc(v, 300) if isinstance(v, str) else v
            if len(json.dumps(dict(out, **{k: v}))) > 2500:
                break
            out[k] = v
        return out

    def _compose_text(self, steps, chosen, also="", heading="CHOSEN (in the cart):"):
        """The compose call's user text in the measured format (c_compose_eval2.user_text): the TELL lines, the optional
        ALSO SAY line, the chosen listings under `heading` (title, price, details; C2, CF4: a before_cart message has
        "ABOUT TO ADD (not in the cart yet):") and the listings looked at (title and price)."""
        r = self.reg

        def price(lid):
            p = (r.listings.get(lid) or {}).get("price")
            return self._money(p) if _is_num(p) else "not stated"
        lines = ["TELL:"] + ["- " + s["says"] for s in steps]
        if also:
            lines += ["", "ALSO SAY: " + also]
        lines += ["", heading]
        for i, lid in enumerate(chosen, 1):
            lines.append("%d. %s | price %s | details: %s" % (i, r.label(lid, 120) or lid, price(lid),
                                                             json.dumps(self._compose_details(lid))))
        seen = list(r.inspected)[-12:]
        lines += ["", "LISTINGS LOOKED AT:"] + (["- %s (%s)" % (r.label(lid, 120) or lid, price(lid)) for lid in seen]
                                                or ["- (none opened)"])
        return "\n".join(lines)

    def _proc_compose(self, steps, chosen, also="", forced=False, key=None, heading="CHOSEN (in the cart):"):
        """One compose call (COMPOSE_PROMPT through the main chain, no reasoning, COMPOSE_SECONDS) writes the message that
        covers `steps` about the `chosen` listings, from the facts the registry holds; `also` (the order-total statement)
        goes in word for word (appended when the answer lacks it). At most one call per cart (or listing, `key`) and
        COMPOSE_MAX per task; it starts only COMPOSE_ROOM seconds or more before the forced finish (inside the forced
        finish: with room for the call and the message). Returns the text, or None (no message; the order goes on)."""
        key = key if key is not None else tuple(sorted(chosen.items() if isinstance(chosen, dict) else chosen))
        if (not steps or not chosen or len(self.proc_composed) >= COMPOSE_MAX or key in self.proc_composed
                or self.money_dead or self.budget_blocked):
            return None
        if self.in_forced_finish or forced:
            if self.time_left() < LLM_RESERVE + COMPOSE_SECONDS:
                return None
        elif self.elapsed() > FORCE_AT - COMPOSE_ROOM:
            return None
        content = self._compose_text(steps, list(chosen), also, heading)
        info = self._model_info(self.model_order[0] if self.model_order else MODELS[0][0])
        if self.cost + (_est_tokens(content) + 800) * info[1] * 1.3 / 1e6 + COMPOSE_MAX_TOKENS * info[3] / 1e6 >= COST_CAP:
            return None
        self.proc_composed.append(key)
        text = self._second_reading(COMPOSE_PROMPT, content, seconds=COMPOSE_SECONDS, max_tokens=COMPOSE_MAX_TOKENS,
                                    raw=True)
        text = _flat(text) if isinstance(text, str) else ""
        if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
            text = text[1:-1].strip()
        if len(text) < 3:   # C2 (CF5): the before_cart steps it covered end; its cart's before_order steps end (_proc_due)
            self.proc_gone.update(s["i"] for s in steps if s["when"] == "before_cart")
            return None
        return text if not also or also in text else text + " " + also

    def _with_total(self, text, also, ask):
        """The combined message's text (the approval question is added after it). C2 (CF3): when it would not fit the
        message field, the procedure content stays whole and the total statement gives way: its short form ("The order
        total is ..."), else none (beyond that, fit_string cuts the end as for any message)."""
        msg = self.roles.get("message") or {}
        hi = (self.roles.props(msg["tool"]).get(msg.get("text_arg")) or {}).get("maxLength") if msg.get("tool") else None
        extra = len(" " + APPROVAL_QUESTION) if ask else 0
        if isinstance(hi, int) and len(text) + extra > hi:
            rest = _flat(text.replace(also, " ")) if also else text
            total = self.reg.total()
            short = ("The order total is %s." % self._money(total)) if total is not None else ""
            text = next((rest + " " + t for t in (also, short) if t and len(rest) + 1 + len(t) + extra <= hi), rest)
        return text

    def _proc_send(self, text, steps):
        """The system sends its procedure message directly (as it sends the order total: gate_message never sees it, so
        the kept message is never refused). True when the shop took it; the steps it covers are then marked."""
        msg = self.roles.get("message")
        if not msg or not msg.get("text_arg") or self.messages_left() < 1:
            return False
        args = dict(msg.get("fixed") or {})
        args[msg["text_arg"]] = fit_string(text, self.roles.props(msg["tool"]).get(msg["text_arg"]) or {})
        args = self.controller_args(msg["tool"], args)
        if args is None:
            return False
        before = len(self.reg.messages)
        self.proc_kind = "procedure"
        try:
            self.execute(msg["tool"], args, "message")
        finally:
            self.proc_kind = None
        sent = len(self.reg.messages) > before and self.reg.messages[-1]["text"] == args[msg["text_arg"]]
        for s in steps if sent else []:
            self.proc_said[s["i"]] = self.step
        return sent

    def _proc_before_cart(self, lid):
        """A before_cart message step is served at the first cart addition: the system writes the message about the
        listing being added (its details) and sends it, and the addition is held once so the model sees the shopper's
        reply. Once per task, whatever happens; without a message (none left, no steps to spare, a failed compose) the
        addition goes through as today."""
        r = self.reg
        if "proc_cart" in self.advice_given or r.cart or r.cart_change_step >= 0 or not isinstance(lid, str):
            return None
        steps = [s for s in self._proc_due() if s["when"] == "before_cart"]
        if not steps:
            return None
        self.advice_given.add("proc_cart")
        if self.messages_left() < 1 or self.steps_left() - self.order_reserve() < 2 or self.time_left() <= MSG_MIN_LEFT:
            return None
        text = self._proc_compose(steps, [lid], key=("listing", lid), heading="ABOUT TO ADD (not in the cart yet):")
        if not text or not self._proc_send(text, steps):
            if ("listing", lid) in self.proc_composed:   # C2 (CF5): a failed compose or send ends the step
                self.proc_gone.update(s["i"] for s in steps)
            return None
        return ("NOT EXECUTED (held once): the request asks to be told something before anything goes into the cart, so "
                "the system sent the shopper: \"%s\" The shopper replied: \"%s\". If the reply does not change the choice, "
                "add %s again; otherwise act on it first." % (_trunc(text, 900), _trunc(_flat(r.messages[-1].get("reply")
                                                                                              or ""), 900), lid))

    def _proc_candidates(self, opened=False):
        """Unread candidates from the searches so far (_open_next's filters: not opened, not in the cart, not sold out,
        within the price cap and the named department), those known to carry the most requirement words first, then the
        cheapest; `opened`: then the opened listings outside the cart, in the same order."""
        out = [c[0] for c in sorted(self._open_next(limit=50), key=lambda c: (-c[1], c[2], c[3]))]
        if opened:
            needs, more = self._needs(), []
            for order, lid in enumerate(self.reg.inspected):
                rec = self.reg.listings.get(lid) or {}
                if lid in self.reg.cart or rec.get("stock") is False or self._dept_ok(lid) is False:
                    continue
                kw, p = self._known_words(lid, opened=True), rec.get("price")
                more.append((-sum(1 for _, w in needs if w <= kw), p if _is_num(p) else float("inf"), order, lid))
            out += [x[3] for x in sorted(more)]
        return out

    def _proc_open(self, lid):
        """The system opens one listing with the detail tool (the tool that shows details, when the detail tool proved it
        shows none). The result's text, or None when no call fits."""
        detail = self.roles.get("detail")
        if not detail or not detail.get("id_arg"):
            return None
        args = self.controller_args(detail["tool"], dict(detail.get("fixed") or {}, **{detail["id_arg"]: lid}))
        if args is None:
            return None
        red = self._detail_redirect(detail["tool"], args) if SEARCH_V2 else None
        if red:
            return self.execute(red[0], red[1], self.roles.classify(red[0], red[1]))
        return self.execute(detail["tool"], args, "detail")

    def _proc_open_hold(self):
        """An open or compare step whose count is short holds the first order call once (explore mode, a cart, steps to
        spare): the system opens the best unread candidates (_proc_candidates) until the count is reached; a compare step
        (with a compare tool) compares the cart's lines with the best candidates instead. The checkout's steps and
        PROC_OPEN_SPARE stay free. Never a second time, never in wrap mode or the forced finish.
        C2 (CF2): only while the system's other reads may run (_ladder_room: explore mode, so before WRAP_AT; at least 8
        steps spare beyond the checkout's; more than 100 s left, so never within LLM_RESERVE + 30 s), checked before every
        call; when it stops the opening before the count is reached, the order goes on at once (no hold).
        Returns (the hold's text, a note for the order's result): ("", "") when nothing was opened."""
        r = self.reg
        if ("proc_open" in self.advice_given or self.order_tries or not r.cart or self.in_forced_finish
                or self.current_mode() != "explore" or not self._ladder_room()):
            return "", ""
        short = [s for s in self.proc_steps if s["does"] in ("open", "compare") and self._proc_count(s) < s["count"]]
        room = self.steps_left() - self.order_reserve() - PROC_OPEN_SPARE
        if not short or room < 1:
            return "", ""
        self.advice_given.add("proc_open")
        compare = self.roles.get("compare")
        start, texts, opened, compared, stopped = self.step, [], [], [], []

        def more():
            if self.finished or self.step - start >= room:
                return False
            if not self._ladder_room():   # C2 (CF2): no time or steps for more reading
                stopped.append(True)
                return False
            return True
        for s in short:
            need = s["count"] - self._proc_count(s)
            if need <= 0:
                continue
            by_compare = bool(compare and compare.get("ids_arg")) and (s["does"] == "compare" or not self.roles.get("detail"))
            if by_compare:
                fresh = [x for x in self._proc_candidates(opened=s["does"] == "compare")
                         if x not in (self.compared if s["does"] == "compare" else r.inspected)]
                lines = list(r.cart) if s["does"] == "compare" else []   # the pick goes side by side with the others
                group = list(dict.fromkeys(lines + fresh[:max(0, need - len([x for x in lines if x not in self.compared]))]))
                for args in self._compare_chunks(compare, group):
                    if not more():
                        break
                    texts.append(self.execute(compare["tool"], args, "compare"))
                    compared += [x for x in args[compare["ids_arg"]] if x not in compared]
                continue
            for lid in self._proc_candidates()[:need]:
                if not more():
                    break
                text = self._proc_open(lid)
                if text is not None:
                    texts.append(text)
                    opened.append(lid)
        if self.step == start:
            return "", ""
        did = []
        if opened:
            did.append("opened %d more listing%s (%s)" % (len(opened), "" if len(opened) == 1 else "s", ", ".join(opened)))
        if compared:
            did.append("compared %s" % ", ".join(compared))
        asks = " and ".join("%s at least %d listing%s (%d so far)" % (s["does"], s["count"], "" if s["count"] == 1 else "s",
                                                                    self._proc_count(s)) for s in short)
        if stopped:
            return "", ("System: the request asks to %s before choosing; the system %s, then time or steps ran short, so "
                        "the order went on.\n" % (asks, " and ".join(did) or "looked at more listings"))
        return ("NOT EXECUTED (the order is held once): the request asks to %s before choosing, so the system %s:\n%s\nIf "
                "one of them fits better than the cart, change the cart; otherwise call the order tool again." % (
                    asks, " and ".join(did) or "looked at more listings", "\n".join(_trunc(t, 2500) for t in texts))), ""

    def checkout_prep(self, forced=False, keep=None):
        """Pre-checkout sequence within a step budget. Returns (reason or None, log).

        `keep` steps always stay free for the order itself and one retry after a refusal; the optional steps are
        spent in this order: cart view (when the cart is uncertain), stock/price re-checks, order-total message.
        Unless forced, a shopper note or a price change that these steps bring is handed back to the model."""
        r = self.reg
        log = []
        if keep is None:
            keep = 2 if forced else 4
        if DURABLE_SOLD_MARK:   # round 16: a line marked gone and not seen since is re-opened before it is withheld
            skey = r.role.get("stock")
            for lid in r.cart:
                rec = r.listings.get(lid) or {}
                mark = rec.get("sold_mark_step")
                if mark is not None and ((rec.get("seen") or {}).get(skey, -1) if skey else -1) <= mark:
                    r.viewed_step[lid] = -1
        view = self.roles.get("cart_view")
        compare = self.roles.get("compare")
        msg = self.roles.get("message")
        notes_before = {t for _, t in r.notes}
        prices_before = {lid: (r.listings.get(lid) or {}).get("price") for lid in r.cart}

        def spare():
            return self.steps_left() - keep

        def wants_message():
            return bool(msg and self.messages_left() >= 1 and r.last_total_statement_step() < r.cart_change_step
                        and self.time_left() > MSG_MIN_LEFT)

        def time_ok():
            return not forced or self.time_left() > VIEW_MIN_LEFT

        def news():
            """New shopper notes (by text: a repeated copy is not new) and, once, carted price changes; with them
            everything else the checks found (sold-out lines, price changes)."""
            found = []
            fresh = list(dict.fromkeys(t for _, t in r.notes if t not in notes_before))
            if fresh:
                found.append("SHOPPER NOTE during the checkout checks (act on it): " + " / ".join(fresh))
            moved = []
            for lid, old in prices_before.items():
                new = (r.listings.get(lid) or {}).get("price")
                if lid in r.cart and _is_num(old) and _is_num(new) and new != old:
                    moved.append("%s (%s) from %s to %s" % (lid, r.label(lid, 50),
                                                            _fmt_num(old), _fmt_num(new)))
            if moved and (fresh or "price" not in self.advice_given):
                self.advice_given.add("price")
                total = r.total()
                found.append("PRICE CHANGED for %s; the cart total is now %s. Re-check the budget and whether another "
                             "listing is now the better choice" % ("; ".join(moved), _fmt_num(total) if total is not None else "unknown"))
            if not found:
                return ""
            gone = [lid for lid in r.cart if (r.listings.get(lid) or {}).get("stock") is False]
            if gone:
                found.append("Carted items no longer in stock: %s" % "; ".join(
                    "%s (%s)" % (g, r.label(g)) for g in gone))
            return " ".join(_sentence(f) for f in found) + " Fix the cart if needed, then call the order tool again"

        # 1. the true cart contents
        if view and (not r.cart_known or r.cart_view_step < max(r.cart_change_step, r.last_note_step)) \
                and spare() >= 1 + (1 if wants_message() else 0):
            args = self.controller_args(view["tool"], dict(view.get("fixed") or {}))
            if args is not None:
                self.execute(view["tool"], args, "cart_view")
                log.append("viewed the cart")
        if not r.cart:
            found = "" if forced else news()
            return "the cart is empty" + ((". " + found) if found else ""), log
        # 2. stock and price of every carted item, after the last cart change and the last note
        since = max(r.cart_change_step, r.last_note_step, 0)
        stale = [lid for lid in r.cart if r.viewed_step.get(lid, -1) < since]
        reopened = []      # what the re-opens returned (handed to the model when the stock field is unknown)
        if stale and time_ok():
            chunks = self._compare_chunks(compare, stale) if compare and len(stale) > 1 else []
            left = [] if chunks else list(stale)
            for args in chunks:
                if spare() < 1 + (1 if wants_message() else 0) or not time_ok():
                    break
                reopened.append(self.execute(compare["tool"], args, "compare"))
                group = list(args[compare["ids_arg"]])
                log.append("compared %d carted items" % len(group))
                # listings the shop did not show (an empty answer to a long id list): open them one by one
                left += [lid for lid in group if lid in stale and r.viewed_step.get(lid, -1) < self.step and lid not in left]
            for lid in left:
                room = spare() - (1 if wants_message() else 0)
                if room < 1 or not time_ok():
                    break
                self._view_for_stock(lid, log, allowed=min(2, room), texts=reopened)
        found = "" if forced else news()
        if found:
            return found, log
        if reopened and r.role.get("stock") is None and not forced and "stockblind" not in self.advice_given:
            self.advice_given.add("stockblind")   # once: the system cannot read this shop's stock field
            return ("the system re-opened the carted listings but cannot tell from this shop's fields whether they can "
                    "still be bought. Check them below: if every carted item is still available, call the order tool "
                    "again; otherwise fix the cart first.\n" + _trunc("\n".join(reopened), 4000)), log
        gone = [lid for lid in r.cart if (r.listings.get(lid) or {}).get("stock") is False]
        if gone and not forced:
            names = "; ".join("%s (%s)" % (g, r.label(g)) for g in gone)
            return ("these carted items are no longer in stock: %s. Remove them and add the next best items that meet "
                    "every requirement, then call the order tool again" % names), log
        budget = self.plan.get("budget")
        if _is_num(budget) and not forced and "over %s" % budget not in self.advice_given:   # once per budget value
            source = ("from the shopper's note at step %d" % self.budget_changes[-1][0]) if self.budget_changes \
                else "from the request"
            source += "; a later note may have changed it"
            if _per_item_scope(self.plan.get("budget_scope")):   # a budget per item
                over = [lid for lid in r.cart if _is_num((r.listings.get(lid) or {}).get("price"))
                        and r.listings[lid]["price"] > budget + 1e-9]
                if over:
                    self.advice_given.add("over %s" % budget)
                    return ("the price of %s is above the budget of %s per item (%s); fix the cart, then call the "
                            "order tool again" % (r.label(over[0]) or over[0], _fmt_num(budget), source)), log
            else:
                total = r.total()
                if total is not None and total > budget + 1e-9:
                    self.advice_given.add("over %s" % budget)
                    return ("the cart total %s is above the budget %s (%s); fix the cart, then call the order tool "
                            "again" % (_fmt_num(total), _fmt_num(budget), source)), log
        # 3. tell the shopper the exact order total after the last cart change
        if wants_message() and spare() >= 1:
            text = self.total_statement()
            ask = bool(text) and self.plan.get("approval") is True and not forced and "approval" not in self.advice_given
            covers = self._proc_due() if PROCEDURE_GATE and text and self.proc_steps and self.messages_left() == 1 else []
            if covers:   # round 27 (item C): one message left: the procedure message carries the total (and the approval)
                composed = self._proc_compose(covers, dict(r.cart), also=text, forced=forced)
                text, covers = (self._with_total(composed, text, ask), covers) if composed else (text, [])
            args = None
            if text:
                args = dict(msg.get("fixed") or {})
                args[msg["text_arg"]] = fit_string(text + (" " + APPROVAL_QUESTION if ask else ""),
                                                   self.roles.props(msg["tool"]).get(msg["text_arg"]) or {})
                args = self.controller_args(msg["tool"], args)
            if args is not None:
                self.execute(msg["tool"], args, "message")
                sent = bool(r.messages) and r.messages[-1]["text"] == args[msg["text_arg"]]
                if sent:
                    r.messages[-1]["kind"] = "total"
                    for s in covers:   # round 27 (item C)
                        self.proc_said[s["i"]] = self.step
                log.append("told the shopper the order total" + (" in the message the request asks for" if covers else ""))
                found = "" if forced else news()
                if ask and sent:   # once: the shopper's answer goes to the model before ordering, with any note
                    self.advice_given.add("approval")
                    asked = ("the shopper was asked to approve the order and replied: \"%s\". If the reply approves "
                             "it, call the order tool again; otherwise act on it first"
                             % _trunc(_flat(r.messages[-1].get("reply") or ""), 900))
                    return (_sentence(found) + " " + asked[0].upper() + asked[1:]) if found else asked, log
                if found:
                    return found, log
        # 4. round 27 (PROCEDURE_GATE): the message the request asks for, right before the order (a message left)
        if (PROCEDURE_GATE and self.proc_steps and msg and r.cart and self.messages_left() >= 1 and spare() >= 1
                and self.time_left() > MSG_MIN_LEFT):
            covers = self._proc_due()
            text = self._proc_compose(covers, dict(r.cart), forced=forced) if covers else None
            if text and self._proc_send(text, covers):
                log.append("sent the shopper the message the request asks for")
                found = "" if forced else news()
                if found:
                    return found, log
        return None, log

    def plan_gap(self):
        """A mismatch between the first reading of the request (products and quantities) and the cart, or ''."""
        prods = self.plan.get("products") if isinstance(self.plan.get("products"), list) else []
        prods = [p for p in prods if isinstance(p, dict)]
        if not prods:
            return ""
        qtys = [_as_int(p.get("qty")) for p in prods]
        want_items = sum(q for q in qtys if q and q > 0) if all(q and q > 0 for q in qtys) else None
        have_lines, have_items = len(self.reg.cart), sum(self.reg.cart.values())
        if have_lines < len(prods) or (want_items is not None and have_items != want_items):
            return ("The first reading of the request lists %d product(s) with %s item(s) in total, but the cart has "
                    "%d line(s) with %d item(s)." % (len(prods), want_items if want_items is not None else "some",
                                                    have_lines, have_items))
        return ""

    def do_order(self, name, args):
        """The model asked to place the order: run the pre-checkout sequence, then order."""
        if self.finished:
            return "The episode has finished.", False
        if SEARCH_V2 and self.reg.cart and self.dept_order_bounces < 2:
            wrong = [k for k in self.reg.cart if self._dept_ok(k) is False]
            if wrong:   # round 13: at most twice per task; the forced finish still orders what the cart holds
                self.dept_order_bounces += 1
                return ("NOT EXECUTED: %s %s in another shop department (%s), but the request names \"%s\": only "
                        "listings of that department fit. Replace %s with a fitting listing of that department."
                        % (", ".join(wrong), "is" if len(wrong) == 1 else "are",
                           ", ".join(sorted({str(self._listing_dept(k)) for k in wrong})), self._dept_names(),
                           "it" if len(wrong) == 1 else "them")), False
        gap = self.plan_gap()
        if gap and "plan" not in self.advice_given and self.reg.cart:
            self.advice_given.add("plan")   # once: the first reading of the request may be wrong
            return ("NOT EXECUTED: " + gap + " Make sure every product of the request is in the cart in its quantity; "
                    "if the cart is right as it is, call the order tool again."), False
        left = self.questions_left()
        if (left > 0 and not self.order_tries and "unused" not in self.advice_given and self.current_mode() == "explore"
                and self.roles.tool("message") and self.reg.cart):
            self.advice_given.add("unused")   # once, before the first order: hidden needs count only when asked
            before = self.step
            sent = self._send_planned_questions() if SYSTEM_QUESTIONS else []   # round 21 (stage C, a)
            if sent:
                return ("NOT EXECUTED (the order is held once): %d question message%s still unused, and hidden needs "
                        "count only when asked, so the system %s %s to the shopper:\n%s\n%sA requirement the shopper "
                        "states is binding (the system adds it to the requirement checklist): if the cart does not meet "
                        "it, fix the cart first; otherwise call the order tool again."
                        % (left, " was" if left == 1 else "s were",
                           "tried to send" if any(h == "refused" for _, _, h in sent) else "sent",
                           "the planned question" if len(sent) == 1 else "%d planned questions" % len(sent),
                           self._asked_text(sent), self._more_allowed())), self.step != before
            return ("NOT EXECUTED: %d question message%s still unused, and hidden needs count only when you ask about "
                    "them. Ask about properties not covered yet, or call the order tool again if you are sure."
                    % (left, " is" if left == 1 else "s are")), False
        pre, opened = "", False   # round 27 (C2, CF2): a hold the time guard stopped leaves a note; the order goes on
        if PROCEDURE_GATE and self.proc_steps:   # round 27 (item C): open or compare the stated number first (held once)
            before = self.step
            held, pre = self._proc_open_hold()
            if held:
                return held, self.step != before
            opened = self.step != before
        points = self._cart_check() if CHECKLIST else self._cart_reading()
        if points:
            return pre + ("NOT EXECUTED: %s found points to verify: %s. Check each against the listing pages; fix the cart "
                          "if a point holds; if none holds, call the order tool again."
                          % ("the requirement check" if CHECKLIST else "a second reading of the cart",
                             "; ".join("(%d) %s" % (i + 1, t) for i, t in enumerate(points)))), opened
        if self.reg.cart:
            self.order_tries += 1   # an order on an empty cart is no order try (the unused-questions reminder stays)
        before = self.step
        reason, log = self.checkout_prep(forced=False, keep=2 if self.current_mode() != "explore" else 4)
        done = ("System checks: " + "; ".join(log) + ".\n") if log else ""
        if reason:
            return pre + done + "NOT EXECUTED: " + _sentence(reason), self.step != before or opened
        final = self.order_args(name, args)
        out = self.execute(name, final if final is not None else args, "order")
        if COPY_AFTER_SOLD_OUT and self.last_refused and not self.finished:   # round 23
            out += self._swap_in_copy()
        return pre + done + out, True

    def _copy_requirements(self):
        """Round 23: (property, value) of every active stated or revealed condition of the requirement list."""
        out = []
        for it in self.checklist:
            if it.get("active") and it.get("kind") == "must":
                t = re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or ""))
                if ":" in t:
                    p, v = t.split(":", 1)
                    if p.strip() and v.strip():
                        out.append((p.strip(), v.strip()))
        return out

    def _copy_open_args(self, lid):
        """Round 23: (tool, args) to open one listing with a tool known to show details (else the detail role's tool),
        or None."""
        detail = self.roles.get("detail") or {}
        tools = [t for t, shows in self.detail_tools.items() if shows]
        if detail.get("tool") and detail["tool"] not in tools and self.detail_tools.get(detail["tool"]) is not False:
            tools.append(detail["tool"])
        for tool in tools[:1]:
            id_arg = detail.get("id_arg") if tool == detail.get("tool") else self._single_id_arg(tool)
            if not id_arg:
                continue
            args = dict(detail.get("fixed") or {}) if tool == detail.get("tool") else {}
            args[id_arg] = lid
            args = self.controller_args(tool, args)
            if args is not None:
                return tool, args
        return None

    def _swap_in_copy(self):
        """Round 23: right after an order refused because the only cart line sold out (the note reading marked it), look
        for an identical listing of it and put that in the cart instead. A candidate has the same title (letters and
        digits), the same department, no higher price, a price within the budget and is in stock. It passes when its
        details share no field with the sold-out listing's that shows another value ("options" aside) and show every
        requirement of the list that the sold-out listing showed in a field named after the requirement. Candidates
        already opened are checked first (no step); otherwise one search for the title, then candidates in id order (the
        shop's order), each opened if needed, at most COPY_MAX_OPENS. Once per task; one product, one cart line (more
        than one unit only with quantity arguments on both cart tools); not when the cheapest is wanted; only while the
        steps left after the rule still cover the checkout reserve, and the time before each call. Returns the text added
        to the order call's result ("" when the rule does not act), with the shopper notes its calls brought. A fault
        never ends the task (Stop still does).
        Review (round 23): the budget; a cart line of several units without quantity arguments; notes forwarded; the
        copies checked named in the text; the rule's search leaves no "already ran" bounce; a query cut at the length
        limit drops the cut-off word; both cart calls are validated before the removal; time checked before each call.
        Review 23b: only notes new to the agent are forwarded (the refusal's own note comes again with the next call);
        the query cut drops only letters and digits cut off inside a word; one clock check covers both cart calls; a
        candidate that cannot be opened is skipped; the text says when copies were found but none could be opened."""
        notes = []
        try:
            prods = self.plan.get("products") if isinstance(self.plan.get("products"), list) else []
            if "copy" in self.advice_given or len(self.reg.cart) != 1 or len(prods) != 1:
                return ""
            gone = next(iter(self.reg.cart))
            rec = self.reg.listings.get(gone) or {}
            facts, title, price = rec.get("facts"), rec.get("title"), rec.get("price")
            search, add, rem = self.roles.get("search"), self.roles.get("cart_add"), self.roles.get("cart_remove")
            qty = self.reg.cart.get(gone, 1) or 1
            if (rec.get("stock") is not False or self._wants_cheapest() or self.current_mode() == "forced"
                    or not isinstance(facts, dict) or not facts or not isinstance(title, str) or not _title_key(title)
                    or not _is_num(price) or not search or not search.get("query_arg") or not add or not rem
                    or not add.get("id_arg") or not rem.get("id_arg") or self.time_left() < ENV_MIN_LEFT + 30.0
                    or (qty > 1 and not (add.get("qty_arg") and rem.get("qty_arg")))):
                return ""
            self.advice_given.add("copy")
            dept, key, reqs = self._listing_dept(gone), _title_key(title), self._copy_requirements()
            known = {t for _, t in self.reg.notes}   # review 23b: the refusal's own note, queued again, is not new

            def call(tool, args, role, clock=True):
                if self.finished or (clock and self.time_left() < ENV_MIN_LEFT + 10.0):
                    return False
                before = len(self.reg.notes)
                self.execute(tool, args, role)
                fresh = []
                for _, t in self.reg.notes[before:]:
                    if t not in known:
                        known.add(t)
                        fresh.append(t)
                if fresh:
                    notes.append("SHOPPER NOTE (act on it): " + " / ".join(fresh))
                return True

            def told(text):
                return (("\n\n" + text) if text else "") + (("\n" + "\n".join(notes)) if notes else "")

            def row_ok(lid):
                r = self.reg.listings.get(lid) or {}
                return (lid != gone and _title_key(r.get("title")) == key and r.get("stock") is True
                        and _is_num(r.get("price")) and r["price"] <= price and not self._over_budget(lid)
                        and (dept is None or self._listing_dept(lid) == dept))

            def why_not(lid):
                r = self.reg.listings.get(lid) or {}
                f = r.get("facts")
                if r.get("stock") is not True:
                    return "not in stock"
                if not isinstance(f, dict) or not f:
                    return "no details shown"
                c = _fact_conflicts(facts, f)
                if c:
                    return "its %s differs" % c[0]
                miss = [(p, v) for p, v in reqs if _shown_in_named_field(p, v, facts) and not _shown_in_named_field(p, v, f)]
                return ("no %s field showing %s" % miss[0]) if miss else ""

            def room(extra):
                return self.steps_left() - extra >= self.order_reserve()

            pick, tested, searched, checked, found = None, set(), False, [], 0
            for lid in sorted(l for l in self.reg.listings if row_ok(l)
                              and isinstance(self.reg.listings[l].get("facts"), dict)):
                tested.add(lid)
                reason = why_not(lid)
                if not reason:
                    pick = lid
                    break
                checked.append((lid, reason))
            if pick is None:
                if not room(1 + 1 + 2):      # the search, one open, the swap
                    return told("")
                spec = self.roles.props(search["tool"]).get(search["query_arg"])
                hi = spec.get("maxLength") if isinstance(spec, dict) else None
                hi = hi if isinstance(hi, int) and not isinstance(hi, bool) and hi > 0 else 200
                args = dict(search.get("fixed") or {})
                args[search["query_arg"]] = _cut_query(title, hi)
                args = self.controller_args(search["tool"], args)
                if args is None or not call(search["tool"], args, "search"):
                    return told("")
                self.search_seen.pop(search["tool"] + _dump(args), None)   # its result never reached the model
                searched = True
                opens = 0
                cands = sorted(l for l in self.reg.listings if row_ok(l) and l not in tested)
                found = len(cands)
                for lid in cands:
                    if opens >= COPY_MAX_OPENS or self.finished:
                        break
                    if not isinstance(self.reg.listings[lid].get("facts"), dict):
                        if not room(1 + 2):
                            break
                        how = self._copy_open_args(lid)
                        if how is None:
                            continue
                        opens += 1
                        if not call(how[0], how[1], "detail"):
                            break
                    reason = why_not(lid)   # the open may have shown it out of stock
                    if not reason and row_ok(lid):
                        pick = lid
                        break
                    checked.append((lid, reason or "not taken"))
            if self.finished:
                return told("")
            if pick is None:
                if not searched and not checked:
                    return told("")
                return told("The system looked for an identical in-stock listing of the sold-out %s (same title and "
                            "department, no higher price, within the budget) whose details show the requirements as the "
                            "sold-out one did: %s." % (gone, ("checked %s; none qualified" % ", ".join(
                                "%s (%s)" % (l, r) for l, r in checked)) if checked else
                                ("the title search found %d candidate%s, but none could be opened to read its details"
                                 % (found, "" if found == 1 else "s")) if found else "the title search found none"))
            r_args = dict(rem.get("fixed") or {})
            r_args[rem["id_arg"]] = gone
            a_args = dict(add.get("fixed") or {})
            a_args[add["id_arg"]] = pick
            if rem.get("qty_arg"):
                r_args[rem["qty_arg"]] = qty
            if add.get("qty_arg"):
                a_args[add["qty_arg"]] = qty
            r_args = self.controller_args(rem["tool"], r_args)
            a_args = self.controller_args(add["tool"], a_args)
            if (r_args is None or a_args is None or not room(2) or self.finished
                    or self.time_left() < ENV_MIN_LEFT + 10.0):    # review 23b: one clock check for both cart calls
                return told("" if self.finished else "The system found %s, an identical in-stock listing of the "
                            "sold-out %s, but could not swap it into the cart%s." % (
                                pick, gone, "" if room(2) else " with the steps left"))
            if not call(rem["tool"], r_args, "cart_remove", clock=False) or gone in self.reg.cart:
                return told("" if self.finished else "The system found %s, an identical in-stock listing of the "
                            "sold-out %s, but the shop did not take %s out of the cart." % (pick, gone, gone))
            try:
                call(add["tool"], a_args, "cart_add", clock=False)
            except Stop:
                raise
            except Exception:
                pass
            if pick not in self.reg.cart:
                return told("" if self.finished else "The system took the sold-out %s out of the cart; adding its "
                            "identical in-stock listing %s did not go through, so the cart is empty." % (gone, pick))
            shown = [("%s: %s" % (p, v)) for p, v in reqs if _shown_in_named_field(p, v, facts)]
            return told("The system replaced the sold-out %s in the cart with %s, an identical listing that is in stock "
                        "(same title%s, price %s%s). Call the order tool again."
                        % (gone, pick, " and department" if dept else "",
                           _fmt_num((self.reg.listings.get(pick) or {}).get("price")),
                           ("; its details show " + "; ".join(shown) + " as the sold-out one did") if shown else ""))
        except Stop:
            raise
        except Exception:
            return ("\n" + "\n".join(notes)) if notes else ""

    def _guard_fits(self, lid, gone_depts, kind_words):
        """Round 28 (DECLINE_GUARD): an opened listing the code itself sees meet every condition, exact-named fields
        first: _fits_by_details (opened, within the budget, not in another department, every "property: value" line held
        by a detail field whose name contains the property) and every such line also held when only the fields named
        exactly like the property count where the listing has any (_detail_holds, exact_first); known in stock, never a
        listing the shopper said was gone. Exclusions (review D1): every "must not" line must be readable ("property:
        value", no comparison) and its value must stand in no detail field at all. The department (review R3): the
        request's department rule holds it (_dept_ok), or when that rule is not active, the department of a listing
        that sold out from the cart. The product kind (review 28b): the title holds the head noun of the product's kind
        (kind_words: _kind_heads of the plan's product, "pants" or "jeans" for "pair of pants or jeans")."""
        rec = self.reg.listings.get(lid) or {}
        if rec.get("sold_mark_step") is not None or rec.get("stock") is not True or not self._fits_by_details(lid):
            return False
        musts = [it for it in self.checklist if it.get("active") and it.get("kind") == "must"]
        if not musts or any(self._detail_holds(lid, it.get("text"), exact_first=True) is not True for it in musts):
            return False
        facts = rec.get("facts") if isinstance(rec.get("facts"), dict) else {}
        for it in self.checklist:
            if not (it.get("active") and it.get("kind") == "must_not"):
                continue
            if self._detail_holds(lid, it.get("text"), exact_first=False) is not False:
                return False      # unreadable, or held
            text = re.sub(r"^must not:\s*", "", re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or "")), flags=re.I)
            words = _need_words(text.split(":", 1)[1] if ":" in text else text)
            if words and any(words <= _shop_words(_flat(v)) for v in facts.values()):
                return False      # the excluded value stands in a field of another name
        ok = self._dept_ok(lid)
        if ok is None:
            dept = self._listing_dept(lid)
            ok = dept is not None and dept in gone_depts
        return ok is True and bool(kind_words) and bool(kind_words & _shop_words(rec.get("title") or ""))

    def _decline_guard(self):
        """Round 28 (DECLINE_GUARD, owner: group 2 option 1): the forced finish is about to decline with an empty cart
        after a cart line sold out (a shopper's note marked it: sold_mark_step) and after the shop refused an order (so
        the events a first order attempt sets off have come). For a one-product order with a stated quantity, the
        cheapest opened listing that passes _guard_fits (then the smallest id) is added, so the forced finish orders it
        instead of declining. Needs the hard stop's two steps (add, order), a plain add tool (no basket-setting tool),
        and ENV_MIN_LEFT + 30 s; once per task. Returns None when it does nothing, True when the add's reply has the
        shape of an accepted add of the sold-out line made before its sell-out mark (the order follows), False when the
        add was sent but was refused, replied in another shape, brought a shopper note, or left the pick no fit
        (review R1, R7, 28b): then the forced finish declines with the step that is left. Stop is raised as elsewhere;
        any other fault: None before the add, False after it."""
        sent = False
        try:
            if self.reg.cart or "decline_guard" in self.advice_given or self.steps_left() < 2 or self.finished:
                return None
            gone = [k for k, r in self.reg.listings.items() if isinstance(r, dict) and r.get("sold_mark_step") is not None]
            prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
            add = self.roles.get("cart_add")
            if (not gone or self.order_refusals < 1 or len(prods) != 1 or not add or not add.get("id_arg")
                    or not self.roles.get("order") or self.roles.get("cart_set")
                    or self.time_left() < ENV_MIN_LEFT + 30.0):
                return None
            qty = prods[0].get("qty")
            if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1 or (qty > 1 and not add.get("qty_arg")):
                return None
            marks = {k: self.reg.listings[k]["sold_mark_step"] for k in gone}
            ok_shapes = {shape for k, mark in marks.items() for ids, shape, st, ref in self.add_shapes
                         if k in ids and st < mark and not ref}
            if len(ok_shapes) != 1:   # reviews 28b-28d: the accepted adds of the sold-out line before its mark all
                return None           # replied alike (one shape), so a failed add cannot pass for a good one
            what = prods[0].get("what") if isinstance(prods[0].get("what"), str) else ""
            if not what.strip():
                cats = [it for it in self.checklist if it.get("active") and it.get("kind") == "category"]
                kind = re.sub(r"^\[[^\]]*\]\s*", "", str(cats[0].get("text") or "")) if cats else ""
                what = kind.split(":", 1)[1] if ":" in kind else ""
            kind_words = _kind_heads(what)
            if not kind_words:
                return None
            depts = {d for d in (self._listing_dept(k) for k in gone) if d}
            fits = [lid for lid in sorted(self.reg.inspected) if self._guard_fits(lid, depts, kind_words)]
            if not fits:
                return None
            pick = min(fits, key=lambda lid: (self.reg.listings[lid]["price"], lid))
            args = dict(add.get("fixed") or {})
            args[add["id_arg"]] = pick
            if add.get("qty_arg"):
                args[add["qty_arg"]] = qty
            args = self.controller_args(add["tool"], args)
            if args is None:
                return None
            self.advice_given.add("decline_guard")
            notes_before = len(self.reg.notes)
            sent = True
            self.execute(add["tool"], args, "cart_add")
            _, shape, _, ref = self.add_shapes[-1] if self.add_shapes else (None, None, None, True)
            if (ref or self.last_refused or shape not in ok_shapes or len(self.reg.notes) != notes_before
                    or self.finished or not self._guard_fits(pick, depts, kind_words)):
                return False
            return True
        except Stop:
            raise
        except Exception:
            return False if sent else None

    def _fill_fits(self, lid, i, heads):
        """Round 30 (FINISH_FILL): an opened listing the code proves for product i of a multi-product plan: in stock, never
        said gone, its title holding a head noun of the product's kind, not in another department, every "property:
        value" line of product i and of the whole plan held by its detail fields (the exact-named field first, and by a
        field named after the property), every exclusion readable and its value in no detail field."""
        rec = self.reg.listings.get(lid) or {}
        facts = rec.get("facts")
        if (rec.get("sold_mark_step") is not None or rec.get("stock") is not True or not _is_num(rec.get("price"))
                or lid not in self.reg.inspected or not isinstance(facts, dict) or not facts
                or not (heads & _shop_words(rec.get("title") or "")) or self._dept_ok(lid) is False):
            return False
        items = [it for it in self.checklist if it.get("active") and it.get("product") in (i, None)]
        musts = [it for it in items if it.get("kind") == "must"]
        if not musts or any(self._detail_holds(lid, it.get("text"), exact_first=True) is not True
                            or self._detail_holds(lid, it.get("text"), exact_first=False) is not True for it in musts):
            return False
        for it in items:
            if it.get("kind") != "must_not":
                continue
            if self._detail_holds(lid, it.get("text"), exact_first=False) is not False:
                return False
            text = re.sub(r"^must not:\s*", "", re.sub(r"^\[[^\]]*\]\s*", "", str(it.get("text") or "")), flags=re.I)
            words = _need_words(text.split(":", 1)[1] if ":" in text else text)
            if words and any(words <= _shop_words(_flat(v)) for v in facts.values()):
                return False
        return True

    def _finish_fill(self):
        """Round 30 (FINISH_FILL, owner: "fix these logic errors"): the forced finish is about to order the cart of a
        multi-product plan, and the cart holds fewer lines than the plan has products. Each product that no cart line names
        (no head noun of its kind in the line's title) gets the cheapest opened listing _fill_fits proves for it, with the
        product's quantity, the order total staying within the budget. It acts only when every cart line names exactly one
        product, each missing product states its quantity, plain add and remove tools exist (with quantity arguments when
        a quantity is above 1), and the steps cover the additions, their removal, the order and a retry. All or nothing
        (review 30): a refused addition, a shopper note with one, or an addition that cannot be sent takes the fill's own
        lines out again (_undo_fill). Otherwise (and on any fault but Stop) today's order of the cart as it is goes on."""
        try:
            prods = [p for p in (self.plan.get("products") or []) if isinstance(p, dict)]
            add = self.roles.get("cart_add")
            if (len(prods) < 2 or "finish_fill" in self.advice_given or not self.reg.cart or not add
                    or not add.get("id_arg") or self.roles.get("cart_set") or self.time_left() < ENV_MIN_LEFT + 30.0
                    or len(self.reg.cart) >= len(prods)
                    or any((self.reg.listings.get(k) or {}).get("stock") is False for k in self.reg.cart)):
                return
            heads = [_kind_heads(p.get("what") if isinstance(p.get("what"), str) and p.get("what").strip()
                                 else p.get("category")) for p in prods]
            if not all(heads):
                return
            covered = set()
            for lid in self.reg.cart:
                title = _shop_words((self.reg.listings.get(lid) or {}).get("title") or "")
                hits = [i for i, h in enumerate(heads) if h & title]
                if len(hits) != 1 or hits[0] in covered:
                    return                     # a line naming no product, several, or the same product twice
                covered.add(hits[0])
            missing = [i for i in range(len(prods)) if i not in covered]
            rem = self.roles.get("cart_remove")
            if not missing or not rem or not rem.get("id_arg") or self.steps_left() < 2 * len(missing) + 2:
                return                         # review 30 D2: the steps to take the fill out again, plus the order
            qtys = []
            for i in missing:
                q = prods[i].get("qty")
                if (not isinstance(q, int) or isinstance(q, bool) or q < 1
                        or (q > 1 and not (add.get("qty_arg") and rem.get("qty_arg")))):
                    return
                qtys.append(q)
            prices = [(self.reg.listings.get(k) or {}).get("price") for k in self.reg.cart]
            if not all(_is_num(x) for x in prices):
                return
            total = sum(x * self.reg.cart[k] for x, k in zip(prices, self.reg.cart))
            budget, per_item = self.plan.get("budget"), _per_item_scope(self.plan.get("budget_scope"))
            picks = []
            for i, q in zip(missing, qtys):
                fits = [lid for lid in sorted(self.reg.inspected) if lid not in self.reg.cart and lid not in picks
                        and self._fill_fits(lid, i, heads[i])]
                if _is_num(budget):
                    fits = [lid for lid in fits if (self.reg.listings[lid]["price"] <= budget + 1e-9 if per_item else
                                                    total + self.reg.listings[lid]["price"] * q <= budget + 1e-9)]
                if not fits:
                    return
                pick = min(fits, key=lambda lid: (self.reg.listings[lid]["price"], lid))
                picks.append(pick)
                total += self.reg.listings[pick]["price"] * q
            self.advice_given.add("finish_fill")
            added = []
            for pick, q in zip(picks, qtys):
                args = dict(add.get("fixed") or {})
                args[add["id_arg"]] = pick
                if add.get("qty_arg"):
                    args[add["qty_arg"]] = q
                args = self.controller_args(add["tool"], args)
                if args is None or self.finished or self.time_left() < ENV_MIN_LEFT + 10.0:
                    self._undo_fill(added, rem)   # review 30b: all or nothing
                    return
                notes_before = len(self.reg.notes)
                self.execute(add["tool"], args, "cart_add")
                added.append((pick, q))
                if self.last_refused or len(self.reg.notes) != notes_before or self.finished:
                    self._undo_fill(added, rem)   # review 30 D2: the shopper spoke: the cart goes back as it was
                    return
        except Stop:
            raise
        except Exception:
            return

    def _undo_fill(self, added, rem):
        """Round 30 (review D2): take FINISH_FILL's own additions out again (a refusal or a shopper note came with one),
        so the order goes on with the cart as it was; one removal per added line, while the episode runs."""
        for pick, q in added:
            if self.finished or pick not in self.reg.cart or self.time_left() < ENV_MIN_LEFT + 5.0:
                continue
            args = dict(rem.get("fixed") or {})
            args[rem["id_arg"]] = pick
            if rem.get("qty_arg"):
                args[rem["qty_arg"]] = q
            args = self.controller_args(rem["tool"], args)
            if args is not None:
                self.execute(rem["tool"], args, "cart_remove")

    def _drop_sold_out_lines(self):
        """Round 9: before the forced order, remove the cart lines known to be sold out while other lines can still be
        bought and the steps allow it (one removal each, the order and a retry). A line that cannot be bought would
        spoil the order of the others."""
        rem = self.roles.get("cart_remove")
        gone = [k for k in self.reg.cart if (self.reg.listings.get(k) or {}).get("stock") is False]
        if not rem or not gone or len(gone) == len(self.reg.cart) or self.steps_left() < len(gone) + 2:
            return
        for lid in gone:
            for _ in range(min(5, max(1, int(self.reg.cart.get(lid, 1) or 1)))):
                if (lid not in self.reg.cart or self.finished or self.time_left() < ENV_MIN_LEFT + 10.0
                        or self.steps_left() < 3):
                    break
                args = dict(rem.get("fixed") or {})
                if rem.get("id_arg"):
                    args[rem["id_arg"]] = lid
                if rem.get("qty_arg"):
                    args[rem["qty_arg"]] = self.reg.cart.get(lid, 1)
                args = self.controller_args(rem["tool"], args)
                if args is None:
                    return
                before = dict(self.reg.cart)
                self.execute(rem["tool"], args, "cart_remove")
                if self.reg.cart == before:
                    break   # the shop did not take it out: no second try

    def forced_finish(self):
        """Deterministic end: order a non-empty cart, else decline. A refused finish is retried; a call that was
        neither accepted nor refused is never sent again (the decline comes next)."""
        order_dead = decline_dead = False
        self.in_forced_finish = True
        for attempt in range(3):
            if self.finished or self.time_left() < ENV_MIN_LEFT + 1.0 or self.steps_left() <= 0:
                return
            order = self.roles.get("order")
            if CHECKLIST and attempt == 0:
                self._drop_sold_out_lines()
            if FINISH_FILL and attempt == 0:
                self._finish_fill()     # round 30: a multi-product cart that lacks a product gets a proven listing for it
            if DECLINE_GUARD and attempt == 0 and self._decline_guard() is False:
                order_dead = True       # round 28: the guard's add did not go as before: decline with the step left
            if order and not order_dead and (self.reg.cart or not self.reg.cart_known):
                self.checkout_prep(forced=True, keep=2 if attempt == 0 else 1)
                cart = self.reg.cart
                gone = [l for l in cart if (self.reg.listings.get(l) or {}).get("stock") is False]
                args = self.order_args(order["tool"], {}) if cart and len(gone) < len(cart) else None
                if args is not None and self.steps_left() >= 1:
                    self.execute(order["tool"], args, "order")
                    order_dead = not self.finished and not self.last_refused
                    continue
            decline = self.roles.get("decline")
            if decline and not decline_dead and self.steps_left() >= 1:
                args = self.decline_args(decline["tool"], {})
                if args is not None:
                    self.execute(decline["tool"], args, "decline")
                    decline_dead = not self.finished and not self.last_refused
                    continue
            return

def agent_main(problem_data):
    """Entry point called once per task by the ORO sandbox."""
    agent = None
    try:
        agent = Agent(problem_data)
        return agent.run()
    except Exception as exc:  # last line of defence
        out = agent.dialogue if agent is not None else []
        out.append({"error": _trunc("%s: %s" % (type(exc).__name__, exc), 300)})
        return out


__all__ = ["agent_main"]
