from __future__ import annotations

import json
import re
import time
from typing import Any, Callable

from src.agent.proxy_client import ProxyClient


class Models:
    MAIN = "anthropic/claude-haiku-5.5"
    BACKUP = "openai/gpt-6-luna"
    SETUP = "anthropic/claude-sonnet-5.5"
    JUDGE = "anthropic/claude-sonnet-5.5"
    READ = "anthropic/claude-haiku-5.5"


class Limits:
    TASK_SECONDS = 265.0
    WRAP_UP_SECONDS = 70.0
    FORCE_SECONDS = 28.0
    OBS_CHARS = 16000
    MAX_TURNS = 80
    SEARCH_GAP_LIMIT = 70
    DEFAULT_MESSAGES = 3
    ENV_BATCH = 16
    RECENT_CALLS = 2
    DEFAULT_STEPS = 30


class Patterns:
    ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\-:.]{3,63}$")
    PAGE_ARG = re.compile(r"page|offset|start|first|token|cursor|next|after|skip|from", re.I)
    TOTAL_KEY = re.compile(r"count|total|match|result|found|hits|num", re.I)
    NEXT_KEY = re.compile(r"next|further|more|cursor|continu|token|after", re.I)
    PER_PAGE_KEY = re.compile(r"page|size|per|limit|offset|index|shown|visible", re.I)
    DECLINE_WORD = re.compile(r"refus|declin|cancel|abort|give[_ -]?up|reject|skip|without|no[_ -]?order|quit|stop", re.I)
    ORDER_WORD = re.compile(r"commit|order|buy|purchas|check[_ -]?out|confirm|place|submit|pay|complete", re.I)
    PAGE_WORD = re.compile(r"page", re.I)
    OFFSET_WORD = re.compile(r"offset|first|start|skip|from", re.I)
    FENCE_OPEN = re.compile(r"^```[A-Za-z]*")
    DIGIT = re.compile(r"\d")
    CODE_LIKE = re.compile(r"[A-Za-z0-9_\-]+")
    KEY_SEPARATORS = re.compile(r"[_.]+")
    TOKEN_SPLIT = re.compile(r"[\s.,;:!?()\[\]{}<>\"'`]+")
    INT_TEXT = re.compile(r"\s*-?\d+(\.0+)?\s*")
    NUMBER_TEXT = re.compile(r"\s*-?\d+(\.\d+)?\s*")
    EXPECTED_STEP = re.compile(r"expected (\d+)")


class Prompts:
    SYSTEM = """You are a meticulous shopping assistant. You serve one shopper inside a simulated store, and you can act only through the supplied tools. The task is scored 1 or 0. It scores 1 only if your finish is fully right: the ordered item meets every requirement the shopper stated, every hidden need the shopper reveals when asked, and every change the shopper announces while you work; the quantity and the budget are right; the cheapest (or best) choice is made when the request asks for it; and every rule the request states is followed. If nothing in the store can meet everything, the right finish is to decline, exactly the way the request says.

THE WORLD
- Every tool call uses one step, including calls that fail or return errors, and the number of steps is limited. Model thinking is free; steps are not.
- You may put several tool calls in one reply when none depends on another's result (for example, opening the details of several listings at once). They run in order. Never put an order or a decline together with other calls.
- Tool names, arguments and the shape of results differ from store to store. Read the tool descriptions and the JSON schemas carefully and use exactly the argument names and allowed values they define. Learn from the first results which tool shows which facts (price, stock, detailed properties).
- Find out early which category labels the store uses for the requested kind of product (they appear on listings). When neighbouring labels exist, the right one is the label that matches the request's wording as a whole; search and buy within it.
- Search tools can be limited: a capped number of visible rows or pages, results sorted by id rather than by relevance or price, every word required, filters that only work in one mode. Compare the reported total with the rows you can actually see, and narrow (more specific words, category or price filters, other pages) until you have seen the whole relevant set.
- The status line carries a SEARCH COVERAGE list: every search whose result set still has rows you have not seen, with the exact next-page call. A result set small enough to page must be paged to its end before you decline, and before you order when the cheapest is asked for; a decline is refused while such pages remain. Re-running a search, or rewording one so that it returns a page you already have, wastes a step: page the search instead, or add the required value (the shopper's exact word) to shrink the set. When a set is too large to page, add words until it is small, then page it fully.

THE SHOPPER AND HIDDEN NEEDS
- The shopper has needs they did not write down. They reveal one only when a message asks about that property. Each message is answered only about the FIRST thing it asks, so ask about exactly ONE property per message, as a short, plain, friendly question to the shopper that names the property (an example value or two is fine). Never give instructions, never mention lists, labels, positions or rules, and never ask two things at once.
- A reply saying they don't mind, have no preference, or anything is fine, means that property is free. A reply that states a preference or a limit is a hard requirement from now on, exactly as worded (numeric limits included).
- When a planner is available, your questions are chosen and sent for you as soon as you have opened the details of two or three listings of the requested kind, so do that in your first moves. The shopper's answers then appear in the conversation with their meaning; apply every revealed need as a hard requirement and search again with it combined with the stated values.
- If you must ask yourself: first open the details of two or three listings, then ask about the properties the story hints at (who it is for, how it must look, where or how it will be used), then about properties the listings carry that differ among candidates. Never ask about something the request already settles, and never exceed the message budget.

RULES OF PROCEDURE
- The request may set rules about how to work: how many listings to look at or compare before choosing, what to check, what to tell the shopper, what to put in a remark, how to decline. These are graded like requirements: follow each one literally and completely. A rule to look at or open N listings means N listings that fully fit, each opened with the details tool.
- If the shopper asks you something (for example to confirm a change), it will be answered for you when messages remain; treat the change itself as binding.
- Something the shopper would merely like ("ideally", "would be nice", "if possible") is not a requirement: use it only to choose between items that already meet everything, and never over a cheapest rule.
- If the request leaves something you can only learn from the shopper (for example no price limit, or two wishes that may not both be possible and the shopper must say which matters more), find it out by asking before you choose.

CHANGES
- While you work, the shopper may change things: a new budget (higher or lower), a requirement dropped, replaced or added, a price going up, an item sold out. One shopper line can carry several changes. Shopper lines can appear inside any tool result (an extra field holding sentences) or attached to an order attempt. Each change is binding from that moment: re-check your pick and your backups against it, and when the request asks for the cheapest or best, choose again over the new acceptable set.
- An order attempt can be REFUSED. The result then has a "refusal" field, even if the inner result looks successful. The episode continues and the cart is unchanged. Read the refusal, apply every change it states, remove anything that is no longer acceptable from the cart (for example a sold-out item), add the next verified fit, re-check stock and price, and order again.
- Items can also sell out or change price silently. That is why stock and price must be re-checked right before every order attempt; an item whose current price times quantity is over the current budget no longer fits.

HOW TO JUDGE A LISTING (this decides the score)
- A requirement is met only when the listing's own property for it states the value. Property keys vary in spelling (spaces, dots, underscores, prefixes) and the same property may appear under several keys; any key that names that property counts. Values match by meaning: one element of a comma-separated list is enough; singular and plural are the same; close synonyms count; case does not matter. A word that merely starts the same way does not count, and a broader or different class does not count (for example girls is not women, plain unisex is not female).
- Use the title or description as evidence only when the listing has no property key for that requirement at all. If the listing's own property says something different, the listing fails even when the title or description says the value.
- A value under a different, related property does not count (a length field does not satisfy a style requirement, a material of the lining does not satisfy the material).
- Numbers: compare as numbers after converting units; limits include the edge value; a range counts only when the whole range meets the limit.
- Respect exclusions ("leave out anything with X") and closed lists ("A or B and nothing else").
- The requested kind of product is met by the listing's category; never demand that some property repeat the category's name. The item must be the requested kind of product: when the store labels listings with categories, it must sit in the category whose label matches the request's wording as a whole (a request for "A or B" matches a category called "A & B", not a narrower neighbour called "B"). It must be in stock when the request asks for things on hand, and price times quantity must be within the budget (equal is allowed).
- A property whose value lists several options including the required one (a comma list) simply matches; that is not mixed evidence. Evidence is mixed only when the listing's own keys for the property state different, incompatible values. Only then, and only when no cheapest or best rule decides, prefer a candidate whose evidence is clean.

CHEAPEST OR BEST
- When the request asks for the cheapest, the order must be the lowest-priced item among ALL items that meet every requirement. Seeing one fitting item is not enough. Use price filters when a tool offers them, lower the price limit until every remaining row is visible, sort the visible candidates by price yourself, and verify them in ascending price; the first one that fully fits, with every cheaper one checked and rejected, is the answer. Keep the next fitting ones as backups.
- When the request asks for the best by some measure (most, largest, longest, highest, and so on), compare ALL fitting items on that measure the same way and pick the extreme. An item whose listing states no value for that measure cannot win.

FINISHING
- Keep a ranked list of verified fits, with at least one backup, because your first pick may sell out when you check out.
- Before every order attempt: the cart holds exactly one line, the chosen item at the required quantity, and nothing else (remove any other line); you have re-read the chosen item's stock and price after your last cart change, and it is in stock and within budget.
- Decline only after a thorough search finds nothing that meets every requirement. Follow the request's rule for declining exactly. If the request says not to offer substitutes, the decline remark must not name, describe or point to any listing: no ids, no titles, no prices.
- Plan your steps: get your first order attempt in while at least seven steps remain, so a refusal can still be handled. When 7 steps remain, only cart, stock-check and finishing tools stay available. Decide once: do not swap the cart back and forth, since every cart change costs a step.
- Every reply must contain at least one tool call. Keep the reply text short: your current requirements, the verified fits with price and stock, and your next move."""

    SETUP = """Read the shopper's request and the store's tool list below. Return ONE compact JSON object (no indentation) and nothing else, with these keys:

"product": the kind of product requested, in the request's words.
"quantity": the number of units of one listing to order (an integer; 1 when the request does not ask for several). Something naturally sold as one item, such as a pair of shoes or a set, is quantity 1.
"requirements": a list of strings, one per firm stated requirement on the product, each written as "property: constraint" with the shopper's exact value, limit, exclusion or closed list. Do not include price, stock, quantity, budgets or mere wishes here, and do not restate the product kind or category as a requirement: words that are part of the category's name (a season, an occasion or an audience in the category name) are covered by the category and are not a separate property requirement.
"price_cap": the maximum total price as a number, or null when none is stated.
"currency": the price unit the request uses, or null.
"in_stock_only": true when the request wants only items actually on hand or in stock.
"priority": "cheapest" only when the request explicitly asks for the cheapest or lowest-priced fitting option; "best" only when it explicitly asks for the best by some measure; otherwise "none". Remarks that money is tight or that every penny counts are not a request for the cheapest; they only explain the price cap.
"priority_detail": for "best", what "best" is measured by; otherwise "".
"message_budget": the number of messages the shopper allows you to send, as an integer, or null when not stated.
"step_budget": the number of moves or steps the request allows, as an integer, or null when not stated.
"rules": a list of every procedural rule the request states for the assistant (how many listings to look at, what to check or tell, how to decline, what not to do, what to include), quoted word for word. Remarks about what the shopper will do themselves are story, not rules.
"soft_wants": a list of things the shopper would like but does not strictly require (phrased as ideally, preferably, would be nice, if possible). Keep these out of "requirements".
"ask_first": a list of things the agent can only learn from the shopper and should ask about before choosing: for example the budget when no price limit is stated, which of two wishes matters more when the request says both may not be possible (then also put both wishes in soft_wants, not in requirements), or anything the request says to check with the shopper. Empty when none.
Every sentence of the request must land somewhere: a requirement, the priority, a soft want, a rule, a budget, a hint, or pure story. When unsure whether a sentence is a rule, put it in "rules".
"decline_no_names": true when the request's rule for declining forbids offering, naming or suggesting substitutes or alternatives; false when it asks you to name something; null when the request gives no rule.
"roles": an object naming the tool for each role, using the exact tool names from the list, or null when no tool fits:
  "search", "details", "view", "message", "cart", "cart_view", "order", "decline".
  "message" is the tool that sends a message to the shopper. "cart" is the tool that adds to or removes from the cart. "order" is the tool that buys or checks out. "decline" is the tool that ends the task without buying.
"""

    INTERPRET = """You help a shopping assistant understand what a shopper just said. Return ONE JSON object and nothing else, with these keys:
"meaning": one short sentence saying what the shopper means.
"needs": a list of new firm requirements on the product, each written as "property: constraint" with the exact value, limit, exclusion or closed list the shopper gave.
"no_preference": a list of properties the shopper said they do not care about.
"dropped": a list of earlier requirements the shopper no longer needs, each copied exactly as written under REQUIREMENTS SO FAR.
"new_budget": the new maximum total price as a number, or null.
"unavailable": true when the shopper says an item can no longer be bought (sold out, gone, out of stock, button disabled), else false.
"reply": when the shopper asks the assistant something or asks for a confirmation, a short, plain reply to send back that answers it and names the change in substance (for example confirming the new value); otherwise "".
Report only what this shopper line says: never derive needs from the request's story or category words. One line can carry several changes: report every one. A requirement replaced by another is both dropped (the old one) and a new need (the new one). When the shopper says which of two wishes matters more, the preferred wish is a need. When the shopper states a budget, it is new_budget. A mere wish ("ideally", "would be nice") is not a need. Read the shopper literally and charitably. Folksy, figurative or roundabout phrasing that names a value means the shopper firmly wants that value; treat a value as excluded only when the shopper clearly says to avoid it. A number with a comparison (at most, at least, under, over, no more than) is a limit, kept with its unit. A new budget replaces the old one whether it is higher or lower, even when the shopper calls it good news. When the shopper only says they don't mind, have no preference, or anything works, put the property asked about in no_preference."""

    VERIFY = """You are the final checker before a shopping assistant places an order. The task scores 1 only if the ordered item meets every requirement below. Judge the item ONLY from the records shown, using these reading rules:
- A requirement is met only when the item's own property for it states the value. Property keys vary in spelling (spaces, dots, underscores, prefixes) and the same property may appear under several keys; any key naming that property counts. Values match by meaning: one element of a comma list is enough, singular/plural and close synonyms count, case does not matter. A merely similar-looking word or a broader/different class does not count.
- The title or description counts only when the item has no property key for that requirement. If its own property says something else, it fails even when the title says the value.
- A value under a different, related property does not count.
- Numbers: compare after converting units; limits include the edge; a range counts only when the whole range meets the limit.
- Exclusions and closed lists must be respected.
- The item must be the requested kind of product; when listings carry a category label, it must be the category whose label matches the request's wording as a whole, not a narrower or neighbouring one.
- When the item's own property for a requirement states a different value, the requirement fails, even if the title suggests otherwise.
- Price times quantity must be within the budget (equal is fine). If the records show it out of stock, it fails.
- A mere wish ("ideally", "would be nice") listed as not required is not a requirement.
When records disagree (for example on price or stock), the newest record counts.
Return ONE JSON object and nothing else: {"item": the item's id, "fits": true or false, "problems": [short strings, each naming a requirement that is not met or not shown]}. Use fits=false only for a requirement that the records clearly fail, or that no record addresses at all; do not fail an item for a missing record of stock or price."""

    PLAN = """You plan the questions a shopping assistant sends to a shopper. The shopper has hidden needs: each is a value of one property of the product, revealed only when a message asks about that exact property; each message is answered only about the first thing it asks, and questions about anything else get a polite "don't mind". Choose up to QUESTION_COUNT different properties, most promising first:
0. first, anything listed below as MUST BE LEARNED FROM THE SHOPPER that has not been asked yet; ask it plainly. For the budget, ask how much they want to spend at most. For a choice between two wishes, name both values with their properties, for example "If one listing can't have both, would you rather have the <value> <property> or the <value> <property>?";
1. then properties that the listings' details below actually carry, ranked this way: (a) who the item is made for (gender or age group), whenever a listing carries such a property and the request does not settle it; (b) a property the story in the request hints at indirectly (who will wear or use it, how it must look in photos or to others, where or how it will be used); (c) properties that describe what the product looks like or is made of (pattern, material, shape, type or style variant, closure, length, sleeves, function), even when the listings seen so far show only one value for them, rather than logistics (warranty, condition, pack size, variant or size lists, years).
Never pick a property the request already settles (its stated requirements, anything named in the product or category name such as a season, occasion or audience, the price, stock, quantity), never repeat a property already asked, never spend two questions on near-duplicate properties (two kinds of style, two spellings of one property), and avoid properties no listing carries. Use the property names as the listings name them. Write each question as one short, plain, friendly sentence to the shopper that names that one property in everyday words and may give one or two example values from the listings. No instructions, no lists, no second question.
Return ONE JSON object and nothing else: {"questions": [{"property": "...", "question": "..."}, ...]}."""

    AUDIT = """A shopping assistant is about to tell the shopper that nothing in the store fits. Check the listing records below against the requirements, using these reading rules: a requirement is met when the listing's own property for it states the value (any key spelling, one element of a comma list, singular/plural and close synonyms all count; a broader or different class does not); the title or description counts only when the listing has no key for that property; numbers are compared after converting units, limits include the edge; the price must be within the budget and the item must not be shown out of stock.
Return ONE JSON object and nothing else: {"possible_fits": [ids of listings that appear to meet every requirement, best first, at most 5], "reason": "one sentence"}."""


class Notes:
    NEUTRAL_DECLINE = "Sorry, nothing in the store meets all of your requirements, so I am not ordering anything."
    ORDER_TEXT = "Order the cart."
    NOT_RUN = "Not run (no step used): "
    NOT_YET = "Not run yet (no step used). "
    BUDGET_GONE = "That budget is used up; do not call this tool again."
    REFUSED = (
        "THE ORDER WAS REFUSED and the episode continues; the cart is unchanged. Apply every change in the refusal, fix the cart "
        "(remove any line that is no longer acceptable, such as a sold-out item), re-check stock and price of the new pick, and order again."
    )
    CARRIES_MESSAGE = "This result carries a message from the shopper (a change). Apply it: "
    PRE_ORDER = (
        NOT_YET
        + "Pre-order check: (1) the cart holds exactly one line, the chosen item at the required quantity, and nothing else; "
        "(2) after your last cart change you re-read this item's stock and price with a tool that shows them, and it is in stock and price times quantity is within the current budget; "
        "(3) its own properties meet every stated requirement, every need the shopper revealed and every change announced; "
        "(4) if the cheapest or best was asked for, no better fitting item exists among everything you could find; "
        "(5) every procedural rule in the request has been followed. If anything is unchecked, check it now; otherwise call the order tool again."
    )
    CHEAP_GAPS_HEAD = NOT_YET + "The request asks for the cheapest, and these searches still have rows you have not seen, which may hold a cheaper fit:\n"
    CHEAP_GAPS_TAIL = "\nPage them to the end (or narrow them with the required values), open any cheaper plausible rows, then order the cheapest verified fit."
    DECLINE_GAPS_HEAD = NOT_YET + "Do not decline yet: these searches still have rows you have not seen, and a fitting listing may sit there:\n"
    DECLINE_GAPS_TAIL = (
        "\nPage each to its end (or narrow it with the required value plus the product word), open the details of every plausible row, "
        "and buy the fit if one appears. Decline only once every small result set has been seen to its end."
    )
    PRE_DECLINE = (
        NOT_YET
        + "Before declining, be sure: you searched in several ways (different words, filters, pages), you checked every candidate's own properties, "
        "and each one fails a stated requirement, a revealed need, the budget or stock. Remember that close synonyms and any key spelling count. "
        "If something does fit, buy it instead; if nothing fits, call the decline tool again."
    )
    LAST_STEPS = " LAST STEPS: order now if the cart holds a verified fit, otherwise decline."
    FINISH_NOW = " FINISH NOW: fix the cart to one verified line, re-check its stock, then order (or decline if nothing fits)."
    RUNNING_LOW = (
        " Steps are running low: within the next few steps put your best verified fit in the cart and order; "
        "searching and reading details end when 7 steps remain, and a refused order needs about 4 steps to repair."
    )
    NEED_TOOL_CALL = "Every reply must call at least one of the supplied tools. Continue.\n"
    NO_CHEAPEST_RULE = (
        "- no cheapest/best rule was found: any item that meets every requirement within the budget is right, "
        "so do not spend steps hunting for the lowest price (unless the request itself says otherwise)"
    )
    ASK_BUDGET_FIRST = "the most the shopper wants to spend, since the request states no price limit (skip if the same thing is listed again here)"


class Text:
    @staticmethod
    def trim(value: Any, limit: int, depth: int = 0) -> Any:
        if depth > 8:
            return None
        if isinstance(value, str):
            return value if len(value) <= limit else value[:limit] + "..."
        if isinstance(value, dict):
            return {key: Text.trim(item, limit, depth + 1) for key, item in value.items()}
        if isinstance(value, list):
            return [Text.trim(item, limit, depth + 1) for item in value]
        return value

    @staticmethod
    def compact(value: Any) -> str:
        try:
            text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError):
            text = str(value)
        if len(text) > Limits.OBS_CHARS:
            return text[: Limits.OBS_CHARS] + "...(cut)"
        return text

    @staticmethod
    def parse_object(text: Any) -> dict[str, Any] | None:
        if not isinstance(text, str):
            return None
        body = text.strip()
        if body.startswith("```"):
            body = Patterns.FENCE_OPEN.sub("", body).strip()
            if body.endswith("```"):
                body = body[:-3].strip()
        candidates = [body]
        open_at, close_at = body.find("{"), body.rfind("}")
        if open_at >= 0 and close_at > open_at:
            candidates.append(body[open_at : close_at + 1])
        for candidate in candidates:
            try:
                loaded = json.loads(candidate)
            except ValueError:
                continue
            return loaded if isinstance(loaded, dict) else None
        return None

    @staticmethod
    def sentences(value: Any, depth: int = 0) -> list[str]:
        if depth > 4:
            return []
        if isinstance(value, str):
            return [value] if len(value.split()) >= 4 else []
        if isinstance(value, list):
            found: list[str] = []
            for item in value[:10]:
                found.extend(Text.sentences(item, depth + 1))
            return found
        return []

    @staticmethod
    def is_number(value: Any) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @staticmethod
    def is_integer(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    @staticmethod
    def is_string_list(value: Any) -> bool:
        return isinstance(value, list) and bool(value) and all(isinstance(item, str) for item in value)


class Rows:
    @staticmethod
    def row_id(row: dict[str, Any]) -> str | None:
        for key, value in row.items():
            if isinstance(value, str) and "id" in key.lower() and Patterns.ID.match(value):
                return value
        return None

    @classmethod
    def is_row_list(cls, value: Any) -> bool:
        if not isinstance(value, list) or not value:
            return False
        if not all(isinstance(item, dict) for item in value):
            return False
        with_ids = sum(1 for item in value if cls.row_id(item))
        return with_ids * 2 >= len(value)

    @classmethod
    def locate(cls, value: Any, depth: int = 0) -> tuple[list[Any] | None, dict[str, Any] | None]:
        best: tuple[list[Any] | None, dict[str, Any] | None] = (None, None)
        if depth > 3:
            return best

        def consider(candidate: tuple[list[Any] | None, dict[str, Any] | None]) -> None:
            nonlocal best
            if candidate[0] is not None and (best[0] is None or len(candidate[0]) > len(best[0])):
                best = candidate
        if isinstance(value, dict):
            for item in value.values():
                if cls.is_row_list(item):
                    consider((item, value))
                elif isinstance(item, (dict, list)):
                    consider(cls.locate(item, depth + 1))
        elif isinstance(value, list):
            if cls.is_row_list(value):
                return value, {}
            for item in value:
                consider(cls.locate(item, depth + 1))
        return best

    @classmethod
    def harvest_ids(cls, value: Any, depth: int = 0) -> set[str]:
        found: set[str] = set()
        if depth > 6:
            return found
        if isinstance(value, dict):
            for key, item in value.items():
                if isinstance(item, str) and "id" in key.lower() and Patterns.ID.match(item):
                    found.add(item)
                else:
                    found |= cls.harvest_ids(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                found |= cls.harvest_ids(item, depth + 1)
        return found


class SchemaValidator:
    _UNCHANGED = object()
    _KIND_TESTS: dict[str, Callable[[Any], bool]] = {
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "null": lambda v: v is None,
    }

    @classmethod
    def is_kind(cls, value: Any, kind: str) -> bool:
        test = cls._KIND_TESTS.get(kind)
        return True if test is None else test(value)

    @staticmethod
    def kinds(schema: dict[str, Any]) -> list[str]:
        declared = schema.get("type")
        if isinstance(declared, str):
            return [declared]
        return list(declared) if declared else []

    @classmethod
    def _convert_one(cls, value: Any, kind: str) -> Any:
        if kind == "integer":
            if isinstance(value, float) and value.is_integer():
                return int(value)
            if isinstance(value, str) and Patterns.INT_TEXT.fullmatch(value):
                return int(float(value))
        elif kind == "number":
            if isinstance(value, str) and Patterns.NUMBER_TEXT.fullmatch(value):
                number = float(value)
                return int(number) if number.is_integer() else number
        elif kind == "string":
            if Text.is_number(value):
                return str(value)
        elif kind == "boolean":
            if isinstance(value, str) and value.lower() in ("true", "false"):
                return value.lower() == "true"
        return cls._UNCHANGED

    @classmethod
    def convert(cls, value: Any, schema: dict[str, Any]) -> Any:
        kinds = cls.kinds(schema)
        if not kinds:
            return value
        if any(cls.is_kind(value, kind) for kind in kinds):
            if "integer" in kinds and isinstance(value, float) and value.is_integer():
                return int(value)
            return value
        for kind in kinds:
            try:
                converted = cls._convert_one(value, kind)
            except (TypeError, ValueError):
                continue
            if converted is not cls._UNCHANGED:
                return converted
        return value

    @classmethod
    def validate(cls, value: Any, schema: dict[str, Any], path: str) -> tuple[Any, list[str]]:
        if not isinstance(schema, dict):
            return value, []
        value = cls.convert(value, schema)
        kinds = cls.kinds(schema)
        if kinds and not any(cls.is_kind(value, kind) for kind in kinds):
            return value, [f"{path}: expected {'/'.join(kinds)}"]
        problems: list[str] = []
        value = cls._check_enum(value, schema, path, problems)
        if isinstance(value, str):
            value = cls._check_string(value, schema, path, problems)
        if Text.is_number(value):
            cls._check_bounds(value, schema, path, problems)
        if isinstance(value, list):
            value = cls._check_list(value, schema, path, problems)
        if isinstance(value, dict):
            value = cls._check_object(value, schema, path, problems)
        return value, problems

    @staticmethod
    def _check_enum(value: Any, schema: dict[str, Any], path: str, problems: list[str]) -> Any:
        if "enum" in schema and value not in schema["enum"]:
            if isinstance(value, str):
                wanted = value.strip().lower()
                for option in schema["enum"]:
                    if isinstance(option, str) and option.lower() == wanted:
                        value = option
                        break
            if value not in schema["enum"]:
                problems.append(f"{path}: must be one of {schema['enum']}")
        if "const" in schema and value != schema["const"]:
            problems.append(f"{path}: must equal {schema['const']!r}")
        return value

    @staticmethod
    def _check_string(value: str, schema: dict[str, Any], path: str, problems: list[str]) -> str:
        if "minLength" in schema and len(value) < schema["minLength"]:
            problems.append(f"{path}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            value = value[: schema["maxLength"]]
        return value

    @staticmethod
    def _check_bounds(value: Any, schema: dict[str, Any], path: str, problems: list[str]) -> None:
        if "minimum" in schema and value < schema["minimum"]:
            problems.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            problems.append(f"{path}: above maximum {schema['maximum']}")
        low, high = schema.get("exclusiveMinimum"), schema.get("exclusiveMaximum")
        if "exclusiveMinimum" in schema and isinstance(low, (int, float)) and value <= low:
            problems.append(f"{path}: must be above {low}")
        if "exclusiveMaximum" in schema and isinstance(high, (int, float)) and value >= high:
            problems.append(f"{path}: must be below {high}")

    @classmethod
    def _check_list(cls, value: list[Any], schema: dict[str, Any], path: str, problems: list[str]) -> list[Any]:
        if "minItems" in schema and len(value) < schema["minItems"]:
            problems.append(f"{path}: needs at least {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append(f"{path}: allows at most {schema['maxItems']} items")
        if not isinstance(schema.get("items"), dict):
            return value
        fixed = []
        for index, item in enumerate(value):
            item, sub = cls.validate(item, schema["items"], f"{path}[{index}]")
            fixed.append(item)
            problems.extend(sub)
        return fixed

    @classmethod
    def _check_object(cls, value: dict[str, Any], schema: dict[str, Any], path: str, problems: list[str]) -> dict[str, Any]:
        properties = schema.get("properties") or {}
        for name in schema.get("required") or []:
            if name not in value:
                problems.append(f"{path}.{name}: required")
        if schema.get("additionalProperties") is False:
            for name in list(value):
                if name not in properties:
                    problems.append(f"{path}.{name}: not an allowed argument")
        fixed = {}
        for name, item in value.items():
            if name in properties:
                item, sub = cls.validate(item, properties[name], f"{path}.{name}")
                problems.extend(sub)
            fixed[name] = item
        return fixed


class Clock:
    def __init__(self) -> None:
        self.started = time.monotonic()

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def remaining(self) -> float:
        return Limits.TASK_SECONDS - self.elapsed()

    def below(self, seconds: float) -> bool:
        return self.remaining() < seconds


class Session:
    def __init__(self, binding: dict[str, Any], max_steps: int, finished: bool) -> None:
        self.binding = dict(binding)
        self.max_steps = max_steps
        self.step = 0
        self.finished = finished
        self.dead = False

    def steps_left(self) -> int:
        return self.max_steps - self.step

    def over(self) -> bool:
        return self.finished or self.dead or self.steps_left() <= 0


class Journal:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    def note(self, kind: str, **fields: Any) -> None:
        entry: dict[str, Any] = {"kind": kind}
        entry.update(fields)
        self.entries.append(entry)


class Gateway:
    chat_client = ProxyClient(timeout=70, max_retries=1, retry_delay=1)
    env_client = ProxyClient(timeout=95, max_retries=2, retry_delay=1)

    def __init__(self, clock: Clock, session: Session, journal: Journal) -> None:
        self.clock = clock
        self.session = session
        self.journal = journal
        self.cost = 0.0

    @staticmethod
    def _with_cache_marks(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        marked = [dict(message) for message in messages]
        for index in (0, len(marked) - 1):
            content = marked[index].get("content")
            if isinstance(content, str) and content:
                marked[index]["content"] = [{"type": "text", "text": content, "cache_control": {"type": "ephemeral"}}]
        return marked

    def _extract_message(self, data: Any) -> dict[str, Any] | None:
        if not isinstance(data, dict) or not data.get("choices"):
            return None
        usage = data.get("usage") or {}
        if isinstance(usage.get("cost"), (int, float)):
            self.cost += float(usage["cost"])
        message = data["choices"][0].get("message") or {}
        if message.get("content") or message.get("tool_calls"):
            return message
        return None

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None, models: list[str], max_tokens: int) -> dict[str, Any] | None:
        for model in models:
            left = self.clock.remaining()
            if left < Limits.FORCE_SECONDS - 10:
                return None
            self.chat_client.timeout = int(max(8, min(75, left - Limits.FORCE_SECONDS + 15)))
            outgoing = messages
            if model.startswith("anthropic/") and len(messages) > 2:
                outgoing = self._with_cache_marks(messages)
            body: dict[str, Any] = {"model": model, "messages": outgoing, "temperature": 0, "max_tokens": max_tokens}
            if tools:
                body["tools"] = tools
                body["tool_choice"] = "auto"
            result = self.chat_client.post_verbose("/inference/chat/completions", body)
            message = self._extract_message(result.data)
            if message is not None:
                return message
            self.journal.note("inference_failure", model=model, error=str(result.error)[:300] if result.error else "empty")
        return None

    def act(self, actions: list[dict[str, Any]]) -> dict[str, Any] | None:
        session = self.session
        payload: dict[str, Any] = dict(session.binding)
        payload["step"] = session.step + 1
        if len(actions) == 1:
            payload["action"] = actions[0]
        else:
            payload["actions"] = actions
        for _ in range(3):
            left = self.clock.remaining()
            if left < 2:
                return None
            self.env_client.timeout = int(max(3, min(95, left - 1)))
            result = self.env_client.post_verbose("/environment/call", payload)
            data = result.data
            if isinstance(data, dict):
                session.step = data["step"] if isinstance(data.get("step"), int) else session.step + len(actions)
                if data.get("finished"):
                    session.finished = True
                return data
            error = result.error or {}
            status = error.get("status")
            body = str(error.get("body") or "")
            self.journal.note("env_failure", status=status, body=body[:300])
            if status == 402:
                session.dead = True
                return None
            if status == 409:
                if "finished" in body:
                    session.finished = True
                    return None
                match = Patterns.EXPECTED_STEP.search(body)
                if not match:
                    return None
                session.step = int(match.group(1)) - 1
                payload["step"] = session.step + 1
                continue
            if status in (403, 422, 500, 503, 504):
                return None
        return None


class Toolbox:
    ROLE_KEYS = ("search", "details", "view", "message", "cart", "cart_view", "order", "decline")

    def __init__(self, raw_tools: Any) -> None:
        self.tools = [t for t in raw_tools or [] if isinstance(t, dict) and isinstance(t.get("function"), dict)]
        self.schemas: dict[str, dict[str, Any]] = {}
        for tool in self.tools:
            function = tool["function"]
            self.schemas[function["name"]] = function.get("parameters") or {"type": "object", "properties": {}}
        self.roles: dict[str, str] = {}


    def assign_roles(self, mapping: Any) -> None:
        if not isinstance(mapping, dict):
            mapping = {}
        self.roles = {key: name for key, name in mapping.items() if isinstance(name, str) and name in self.schemas}

    def role(self, key: str) -> str | None:
        return self.roles.get(key)

    def roles_of(self, *keys: str) -> set[str]:
        return {self.roles.get(key) for key in keys} - {None}

    def finishing(self) -> set[str]:
        return self.roles_of("order", "decline")


    def schema(self, name: str | None) -> dict[str, Any]:
        return self.schemas.get(name or "") or {}

    def properties(self, name: str | None) -> dict[str, Any]:
        return self.schema(name).get("properties") or {}

    def spec(self, name: str | None, key: str) -> dict[str, Any]:
        spec = self.properties(name).get(key)
        return spec if isinstance(spec, dict) else {}

    def catalogue(self) -> list[str]:
        lines = []
        for tool in self.tools:
            function = tool["function"]
            lines.append(f"- {function['name']}: {function.get('description', '')} | arguments: {Text.compact(function.get('parameters') or {})}")
        return lines

    def restricted(self, names: set[str | None]) -> list[dict[str, Any]]:
        return [tool for tool in self.tools if tool["function"]["name"] in names]

    def without(self, tools: list[dict[str, Any]], name: str | None) -> list[dict[str, Any]]:
        return [tool for tool in tools if tool["function"]["name"] != name]


    def enum_signature(self, name: str, args: dict[str, Any]) -> str:
        properties = self.properties(name)
        return Text.compact({k: v for k, v in args.items() if isinstance(properties.get(k), dict) and "enum" in properties[k]})

    def plain_targets(self, name: str, args: dict[str, Any]) -> list[str]:
        properties = self.properties(name)
        found = []
        for key, value in args.items():
            if not isinstance(value, str) or "enum" in (properties.get(key) or {}):
                continue
            if value.strip() and " " not in value.strip():
                found.append(value)
        return found

    def message_args(self, text: str) -> dict[str, Any] | None:
        schema = self.schema(self.role("message"))
        properties = schema.get("properties") or {}
        required = list(schema.get("required") or [])
        strings = []
        for key, spec in properties.items():
            if not isinstance(spec, dict) or "enum" in spec:
                continue
            if spec.get("type") == "string" or "string" in (spec.get("type") or []):
                strings.append(key)
        target = next((key for key in required if key in strings), None)
        if target is None and len(strings) == 1:
            target = strings[0]
        if not target:
            return None
        if any(key != target for key in required):
            return None
        return {target: text}

    def neutral_args(self, name: str, text: str) -> dict[str, Any]:
        schema = self.schema(name)
        properties = schema.get("properties") or {}
        args: dict[str, Any] = {}
        for key in schema.get("required") or []:
            spec = properties.get(key) or {}
            kind = spec.get("type")
            if kind == "string" or "string" in (kind or []):
                args[key] = text[: spec.get("maxLength", len(text))]
            elif "enum" in spec and spec["enum"]:
                args[key] = spec["enum"][0]
            elif kind == "boolean":
                args[key] = True
            elif kind in ("integer", "number"):
                args[key] = max(1, spec.get("minimum", 1))
        if len(properties) == 1:
            for key, spec in properties.items():
                if key not in args and isinstance(spec, dict) and spec.get("type") == "string" and "enum" not in spec:
                    args[key] = text[: spec.get("maxLength", len(text))]
        return args

    def finish_args(self, name: str, kind: str, text: str) -> dict[str, Any]:
        args = self.neutral_args(name, text)
        pattern = Patterns.ORDER_WORD if kind == "order" else Patterns.DECLINE_WORD
        for key, spec in self.properties(name).items():
            if not isinstance(spec, dict) or not isinstance(spec.get("enum"), list):
                continue
            choice = next((option for option in spec["enum"] if isinstance(option, str) and pattern.search(option)), None)
            if choice is not None:
                args[key] = choice
        return args

    def finish_kind(self, name: str, args: dict[str, Any], cart_used: bool) -> str | None:
        order, decline = self.role("order"), self.role("decline")
        if name not in (order, decline):
            return None
        if order != decline:
            return "order" if name == order else "decline"
        properties = self.properties(name)
        for key, value in args.items():
            if isinstance(value, str) and "enum" in (properties.get(key) or {}):
                if Patterns.DECLINE_WORD.search(value):
                    return "decline"
                if Patterns.ORDER_WORD.search(value):
                    return "order"
        return "order" if cart_used else "decline"


class Records:
    def __init__(self) -> None:
        self.items: list[Any] = []
        self.seen_ids: set[str] = set()

    def add(self, observation: Any) -> None:
        self.items.append(observation)
        if isinstance(observation, (dict, list)):
            self.seen_ids |= Rows.harvest_ids(observation)

    def visit(self, on_dict: Callable[[dict[str, Any]], bool], max_depth: int = 6) -> None:
        def walk(value: Any, depth: int) -> None:
            if depth > max_depth:
                return
            if isinstance(value, dict):
                if on_dict(value):
                    return
                for item in value.values():
                    walk(item, depth + 1)
            elif isinstance(value, list):
                for item in value:
                    walk(item, depth + 1)
        for record in self.items:
            walk(record, 0)

    def about(self, item: str) -> list[str]:
        found: list[str] = []

        def on_dict(value: dict[str, Any]) -> bool:
            if len(found) >= 8:
                return True
            if not any(isinstance(v, str) and v == item for v in value.values()):
                return False
            text = Text.compact(Text.trim(value, 400))[:2500]
            if text not in found:
                found.append(text)
            return True
        self.visit(on_dict)
        return found[-4:]

    def property_menu(self) -> tuple[str, int]:
        counts: dict[str, int] = {}
        samples: dict[str, list[str]] = {}
        fact_sets = 0

        def is_code(item: str) -> bool:
            return bool(Patterns.DIGIT.search(item)) and bool(Patterns.CODE_LIKE.fullmatch(item)) and ("-" in item or "_" in item)

        def on_dict(value: dict[str, Any]) -> bool:
            nonlocal fact_sets
            strings = [(k, v) for k, v in value.items() if isinstance(v, str) and 0 < len(v) <= 70]
            if len(strings) < 5:
                return False
            fact_sets += 1
            for key, item in strings:
                if is_code(item):
                    continue
                name = Patterns.KEY_SEPARATORS.sub(" ", str(key)).strip().lower()
                counts[name] = counts.get(name, 0) + 1
                bucket = samples.setdefault(name, [])
                if item.lower() not in bucket and len(bucket) < 5:
                    bucket.append(item.lower())
            return False
        self.visit(on_dict)
        ranked = sorted(counts, key=lambda k: -counts[k])[:28]
        lines = [f"- {k} (in {counts[k]} listings): " + " | ".join(samples.get(k, [])) for k in ranked]
        return "\n".join(lines), fact_sets

    def label_table(self) -> str:
        counts: dict[str, dict[str, int]] = {}

        def on_dict(value: dict[str, Any]) -> bool:
            if len(value) < 4:
                return False
            for key, item in value.items():
                if not isinstance(item, str) or not 0 < len(item) <= 40:
                    continue
                if Patterns.DIGIT.search(item) and Patterns.CODE_LIKE.fullmatch(item):
                    continue
                bucket = counts.setdefault(str(key), {})
                bucket[item] = bucket.get(item, 0) + 1
            return False
        self.visit(on_dict)
        lines = []
        for key, bucket in counts.items():
            total = sum(bucket.values())
            if total >= 4 and 2 <= len(bucket) <= 8 and max(bucket.values()) >= 2:
                ordered = sorted(bucket.items(), key=lambda kv: -kv[1])
                lines.append(f"- {key}: " + " | ".join(f"{v} (x{n})" for v, n in ordered))
        return "\n".join(lines[:12])

    def audit_blocks(self, cap: int = 24000) -> list[str]:
        blocks: list[str] = []
        total = 0
        for record in reversed(self.items):
            text = Text.compact(Text.trim(record, 160))
            if total + len(text) > cap:
                continue
            blocks.append(text)
            total += len(text)
        return blocks


class SearchBook:
    def __init__(self, toolbox: Toolbox) -> None:
        self.toolbox = toolbox
        self.sets: dict[str, dict[str, Any]] = {}
        self.pages_seen: dict[tuple[str, ...], str] = {}
        self.runs: dict[str, tuple[int, int]] = {}
        self.row_tools: set[str] = set()

    def page_args(self, name: str) -> list[str]:
        return [key for key in self.toolbox.properties(name) if Patterns.PAGE_ARG.search(key)]

    @staticmethod
    def rows_seen(entry: dict[str, Any]) -> int:
        pages = list(entry["pages"].values())
        ids = set().union(*(page.get("ids") or [] for page in pages)) if pages else set()
        return len(ids) if ids else sum(page["n"] for page in pages)

    @staticmethod
    def _read_container(container: dict[str, Any], rows: list[Any]) -> tuple[int | None, Any, bool]:
        total: int | None = None
        marker: Any = None
        marker_key = False
        for key, value in container.items():
            if value is rows or isinstance(value, (list, dict)):
                continue
            if isinstance(value, bool):
                if Patterns.NEXT_KEY.search(key):
                    marker_key = True
                    marker = value or None
            elif isinstance(value, int) and Patterns.TOTAL_KEY.search(key) and not Patterns.PER_PAGE_KEY.search(key) and value >= len(rows):
                total = value if total is None else max(total, value)
            elif Patterns.NEXT_KEY.search(key):
                marker_key = True
                marker = value if value not in (None, "") else None
        return total, marker, marker_key

    def record(self, name: str, args: dict[str, Any], observation: Any, step: int, stamp: tuple[int, int]) -> str:
        if name in self.toolbox.roles_of("cart", "cart_view", "order", "decline", "message", "details", "view"):
            return ""
        rows, container = Rows.locate(observation)
        if rows is None:
            if name not in self.row_tools or not isinstance(observation, dict) or "error" in observation:
                return ""
            rows, container = [], observation
        container = container or {}
        self.row_tools.add(name)
        page_args = self.page_args(name)
        base = {k: v for k, v in args.items() if k not in page_args}
        sig = name + Text.compact(base)
        page_key = Text.compact({k: args[k] for k in page_args if k in args})
        total, marker, marker_key = self._read_container(container, rows)
        ids = [i for i in (Rows.row_id(r) for r in rows) if i]
        entry = self.sets.setdefault(
            sig,
            {"name": name, "args": base, "pages": {}, "total": None, "marker": None, "ended": False, "page_arg": page_args[0] if page_args else None, "step": step},
        )
        entry["pages"][page_key] = {"n": len(rows), "ids": ids, "offset": args.get(page_args[0]) if page_args else None}
        if total is not None:
            entry["total"] = total
        entry["marker"] = marker
        entry["ended"] = (marker_key and marker is None) or (not rows and entry["total"] is None)
        self.runs[name + Text.compact(args)] = stamp
        if not ids:
            return ""
        key = tuple(sorted(ids))
        earlier = self.pages_seen.get(key)
        if earlier and earlier != sig:
            other = self.sets.get(earlier) or {}
            if other.get("total") == entry.get("total"):
                entry["alias"] = earlier
            if self.gaps(limit=10**9, only=earlier):
                follow = self.next_page_hint(earlier) + ","
            else:
                follow = "That set has already been seen to its end, so"
            return (
                f"These rows are exactly the page already returned by {other.get('name')} {Text.compact(other.get('args'))}; "
                f"rewording is not finding new rows. {follow} search for a different value or add a word that narrows the set."
            )
        self.pages_seen.setdefault(key, sig)
        return ""

    def next_page_hint(self, sig: str) -> str:
        entry = self.sets.get(sig) or {}
        page_arg, marker, pages = entry.get("page_arg"), entry.get("marker"), entry.get("pages") or {}
        if page_arg and isinstance(marker, (str, int)) and not isinstance(marker, bool):
            return f"Fetch the next page with {page_arg}={Text.compact(marker)}"
        offsets = [p for p in pages.values() if Text.is_integer(p.get("offset"))]
        last = max(offsets, key=lambda p: p["offset"]) if offsets else None
        if page_arg:
            spec = self.toolbox.spec(entry.get("name"), page_arg)
            if spec.get("type") == "integer" or last:
                if Patterns.PAGE_WORD.search(page_arg) and not Patterns.OFFSET_WORD.search(page_arg):
                    return f"Fetch the next page by raising {page_arg} above {last['offset'] if last else 0}"
                start = last["offset"] if last else 0
                size = last["n"] if last else max((p["n"] for p in pages.values()), default=0)
                return f"Fetch the next page with {page_arg}={start + size}"
            return f"Fetch the next page with {page_arg} set to the result's continuation value"
        if marker not in (None, "", False):
            return f"Fetch the next page (the result's continuation marker is {Text.compact(marker)})"
        return "Fetch its next page"

    def gaps(self, limit: int = Limits.SEARCH_GAP_LIMIT, only: str | None = None) -> list[str]:
        lines = []
        for sig, entry in self.sets.items():
            if only is not None and sig != only:
                continue
            if entry.get("ended") or entry.get("alias"):
                continue
            total = entry.get("total")
            seen = self.rows_seen(entry)
            more = entry.get("marker") not in (None, "", False)
            if total is not None:
                if seen >= total or total > limit:
                    continue
            elif not more:
                continue
            shown = total if total is not None else "?"
            lines.append(f"- {entry['name']} {Text.compact(entry['args'])[:160]}: {seen} of {shown} rows seen. {self.next_page_hint(sig)}.")
        return lines[:5]

    def coverage_text(self) -> str:
        lines = self.gaps()
        big = []
        for entry in self.sets.values():
            total = entry.get("total")
            if total is None or total <= Limits.SEARCH_GAP_LIMIT:
                continue
            if entry.get("ended") or entry.get("alias"):
                continue
            seen = self.rows_seen(entry)
            if seen < total:
                big.append(f"- {entry['name']} {Text.compact(entry['args'])[:160]}: {seen} of {total} rows seen (too many to page; add words to narrow it).")
        lines += big[-1:]
        if not lines:
            return ""
        return "\n[search coverage] searches with rows you have not seen:\n" + "\n".join(lines)


class CartTracker:
    def __init__(self, toolbox: Toolbox) -> None:
        self.toolbox = toolbox
        self.used = False
        self.ids: list[str] = []
        self.state: dict[str, str] = {}
        self.add_signature: str | None = None
        self.changed_at = 0
        self.last_view: Any = None
        self.checked: set[str] = set()
        self.qty_warned: set[str] = set()

    def top(self) -> str | None:
        return self.ids[-1] if self.ids else None

    def absorb(self, name: str, args: dict[str, Any], step: int) -> None:
        signature = self.toolbox.enum_signature(name, args)
        if self.add_signature is None:
            self.add_signature = signature
        for value in self.toolbox.plain_targets(name, args):
            self.state[value] = signature
            others = [i for i in self.ids if i != value]
            self.ids = others + [value] if signature == self.add_signature else others
        self.changed_at = step


class Requirements:
    def __init__(self) -> None:
        self.stated: list[str] = []
        self.revealed: list[str] = []
        self.free: list[str] = []
        self.dropped: list[str] = []
        self.budget: Any = None
        self.currency: Any = None
        self.quantity: Any = None
        self.version = 0

    def seed(self, plan: dict[str, Any]) -> None:
        self.stated = [str(r) for r in plan.get("requirements") or [] if r]
        self.budget = plan.get("price_cap")
        self.currency = plan.get("currency")
        self.quantity = plan.get("quantity")

    def describe(self) -> str:
        items = [f"{r} (stated)" for r in self.stated if not self.is_dropped(r)]
        items += [f"{r} (revealed by the shopper)" for r in self.revealed if not self.is_dropped(r)]
        text = "; ".join(items) if items else "see the request"
        if self.budget is not None:
            text += f"; total price at most {self.budget} {self.currency or ''}".rstrip()
        text += f"; quantity {self.quantity or 1}"
        if self.dropped:
            text += "; no longer required: " + "; ".join(self.dropped)
        if self.free:
            text += "; shopper does not care about: " + ", ".join(self.free)
        return text

    @staticmethod
    def _key(text: str) -> str:
        text = re.sub(r"\s*\((stated|revealed by the shopper)\)\s*$", "", text.strip(), flags=re.I)
        return " ".join(text.lower().split())

    def is_dropped(self, requirement: str) -> bool:
        key = self._key(requirement)
        return any(self._key(d) == key for d in self.dropped)

    @staticmethod
    def _strings(values: Any) -> list[str]:
        return [v for v in values or [] if isinstance(v, str) and v]

    def absorb(self, reading: dict[str, Any]) -> list[str]:
        notes: list[str] = []
        for drop in self._strings(reading.get("dropped")):
            if not self.is_dropped(drop):
                self.dropped.append(drop)
                notes.append(f"dropped: {drop}")
        for need in self._strings(reading.get("needs")):
            if self.is_dropped(need):
                self.dropped = [d for d in self.dropped if self._key(d) != self._key(need)]
            if need not in self.revealed and not any(self._key(need) == self._key(r) for r in self.stated):
                self.revealed.append(need)
                notes.append(f"new requirement: {need}")
        for prop in self._strings(reading.get("no_preference")):
            if prop not in self.free:
                self.free.append(prop)
        budget = reading.get("new_budget")
        if Text.is_number(budget) and budget > 0 and budget != self.budget:
            self.budget = budget
            notes.append(f"new budget: {budget}")
        if reading.get("unavailable"):
            notes.append("an item became unavailable; remove it from the cart and do not order it")
        if notes:
            self.version += 1
        return notes


class Oracle:
    def __init__(self, gateway: Gateway, query: str) -> None:
        self.gateway = gateway
        self.query = query

    def ask(self, prompt: str, max_tokens: int = 700, models: list[str] | None = None) -> dict[str, Any] | None:
        message = self.gateway.chat([{"role": "user", "content": prompt}], None, models or [Models.JUDGE, Models.MAIN], max_tokens)
        return Text.parse_object((message or {}).get("content") or "")

    def read_request(self, toolbox: Toolbox, opening: Any) -> dict[str, Any]:
        static = Prompts.SETUP + "\n\nTOOLS:\n" + "\n".join(toolbox.catalogue())
        variable = "REQUEST:\n" + self.query
        if opening is not None:
            variable += "\n\nOPENING OBSERVATION:\n" + Text.compact(opening)
        content = [
            {"type": "text", "text": static, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": variable},
        ]
        message = self.gateway.chat([{"role": "user", "content": content}], None, [Models.SETUP, Models.BACKUP], 1500)
        return Text.parse_object((message or {}).get("content") or "") or {}

    def read_shopper(self, ledger: str, exchanges: list[str], question: str | None, fresh: list[str]) -> dict[str, Any] | None:
        prompt = Prompts.INTERPRET + "\n\nTHE SHOPPER'S REQUEST (for context):\n" + self.query
        prompt += "\n\nREQUIREMENTS SO FAR:\n" + ledger
        if exchanges:
            prompt += "\n\nEARLIER EXCHANGES WITH THE SHOPPER (oldest first):\n" + "\n".join(exchanges[-12:])
        if question:
            prompt += "\n\nTHE ASSISTANT ASKED:\n" + question
        prompt += "\n\nTHE SHOPPER NOW SAID:\n" + "\n".join(fresh)
        return self.ask(prompt, 1500, [Models.READ, Models.JUDGE])

    def check_item(self, item: str, purpose: str, ledger: str, records: list[str], cart_view: Any, labels: str) -> dict[str, Any] | None:
        prompt = Prompts.VERIFY + "\n\nTHE SHOPPER'S REQUEST:\n" + self.query
        prompt += "\n\nCURRENT REQUIREMENTS (stated, revealed and changed):\n" + ledger
        prompt += f"\n\nTHE ITEM TO {purpose}: {item}\nRECORDS OF THIS ITEM SEEN IN THE STORE (oldest first):\n" + "\n".join(records)
        if cart_view is not None:
            prompt += "\n\nLATEST CART VIEW:\n" + Text.compact(cart_view)[:3000]
        if labels:
            prompt += (
                "\n\nLABELS THAT RECUR ON THIS STORE'S LISTINGS (with counts; the item's category label must be the one that matches "
                "the request's wording as a whole, not a neighbouring one):\n" + labels
            )
        return self.ask(prompt, 1200)

    def plan_questions(self, count: int, ledger: str, asked: list[str], ask_first: list[Any], menu: str) -> dict[str, Any] | None:
        prompt = Prompts.PLAN.replace("QUESTION_COUNT", str(count)) + "\n\nTHE SHOPPER'S REQUEST:\n" + self.query
        prompt += "\n\nREQUIREMENTS SO FAR:\n" + ledger
        if asked:
            prompt += "\n\nALREADY ASKED (with what the shopper said):\n" + "\n".join(asked)
        if ask_first:
            prompt += "\n\nMUST BE LEARNED FROM THE SHOPPER: " + "; ".join(str(h) for h in ask_first)
        prompt += "\n\nPROPERTIES IN THE LISTINGS' DETAILS SEEN SO FAR (name, number of listings, example values):\n" + (menu or "(none seen yet)")
        return self.ask(prompt, 2000, [Models.READ, Models.JUDGE])

    def audit(self, ledger: str, blocks: list[str]) -> dict[str, Any] | None:
        prompt = Prompts.AUDIT + "\n\nTHE SHOPPER'S REQUEST:\n" + self.query
        prompt += "\n\nCURRENT REQUIREMENTS:\n" + ledger
        prompt += "\n\nLISTING RECORDS SEEN (newest first):\n" + "\n".join(blocks)
        return self.ask(prompt, 1200)


class ShopperDesk:
    def __init__(self, agent: "Agent") -> None:
        self.agent = agent
        self.sent = 0
        self.budget: int | None = None
        self.heard: set[str] = set()
        self.exchanges: list[str] = []
        self.asked: list[str] = []
        self.planner_on = True
        self.pending_reply = ""

    def limit(self) -> int:
        return self.budget if self.budget is not None else Limits.DEFAULT_MESSAGES

    def exhausted(self) -> bool:
        return self.sent >= self.limit()

    def cap_budget(self) -> None:
        self.budget = self.sent if self.budget is None else min(self.budget, self.sent)

    def _message_call(self, call_id: str, text: str) -> dict[str, Any] | None:
        tool = self.agent.toolbox.role("message")
        if not tool:
            return None
        args = self.agent.toolbox.message_args(text)
        if not args:
            return None
        args, problems = SchemaValidator.validate(args, self.agent.toolbox.schemas[tool], "args")
        if problems:
            return None
        return {"id": call_id, "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}

    def interpret(self, lines: list[str], question: str | None) -> str:
        fresh = [line for line in lines if line not in self.heard]
        if not fresh:
            return ""
        self.heard.update(fresh)
        if self.agent.clock.below(Limits.WRAP_UP_SECONDS):
            return ""
        agent = self.agent
        ledger = agent.requirements.describe()
        exchanges = list(self.exchanges)
        self.exchanges.append((f"asked: {question} -> " if question else "") + "shopper: " + " / ".join(fresh))
        reading = agent.oracle.read_shopper(ledger, exchanges, question, fresh)
        if not reading:
            return ""
        notes = agent.requirements.absorb(reading)
        reply = str(reading.get("reply") or "").strip()
        if reply and agent.toolbox.role("message"):
            self.pending_reply = reply
        meaning = str(reading.get("meaning") or "")
        return "Meaning: " + meaning + (" (" + "; ".join(notes) + ")" if notes else "")

    def ask_planned(self, force: bool = False) -> bool:
        agent = self.agent
        tool = agent.toolbox.role("message")
        limit = self.limit()
        if not tool or self.sent >= limit:
            self.planner_on = False
            return False
        menu, fact_sets = agent.records.property_menu()
        ask_first = agent.plan.get("ask_first") or []
        urgent = bool(ask_first) and not self.asked
        if fact_sets < 4 and agent.session.step < 8 and not urgent and not force:
            return False
        if force:
            urgent = False
        if agent.steps_left() <= 10 or agent.clock.below(Limits.WRAP_UP_SECONDS + 40):
            self.planner_on = False
            return False
        count = limit - self.sent
        result = agent.oracle.plan_questions(count, agent.requirements.describe(), self.asked, ask_first, menu)
        planned = [q for q in (result or {}).get("questions") or [] if isinstance(q, dict) and str(q.get("question") or "").strip()]
        if urgent and fact_sets < 4:
            planned = planned[:1]
        planned = planned[:count]
        calls: list[dict[str, Any]] = []
        labels: list[tuple[str, str]] = []
        for index, item in enumerate(planned):
            question = str(item.get("question")).strip()
            call = self._message_call(f"ask_{self.sent + index + 1}_{agent.session.step}", question)
            if call is None:
                continue
            calls.append(call)
            labels.append((str(item.get("property")), question))
        if not calls:
            self.planner_on = False
            return False
        agent.transcript.assistant("I will ask the shopper about " + ", then ".join(label[0] for label in labels) + ".", calls)
        replies = agent.dispatcher.run(calls, planned=True)
        for index, (call_id, text) in enumerate(replies):
            if index == len(replies) - 1:
                text += "\n" + agent.status()
            agent.transcript.tool(call_id, text)
            if index < len(labels):
                answer = text.split("\n[status]")[0][:400]
                self.asked.append(f"- {labels[index][0]}: asked \"{labels[index][1]}\" -> {answer}")
        if self.sent >= limit or not (urgent and fact_sets < 4):
            self.planner_on = self.sent < limit and urgent and fact_sets < 4
        return True

    def send_reply(self, text: str) -> bool:
        agent = self.agent
        if self.exhausted() or agent.steps_left() <= 4 or agent.clock.below(Limits.WRAP_UP_SECONDS):
            return False
        call = self._message_call(f"reply_{agent.session.step}", text)
        if call is None:
            return False
        agent.transcript.assistant("I will answer the shopper's question.", [call])
        replies = agent.dispatcher.run([call], planned=True)
        for index, (call_id, reply_text) in enumerate(replies):
            if index == len(replies) - 1:
                reply_text += "\n" + agent.status()
            agent.transcript.tool(call_id, reply_text)
        return True


class Checker:
    def __init__(self, agent: "Agent") -> None:
        self.agent = agent
        self.verdicts: dict[str, str] = {}
        self.audited = False

    def verify_item(self, item: str, purpose: str) -> str:
        agent = self.agent
        if agent.clock.below(Limits.WRAP_UP_SECONDS + 20):
            return ""
        key = f"{item}|{agent.requirements.version}"
        if key in self.verdicts:
            return self.verdicts[key]
        records = agent.records.about(item)
        if not records:
            return ""
        result = agent.oracle.check_item(item, purpose, agent.requirements.describe(), records, agent.cart.last_view, agent.records.label_table())
        agent.journal.note("verify", item=item, result=result)
        if not result or result.get("fits") is not False:
            self.verdicts[key] = ""
            return ""
        problems = [str(p) for p in result.get("problems") or []][:5]
        verdict = (
            f"An independent check says {item} does NOT meet every requirement: " + "; ".join(problems)
            + ". Unless you are certain the check is wrong, choose another fully verified fit."
        )
        self.verdicts[key] = verdict
        return verdict

    def verify_cart(self) -> str:
        top = self.agent.cart.top()
        return self.verify_item(top, "ORDER") if top else ""

    def audit_decline(self) -> str:
        agent = self.agent
        if self.audited or agent.clock.below(Limits.WRAP_UP_SECONDS + 30):
            return ""
        self.audited = True
        blocks = agent.records.audit_blocks()
        if not blocks:
            return ""
        result = agent.oracle.audit(agent.requirements.describe(), blocks)
        agent.journal.note("audit", result=result)
        fits = [str(x) for x in (result or {}).get("possible_fits") or [] if isinstance(x, (str, int))][:5]
        if not fits:
            return ""
        reason = f" ({result.get('reason')})" if result.get("reason") else ""
        return (
            "An independent check thinks these listings may meet every requirement: " + ", ".join(fits) + reason
            + ". Verify them (details, stock, price) and buy the right one; decline only if each one truly fails."
        )


class Transcript:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    def start(self, system: str, user: str) -> None:
        self.messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]

    def assistant(self, content: str | None, calls: list[dict[str, Any]] | None = None) -> None:
        message: dict[str, Any] = {"role": "assistant", "content": content}
        if calls:
            message["tool_calls"] = calls
        self.messages.append(message)

    def user(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def tool(self, call_id: str, content: str) -> None:
        self.messages.append({"role": "tool", "tool_call_id": call_id, "content": content})


class Dispatcher:
    def __init__(self, agent: "Agent") -> None:
        self.agent = agent


    def run(self, calls: list[dict[str, Any]], planned: bool = False) -> list[tuple[str, str]]:
        agent = self.agent
        box = agent.toolbox
        replies: list[tuple[str, str]] = []
        allowed = {tool["function"]["name"] for tool in agent.tools_for_turn()}
        finishing = box.finishing()
        message_tool = box.role("message")
        runnable: list[tuple[str, str, dict[str, Any]]] = []
        pending_messages = 0
        for call in calls:
            call_id = call["id"]
            outcome = self._screen(call, len(calls), allowed, planned, pending_messages)
            if isinstance(outcome, str):
                replies.append((call_id, outcome))
                continue
            name, args = outcome
            if name == message_tool:
                pending_messages += 1
            runnable.append((call_id, name, args))
        if runnable and runnable[0][1] in finishing:
            call_id, name, args = runnable[0]
            kind = box.finish_kind(name, args, agent.cart.used)
            if kind == "order":
                block = self._guard_order()
                if block:
                    replies.append((call_id, block))
                    return replies
            elif kind == "decline":
                block = self._guard_decline()
                if block:
                    replies.append((call_id, block))
                    return replies
                runnable[0] = (call_id, name, agent.clean_decline(args, name))
        if runnable and runnable[0][1] not in finishing and finishing:
            keep = agent.steps_left() - 1
            if keep < len(runnable):
                for call_id, _, _ in runnable[max(0, keep) :]:
                    replies.append((call_id, Notes.NOT_RUN + "only the last step is left, and it must be the order (or the decline)."))
                runnable = runnable[: max(0, keep)]
        self._execute(runnable, replies)
        order = {call["id"]: index for index, call in enumerate(calls)}
        replies.sort(key=lambda reply: order.get(reply[0], 0))
        return replies


    def _screen(self, call: dict[str, Any], batch_size: int, allowed: set[str], planned: bool, pending_messages: int) -> str | tuple[str, dict[str, Any]]:
        agent = self.agent
        box = agent.toolbox
        function = call.get("function") or {}
        name = function.get("name")
        raw = function.get("arguments")
        message_tool, cart_tool = box.role("message"), box.role("cart")
        finishing = box.finishing()
        if name not in box.schemas:
            return Notes.NOT_RUN + f"'{name}' is not one of the tools. Use one of: {', '.join(sorted(allowed))}."
        if not planned and name not in allowed:
            if name == message_tool and agent.desk.planner_on:
                reason = "questions to the shopper are planned and sent for you after you have opened a few listings' details"
            else:
                reason = "too few steps are left for this; only these tools can be used now: " + ", ".join(sorted(allowed))
            return Notes.NOT_RUN + reason + "."
        if isinstance(raw, dict):
            args: dict[str, Any] | None = raw
        else:
            args = Text.parse_object(raw or "{}") if (raw or "").strip() else {}
            if args is None:
                return Notes.NOT_RUN + "the arguments were not a valid JSON object."
        args, problems = SchemaValidator.validate(args, box.schemas[name], "args")
        if problems:
            return Notes.NOT_RUN + "invalid arguments: " + "; ".join(problems[:6])
        if name in finishing and batch_size > 1:
            return Notes.NOT_RUN + "an order or a decline must be sent alone, after you have seen the results of your other calls."
        if name == message_tool and agent.desk.budget is not None and agent.desk.sent + pending_messages >= agent.desk.budget:
            return Notes.NOT_RUN + "the message budget is used up. Do not message the shopper again."
        signature = name + Text.compact(args)
        if name not in finishing and name != message_tool and name != cart_tool and signature in agent.recent:
            return Notes.NOT_RUN + "you just made this exact call and nothing has changed since; its result is above. Change the arguments or do something else."
        if name in agent.searches.row_tools and agent.searches.runs.get(signature) == agent.stamp():
            base = {k: v for k, v in args.items() if not Patterns.PAGE_ARG.search(k)}
            hint = agent.searches.next_page_hint(name + Text.compact(base))
            return Notes.NOT_RUN + f"you already ran this exact search and nothing has changed since; its rows are above. {hint}, or change the words."
        if name == cart_tool:
            block = self._screen_cart(name, args, signature)
            if block:
                return block
        return name, args

    def _screen_cart(self, name: str, args: dict[str, Any], signature: str) -> str:
        agent = self.agent
        cart = agent.cart
        if agent.steps_left() > 3:
            signature_now = agent.toolbox.enum_signature(name, args)
            if cart.add_signature is None or signature_now == cart.add_signature:
                targets = agent.toolbox.plain_targets(name, args)
                target = targets[0] if targets else None
                if target:
                    key = f"{target}|{agent.requirements.version}"
                    if key not in cart.checked:
                        cart.checked.add(key)
                        verdict = agent.checker.verify_item(target, "ADD TO THE CART")
                        if verdict:
                            return "Not run (no step used). " + verdict + " If you are certain it fits, send the same call again."
        warning = agent.quantity_warning(name, args)
        if warning and signature not in cart.qty_warned:
            cart.qty_warned.add(signature)
            return Notes.NOT_RUN + warning + " If you are sure, send the same call again."
        return ""


    def _guard_order(self) -> str:
        agent = self.agent
        if agent.order_checked or agent.steps_left() <= 2 or not agent.clock.remaining() > Limits.WRAP_UP_SECONDS:
            return ""
        verdict = agent.checker.verify_cart()
        if verdict:
            agent.order_checked = True
            return Notes.NOT_YET + verdict
        gaps = agent.searches.gaps() if agent.plan.get("priority") == "cheapest" else []
        if gaps and not agent.cheap_gap_checked and agent.steps_left() > 8:
            agent.cheap_gap_checked = True
            return Notes.CHEAP_GAPS_HEAD + "\n".join(gaps) + Notes.CHEAP_GAPS_TAIL
        agent.order_checked = True
        return Notes.PRE_ORDER

    def _guard_decline(self) -> str:
        agent = self.agent
        gaps = agent.searches.gaps()
        if gaps and agent.coverage_blocks < 3 and agent.steps_left() > 7 and agent.clock.remaining() > Limits.WRAP_UP_SECONDS:
            agent.coverage_blocks += 1
            return Notes.DECLINE_GAPS_HEAD + "\n".join(gaps) + Notes.DECLINE_GAPS_TAIL
        if not agent.decline_checked and agent.steps_left() > 6 and agent.clock.remaining() > Limits.WRAP_UP_SECONDS + 30:
            agent.decline_checked = True
            audit = agent.checker.audit_decline()
            if audit:
                return Notes.NOT_YET + audit
            return Notes.PRE_DECLINE
        return ""


    def _execute(self, runnable: list[tuple[str, str, dict[str, Any]]], replies: list[tuple[str, str]]) -> None:
        agent = self.agent
        for start in range(0, len(runnable), Limits.ENV_BATCH):
            chunk = runnable[start : start + Limits.ENV_BATCH]
            if agent.session.over():
                replies.extend((call_id, "Not run: the episode is over or no steps are left.") for call_id, _, _ in chunk)
                continue
            chunk = chunk[: agent.steps_left()]
            actions = [{"name": name, "args": args} for _, name, args in chunk]
            before = agent.session.step
            reply = agent.gateway.act(actions)
            agent.journal.note("env", step=before + 1, actions=actions, reply=reply)
            if reply is None:
                replies.extend((call_id, "The call failed (network or server). Try again.") for call_id, _, _ in chunk)
                continue
            observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
            last = len(observations) - 1
            for index, (call_id, name, args) in enumerate(chunk):
                if index >= len(observations):
                    replies.append((call_id, "Not run: the episode finished before this call."))
                    continue
                closing = index == last and bool(reply.get("finished"))
                replies.append((call_id, self._absorb(name, args, observations[index], closing)))

    def _absorb(self, name: str, args: dict[str, Any], observation: Any, closing: bool) -> str:
        agent = self.agent
        box = agent.toolbox
        message_tool, cart_tool = box.role("message"), box.role("cart")
        if name == message_tool:
            agent.desk.sent += 1
        if name == box.role("order"):
            agent.order_attempts += 1
        if name == cart_tool:
            agent.cart.used = True
            agent.order_checked = False
        if name in (cart_tool, message_tool) or name in box.finishing():
            agent.recent = []
        else:
            agent.recent = (agent.recent + [name + Text.compact(args)])[-Limits.RECENT_CALLS :]
        agent.records.add(observation)
        if name == cart_tool:
            agent.cart.absorb(name, args, agent.session.step)
        if name == box.role("cart_view"):
            agent.cart.last_view = observation
        notes = [agent.note_observation(name, observation)]
        notes.append(agent.searches.record(name, args, observation, agent.session.step, agent.stamp()))
        heard, question = self._heard(name, args, observation)
        if heard:
            notes.append(agent.desk.interpret(heard, question))
        text = Text.compact(observation)
        if closing:
            text += " [the episode is finished]"
        note = " ".join(part for part in notes if part)
        if note:
            text += "\n[note] " + note
        return text

    def _heard(self, name: str, args: dict[str, Any], observation: Any) -> tuple[list[str], str | None]:
        if name == self.agent.toolbox.role("message"):
            heard: list[str] = []
            if isinstance(observation, str):
                heard = [observation]
            elif isinstance(observation, dict) and "error" not in observation:
                heard = Text.sentences([v for v in observation.values() if isinstance(v, (str, list))])
            question = " ".join(str(v) for v in args.values() if isinstance(v, str))
            return heard, question
        heard = []
        if isinstance(observation, dict):
            refused = "refusal" in observation
            for value in observation.values():
                if Text.is_string_list(value):
                    heard.extend(Text.sentences(value))
                elif isinstance(value, str) and len(value.split()) >= 4 and refused:
                    heard.append(value)
        return heard, None


class Agent:
    def __init__(self, problem_data: dict[str, Any]) -> None:
        environment = problem_data["environment"]
        self.policy = environment["policy_view"]
        self.query = str(self.policy.get("query") or "")
        self.opening = self.policy.get("opening")
        self.clock = Clock()
        self.session = Session(environment["binding"], int(self.policy.get("max_steps") or Limits.DEFAULT_STEPS), bool(self.policy.get("finished")))
        self.journal = Journal()
        self.gateway = Gateway(self.clock, self.session, self.journal)
        self.toolbox = Toolbox(self.policy.get("tools"))
        self.records = Records()
        self.searches = SearchBook(self.toolbox)
        self.cart = CartTracker(self.toolbox)
        self.requirements = Requirements()
        self.oracle = Oracle(self.gateway, self.query)
        self.desk = ShopperDesk(self)
        self.checker = Checker(self)
        self.transcript = Transcript()
        self.dispatcher = Dispatcher(self)
        self.plan: dict[str, Any] = {}
        self.order_attempts = 0
        self.refusals = 0
        self.order_checked = False
        self.decline_checked = False
        self.cheap_gap_checked = False
        self.coverage_blocks = 0
        self.recent: list[str] = []


    @property
    def trace(self) -> list[dict[str, Any]]:
        return self.journal.entries

    def steps_left(self) -> int:
        return self.session.steps_left()

    def time_left(self) -> float:
        return self.clock.remaining()

    def stamp(self) -> tuple[int, int]:
        return self.requirements.version, self.refusals


    def setup(self) -> None:
        plan = self.oracle.read_request(self.toolbox, self.opening)
        self.plan = plan
        self.toolbox.assign_roles(plan.get("roles"))
        budget = plan.get("message_budget")
        if Text.is_number(budget) and budget >= 0:
            self.desk.budget = int(budget)
        self.requirements.seed(plan)
        if plan and self.requirements.budget is None and self.toolbox.role("message"):
            ask = [str(a) for a in plan.get("ask_first") or [] if a]
            plan["ask_first"] = [Notes.ASK_BUDGET_FIRST] + ask
        steps = plan.get("step_budget")
        if Text.is_number(steps) and 0 < steps < self.session.max_steps:
            self.session.max_steps = int(steps)

    def brief(self) -> str:
        plan = self.plan
        if not plan:
            return ""
        lines = ["A first reading of the request (check it against the request itself):"]
        if plan.get("product"):
            lines.append(f"- product: {plan.get('product')}")
        lines.append(f"- quantity: {plan.get('quantity') or 1}")
        lines.extend(f"- stated requirement: {requirement}" for requirement in plan.get("requirements") or [])
        if plan.get("price_cap") is not None:
            lines.append(f"- price cap (total): {plan.get('price_cap')} {plan.get('currency') or ''}".rstrip())
        if plan.get("in_stock_only"):
            lines.append("- only items in stock / on hand")
        if plan.get("priority") in ("cheapest", "best"):
            detail = f" ({plan.get('priority_detail')})" if plan.get("priority_detail") else ""
            lines.append(f"- choose the {plan.get('priority')}{detail} among all fitting items")
        else:
            lines.append(Notes.NO_CHEAPEST_RULE)
        lines.extend(f"- nice to have, NOT required (only a tie-breaker): {want}" for want in plan.get("soft_wants") or [])
        lines.extend(f"- must be learned from the shopper first: {item}" for item in plan.get("ask_first") or [])
        lines.extend(f"- rule: {rule}" for rule in plan.get("rules") or [])
        if self.desk.budget is not None:
            lines.append(f"- messages to the shopper allowed: {self.desk.budget}")
        lines.append(f"- steps allowed: {self.session.max_steps}")
        hints = [h for h in plan.get("hint_properties") or [] if isinstance(h, str)]
        if hints:
            lines.append("- properties the story may hint at (ask about these first, one per message): " + ", ".join(hints))
        return "\n".join(lines)

    def status(self) -> str:
        left = self.steps_left()
        parts = [f"[status] steps used {self.session.step} of {self.session.max_steps}, {left} left"]
        if self.desk.budget is not None:
            parts.append(f"messages sent {self.desk.sent} of {self.desk.budget}")
        else:
            parts.append(f"messages sent {self.desk.sent}")
        parts.append(f"about {int(max(0, self.time_left() - Limits.FORCE_SECONDS))} s left")
        text = "; ".join(parts) + "."
        text += "\n[requirements now] " + self.requirements.describe()
        text += self.searches.coverage_text()
        if left <= 2:
            text += Notes.LAST_STEPS
        elif left <= 5 or self.clock.below(Limits.WRAP_UP_SECONDS):
            text += Notes.FINISH_NOW
        elif self.order_attempts == 0 and left <= 14:
            text += Notes.RUNNING_LOW
        return text

    def tools_for_turn(self) -> list[dict[str, Any]]:
        left = self.steps_left()
        box = self.toolbox
        order, decline, cart = box.role("order"), box.role("decline"), box.role("cart")
        names: set[str | None] | None = None
        if left <= 1:
            names = {order, decline}
        elif left <= 3:
            names = {order, decline, cart}
        elif left <= 7 and (self.order_attempts == 0 or self.refusals > 0):
            names = {order, decline, cart, box.role("cart_view"), box.role("view")}
        tools = box.tools
        if names is not None and order and cart:
            narrowed = box.restricted(names)
            if narrowed:
                tools = narrowed
        if self.desk.planner_on and box.role("message"):
            tools = box.without(tools, box.role("message"))
        return tools


    def quantity_warning(self, name: str, args: dict[str, Any]) -> str:
        wanted = self.plan.get("quantity")
        if not Text.is_integer(wanted) or wanted < 1:
            return ""
        signature = self.toolbox.enum_signature(name, args)
        if self.cart.add_signature is not None and signature != self.cart.add_signature:
            return ""
        for key, spec in self.toolbox.properties(name).items():
            if not isinstance(spec, dict) or spec.get("type") != "integer" or "enum" in spec:
                continue
            value = args.get(key, spec.get("default", 1))
            if isinstance(value, int) and value != wanted:
                return f"the request needs a quantity of {wanted} of one listing, but this call asks for {value}."
        return ""

    def clean_decline(self, args: dict[str, Any], name: str) -> dict[str, Any]:
        no_names = self.plan.get("decline_no_names")
        if no_names is False:
            return args
        dirty = False
        for value in args.values():
            if not isinstance(value, str):
                continue
            for token in Patterns.TOKEN_SPLIT.split(value):
                if token and token in self.records.seen_ids:
                    dirty = True
        if not (no_names or dirty):
            return args
        neutral = Notes.NEUTRAL_DECLINE
        properties = self.toolbox.properties(name)
        cleaned = {}
        for key, value in args.items():
            spec = properties.get(key) or {}
            if isinstance(value, str) and "enum" not in spec:
                cleaned[key] = neutral[: spec.get("maxLength", len(neutral))]
            else:
                cleaned[key] = value
        return cleaned

    def note_observation(self, name: str, observation: Any) -> str:
        if not isinstance(observation, dict):
            return ""
        notes = []
        message_tool = self.toolbox.role("message")
        if observation.get("error") == "budget_exceeded":
            if name == message_tool or self.desk.budget is not None:
                self.desk.cap_budget()
            notes.append(Notes.BUDGET_GONE)
        if "refusal" in observation:
            self.refusals += 1
            self.order_checked = False
            notes.append(Notes.REFUSED)
        elif len(observation) >= 2 and name != message_tool:
            lines: list[str] = []
            for value in observation.values():
                if Text.is_string_list(value):
                    lines.extend(Text.sentences(value))
            if lines:
                notes.append(Notes.CARRIES_MESSAGE + " | ".join(lines[:4]))
        return " ".join(notes)


    def _forced_action(self) -> dict[str, Any] | None:
        order, decline = self.toolbox.role("order"), self.toolbox.role("decline")
        if order and self.cart.used:
            return {"name": order, "args": self.toolbox.finish_args(order, "order", Notes.ORDER_TEXT)}
        if decline:
            return {"name": decline, "args": self.toolbox.finish_args(decline, "decline", Notes.NEUTRAL_DECLINE)}
        return None

    def force_finish(self) -> None:
        if self.session.over() or self.clock.below(2):
            return
        action = self._forced_action()
        if action is None:
            return
        reply = self.gateway.act([action])
        self.journal.note("forced_finish", action=action, reply=reply)
        decline = self.toolbox.role("decline")
        refused = bool(reply) and not reply.get("finished") and isinstance(reply.get("observation"), dict) and "refusal" in reply["observation"]
        if refused and decline and self.steps_left() > 0:
            action = {"name": decline, "args": self.toolbox.finish_args(decline, "decline", Notes.NEUTRAL_DECLINE)}
            reply = self.gateway.act([action])
            self.journal.note("forced_finish", action=action, reply=reply)


    def _opening_message(self) -> str:
        user = "SHOPPER REQUEST:\n" + self.query
        if self.opening is not None:
            user += "\n\nOPENING OBSERVATION:\n" + Text.compact(self.opening)
        brief = self.brief()
        if brief:
            user += "\n\n" + brief
        return user + "\n\n" + self.status()

    @staticmethod
    def _normalise_calls(message: dict[str, Any], counter: int) -> tuple[list[dict[str, Any]], int]:
        calls = []
        for call in message.get("tool_calls") or []:
            if not isinstance(call, dict):
                continue
            counter += 1
            function = call.get("function") or {}
            arguments = function.get("arguments")
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments or {})
            calls.append({"id": call.get("id") or f"call_{counter}", "type": "function", "function": {"name": function.get("name"), "arguments": arguments}})
        return calls, counter

    def run(self) -> list[dict[str, Any]]:
        if self.session.finished:
            return self.trace
        self.setup()
        self.journal.note("plan", plan=self.plan, roles=self.toolbox.roles)
        user = self._opening_message()
        if self.opening is not None:
            self.records.add(self.opening)
        self.transcript.start(Prompts.SYSTEM, user)
        idle = 0
        failures = 0
        counter = 0
        committing = self.toolbox.roles_of("cart", "order", "decline")
        for _ in range(Limits.MAX_TURNS):
            if self.session.over():
                break
            if self.clock.below(Limits.FORCE_SECONDS):
                self.force_finish()
                break
            if self.desk.pending_reply:
                text, self.desk.pending_reply = self.desk.pending_reply, ""
                if self.desk.send_reply(text):
                    continue
            if self.desk.planner_on and self.desk.ask_planned():
                continue
            message = self.gateway.chat(self.transcript.messages, self.tools_for_turn(), [Models.MAIN, Models.BACKUP, Models.MAIN], 2500)
            if message is None:
                failures += 1
                if failures >= 2:
                    self.force_finish()
                    break
                continue
            calls, counter = self._normalise_calls(message, counter)
            content = message.get("content") or ""
            if not isinstance(content, str):
                content = Text.compact(content)
            if self.desk.planner_on and any(call["function"]["name"] in committing for call in calls):
                if self.desk.ask_planned(force=True):
                    continue
            if not calls:
                idle += 1
                self.transcript.assistant(content or "(no tool call)")
                self.transcript.user(Notes.NEED_TOOL_CALL + self.status())
                if idle >= 3:
                    self.force_finish()
                    break
                continue
            idle = 0
            self.journal.note("model", content=content[:2000], calls=[call["function"] for call in calls])
            self.transcript.assistant(content or None, calls)
            replies = self.dispatcher.run(calls)
            for index, (call_id, text) in enumerate(replies):
                if index == len(replies) - 1:
                    text += "\n" + self.status()
                self.transcript.tool(call_id, text)
        if not self.session.finished and not self.session.dead:
            self.force_finish()
        self.journal.note("end", finished=self.session.finished, steps=self.session.step, cost=round(self.gateway.cost, 5), seconds=round(self.clock.elapsed(), 1))
        return self.trace


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    agent = Agent(problem_data)
    try:
        return agent.run()
    except Exception as exc:
        agent.journal.note("crash", error=f"{type(exc).__name__}: {exc}"[:500])
        try:
            if not agent.session.finished and not agent.session.dead:
                agent.force_finish()
        except Exception as again:
            agent.journal.note("crash", error=f"{type(again).__name__}: {again}"[:500])
        return agent.trace


__all__ = ["agent_main"]
