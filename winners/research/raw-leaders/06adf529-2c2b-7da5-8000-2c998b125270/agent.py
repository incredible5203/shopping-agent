from __future__ import annotations

import json
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

MAIN_MODEL = "anthropic/claude-haiku-5.5"
BACKUP_MODEL = "openai/gpt-6-luna"
SETUP_MODEL = "anthropic/claude-sonnet-5.5"
JUDGE_MODEL = "anthropic/claude-sonnet-5.5"
READ_MODEL = "anthropic/claude-haiku-5.5"
# Provider parameters: none of these models lists temperature; for the light models' JSON helper calls reasoning is switched
# down so a small max_tokens is spent on the answer, not on hidden reasoning.
REASONING = {"anthropic/claude-haiku-5.5": {"effort": "none"}, "openai/gpt-6-luna": {"effort": "low"}}

TASK_SECONDS = 265.0
WRAP_UP_SECONDS = 70.0
FORCE_SECONDS = 28.0
OBS_CHARS = 16000
MAX_TURNS = 80
SOFT_COST = 0.035
HARD_COST = 0.050
REF_STEP_CAP = 8
EXPLORE_CAP = 10
ORDER_RESERVE = 8

SYSTEM_PROMPT = """You are a meticulous shopping assistant. You serve one shopper inside a simulated store, and you can act only through the supplied tools. The task is scored 1 or 0. It scores 1 only if your finish is fully right: every requested product is ordered, each listing meets every requirement the shopper stated for that product, every hidden need the shopper reveals when asked, and every change the shopper announces while you work; each quantity and the budget are right; the cheapest (or best) choice is made when the request asks for it; and every rule the request states is followed. If nothing in the store can meet everything, the right finish is to decline, exactly the way the request says.

THE WORLD
- Every tool call uses one step, including calls that fail or return errors, and the number of steps is limited. Model thinking is free; steps are not.
- You may put several tool calls in one reply when none depends on another's result (for example, opening the details of several listings at once). They run in order. Never put an order or a decline together with other calls.
- Tool names, arguments and the shape of results differ from store to store. Read the tool descriptions and the JSON schemas carefully and use exactly the argument names and allowed values they define. Learn from the first results which tool shows which facts (price, stock, seller, the seller's note, detailed properties).
- Prices, budgets and price limits are in the store's own money unit, exactly as the listings show them. Never convert them.
- Find out early which shelf or category label the store uses for each requested product (labels appear on listings). When neighbouring labels exist, the right one is the label that matches the request's wording as a whole; search and buy within it.
- Search tools can be limited: a capped number of visible rows or pages, results sorted by id rather than by relevance or price, every word required, filters that only work in one mode. Compare the reported total with the rows you can actually see, and narrow (more specific words, shelf or price filters, other pages) until you have seen the whole relevant set. The notes after a result tell you when a mode ignored a filter.

SEVERAL PRODUCTS
- A request can ask for several different products (lines), each with its own quantity and its own requirements. Order exactly one listing per line, at that line's quantity, all in one basket, and nothing else. A requirement or a hidden need belongs to the product it is about; never apply one line's requirement to another line.

THE SHOPPER AND HIDDEN NEEDS
- The shopper has needs they did not write down. They reveal one only when a message asks about that property. Each message is answered only about the FIRST thing it asks, so a message names exactly ONE property.
- Questions are planned and sent for you, one at a time, once you have opened the details of two or three listings of a product, so do that in your first moves for each product. The shopper's answers then appear with their meaning; apply every revealed need as a hard requirement of its product and search again with it.
- A reply that gives no value (no preference, confusion, a request to ask again) means that property holds no hidden need.
- Something the shopper would merely like ("ideally", "would be nice", "if possible") is not a requirement: use it only to choose between items that already meet everything, and never over a cheapest rule.

RULES OF PROCEDURE
- The request may set rules about how to work: how many listings to look at or compare before choosing, what to check, what to tell the shopper, what to put in a remark, how to decline. These are graded like requirements: follow each one literally and completely. A rule to look at or open N listings means N listings that fully fit, each opened with the details tool.
- If the shopper asks you something (for example to confirm a change), it will be answered for you when messages remain; treat the change itself as binding.

CHANGES AND REFERENCES
- While you work, the shopper may change things: a new budget (higher or lower), a requirement dropped, replaced or added, a price going up, an item sold out. One shopper line can carry several changes. Shopper lines can appear inside any tool result (an extra field holding sentences) or attached to an order attempt. Each change is binding from that moment: re-check your picks and backups against it, and when a line asks for the cheapest or best, choose again over the new acceptable set.
- The shopper may define a value through another listing (for example "not the colour shown for that seller's product"). The assistant's code resolves such a reference by reading that listing and any listing its seller's note refers it to; follow the [reference] notes, and apply the resolved value as a requirement.
- An order attempt can be REFUSED: the episode then continues and the basket is unchanged. Apply every change the refusal states. Before the next attempt the code re-reads every basket line's offer and tells you which line can no longer be had; remove that line and add the next verified fit for the same product.

HOW TO JUDGE A LISTING (this decides the score)
- A requirement is met only when the listing's own property for it states the value. Property keys vary in spelling (spaces, dots, underscores, prefixes) and the same property may appear under several keys; any key that names that property counts. Values match by meaning: one element of a comma-separated list is enough; singular and plural are the same; close synonyms count; case does not matter. A word that merely starts the same way does not count, and a broader or different class does not count.
- Use the title or description as evidence only when the listing has no property key for that requirement at all. If the listing's own property says something different, the listing fails even when the title or description says the value.
- A seller's note can say that one of the listing's properties is taken from another listing ("not from this item"). Then the listing's own value for that property does not count: prefer another fit for that property.
- When several keys or a comma list give several values for the same property, the listing meets the requirement as soon as one of them states the required value: that is not a conflict, and such a listing must not be passed over for it.
- Never reject a listing for a reason that neither the request nor the shopper stated (who it seems made for, an age group, its looks, its title wording): only the stated requirements, the revealed needs, the budget and stock decide. The code's [fits by the store's facts] list applies exactly these rules; trust it over your own impression.
- A value under a different, related property does not count (a length field does not satisfy a style requirement, a material of the lining does not satisfy the material).
- Numbers: compare as numbers after converting units; limits include the edge value; a range counts only when the whole range meets the limit.
- Respect exclusions ("leave out anything with X") and closed lists ("A or B and nothing else").
- The requested kind of product is met by the listing's shelf; never demand that some property repeat the shelf's name. It must be in stock when the request asks for things on hand, and the basket's total must be within the budget (equal is allowed).

CHEAPEST OR BEST
- When a line asks for the cheapest, its listing must be the lowest-priced item among ALL items that meet every requirement of that line. Seeing one fitting item is not enough. Use price filters in the search mode that honours them, lower the price limit until every remaining row is visible, sort the visible candidates by price yourself, and verify them in ascending price; the first one that fully fits, with every cheaper one checked and rejected, is the answer. Keep the next fitting ones as backups.
- When a line asks for the best by some measure (most, largest, longest, highest, and so on), compare ALL fitting items on that measure the same way and pick the extreme. An item whose listing states no value for that measure cannot win.

FINISHING
- Keep, per line, a ranked list of verified fits with at least one backup, because a pick may sell out when you check out.
- Before every order attempt the basket holds exactly the requested lines, each at its quantity, and nothing else. The code then re-reads each line's offer and the basket before the order goes out.
- Decline only after a thorough search finds nothing that meets every requirement of some line. A decline scores 0 whenever every line could have been met, so between ordering listings that meet them and declining, order. Follow the request's rule for declining exactly. If the request says not to offer substitutes, the decline remark must not name, describe or point to any listing: no ids, no titles, no prices.
- Plan your steps: get your first order attempt in while at least eight steps remain, so a refusal can still be handled. When few steps remain, only basket, stock-check and finishing tools stay available. Decide once: do not swap the basket back and forth, since every basket change costs a step.
- Every reply must contain at least one tool call. Keep the reply text short: your current requirements per line, the verified fits with price and stock, and your next move."""

SETUP_PROMPT = """Read the shopper's request and the store's tool list below. Return ONE compact JSON object (no indentation) and nothing else, with these keys:

"lines": a list with one object per DIFFERENT product the request asks to buy (most requests ask for one). Each object:
  "product": the kind of product, in the request's words;
  "quantity": the number of units of one listing to order for this product (an integer; 1 when the request does not ask for several). Something naturally sold as one item, such as a pair of shoes or a set, is quantity 1;
  "priority": "cheapest" only when the request explicitly asks for the cheapest or lowest-priced fitting option of this product; "best" only when it explicitly asks for the best by some measure; otherwise "none". Remarks that money is tight are not a request for the cheapest;
  "priority_detail": for "best", what "best" is measured by; otherwise "";
  "requirements": a list of objects, one per firm stated requirement on THIS product: {"property": the property in the request's words, "relation": "is" | "one_of" | "not" | "at_most" | "at_least" | "between", "values": [the value words exactly as the request gives them, bare values, no sentences], "numbers": [the figures, for the numeric relations], "unit": the unit of the figures or ""}. Do not include price, stock, quantity, budgets, delivery or mere wishes, and do not restate the product kind or shelf as a requirement. A requirement is only what the request states outright as a condition on the product; what the story merely implies goes in "hints". A condition the shopper says they will check, verify or look at themselves is still a firm requirement (it is exactly what they will check), never a soft want.
"hints": a list of objects {"line": the product's number in "lines" (1 = first), "property": ..., "likely": ..., "why": ...}: the product properties the request's story points at without stating a value, named as a listing would name them, with the value the story implies in "likely" (or "") and the request's words in "why". Hints are what to ask the shopper about first and what to prefer among items that already fit; they are never a reason to reject an item.
"price_cap": the maximum total price of the whole order as a number in the request's money unit, or null when none is stated.
"currency": the money unit the request uses, or null.
"price_cap_store": the same cap expressed in the money unit the store's tools use for prices and price limits (read their descriptions; equal to price_cap when the units are the same or the tools do not say), or null.
"in_stock_only": true when the request wants only items actually on hand or in stock.
"message_budget": the number of messages the shopper allows you to send, as an integer, or null when not stated.
"step_budget": the number of moves or steps the request allows, as an integer, or null when not stated.
"rules": a list of every procedural rule the request states for the assistant (how many listings to look at, what to check or tell, how to decline, what not to do, what to include), quoted word for word.
"soft_wants": a list of things the shopper would like but does not strictly require.
"ask_first": a list of things the agent can only learn from the shopper and should ask about before choosing (for example the budget when no price limit is stated, or which of two wishes matters more). Empty when none.
Every sentence of the request must land somewhere: a requirement, a priority, a soft want, a rule, a budget, a hint, or pure story. When unsure whether a sentence is a rule, put it in "rules".
"decline_no_names": true when the request's rule for declining forbids offering, naming or suggesting substitutes; false when it asks you to name something; null when the request gives no rule.
"roles": an object naming the tool for each role, using the exact tool names from the list, or null when no tool fits: "search", "details" (shows a listing's detailed properties), "view" (shows a listing's offer: price, stock, seller, seller's note), "message" (sends a message to the shopper), "cart" (adds to or removes from the basket), "cart_view" (shows the basket), "order" (buys or checks out), "decline" (ends the task without buying).
"finish_args": when one tool both buys and ends without buying, an object {"order": {...}, "decline": {...}} with the argument values that select each; null otherwise.
"cart_add": {"tool": the basket tool, "item_arg": the argument that names the listing, "qty_arg": the argument for the number of units or null, "fixed": {other arguments and the values that make the call ADD}}.
"cart_remove": {"tool": the basket tool, "item_arg": ..., "qty_arg": the units argument when removal is done by setting units, else null, "qty_value": the units value that removes (for example 0) or null, "fixed": {other arguments and the values that make the call REMOVE}}.
"arg_roles": an object keyed by tool name giving, for each tool that takes a listing or a search, which of ITS argument names plays each role: {"listing": ..., "text": ..., "page": ..., "price_limit": ..., "shelf": ..., "mode": ...} (omit roles the tool does not have).
"search_modes": when the search tool has modes, {"text": {argument: value for a word search}, "shelf": {argument: value for listing one shelf or category, the mode that honours filters}}; null otherwise.
"""

FIELDS_PROMPT = """You map the store's records. Below are the store's tool descriptions and raw results it returned. Name the exact JSON key that plays each role, as it appears in the results (null when absent): "rows" (the key holding the list of listings in a search result), "total_count" (the number of matches of a search), "id" (a listing's identifier, as the tools expect it), "price", "stock" (in stock / available), "category" (shelf or category label), "title", "seller" (shop or seller name), "brand", "facts" (the key holding a listing's detailed properties), "notes" (the key holding the seller's free-text note), "cart_entries" (the key holding the basket's lines), "entry_units" (the key in a basket line holding its units), "cart_sum" (the basket's amount to pay). Return ONE JSON object with exactly those keys and nothing else."""

SHELVES_PROMPT = """You sort the store's shelves. The shopper wants the numbered products below. For each shelf or category label below, give the number of the product it holds listings of, or null when it holds none of them (a neighbouring or accessory shelf is null). Return ONE JSON object and nothing else: {"shelves": {"<label exactly as written>": number or null}}."""

INTERPRET_PROMPT = """You help a shopping assistant understand what a shopper just said. Return ONE JSON object and nothing else, with these keys:
"meaning": one short sentence saying what the shopper means.
"needs": a list of new firm requirements, each {"line": the number of the product it is about (see PRODUCTS; 1 when there is one product), "property": the property the shopper's words name (when the reply names a different property from the one asked, the one the shopper names), "relation": "is" | "one_of" | "not" | "at_most" | "at_least" | "between", "values": [the value words exactly as the shopper gives them], "numbers": [figures for numeric relations], "unit": ""}.
"references": a list of needs whose value the shopper defines through ANOTHER listing instead of saying it (for example "not the colour on that seller's product page", "whatever that listing says"): {"line": ..., "property": ..., "relation": "different" when the item must differ from that listing's value, "same" when it must equal it, "listing": the shopper's description of that listing (seller, product, properties), "follow_pointers": true when the shopper says to follow where that listing points}. A reference is never also put in "needs".
"no_preference": a list of {"line": ..., "property": ...} the shopper said they do not care about, including any reply to a question that gives no value at all (confusion, a request to rephrase or to use simpler words, a request to ask one thing at a time, a refusal to choose): then the property asked about is listed here.
"dropped": a list of {"line": number or null, "property": ...}: earlier requirements the shopper no longer needs.
"new_budget": the new maximum total price as a number, or null.
"unavailable": true when the shopper says an item can no longer be bought (sold out, gone, out of stock), else false.
"reply": when the shopper asks the assistant something or asks for a confirmation, a short, plain reply to send back that answers it; otherwise "".
One line can carry several changes: report every one. A requirement replaced by another is both dropped and a new need. A mere wish is not a need. Read the shopper literally and charitably: folksy, figurative or roundabout phrasing that names a value means the shopper firmly wants that value; treat a value as excluded only when the shopper clearly says to avoid it. A number with a comparison (at most, at least, under, over) is a limit. A new budget replaces the old one whether it is higher or lower."""

VERIFY_PROMPT = """You are the final checker before a shopping assistant places an order. The task scores 1 only if the listing below meets every requirement of its product line. Judge the listing ONLY from the records shown, using these reading rules:
- A requirement is met only when the listing's own property for it states the value. Property keys vary in spelling and the same property may appear under several keys; any key naming that property counts. A key for a different property (a style, a category, a material) does not name it, even when its value is the wanted word; when the requirement's property is a general word such as type, only a key carrying that word names it. Values match by meaning: one element of a comma list is enough, singular/plural and close synonyms count, case does not matter. A merely similar-looking word or a broader/different class does not count.
- The title or description counts only when the listing has no property key for that requirement. If its own property says something else, it fails even when the title says the value.
- A value under a different, related property does not count. Numbers: compare after converting units; limits include the edge; a range counts only when the whole range meets the limit. Exclusions and closed lists must be respected.
- When the seller's note says a property is taken from another listing ("not from this item"), the listing's own value for that property does not count: that requirement is not shown.
- The listing must be the requested kind of product on the matching shelf. If the records show it out of stock, it fails.
When records disagree (for example on price or stock), the newest record counts.
Return ONE JSON object and nothing else: {"item": the listing's id, "fits": true or false, "problems": [short strings, each naming a requirement that is not met or not shown]}. Use fits=false only for a requirement that the records clearly fail, or that no record addresses at all; do not fail an item for a missing record of stock or price."""

RANK_PROMPT = """You rank the properties of ONE product by how likely it is that the shopper's hidden need sits on each of them. The shopper has a need they did not write down; it is a value of one property, revealed only when a question names that exact property, and the number of questions is small. Use the request's story:
- who will use or wear it (an audience, gender, age group or size the story implies) points at the property describing who it is made for;
- how it must look (photos, matching other things, a room, an outfit, a first impression) points at pattern, colour, style or shape;
- what it is made of (feel, a tag or label the shopper will read, care, allergies) points at material or fabric;
- where or how it will be used (weather, water, travel, power, a space it must fit) points at the property that decides that use.
Prefer properties that describe what the product is like and whose values differ across the listings below; put logistics (warranty, condition, options or variant lists, model, pack or unit counts, delivery) last. The hidden need is a quality a shopper personally cares about: what it is made of, its size or measurements, who it is for, how it looks, or the specification its use depends on. A property whose values only name sub-kinds of the product itself, or how it is packed or stored, is a poor guess. Never include a property the request already settles or one listed as already asked.
Return ONE JSON object and nothing else: {"properties": [property names exactly as listed below, most likely first]}."""

AUDIT_PROMPT = """A shopping assistant is about to tell the shopper that nothing in the store fits. Check the listing records below against the requirements of each product line, using these reading rules: a requirement is met when the listing's own property for it states the value (any key spelling of that property — a key for a different property does not count even when it holds the wanted word, one element of a comma list, singular/plural and close synonyms all count; a broader or different class does not); the title or description counts only when the listing has no key for that property; numbers are compared after converting units, limits include the edge; the price must be within the budget and the item must not be shown out of stock.
Return ONE JSON object and nothing else: {"possible_fits": [ids of listings that appear to meet every requirement of their line, best first, at most 5], "reason": "one sentence"}."""

RESOLVE_PROMPT = """You resolve a reference. The shopper defined a value of one property through ANOTHER listing, described below. Use the store records seen so far (search rows with sellers and shelves, detailed properties, offers with sellers' notes):
1. Identify the described listing: its seller, shelf and the properties named must all match.
2. If that listing's seller note says the property is taken from, read from or set by another listing ("not from this item"), the described listing becomes that other listing; repeat this step (follow at most a few notes).
3. When you have the final listing's own value for the property, report it.
If the records do not yet show what you need, ask for it: "open" lists ids (at most 2) whose details and offer must be read next; "search" gives words (and a shelf label when you know it) that will list the described listing.
Return ONE JSON object and nothing else: {"status": "resolved" | "open" | "search" | "give_up", "value": the final value or null, "listing": the final listing's id or null, "open": [ids], "search_words": "...", "shelf": "<shelf label>" or null}."""

NOTES_PROMPT = """You read seller notes. For each listing note below, list every property the note says is taken from, read from, set by or to be looked up on ANOTHER listing (not from this item). A note that only describes the listing itself gives nothing. Return ONE JSON object and nothing else: {"redirects": [{"listing": "<id exactly as written>", "property": "<property as the note names it>"}]}."""

_llm = ProxyClient(timeout=70, max_retries=1, retry_delay=1)
_env = ProxyClient(timeout=95, max_retries=2, retry_delay=1)

RELATIONS = ("is", "one_of", "not", "at_most", "at_least", "between")


def _brief(value: Any, limit: int, depth: int = 0) -> Any:
    if depth > 8:
        return None
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + "..."
    if isinstance(value, dict):
        return {k: _brief(v, limit, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [_brief(v, limit, depth + 1) for v in value]
    return value


_ID_HINT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\-:.]{3,63}$")


def _compact(value: Any) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        text = str(value)
    if len(text) > OBS_CHARS:
        text = text[:OBS_CHARS] + "...(cut)"
    return text


def _parse_json_object(text: str) -> dict[str, Any] | None:
    if not isinstance(text, str):
        return None
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[A-Za-z]*", "", text).strip()
        if text.endswith("```"):
            text = text[:-3].strip()
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except ValueError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        try:
            value = json.loads(text[start : end + 1])
            return value if isinstance(value, dict) else None
        except ValueError:
            return None
    return None


def _type_ok(value: Any, kind: str) -> bool:
    if kind == "string":
        return isinstance(value, str)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "object":
        return isinstance(value, dict)
    if kind == "array":
        return isinstance(value, list)
    if kind == "null":
        return value is None
    return True


def _coerce(value: Any, schema: dict[str, Any]) -> Any:
    kinds = schema.get("type")
    if isinstance(kinds, str):
        kinds = [kinds]
    if not kinds:
        return value
    if any(_type_ok(value, k) for k in kinds):
        if "integer" in kinds and isinstance(value, float) and value.is_integer():
            return int(value)
        return value
    for kind in kinds:
        try:
            if kind == "integer":
                if isinstance(value, float) and value.is_integer():
                    return int(value)
                if isinstance(value, str) and re.fullmatch(r"\s*-?\d+(\.0+)?\s*", value):
                    return int(float(value))
            if kind == "number" and isinstance(value, str) and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", value):
                number = float(value)
                return int(number) if number.is_integer() else number
            if kind == "string" and isinstance(value, (int, float)) and not isinstance(value, bool):
                return str(value)
            if kind == "boolean" and isinstance(value, str) and value.lower() in ("true", "false"):
                return value.lower() == "true"
        except (TypeError, ValueError):
            continue
    return value


def _check(value: Any, schema: dict[str, Any], path: str) -> tuple[Any, list[str]]:
    if not isinstance(schema, dict):
        return value, []
    problems: list[str] = []
    value = _coerce(value, schema)
    kinds = schema.get("type")
    if isinstance(kinds, str):
        kinds = [kinds]
    if kinds and not any(_type_ok(value, k) for k in kinds):
        return value, [f"{path}: expected {'/'.join(kinds)}"]
    if "enum" in schema and value not in schema["enum"]:
        if isinstance(value, str):
            for option in schema["enum"]:
                if isinstance(option, str) and option.lower() == value.strip().lower():
                    value = option
                    break
        if value not in schema["enum"]:
            problems.append(f"{path}: must be one of {schema['enum']}")
    if "const" in schema and value != schema["const"]:
        problems.append(f"{path}: must equal {schema['const']!r}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            problems.append(f"{path}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            value = value[: schema["maxLength"]]
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            problems.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            problems.append(f"{path}: above maximum {schema['maximum']}")
        if "exclusiveMinimum" in schema and isinstance(schema["exclusiveMinimum"], (int, float)) and value <= schema["exclusiveMinimum"]:
            problems.append(f"{path}: must be above {schema['exclusiveMinimum']}")
        if "exclusiveMaximum" in schema and isinstance(schema["exclusiveMaximum"], (int, float)) and value >= schema["exclusiveMaximum"]:
            problems.append(f"{path}: must be below {schema['exclusiveMaximum']}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            problems.append(f"{path}: needs at least {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append(f"{path}: allows at most {schema['maxItems']} items")
        if isinstance(schema.get("items"), dict):
            fixed = []
            for index, item in enumerate(value):
                item, sub = _check(item, schema["items"], f"{path}[{index}]")
                fixed.append(item)
                problems += sub
            value = fixed
    if isinstance(value, dict):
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
                item, sub = _check(item, properties[name], f"{path}.{name}")
                problems += sub
            fixed[name] = item
        value = fixed
    return value, problems


def _sentences(value: Any, out: list[str], depth: int = 0) -> None:
    if depth > 4:
        return
    if isinstance(value, str):
        if len(value.split()) >= 4:
            out.append(value)
    elif isinstance(value, list):
        for item in value[:10]:
            _sentences(item, out, depth + 1)


def _scalar(value: Any) -> bool:
    return isinstance(value, (str, int, float)) and not isinstance(value, bool)


def _num(value: Any) -> float | None:
    """A money or count value as a number: a plain number, or the first figure of a short text; a one-number object counts too."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"-?\d+(?:[.,]\d+)?", value.replace(",", "") if value.count(",") and value.count(".") else value)
        if match and len(value) <= 40:
            try:
                return float(match.group(0).replace(",", "."))
            except ValueError:
                return None
    if isinstance(value, dict):
        numbers = [v for v in value.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if len(numbers) == 1:
            return float(numbers[0])
    return None


def _unwrap(observation: Any) -> Any:
    """The payload inside a two-part wrapper (a result plus a list of shopper lines, or a refusal)."""
    if isinstance(observation, dict) and len(observation) == 2:
        inner = [v for v in observation.values() if isinstance(v, dict)]
        lines = [v for v in observation.values() if isinstance(v, (list, str)) and not isinstance(v, dict)]
        if len(inner) == 1 and lines:
            return inner[0]
    return observation


def _rows_in(value: Any) -> list[dict[str, Any]] | None:
    if isinstance(value, dict):
        for item in value.values():
            if isinstance(item, list) and item and all(isinstance(x, dict) for x in item):
                return item
    return None


def _words(text: Any, join: bool) -> list[str]:
    """Matching words: lower case, possessives off, a figure joined to its unit when `join` ('30 mm' = '30mm')."""
    text = re.sub(r"'s\b", "", str(text if text is not None else "").lower())
    if join:
        text = re.sub(r"(\d)\s+(?=[a-z%])", r"\1", text)
    return re.findall(r"[a-z0-9]+", text)


def _one(word: str) -> str:
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "xes", "sses")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _same(one: str, other: str) -> bool:
    """One word in another number or form (stripe and striped, colour and color), never a word and its '-less' opposite,
    never two different figures."""
    one, other = _one(one), _one(other)
    if one == other:
        return True
    if re.search(r"\d", one + other):
        return False
    short, longer = sorted((one, other), key=len)
    if longer.startswith(short):
        return len(short) >= 4 and len(longer) - len(short) <= 3 and not longer.endswith("less")
    common = 0
    for a, b in zip(one, other):
        if a != b:
            break
        common += 1
    if common >= max(5, len(short) - 2):
        return True
    if len(short) < 5 or len(longer) - len(short) > 1:
        return False
    i = j = edits = 0
    while i < len(longer) and j < len(short):
        if longer[i] == short[j]:
            i += 1
            j += 1
            continue
        edits += 1
        i += 1
        j += 1 if len(longer) == len(short) else 0
    return edits + (len(longer) - i) + (len(short) - j) <= 1


def _stated(value: str, text: str) -> bool:
    """Every word of the value appears, in some form, among the words of the text; or the value written without spaces sits
    inside the text ('particle board' in 'particleboard')."""
    for join in (True, False):
        wanted = _words(value, join)
        have = _words(text, join)
        if wanted and all(any(_same(w, h) for h in have) for w in wanted):
            return True
    flat = re.sub(r"[^a-z0-9]+", "", value.lower())
    return len(flat) >= 8 and flat in re.sub(r"[^a-z0-9]+", "", str(text).lower())


def _plain(label: str) -> list[str]:
    parts = _words(label, False)
    while len(parts) > 1 and len(parts[0]) <= 2:
        parts = parts[1:]
    return [_one(w) for w in parts]


def _names(label: str, prop: str, spare: set[str]) -> bool:
    """A fact label names a property when it holds the property's words (the product's own words may be left out) and at most
    two more, and holds 'type' when the property does: 'top material' names material, 'system memory' does not name memory
    type. A property that is only 'type' is named by a label that is 'type' alone, never by a fact for another property
    ('warranty type', 'milk type', a style): a request's 'type' often means the product's kind, which such facts do not hold."""
    lw, pw = set(_plain(label)), set(_plain(prop))
    if lw and lw == pw:
        return True
    core = pw - {"type"}
    if core and not core <= lw:
        core, pw = core - spare, pw - spare
    if not core:
        return "type" in pw and lw == {"type"}
    if not core <= lw:
        return False
    if "type" in pw and "type" not in lw and lw != core:
        return False
    return len(lw - pw) <= 2


def _figures(text: str) -> list[tuple[float, str]]:
    return [(float(m.group(1)), _one(m.group(2))) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*([a-z%\"]*)", str(text).lower().replace(",", ""))]


def _req(obj: Any) -> dict[str, Any] | None:
    """A structured requirement from a model's object, or from a legacy "property: value" string."""
    if isinstance(obj, str) and ":" in obj:
        prop, _, value = obj.partition(":")
        obj = {"property": prop, "relation": "is", "values": [value.strip()]}
    if not isinstance(obj, dict):
        return None
    prop = str(obj.get("property") or "").strip().lower()
    relation = str(obj.get("relation") or "is").strip().lower()
    if relation not in RELATIONS:
        relation = "is"
    values = [str(v).strip().lower() for v in (obj.get("values") or []) if str(v).strip()]
    numbers = [float(n) for n in (obj.get("numbers") or []) if isinstance(n, (int, float)) and not isinstance(n, bool)]
    if relation in ("at_most", "at_least", "between") and not numbers:
        numbers = [f for v in values for f, _ in _figures(v)]
        if not numbers:
            relation = "is"
    if not prop or (not values and not numbers):
        return None
    return {"property": prop, "relation": relation, "values": values, "numbers": numbers, "unit": str(obj.get("unit") or "").strip().lower(),
            "source": str(obj.get("source") or "stated")}


def _req_text(r: dict[str, Any]) -> str:
    rel, values, numbers, unit = r["relation"], r["values"], r["numbers"], r.get("unit") or ""
    num = lambda n: f"{n:g}{(' ' + unit) if unit else ''}"  # noqa: E731
    if rel == "not":
        body = "not " + ", ".join(values)
    elif rel == "one_of":
        body = " or ".join(values)
    elif rel == "at_most":
        body = "at most " + num(numbers[0])
    elif rel == "at_least":
        body = "at least " + num(numbers[0])
    elif rel == "between":
        body = f"between {numbers[0]:g} and {num(numbers[-1])}"
    else:
        body = ", ".join(values)
    return f"{r['property']}: {body}"


def _reading(sheet: dict[str, Any], req: dict[str, Any], spare: set[str], title_keys: set[str], redirected: set[str]) -> tuple[str, str]:
    """The store's literal rule: a value counts only when a fact named for the property states it, or the title when no fact is
    named for it; a named fact stating something else loses whatever the title says; a property the seller's note takes from
    another listing is not shown by this listing. Returns 'yes', 'no' or 'unshown', with the evidence read."""
    prop = req["property"]
    if any(_names(r, prop, spare) or _names(prop, r, spare) for r in redirected):
        return "unshown", "its seller note takes this property from another listing"
    facts: dict[str, Any] = {}
    for value in sheet.values():
        if isinstance(value, dict) and value and all(_scalar(x) or x is None for x in value.values()):
            facts.update(value)
    pairs = [(str(k), str(v)) for k, v in list(sheet.items()) + list(facts.items()) if _scalar(v) and re.search(r"[A-Za-z0-9]", str(v))]
    named = [(k, v) for k, v in pairs if k not in title_keys and _names(k, prop, spare)]
    texts = [v for _, v in named] or [v for k, v in pairs if k in title_keys]
    shown = "; ".join(f"{k}: {v[:60]}" for k, v in named[:2]) or "no fact named for it"
    rel = req["relation"]
    if rel in ("at_most", "at_least", "between"):
        nums = req["numbers"]
        low = nums[0] if rel == "at_least" else (min(nums) if rel == "between" else None)
        high = nums[0] if rel == "at_most" else (max(nums) if rel == "between" else None)
        unit = _one(req.get("unit") or "")
        figures = [f for t in texts for f in _figures(t)]
        comparable = [n for n, u in figures if not unit or not u or u == unit or _same(u, unit)]
        if any((low is None or n >= low) and (high is None or n <= high) for n in comparable):
            return "yes", shown
        return ("no" if comparable and named else "unshown"), shown
    hit = any(_stated(v, t) for v in req["values"] for t in texts)
    if rel == "not":
        if hit:
            return "no", shown
        # an exclusion is met only by a listing whose own fact states some other value
        return ("yes" if named else "unshown"), shown
    if hit:
        return "yes", shown
    if not named:
        return "unshown", shown
    units = {u for v in req["values"] for _, u in _figures(v) if u}
    if units and any(u and u not in units for t in texts for _, u in _figures(t)):
        return "unshown", shown
    return "no", shown


class Episode:
    def __init__(self, problem_data: dict[str, Any]):
        self.started = time.monotonic()
        environment = problem_data["environment"]
        self.binding = dict(environment["binding"])
        self.policy = environment["policy_view"]
        self.tools = [t for t in self.policy.get("tools") or [] if isinstance(t, dict) and isinstance(t.get("function"), dict)]
        self.schemas = {t["function"]["name"]: t["function"].get("parameters") or {"type": "object", "properties": {}} for t in self.tools}
        self.max_steps = int(self.policy.get("max_steps") or 30)
        self.step = 0
        self.finished = bool(self.policy.get("finished"))
        self.dead = False
        self.messages_used = 0
        self.message_budget: int | None = None
        self.order_attempts = 0
        self.refusals = 0
        self.refused_at = -1
        self.decline_checked = False
        self.cart_used = False
        self.seen_ids: set[str] = set()
        self.lines: list[dict[str, Any]] = []
        self.budget_now: float | None = None
        self.money_factor = 1.0
        self.heard: set[str] = set()
        self.cart: dict[str, int] = {}
        self.records: list[Any] = []
        self.last_cart_view: Any = None
        self.cart_changed_at = 0
        self.cart_view_at = -1
        self.asked: list[dict[str, Any]] = []
        self.planner_on = True
        self.ask_done: dict[int, int] = {}  # lines whose listed properties were all settled or asked -> menu size then
        self.driver_questions = 0           # the driver's own questions about what the request says only the shopper can settle
        self.audited = False
        self.qty_warned: set[str] = set()
        self.pending_reply = ""
        self.verdicts: dict[str, str] = {}
        self.ledger_version = 0
        self.cart_checked: set[str] = set()
        self.said: list[str] = []
        self.recent: list[str] = []
        self.roles: dict[str, str] = {}
        self.plan: dict[str, Any] = {}
        self.cost = 0.0
        self.finish_args: dict[str, dict[str, Any]] = {}
        self.cart_add: dict[str, Any] = {}
        self.cart_remove: dict[str, Any] = {}
        self.arg_roles: dict[str, dict[str, str]] = {}
        self.search_modes: dict[str, dict[str, Any]] = {}
        self.sheets: dict[str, dict[str, Any]] = {}
        self.rows: dict[str, dict[str, Any]] = {}
        self.offers: dict[str, dict[str, Any]] = {}
        self.redirects: dict[str, set[str]] = {}
        self.notes_read: set[str] = set()
        self.fmap: dict[str, str] = {}
        self.fields_calls = 0
        self.shelf_line: dict[str, int | None] = {}
        self.shelf_calls = 0
        self.refs: list[dict[str, Any]] = []
        self.ref_calls = 0
        self.ref_steps = 0
        self.records_at_resolve = -1
        self.searches_done = 0
        self.search_guarded = False
        self.holds_shown: set[str] = set()
        self.fits_shown = ""
        self.told_once: set[str] = set()
        self.coverage: dict[str, dict[str, Any]] = {}
        self.prepared: str = ""
        self.repaired: set[str] = set()
        self.rule_strong = False
        self.strong_holds: dict[str, int] = {}
        self.explore_steps = 0
        self.dup_blocked: set[str] = set()
        self.last_args: dict[str, Any] = {}
        self.rank_cache: dict[int, list[str]] = {}
        self.rank_calls: dict[int, int] = {}
        self.gone: set[str] = set()
        self.unavailable_heard = False
        self.searches_since_open = 0
        self.confirmed: set[str] = set()
        self.verified_fit: set[str] = set()
        self.inline_note = ""
        self.trace: list[dict[str, Any]] = []
        self.messages: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ clock, models, environment
    def time_left(self) -> float:
        return TASK_SECONDS - (time.monotonic() - self.started)

    def steps_left(self) -> int:
        return self.max_steps - self.step

    def scaled(self, steps: int) -> int:
        """A step threshold set for a full-length episode, shrunk in proportion when the episode allows fewer steps."""
        if self.max_steps >= 36:
            return steps
        return max(2, round(steps * self.max_steps / 40))

    def infer(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None, models: list[str], max_tokens: int) -> dict[str, Any] | None:
        for model in models:
            left = self.time_left()
            if left < FORCE_SECONDS - 10:
                return None
            _llm.timeout = int(max(8, min(75, left - FORCE_SECONDS + 15)))
            sent = messages
            if model.startswith("anthropic/") and len(messages) > 2:
                sent = [dict(m) for m in messages]
                for index in (0, len(sent) - 1):
                    if isinstance(sent[index].get("content"), str) and sent[index]["content"]:
                        sent[index]["content"] = [{"type": "text", "text": sent[index]["content"], "cache_control": {"type": "ephemeral"}}]
            body: dict[str, Any] = {"model": model, "messages": sent, "max_tokens": max_tokens}
            if model in REASONING and not tools:
                body["reasoning"] = dict(REASONING[model])   # helper calls only; the driver's request stays as it raced
            if tools:
                body["tools"] = tools
                body["tool_choice"] = "auto"
            result = _llm.post_verbose("/inference/chat/completions", body)
            data = result.data
            if isinstance(data, dict) and data.get("choices"):
                usage = data.get("usage") or {}
                if isinstance(usage.get("cost"), (int, float)):
                    self.cost += float(usage["cost"])
                message = data["choices"][0].get("message") or {}
                if message.get("content") or message.get("tool_calls"):
                    return message
            self.trace.append({"kind": "inference_failure", "model": model, "error": str(result.error)[:300] if result.error else "empty"})
        return None

    def env_call(self, actions: list[dict[str, Any]]) -> dict[str, Any] | None:
        payload: dict[str, Any] = dict(self.binding)
        payload["step"] = self.step + 1
        if len(actions) == 1:
            payload["action"] = actions[0]
        else:
            payload["actions"] = actions
        for _ in range(3):
            left = self.time_left()
            if left < 2:
                return None
            _env.timeout = int(max(3, min(95, left - 1)))
            result = _env.post_verbose("/environment/call", payload)
            if isinstance(result.data, dict):
                data = result.data
                if isinstance(data.get("step"), int):
                    self.step = data["step"]
                else:
                    self.step += len(actions)
                if data.get("finished"):
                    self.finished = True
                return data
            error = result.error or {}
            status = error.get("status")
            body = str(error.get("body") or "")
            self.trace.append({"kind": "env_failure", "status": status, "body": body[:300]})
            if status == 402:
                self.dead = True
                return None
            if status == 409:
                if "finished" in body:
                    self.finished = True
                    return None
                match = re.search(r"expected (\d+)", body)
                if match:
                    self.step = int(match.group(1)) - 1
                    payload["step"] = self.step + 1
                    continue
                return None
            if status in (403, 422, 500, 503, 504):
                return None
        return None

    def judge(self, prompt: str, max_tokens: int = 700, strong: bool = True) -> dict[str, Any] | None:
        """A helper call returning JSON. Strong checks fall back to the light model above the soft cost line; every optional
        helper stops above the hard line (setup and the driver are not governed)."""
        if self.cost > HARD_COST:
            return None
        models = [JUDGE_MODEL, MAIN_MODEL] if strong and self.cost < SOFT_COST else [READ_MODEL, BACKUP_MODEL]
        message = self.infer([{"role": "user", "content": prompt}], None, models, max_tokens)
        return _parse_json_object((message or {}).get("content") or "")

    # ------------------------------------------------------------------ setup
    def tool_lines(self) -> str:
        lines = []
        for tool in self.tools:
            function = tool["function"]
            lines.append(f"- {function['name']}: {function.get('description', '')} | arguments: {_compact(function.get('parameters') or {})}")
        return "\n".join(lines)

    def setup(self) -> None:
        static = SETUP_PROMPT + "\n\nTOOLS:\n" + self.tool_lines()
        variable = "REQUEST:\n" + str(self.policy.get("query") or "")
        if self.policy.get("opening") is not None:
            variable += "\n\nOPENING OBSERVATION:\n" + _compact(self.policy.get("opening"))
        content = [{"type": "text", "text": static, "cache_control": {"type": "ephemeral"}}, {"type": "text", "text": variable}]
        message = self.infer([{"role": "user", "content": content}], None, [SETUP_MODEL, BACKUP_MODEL], 2600)
        plan = _parse_json_object((message or {}).get("content") or "") or {}
        self.plan = plan
        roles = plan.get("roles") if isinstance(plan.get("roles"), dict) else {}
        self.roles = {k: v for k, v in roles.items() if isinstance(v, str) and v in self.schemas}
        modes = plan.get("finish_args")
        if isinstance(modes, dict):
            self.finish_args = {k: v for k, v in modes.items() if k in ("order", "decline") and isinstance(v, dict)}
        budget = plan.get("message_budget")
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget >= 0:
            self.message_budget = int(budget)
        for raw in plan.get("lines") or []:
            if not isinstance(raw, dict):
                continue
            quantity = raw.get("quantity")
            quantity = int(quantity) if isinstance(quantity, (int, float)) and not isinstance(quantity, bool) and quantity >= 1 else 1
            priority = raw.get("priority") if raw.get("priority") in ("cheapest", "best") else "none"
            reqs = [r for r in (_req(x) for x in raw.get("requirements") or []) if r]
            self.lines.append({"product": str(raw.get("product") or "").strip(), "quantity": quantity, "priority": priority,
                               "priority_detail": str(raw.get("priority_detail") or ""), "reqs": reqs, "dropped": [], "free": []})
        if not self.lines:
            quantity = plan.get("quantity")
            quantity = int(quantity) if isinstance(quantity, (int, float)) and not isinstance(quantity, bool) and quantity >= 1 else 1
            reqs = [r for r in (_req(x) for x in plan.get("requirements") or []) if r]
            priority = plan.get("priority") if plan.get("priority") in ("cheapest", "best") else "none"
            self.lines = [{"product": str(plan.get("product") or "").strip(), "quantity": quantity, "priority": priority,
                           "priority_detail": str(plan.get("priority_detail") or ""), "reqs": reqs, "dropped": [], "free": []}]
        cap, store_cap = _num(plan.get("price_cap")), _num(plan.get("price_cap_store"))
        if cap and store_cap and cap > 0:
            self.money_factor = store_cap / cap
        self.budget_now = store_cap if store_cap is not None else cap
        if plan and self.budget_now is None and self.roles.get("message"):
            ask = [str(a) for a in plan.get("ask_first") or [] if a]
            plan["ask_first"] = ["the most the shopper wants to spend, since the request states no price limit (skip if the same thing is listed again here)"] + ask
        steps = plan.get("step_budget")
        if isinstance(steps, (int, float)) and not isinstance(steps, bool) and 0 < steps < self.max_steps:
            self.max_steps = int(steps)
        self.cart_add = self._cart_form(plan.get("cart_add"), adding=True)
        self.cart_remove = self._cart_form(plan.get("cart_remove"), adding=False)
        for tool, spec in (plan.get("arg_roles") or {}).items() if isinstance(plan.get("arg_roles"), dict) else []:
            props = (self.schemas.get(tool) or {}).get("properties") or {}
            if isinstance(spec, dict):
                self.arg_roles[tool] = {r: a for r, a in spec.items() if isinstance(a, str) and a in props}
        smodes = plan.get("search_modes")
        search = self.roles.get("search")
        if isinstance(smodes, dict) and search:
            props = (self.schemas.get(search) or {}).get("properties") or {}
            for kind in ("text", "shelf"):
                fixed = smodes.get(kind)
                if isinstance(fixed, dict) and fixed and all(k in props for k in fixed):
                    self.search_modes[kind] = dict(fixed)

    def _cart_form(self, form: Any, adding: bool) -> dict[str, Any]:
        """The model's reading of how the basket tool adds or removes, kept only when it fits the tool's schema."""
        tool = self.roles.get("cart")
        if not isinstance(form, dict) or not tool:
            return {}
        if form.get("tool") not in (None, tool):
            return {}
        props = (self.schemas.get(tool) or {}).get("properties") or {}
        item = form.get("item_arg")
        if item not in props:
            return {}
        qty = form.get("qty_arg") if form.get("qty_arg") in props else None
        fixed = {k: v for k, v in (form.get("fixed") or {}).items() if k in props} if isinstance(form.get("fixed"), dict) else {}
        for key, value in list(fixed.items()):
            if _check(value, props[key], key)[1]:
                fixed.pop(key)
        out = {"item_arg": item, "qty_arg": qty, "fixed": fixed}
        if not adding:
            out["qty_value"] = form.get("qty_value") if isinstance(form.get("qty_value"), (int, float)) and not isinstance(form.get("qty_value"), bool) else None
            if out["qty_value"] is None and not fixed:
                return {}
        return out

    # ------------------------------------------------------------------ field map (by structure, confirmed by a reader)
    def f(self, role: str) -> str | None:
        return self.fmap.get(role)

    def learn_fields(self, inner: Any, name: str = "") -> None:
        """Learn which keys hold ids, prices, stock, shelves and notes from the shapes of the first results: a structural guess
        first, one light reader call to settle what structure cannot (and once more when details and offers have been seen)."""
        rows = _rows_in(inner)
        if rows and "id" not in self.fmap:
            self.fmap.update({k: v for k, v in self._guess_rows(inner, rows).items() if v})
        if rows and "category" not in self.fmap:
            # the row field that repeats the shelf the search asked for is the shelf/category label: the shelf argument named
            # at setup when known, otherwise only when exactly one asked value and one field match
            shelf_arg = (self.arg_roles.get(name) or {}).get("shelf") if name else None
            if shelf_arg:
                value = self.last_args.get(shelf_arg)
                asked = {value.strip().lower()} if isinstance(value, str) and value.strip() else set()
            else:
                asked = {v.strip().lower() for v in self.last_args.values() if isinstance(v, str) and v.strip()}
            matches = []
            for key in rows[0]:
                vals = [str(r.get(key) or "").strip().lower() for r in rows if isinstance(r, dict)]
                hit = {v for v in vals if v in asked}
                if vals and hit and sum(v in asked for v in vals) * 2 >= len(vals) and key != self.f("id"):
                    matches.append((key, hit))
            if len(matches) == 1 and (shelf_arg or len(asked) == 1):
                self.fmap["category"] = matches[0][0]
        if isinstance(inner, dict) and "facts" not in self.fmap and name and name == self.roles.get("details"):
            dicts = [k for k, v in inner.items() if isinstance(v, dict) and v and all(_scalar(x) or x is None for x in v.values())]
            if len(dicts) == 1 and not rows:
                self.fmap["facts"] = dicts[0]
        row_keys = set()
        for row in self.rows.values():
            row_keys |= set(row)
        if isinstance(inner, dict) and "notes" not in self.fmap and row_keys and not rows and self.f("id") in inner:
            extra = [k for k, v in inner.items() if k not in row_keys and (isinstance(v, str) or v is None) and k != self.f("id")]
            if len(extra) == 1 and self.f("price") in inner:
                self.fmap["notes"] = extra[0]
        want = rows is not None and self.fields_calls == 0
        later = self.fields_calls == 1 and ("facts" not in self.fmap or "notes" not in self.fmap) and len(self.records) >= 4
        if (want or later) and self.time_left() > WRAP_UP_SECONDS + 20:
            self.fields_calls += 1
            samples = [_brief(r, 200) for r in self.records[-6:]]
            prompt = FIELDS_PROMPT + "\n\nTOOLS:\n" + self.tool_lines()[:6000] + "\n\nRESULTS (newest last):\n" + "\n".join(_compact(s)[:2500] for s in samples)
            result = self.judge(prompt, 500, strong=False) or {}
            for role in ("rows", "total_count", "id", "price", "stock", "category", "title", "seller", "brand", "facts", "notes",
                         "cart_entries", "entry_units", "cart_sum"):
                key = result.get(role)
                if isinstance(key, str) and key and self._key_seen(key) and self._sane(role, key):
                    self.fmap[role] = key
            if self.f("id") and self.f("id") == self.f("price"):
                self.fmap.pop("id")
            self.trace.append({"kind": "fields", "map": dict(self.fmap)})

    def _sane(self, role: str, key: str) -> bool:
        """A reader's key is kept only when the latest listing rows agree with its role (distinct ids, numeric prices, a
        yes/no or count for stock); roles the rows do not carry are taken as read."""
        rows = None
        for record in reversed(self.records[-8:]):
            rows = _rows_in(_unwrap(record))
            if rows and any(key in r for r in rows if isinstance(r, dict)):
                break
            rows = None
        if not rows or role not in ("id", "price", "stock"):
            return True
        vals = [r.get(key) for r in rows if isinstance(r, dict) and key in r]
        if not vals:
            return True
        if role == "id":
            return all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in vals) and len(set(map(str, vals))) == len(vals)
        if role == "price":
            return all(_num(v) is not None for v in vals)
        return all(isinstance(v, bool) or _num(v) is not None for v in vals)

    def _key_seen(self, key: str) -> bool:
        def walk(value: Any, depth: int) -> bool:
            if depth > 5:
                return False
            if isinstance(value, dict):
                return key in value or any(walk(v, depth + 1) for v in value.values())
            if isinstance(value, list):
                return any(walk(v, depth + 1) for v in value[:5])
            return False
        return any(walk(r, 0) for r in self.records[-8:])

    def _guess_rows(self, inner: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, str | None]:
        keys = [k for k in rows[0]]
        out: dict[str, str | None] = {"rows": next((k for k, v in inner.items() if v is rows), None)}
        nums = [k for k in keys if all(isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) for r in rows)]
        ids = []
        for k in keys:
            vals = [r.get(k) for r in rows]
            if all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in vals) and len(set(map(str, vals))) == len(vals) > 1:
                if all(" " not in str(v) and len(str(v)) <= 64 for v in vals):
                    text = all(isinstance(v, str) for v in vals)
                    mixed = text and all(re.search(r"\d", v) and re.search(r"[A-Za-z]", v) for v in vals)
                    ids.append((not mixed, not text, sum(len(str(v)) for v in vals), k))
        text_ids = [c for c in ids if not c[1]]
        number_ids = [c for c in ids if c[1]]
        # a text id is clear; among number-only keys an id cannot be told from a price, so that is left to the reader
        pool = text_ids or (number_ids if len(number_ids) == 1 and len(nums) == 1 else [])
        out["id"] = sorted(pool)[0][3] if pool else None
        prices = [k for k in nums if k != out["id"]]
        fractional = [k for k in prices if any(isinstance(r.get(k), float) and not float(r.get(k)).is_integer() for r in rows)]
        out["price"] = prices[0] if len(prices) == 1 else (fractional[0] if len(fractional) == 1 else None)
        if out["id"] and out["id"] == out["price"]:
            out["price"] = None
        bools = [k for k in keys if all(isinstance(r.get(k), bool) for r in rows)]
        out["stock"] = bools[0] if len(bools) == 1 else None
        totals = [k for k, v in inner.items() if isinstance(v, int) and not isinstance(v, bool) and v >= len(rows)]
        out["total_count"] = totals[0] if len(totals) == 1 else None
        return out

    def id_of(self, record: Any) -> str | None:
        if not isinstance(record, dict):
            return None
        key = self.f("id")
        value = record.get(key) if key else None
        if value is None:
            for k, v in record.items():
                if isinstance(v, str) and _ID_HINT.match(v) and re.search(r"\d", v) and (v in self.seen_ids or not self.seen_ids):
                    value = v
                    break
        if isinstance(value, bool) or value is None:
            return None
        return str(value) if isinstance(value, (str, int)) else None

    def price_of(self, record: dict[str, Any]) -> float | None:
        key = self.f("price")
        if key and key in record:
            return _num(record.get(key))
        return None

    def stock_of(self, record: dict[str, Any]) -> bool | None:
        key = self.f("stock")
        if not key or key not in record:
            return None
        value = record.get(key)
        if isinstance(value, bool):
            return value
        number = _num(value)
        if number is not None:
            return number > 0
        return None

    def shelf_of(self, record: dict[str, Any]) -> str:
        key = self.f("category")
        value = record.get(key) if key else None
        return value.strip() if isinstance(value, str) else ""

    def title_keys(self) -> set[str]:
        return {k for k in (self.f("title"),) if k}

    # ------------------------------------------------------------------ remembering what the store showed
    def remember(self, name: str, observation: Any) -> None:
        inner = _unwrap(observation)
        if not isinstance(inner, dict):
            return
        self.learn_fields(inner, name)
        rows = inner.get(self.f("rows")) if self.f("rows") and isinstance(inner.get(self.f("rows")), list) else _rows_in(inner)
        basket_key = self.f("cart_entries")
        is_basket = name in (self.roles.get("cart"), self.roles.get("cart_view")) or (basket_key is not None and basket_key in inner)
        if rows is not None and is_basket:
            self.read_basket(inner, rows)
            return
        if is_basket and isinstance(inner, dict) and not rows and any(isinstance(v, list) for v in inner.values()):
            self.read_basket(inner, [])
            return
        if rows is not None:
            detailed = 0
            for row in rows:
                if not isinstance(row, dict):
                    continue
                key = self.id_of(row)
                if not key:
                    continue
                self.seen_ids.add(key)
                flat = {k: v for k, v in row.items() if (_scalar(v) or isinstance(v, bool)) and not (isinstance(v, str) and len(v) > 160)}
                self.rows[key] = {**self.rows.get(key, {}), **flat}
                if any(isinstance(v, dict) and v for v in row.values()):
                    self.sheets[key] = {**self.sheets.get(key, {}), **{k: (_brief(v, 160) if not isinstance(v, dict) else v) for k, v in row.items()}}
                    detailed += 1
            if detailed * 2 < len(rows):
                self.searches_done += 1
            return
        ident = self.id_of(inner)
        if not ident:
            return
        self.seen_ids.add(ident)
        facts_key = self.f("facts")
        has_facts = (facts_key in inner) or any(isinstance(v, dict) and v and all(_scalar(x) or x is None for x in v.values()) for v in inner.values())
        flat = {k: v for k, v in inner.items() if (_scalar(v) or isinstance(v, bool)) and not (isinstance(v, str) and len(v) > 400)}
        if has_facts:
            self.sheets[ident] = {**self.rows.get(ident, {}), **self.sheets.get(ident, {}),
                                  **{k: (_brief(v, 160) if not isinstance(v, dict) else v) for k, v in inner.items()}}
            if self.price_of(inner) is not None or self.stock_of(inner) is not None:
                # a details page that shows price or stock is as fresh a record of them as an offer
                self.rows[ident] = {**self.rows.get(ident, {}), **flat}
                previous = self.offers.get(ident) or {}
                self.offers[ident] = {"price": self.price_of(inner), "stock": self.stock_of(inner), "note": previous.get("note"), "at": self.step}
        notes_key = self.f("notes")
        if name == self.roles.get("view") or (notes_key and notes_key in inner) or (self.price_of(inner) is not None and not has_facts):
            note = inner.get(notes_key) if notes_key else None
            self.offers[ident] = {"price": self.price_of(inner), "stock": self.stock_of(inner),
                                  "note": note if isinstance(note, str) and note.strip() else None, "at": self.step}
            self.rows[ident] = {**self.rows.get(ident, {}), **{k: v for k, v in flat.items() if k != notes_key}}
            if ident in self.sheets:
                self.sheets[ident].update({k: v for k, v in flat.items() if k != notes_key})

    def read_basket(self, inner: dict[str, Any], rows: list[dict[str, Any]]) -> None:
        cart: dict[str, int] = {}
        qty_key = self.f("entry_units")
        for row in rows:
            ident = self.id_of(row)
            if not ident:
                continue
            qty = _num(row.get(qty_key)) if qty_key else None
            if qty is None:
                counts = [_num(v) for k, v in row.items() if k != self.f("price") and isinstance(v, (int, float)) and not isinstance(v, bool)]
                counts = [c for c in counts if c is not None and float(c).is_integer() and 0 < c < 1000]
                qty = counts[0] if len(counts) == 1 else 1
            cart[ident] = int(qty)
            price = self.price_of(row)
            if price is not None:
                self.rows[ident] = {**self.rows.get(ident, {}), self.f("price"): row.get(self.f("price"))}
                if ident in self.offers:
                    self.offers[ident]["price"] = price      # the basket view is the newest price record
        if rows or not any(isinstance(v, list) and v for v in inner.values()):
            self.cart = cart
        self.cart_view_at = self.step
        self.last_cart_view = inner
        if self.f("price") and rows and not self.f("cart_sum"):
            totals = [k for k, v in inner.items() if _num(v) is not None and not isinstance(v, (list, dict, bool))]
            for key in totals:
                total = _num(inner.get(key))
                lines = sum((self.price_of(r) or 0) * (_num(r.get(qty_key)) or 1 if qty_key else 1) for r in rows)
                if total is not None and abs(total - lines) <= max(0.01, abs(total) * 0.01):
                    self.fmap["cart_sum"] = key
                    break

    def track_cart_call(self, args: dict[str, Any]) -> None:
        """When the basket tool's reply shows no lines, follow the basket from the calls themselves."""
        item = args.get(self.cart_add.get("item_arg") or self.cart_remove.get("item_arg") or "")
        if not isinstance(item, (str, int)):
            return
        item = str(item)
        removing = False
        if self.cart_remove:
            fixed = self.cart_remove.get("fixed") or {}
            if fixed and all(args.get(k) == v for k, v in fixed.items()):
                removing = True
            qty_arg, qty_value = self.cart_remove.get("qty_arg"), self.cart_remove.get("qty_value")
            if qty_arg and qty_value is not None and args.get(qty_arg) == qty_value:
                removing = True
        if removing:
            self.cart.pop(item, None)
        else:
            qty = args.get(self.cart_add.get("qty_arg") or "", 1)
            self.cart[item] = int(qty) if isinstance(qty, (int, float)) and not isinstance(qty, bool) and qty > 0 else 1

    # ------------------------------------------------------------------ lines, shelves, requirements
    def map_shelves(self) -> None:
        labels = sorted({self.shelf_of(r) for r in list(self.sheets.values()) + list(self.rows.values())} - {""} - set(self.shelf_line))
        if not labels:
            return
        if len(self.lines) == 1 and len(labels) == 1 and not self.shelf_line:
            self.shelf_line[labels[0]] = 0
            return
        if self.shelf_calls < 3 and self.time_left() > WRAP_UP_SECONDS + 20:
            self.shelf_calls += 1
            prompt = SHELVES_PROMPT + "\n\nPRODUCTS:\n" + "\n".join(f"{i + 1}. {l['product']}" for i, l in enumerate(self.lines))
            prompt += "\n\nREQUEST (for context):\n" + str(self.policy.get("query") or "")[:2000]
            prompt += "\n\nSHELF LABELS:\n" + "\n".join(f"- {lab}" for lab in labels[:30])
            result = self.judge(prompt, 600, strong=False) or {}
            shelves = result.get("shelves") if isinstance(result.get("shelves"), dict) else {}
            for lab in labels:
                value = shelves.get(lab)
                if isinstance(value, (int, float)) and not isinstance(value, bool) and 1 <= int(value) <= len(self.lines):
                    self.shelf_line[lab] = int(value) - 1
                elif lab in shelves:
                    self.shelf_line[lab] = None
        for lab in labels:
            if lab in self.shelf_line:
                continue
            scores = [(len(set(_plain(l["product"])) & set(_plain(lab))), i) for i, l in enumerate(self.lines)]
            best = max(scores) if scores else (0, 0)
            if best[0] > 0:
                self.shelf_line[lab] = best[1]

    def line_of(self, item: str) -> int | None:
        record = self.sheets.get(item) or self.rows.get(item) or {}
        label = self.shelf_of(record)
        if label and label in self.shelf_line:
            return self.shelf_line[label]
        if len(self.lines) == 1:
            return 0               # one product: a shelf not ruled out by the shelf map belongs to it
        return None

    def demands(self, index: int) -> list[dict[str, Any]]:
        line = self.lines[index]
        return [r for r in line["reqs"] if not any(_names(r["property"], d, set()) or _names(d, r["property"], set()) for d in line["dropped"])]

    def spare(self, index: int) -> set[str]:
        return {_one(w) for w in _words(self.lines[index]["product"], False)}

    def item_redirects(self, item: str) -> set[str]:
        return self.redirects.get(item, set())

    def affordable(self, record: dict[str, Any], quantity: int) -> bool:
        price, cap = self.price_of(record), self.budget_now
        if cap is not None and price is not None and price * quantity > cap + 1e-9:
            return False
        return self.stock_of(record) is not False

    def latest_price(self, item: str) -> float | None:
        offer = self.offers.get(item) or {}
        if offer.get("price") is not None:
            return offer["price"]
        return self.price_of(self.rows.get(item) or self.sheets.get(item) or {})

    def latest_stock(self, item: str) -> bool | None:
        if item in self.gone:
            return False                     # the shopper said it can no longer be had, whatever the listing shows
        offer = self.offers.get(item) or {}
        if offer.get("stock") is not None:
            return offer["stock"]
        return self.stock_of(self.rows.get(item) or self.sheets.get(item) or {})

    def on_line(self, item: str, index: int) -> bool:
        return self.line_of(item) == index

    def confirm_near_misses(self, index: int) -> bool:
        """The literal reading misses synonyms (a value the store words differently). When a line has no verified fit, the
        strong check reads the closest misses — listings whose own facts state every requirement but one, and that one with
        another value — and a listing it judges to fit counts as verified from then on (at most 3 checks per state)."""
        if self.proven(index) or self.cost >= SOFT_COST or self.time_left() < WRAP_UP_SECONDS + 30:
            return False
        key = f"near|{index}|{self.ledger_version}|{len(self.sheets)}"
        if key in self.repaired:
            return False
        self.repaired.add(key)
        demands = self.demands(index)
        if not demands:
            return False
        spare, quantity, titles = self.spare(index), self.lines[index]["quantity"], self.title_keys()
        near = []
        for ident, sheet in self.sheets.items():
            if not self.on_line(ident, index) or not self.affordable({**sheet, **self.rows.get(ident, {})}, quantity) or self.latest_stock(ident) is False:
                continue
            readings = [_reading(sheet, r, spare, titles, self.item_redirects(ident))[0] for r in demands]
            if readings.count("no") == 1 and readings.count("yes") == len(readings) - 1:
                near.append((self.latest_price(ident) or 0.0, ident))
        found = False
        for _, ident in sorted(near)[:3]:
            if not self.verify_item(ident, "ADD TO THE BASKET") and f"{ident}|{self.ledger_version}" in self.verified_fit:
                self.confirmed.add(f"{ident}|{self.ledger_version}")
                found = True
        return found

    def confirm_cheaper(self, index: int, below: float) -> None:
        """On a cheapest line: opened listings cheaper than the pick that the literal reading cannot prove (at most one requirement
        read as another value, the rest stated or unshown) go to the strong check, cheapest first, at most 3 per state; one it
        judges to fit counts as verified, so a dearer proven pick never stands on the literal reading alone."""
        if self.cost >= SOFT_COST or self.time_left() < WRAP_UP_SECONDS + 30:
            return
        key = f"cheaper-check|{index}|{self.ledger_version}|{len(self.sheets)}|{below:g}"
        if key in self.repaired:
            return
        self.repaired.add(key)
        demands = self.demands(index)
        if not demands:
            return
        spare, quantity, titles = self.spare(index), self.lines[index]["quantity"], self.title_keys()
        proven_ids = {i for i, _ in self.proven(index)}
        candidates = []
        for ident, sheet in self.sheets.items():
            if ident in proven_ids or not self.on_line(ident, index) or self.latest_stock(ident) is False:
                continue
            if not self.affordable({**sheet, **self.rows.get(ident, {})}, quantity):
                continue
            price = self.latest_price(ident)
            if price is None or price >= below:
                continue
            readings = [_reading(sheet, r, spare, titles, self.item_redirects(ident))[0] for r in demands]
            if readings.count("no") <= 1:
                candidates.append((price, ident))
        for _, ident in sorted(candidates)[:3]:
            if not self.verify_item(ident, "ADD TO THE BASKET") and f"{ident}|{self.ledger_version}" in self.verified_fit:
                self.confirmed.add(f"{ident}|{self.ledger_version}")

    def proven(self, index: int) -> list[tuple[str, float | None]]:
        """Opened listings of this line that state every current requirement by the store's rule, within budget and not shown
        sold out; by price."""
        demands = self.demands(index)       # with no requirement every opened, affordable, in-stock listing of the line fits
        spare, quantity, titles = self.spare(index), self.lines[index]["quantity"], self.title_keys()
        out = []
        for ident, sheet in self.sheets.items():
            if not self.on_line(ident, index) or not self.affordable({**sheet, **self.rows.get(ident, {})}, quantity) or self.latest_stock(ident) is False:
                continue
            if f"{ident}|{self.ledger_version}" in self.confirmed or all(
                    _reading(sheet, r, spare, titles, self.item_redirects(ident))[0] == "yes" for r in demands):
                out.append((ident, self.latest_price(ident)))
        out.sort(key=lambda pair: (pair[1] is None, pair[1] or 0.0))
        return out

    def plausible(self, index: int) -> list[tuple[str, float | None]]:
        demands = self.demands(index)
        spare, quantity, titles = self.spare(index), self.lines[index]["quantity"], self.title_keys()
        out = []
        for ident, sheet in self.sheets.items():
            if not self.on_line(ident, index) or not self.affordable({**sheet, **self.rows.get(ident, {})}, quantity) or self.latest_stock(ident) is False:
                continue
            readings = [_reading(sheet, r, spare, titles, self.item_redirects(ident))[0] for r in demands]
            if "no" in readings:
                continue
            out.append((ident, self.latest_price(ident), readings.count("yes")))
        out.sort(key=lambda row: (-row[2], row[1] is None, row[1] or 0.0))
        return [(i, p) for i, p, _ in out]

    def preferred(self, index: int, fits: list[tuple[str, float | None]]) -> str:
        if self.lines[index]["priority"] in ("cheapest", "best"):
            return fits[0][0]
        spare, titles = self.spare(index), self.title_keys()
        for ident, _ in fits:
            for prop, likely in self.hints(index):
                if likely and _reading(self.sheets.get(ident) or {}, {"property": prop, "relation": "is", "values": [likely], "numbers": [], "unit": ""},
                                       spare, titles, self.item_redirects(ident))[0] == "yes":
                    return ident
        return fits[0][0]

    def hints(self, index: int) -> list[tuple[str, str]]:
        settled = [r["property"] for r in self.demands(index)] + list(self.lines[index]["free"])
        out: list[tuple[str, str]] = []
        for item in self.plan.get("hints") or []:
            if not isinstance(item, dict):
                continue
            line = item.get("line")
            if isinstance(line, (int, float)) and not isinstance(line, bool) and int(line) - 1 != index:
                continue
            if not isinstance(line, (int, float)) and len(self.lines) > 1:
                continue
            prop = str(item.get("property") or "").strip().lower()
            likely = str(item.get("likely") or "").strip().lower()
            words = set(_plain(prop)) - {"type"}
            if not words or any(words <= set(_plain(s)) or (set(_plain(s)) - {"type"} and set(_plain(s)) - {"type"} <= words) for s in settled):
                continue
            if prop not in [p for p, _ in out]:
                out.append((prop, likely))
        return out[:4]

    def backup(self, index: int, exclude: set[str]) -> str | None:
        fits = [f for f in self.proven(index) if f[0] not in exclude]
        return self.preferred(index, fits) if fits else None

    def line_label(self, index: int) -> str:
        line = self.lines[index]
        return f"line {index + 1} {line['product'] or 'product'} x{line['quantity']}"

    # ------------------------------------------------------------------ ledger and status
    def ledger(self) -> str:
        parts = []
        for index, line in enumerate(self.lines):
            items = [_req_text(r) + (f" ({r['source']})" if r.get("source") not in (None, "stated") else "") for r in self.demands(index)]
            text = f"{self.line_label(index)} => " + ("; ".join(items) if items else "see the request")
            if line["priority"] in ("cheapest", "best"):
                text += f"; choose the {line['priority']}" + (f" ({line['priority_detail']})" if line["priority_detail"] else "")
            if line["dropped"]:
                text += "; no longer required: " + ", ".join(line["dropped"])
            if line["free"]:
                text += "; shopper does not care about: " + ", ".join(line["free"])
            parts.append(text)
        text = " | ".join(parts)
        if self.budget_now is not None:
            text += f" | total price of the basket at most {self.budget_now:g}"
        return text

    def brief(self) -> str:
        plan = self.plan
        if not plan:
            return ""
        lines = ["A first reading of the request (check it against the request itself):"]
        for index, line in enumerate(self.lines):
            lines.append(f"- {self.line_label(index)}: " + ("; ".join(_req_text(r) for r in line["reqs"]) or "no stated requirement"))
            if line["priority"] in ("cheapest", "best"):
                lines.append(f"  choose the {line['priority']}" + (f" ({line['priority_detail']})" if line["priority_detail"] else "") + " among all fitting items of this line")
        if len(self.lines) > 1:
            lines.append("- this request asks for several products: one listing per line, each at its own quantity, all in one basket")
        if self.budget_now is not None:
            lines.append(f"- price cap for the whole basket, in the store's money unit: {self.budget_now:g}")
        if plan.get("in_stock_only"):
            lines.append("- only items in stock / on hand")
        if not any(line["priority"] in ("cheapest", "best") for line in self.lines):
            lines.append("- no cheapest/best rule was found: any item that meets every requirement within the budget is right, so do not spend steps hunting for the lowest price (unless the request itself says otherwise)")
        for want in plan.get("soft_wants") or []:
            lines.append(f"- nice to have, NOT required (only a tie-breaker): {want}")
        for item in plan.get("ask_first") or []:
            lines.append(f"- must be learned from the shopper first: {item}")
        for rule in plan.get("rules") or []:
            lines.append(f"- rule: {rule}")
        if self.message_budget is not None:
            lines.append(f"- messages to the shopper allowed: {self.message_budget}")
        lines.append(f"- steps allowed: {self.max_steps}")
        return "\n".join(lines)

    def status(self) -> str:
        left = self.steps_left()
        parts = [f"[status] steps used {self.step} of {self.max_steps}, {left} left"]
        parts.append(f"messages sent {self.messages_used}" + (f" of {self.message_budget}" if self.message_budget is not None else ""))
        parts.append(f"about {int(max(0, self.time_left() - FORCE_SECONDS))} s left")
        text = "; ".join(parts) + "."
        text += "\n[requirements now] " + self.ledger()
        if self.cart:
            text += "\n[basket] " + ", ".join(f"{i} x{q}" + (f" (line {self.line_of(i) + 1})" if self.line_of(i) is not None else "") for i, q in self.cart.items())
        for ref in self.refs:
            if ref["status"] in ("pending", "searching"):
                text += f"\n[reference] {self.line_label(ref['line'])}: {ref['property']} must be {'different from' if ref['relation'] == 'different' else 'the same as'} the value of {ref['listing']} — being resolved by the code; do not order this line before it is resolved unless steps run short."
            elif ref["status"] == "failed":
                text += f"\n[reference] could not resolve {ref['property']} via {ref['listing']}; choose the fit whose {ref['property']} is least likely to equal that listing's value."
        hints = [(i, p, v) for i in range(len(self.lines)) for p, v in self.hints(i)]
        if hints:
            text += "\n[story hints] " + "; ".join(f"line {i + 1} {p}" + (f" (likely {v})" if v else "") for i, p, v in hints) + ": prefer the fit that matches; never reject an item or decline over a hint."
        text += self.fits_line()
        if left <= 2:
            text += " LAST STEPS: order now if the basket holds a fit for every line; decline only when some line has no listing at all."
        elif left <= 5 or self.time_left() < WRAP_UP_SECONDS:
            text += " FINISH NOW: fix the basket to one verified listing per line, then order (or decline if a line has nothing)."
        elif self.order_attempts == 0 and left <= self.scaled(ORDER_RESERVE + 6):
            text += " Steps are running low: within the next few steps put your verified fits in the basket and order; searching ends when 7 steps remain, and a refused order needs about 4 steps to repair."
        return text

    def fits_line(self) -> str:
        chunks = []
        for index in range(len(self.lines)):
            fits = self.proven(index)
            if fits:
                chunks.append(f"{self.line_label(index)}: " + ", ".join(f"{i} ({p:g})" if p is not None else i for i, p in fits[:4]))
        line = " | ".join(chunks)
        if line == self.fits_shown:
            return ""
        before, self.fits_shown = self.fits_shown, line
        if not chunks:
            return "\n[fits by the store's facts] none of the opened listings states every current requirement of its line now." if before else ""
        return "\n[fits by the store's facts] opened listings whose own facts state every current requirement of their line, within budget and in stock, by price: " + line + "."

    # ------------------------------------------------------------------ cart arguments
    def cart_args(self, ident: str, quantity: int) -> dict[str, Any]:
        tool = self.roles.get("cart") or ""
        schema = self.schemas.get(tool) or {}
        properties = schema.get("properties") or {}
        if self.cart_add:
            args = dict(self.cart_add.get("fixed") or {})
            args[self.cart_add["item_arg"]] = ident
            if self.cart_add.get("qty_arg"):
                spec = properties.get(self.cart_add["qty_arg"]) or {}
                args[self.cart_add["qty_arg"]] = max(quantity, spec.get("minimum", 1) if isinstance(spec.get("minimum"), (int, float)) else 1)
            return args
        args: dict[str, Any] = {}
        placed = False
        for key, spec in properties.items():
            if not isinstance(spec, dict):
                continue
            kind = spec.get("type")
            if "enum" in spec and spec["enum"]:
                args[key] = spec["enum"][0]
            elif kind in ("integer", "number") or (isinstance(kind, list) and ("integer" in kind or "number" in kind)):
                args[key] = max(quantity, spec.get("minimum", 1) if isinstance(spec.get("minimum"), (int, float)) else 1)
            elif (kind == "string" or (isinstance(kind, list) and "string" in kind)) and not placed:
                args[key] = ident
                placed = True
        return args

    def remove_args(self, ident: str) -> dict[str, Any] | None:
        if not self.cart_remove:
            return None
        args = dict(self.cart_remove.get("fixed") or {})
        args[self.cart_remove["item_arg"]] = ident
        if self.cart_remove.get("qty_arg") and self.cart_remove.get("qty_value") is not None:
            args[self.cart_remove["qty_arg"]] = self.cart_remove["qty_value"]
        return args

    # ------------------------------------------------------------------ decline and order guards
    def instead_of_decline(self) -> tuple[str, dict[str, Any], str] | None:
        """A decline while every line has a fit scores 0. Late in the episode, or once the fits have been named, the decline
        becomes the order of the basket (when it holds a fit for every line) or the carting of the next line's fit."""
        late = self.decline_checked or f"decline|{self.ledger_version}" in self.holds_shown or self.steps_left() <= self.scaled(6)
        if not late:
            return None
        order, cart = self.roles.get("order"), self.roles.get("cart")
        if not order or self.steps_left() <= 1 or self.time_left() < FORCE_SECONDS:
            return None
        picks: list[tuple[int, str]] = []
        for index in range(len(self.lines)):
            in_cart = [i for i in self.cart if self.on_line(i, index)]
            if in_cart:
                continue
            fits = self.proven(index)
            if not fits:
                return None
            picks.append((index, self.preferred(index, fits)))
        if not picks:
            return (order, self.neutral_args(order, "Order the basket.", "order"),
                    "Your decline was not sent: a decline scores 0 while every line has a fitting listing, and the basket holds one for every line. The order was sent instead.")
        if cart and self.steps_left() > 2:
            index, best = picks[0]
            return (cart, self.cart_args(best, self.lines[index]["quantity"]),
                    f"Your decline was not sent: a decline scores 0 while every line has a fitting listing. {best} was put in the basket for {self.line_label(index)}; add the fits of any other empty line the same way, then order.")
        return None

    def rule_check(self, item: str, adding: bool) -> str:
        index = self.line_of(item)
        sheet = self.sheets.get(item)
        if index is None:
            if len(self.lines) > 1 and (self.sheets.get(item) or self.rows.get(item)) and self.shelf_line:
                return f"{item} is on a shelf that is none of the requested products. Choose a listing from the right shelf."
            return ""
        if sheet is None:
            if adding and self.sheets and self.roles.get("details") and self.steps_left() > self.scaled(8):
                return f"The details of {item} have not been opened: the store grades a listing by its own facts, which only the details show. Open them first."
            return ""
        fails = []
        self.rule_strong = False
        for r in self.demands(index):
            verdict, shown = _reading(sheet, r, self.spare(index), self.title_keys(), self.item_redirects(item))
            if verdict == "unshown" and shown.startswith("its seller note"):
                self.rule_strong = True
                fails.append(f"{_req_text(r)} ({shown})")
            elif verdict == "no":
                fails.append(f"{_req_text(r)} (its own fact says {shown})")
        if not fails:
            return ""
        text = f"By the store's own facts {item} does not meet {self.line_label(index)}: " + "; ".join(fails[:4]) + ". The store reads a requirement from the listing's own fact for that property, not from the title or a look-alike word."
        backup = self.backup(index, {item} | set(self.cart))
        return text + (f" A verified fit of this line is {backup}." if backup else self.open_more(index).replace("; no verified", " No verified", 1))

    def cheaper_note(self, item: str) -> str:
        index = self.line_of(item)
        if index is None or self.lines[index]["priority"] != "cheapest":
            return ""
        price = self.latest_price(item)
        if price is None:
            return ""
        notes = []
        cheaper = [f"{i} ({p:g})" for i, p in self.proven(index) if i != item and p is not None and p < price]
        if cheaper and self.steps_left() > 4:
            notes.append(f"by the store's own facts these opened listings meet every current requirement of {self.line_label(index)} and cost less than {item} ({price:g}): " + ", ".join(cheaper[:4]))
        shelf = self.shelf_of(self.sheets.get(item) or self.rows.get(item) or {})
        unread = sorted((self.price_of(row), i) for i, row in self.rows.items() if i not in self.sheets and shelf and self.shelf_of(row) == shelf
                        and self.price_of(row) is not None and self.price_of(row) < price and self.affordable(row, self.lines[index]["quantity"]))
        if unread and self.steps_left() > self.scaled(9):
            notes.append("cheaper listings on the same shelf were seen in results but never opened: " + ", ".join(f"{i} ({p:g})" for p, i in unread[:5]) + "; open them, cheapest first, before ordering")
        if not notes:
            return ""
        return f"{self.line_label(index)} asks for the cheapest fitting item: " + "; ".join(notes) + ". Use the cheapest one that fits."

    def hold_once(self, key: str, text: str) -> str:
        if not text or key in self.holds_shown:
            return ""
        self.holds_shown.add(key)
        return text

    def prepare_order(self) -> str:
        """Before an order: read each basket line's offer after the last basket change or refusal, and view the basket. Done by
        code, one step each, while steps allow (orders preceded by these reads passed far more often in the race logs)."""
        view, cart_view = self.roles.get("view") or self.roles.get("details"), self.roles.get("cart_view")
        if not view and not cart_view:
            return ""
        signature = _compact(sorted(self.cart.items())) + f"|{self.refusals}|{self.ledger_version}"
        if signature == self.prepared:
            return ""
        since = max(self.cart_changed_at, self.refused_at)
        actions = []
        if view:
            arg = (self.arg_roles.get(view) or {}).get("listing") or self._single_string_arg(view)
            for item in list(self.cart)[:5]:
                if (self.offers.get(item) or {}).get("at", -1) <= since and arg:
                    actions.append({"name": view, "args": {arg: self._typed(view, arg, item)}})
        if cart_view and self.cart_view_at <= since:
            actions.append({"name": cart_view, "args": {}})
        budget_steps = self.steps_left() - 2
        if not actions or budget_steps < 1 or self.time_left() < FORCE_SECONDS + 15:
            self.prepared = signature
            return ""
        self.prepared = signature
        return self.auto_calls(actions[:budget_steps], "pre-order reads")

    def repair_basket(self) -> str:
        """Before an order, the code fixes the basket itself where the evidence is clear, with the same basket calls a model
        would send (2 steps per swap, each swap once per state): a line sold out, a line whose required property its seller's
        note takes from another listing, a line its own facts fail, a cheaper verified fit on a cheapest line, a wrong
        quantity, a missing line, a listing from a shelf that is none of the requested products, a basket over the budget."""
        cart_tool = self.roles.get("cart")
        if not cart_tool or not self.cart_add or self.time_left() < WRAP_UP_SECONDS:
            return ""
        actions: list[dict[str, Any]] = []
        why: list[str] = []
        explored: list[str] = []
        planned = dict(self.cart)
        state = f"{self.ledger_version}|{self.refusals}"

        def swap(old: str | None, new: str, quantity: int, reason: str) -> bool:
            key = f"{old}>{new}|{state}"
            if key in self.repaired:
                return False
            remove = self.remove_args(old) if old else None
            if old and remove is None:
                return False
            if self.verify_item(new, "ADD TO THE BASKET"):
                self.repaired.add(key)
                return False
            self.repaired.add(key)
            if old:
                actions.append({"name": cart_tool, "args": remove})
                planned.pop(old, None)
            actions.append({"name": cart_tool, "args": self.cart_args(new, quantity)})
            planned[new] = quantity
            why.append(reason)
            return True

        for item in list(self.cart):
            index = self.line_of(item)
            if index is None:
                label = self.shelf_of(self.sheets.get(item) or self.rows.get(item) or {})
                remove = self.remove_args(item)
                if label and self.shelf_line.get(label, 0) is None and remove and f"stray|{item}|{state}" not in self.repaired:
                    self.repaired.add(f"stray|{item}|{state}")
                    actions.append({"name": cart_tool, "args": remove})
                    planned.pop(item, None)
                    why.append(f"{item} is not one of the requested products: removed")
                continue
            line = self.lines[index]
            quantity = line["quantity"]
            exclude = set(planned) | {item}
            reason = ""
            redirected = [r for r in self.demands(index) if any(_names(x, r["property"], set()) or _names(r["property"], x, set()) for x in self.item_redirects(item))]
            if self.latest_stock(item) is False:
                reason = f"{item} can no longer be had"
            elif redirected:
                reason = f"the seller's note of {item} takes its {redirected[0]['property']} from another listing"
            elif self.rule_check(item, False):
                reason = f"{item}'s own facts fail a requirement of {self.line_label(index)}"
            elif self.demands(index) and item not in {i for i, _ in self.proven(index)} and self.backup(index, exclude):
                reason = f"{item}'s own facts do not show every requirement of {self.line_label(index)}"
            if reason:
                new = self.backup(index, exclude)
                if not new and self.confirm_near_misses(index):
                    new = self.backup(index, exclude)
                if not new and f"explore|{index}|{state}|{len(self.sheets)}" not in self.repaired and self.steps_left() > self.reserve() and self.explore_steps < EXPLORE_CAP:
                    self.repaired.add(f"explore|{index}|{state}|{len(self.sheets)}")
                    before = self.step
                    read = self.read_candidates(index, 3)
                    self.explore_steps += self.step - before
                    if read:
                        explored.append(read)
                        new = self.backup(index, exclude)
                if new:
                    swap(item, new, quantity, f"{reason}: replaced by {new}")
                continue
            if line["priority"] == "cheapest":
                price = self.latest_price(item)
                key = f"cheap-explore|{index}|{state}|{len(self.sheets)}"
                if (price is not None and key not in self.repaired and self.steps_left() > self.scaled(ORDER_RESERVE) and self.explore_steps < EXPLORE_CAP
                        and any(p < price for _, p, _ in self.ranked_unread(index))):
                    # the cheapest needs every cheaper candidate read: open the cheaper unread listings of this line first
                    self.repaired.add(key)
                    before = self.step
                    read = self.read_candidates(index, 3, price - 1e-6)
                    self.explore_steps += self.step - before
                    if read:
                        explored.append(read)
                if price is not None:
                    self.confirm_cheaper(index, price)
                cheaper = [(i, p) for i, p in self.proven(index) if i not in exclude and p is not None and price is not None and p < price]
                if cheaper and swap(item, cheaper[0][0], quantity, f"{cheaper[0][0]} ({cheaper[0][1]:g}) meets every requirement of {self.line_label(index)} and costs less than {item} ({price:g}): swapped"):
                    continue
            if planned.get(item) != quantity and f"qty|{item}|{quantity}|{state}" not in self.repaired:
                remove = self.remove_args(item)
                if remove:
                    self.repaired.add(f"qty|{item}|{quantity}|{state}")
                    actions += [{"name": cart_tool, "args": remove}, {"name": cart_tool, "args": self.cart_args(item, quantity)}]
                    planned[item] = quantity
                    why.append(f"{item} set to quantity {quantity} for {self.line_label(index)}")
        for index, line in enumerate(self.lines):
            if not any(self.on_line(i, index) for i in planned):
                new = self.backup(index, set(planned))
                if new:
                    swap(None, new, line["quantity"], f"{self.line_label(index)} had nothing in the basket: added {new}")
        if self.budget_now is not None:
            prices = {i: self.latest_price(i) for i in planned}
            if all(p is not None for p in prices.values()):
                total = sum(prices[i] * q for i, q in planned.items())
                for item in sorted(planned, key=lambda i: -(prices[i] or 0) * planned[i]):
                    if total <= self.budget_now + 1e-9:
                        break
                    index = self.line_of(item)
                    if index is None:
                        continue
                    quantity = self.lines[index]["quantity"]
                    room_price = (self.budget_now - (total - (prices[item] or 0) * planned[item])) / max(1, quantity)
                    cheaper_known = any(p is not None and p <= room_price and i not in planned for i, p in self.proven(index))
                    key = f"explore|{index}|{state}|{len(self.sheets)}|budget"
                    if not cheaper_known and key not in self.repaired and self.steps_left() > self.scaled(ORDER_RESERVE) and self.explore_steps < EXPLORE_CAP:
                        self.repaired.add(key)
                        before = self.step
                        read = self.read_candidates(index, 3, room_price)
                        self.explore_steps += self.step - before
                        if read:
                            explored.append(read)
                    for new, price in self.proven(index):
                        if new in planned or price is None:
                            continue
                        if total - (prices[item] or 0) * planned[item] + price * quantity <= self.budget_now + 1e-9:
                            old_cost = (prices[item] or 0) * planned[item]
                            if swap(item, new, quantity, f"the basket was over the budget of {self.budget_now:g}: {item} replaced by the cheaper fit {new} ({price:g})"):
                                total = total - old_cost + price * quantity
                            break
        if not actions:
            return "\n".join(explored)
        if self.steps_left() - 2 < len(actions):
            return "\n".join(explored)
        return "\n".join(explored + [self.auto_calls(actions, "basket repair — " + "; ".join(why))])

    def ensure_backups(self) -> str:
        """Before the first order attempt: a pick may sell out at checkout, so each basket line gets at least one verified
        backup ready — the most promising unread listings of a line without one are opened (once, within the exploration cap)."""
        if self.order_attempts:
            return ""
        shown = []
        for index in range(len(self.lines)):
            # its own small allowance (two reads a line), only while steps are ample, so the repairs keep theirs
            if self.steps_left() <= self.scaled(ORDER_RESERVE) + 6:
                break
            in_cart = {i for i in self.cart if self.on_line(i, index)}
            if not in_cart or self.backup(index, set(self.cart)):
                continue
            key = f"backup|{index}"
            if key in self.repaired:
                continue
            self.repaired.add(key)
            # insurance stays cheap: only unread rows that already show a wanted value, never a blind page
            details = self.roles.get("details")
            arg = ((self.arg_roles.get(details or "") or {}).get("listing") or self._single_string_arg(details)) if details else None
            ids = [i for hits, _, i in self.ranked_unread(index) if hits < 0][:2]
            if details and arg and ids:
                text = self.auto_calls([{"name": details, "args": {arg: self._typed(details, arg, i)}} for i in ids],
                                       f"opening likely backups for {self.line_label(index)} before the first order")
                if text:
                    shown.append(text)
        return "\n".join(shown)

    def firm_failures(self) -> list[tuple[str, int, str]]:
        """Basket listings that cannot serve their line: a named fact of their own states another value for a requirement
        (confirmed by the strong check when it can run, since the literal reading may miss a synonym), or the listing can no
        longer be had. They are never ordered."""
        out = []
        for item in list(self.cart):
            index = self.line_of(item)
            sheet = self.sheets.get(item)
            if index is None:
                continue
            bad = []
            if sheet:
                for r in self.demands(index):
                    verdict, shown = _reading(sheet, r, self.spare(index), self.title_keys(), self.item_redirects(item))
                    if verdict == "no":
                        bad.append(f"{_req_text(r)} (its own fact says {shown})")
            gone = self.latest_stock(item) is False
            if gone:
                bad.append("stock (it can no longer be had)")
            if not bad:
                continue
            checkable = self.time_left() > WRAP_UP_SECONDS + 20 and self.cost < HARD_COST
            if not gone and checkable and not self.verify_item(item, "ORDER"):
                continue
            out.append((item, index, "; ".join(bad)))
        return out

    def line_exhausted(self, index: int) -> bool:
        """No unread listing of this line is left in the results seen, no search of its shelf has pages left, or the steps or
        the exploration allowance have run out."""
        if self.steps_left() <= 3 or self.explore_steps >= EXPLORE_CAP:
            return True                      # only the last steps (or the spent allowance) end the search without evidence
        if self.ranked_unread(index):
            return False
        for entry in self.coverage.values():
            if len(entry["seen"]) < entry["total"] and any(self.on_line(i, index) for i in entry["seen"]):
                return False
        return True

    def explore_before_decline(self) -> str:
        """Before a decline, open the most promising never-read listings of each line without a verified fit (once per state,
        within the exploration cap): a decline is only right when the candidates were read."""
        shown = []
        state = f"{self.ledger_version}|{len(self.sheets)}"
        for index in range(len(self.lines)):
            if self.proven(index) or self.explore_steps >= EXPLORE_CAP or self.steps_left() <= 2:
                continue
            key = f"decline-explore|{index}|{state}"
            if key in self.repaired:
                continue
            self.repaired.add(key)
            before = self.step
            text = self.read_candidates(index, 3, keep=1)
            self.explore_steps += self.step - before
            if text:
                shown.append(text)
        return "\n".join(shown)

    def reserve(self) -> int:
        """Steps kept back by code-run reads: the full order reserve before the first order; after a refusal only what the repair
        and the next order need (remove, add, re-read, order)."""
        return min(self.scaled(ORDER_RESERVE), 4) if self.refusals else self.scaled(ORDER_RESERVE)

    def read_candidates(self, index: int, count: int, max_price: float | None = None, keep: int | None = None) -> str:
        """Open the most promising unread listings of a line (code-run detail reads, one step each), keeping `keep` steps (the
        order reserve unless given) for what must follow."""
        details = self.roles.get("details")
        arg = ((self.arg_roles.get(details or "") or {}).get("listing") or self._single_string_arg(details)) if details else None
        if not details or not arg:
            return ""
        ranked = [r for r in self.ranked_unread(index) if max_price is None or r[1] <= max_price + 1e-9]
        ids = [i for hits, _, i in ranked if hits < 0][:count]
        shown = []
        if not ids:
            # no unread row shows a wanted value: list the next page first, and open rows without a sign only when none is left
            more = self.next_page(index)
            if more:
                shown.append(more)
            ranked = [r for r in self.ranked_unread(index) if max_price is None or r[1] <= max_price + 1e-9]
            ids = [i for hits, _, i in ranked if hits < 0][: max(1, count - 1)]
            if not ids and not more:
                ids = [i for _, _, i in ranked][: max(1, count - 1)]
        room = min(len(ids), self.steps_left() - (self.reserve() if keep is None else keep))
        if room > 0:
            shown.append(self.auto_calls([{"name": details, "args": {arg: self._typed(details, arg, i)}} for i in ids[:room]],
                                         f"opening unread listings of {self.line_label(index)} to find a verified replacement"))
        return "\n".join(x for x in shown if x)

    def next_page(self, index: int) -> str:
        """The next page of a search that listed this line's shelf and still has matches unseen (one code-run step)."""
        search = self.roles.get("search")
        page_arg = (self.arg_roles.get(search or "") or {}).get("page")
        if not search or not page_arg or self.steps_left() <= self.reserve() + 1:
            return ""
        for entry in self.coverage.values():
            if entry.get("tool") != search or len(entry["seen"]) >= entry["total"] or entry.get("done"):
                continue
            if not any(self.on_line(i, index) for i in entry["seen"]):
                continue
            args = dict(entry["args"])
            args[page_arg] = entry["next"] if entry.get("next") is not None else entry["page"] + 1
            if _check(args, self.schemas[search], "args")[1]:
                continue
            return self.auto_calls([{"name": search, "args": args}], f"next page of a search for {self.line_label(index)}")
        return ""

    def _single_string_arg(self, tool: str) -> str | None:
        props = (self.schemas.get(tool) or {}).get("properties") or {}
        strings = [k for k, v in props.items() if isinstance(v, dict) and "enum" not in v and (v.get("type") in ("string", "integer") or v.get("type") is None)]
        required = [k for k in (self.schemas.get(tool) or {}).get("required") or [] if k in strings]
        return required[0] if len(required) == 1 else (strings[0] if len(strings) == 1 else None)

    def _typed(self, tool: str, arg: str, value: str) -> Any:
        spec = ((self.schemas.get(tool) or {}).get("properties") or {}).get(arg) or {}
        return _coerce(value, spec)

    def order_holds(self) -> str:
        """The basket against the plan, once per state: lines missing or doubled, quantities, sold-out lines, the budget,
        notes that take a required property from elsewhere, the literal rule, a cheaper fit, then the strong check."""
        version = f"{self.ledger_version}|{self.refusals}|{_compact(sorted(self.cart.items()))}"
        by_line: dict[int, list[str]] = {}
        stray = []
        for item in self.cart:
            index = self.line_of(item)
            if index is None:
                stray.append(item)
            else:
                by_line.setdefault(index, []).append(item)
        notes = []
        for item in stray:
            if self.shelf_line and (self.sheets.get(item) or self.rows.get(item)):
                notes.append(f"{item} is not one of the requested products: remove it")
        for index, line in enumerate(self.lines):
            items = by_line.get(index, [])
            if not items:
                if len(self.lines) > 1 or not stray:
                    fit = self.backup(index, set())
                    notes.append(f"{self.line_label(index)} has nothing in the basket" + (f": cart {fit} at quantity {line['quantity']}" if fit else ""))
                continue
            if len(items) > 1:
                notes.append(f"{self.line_label(index)} has {len(items)} listings in the basket; keep only the best verified one")
            for item in items:
                if self.cart.get(item) != line["quantity"]:
                    notes.append(f"{item} is in the basket x{self.cart.get(item)} but {self.line_label(index)} needs quantity {line['quantity']}")
                if self.latest_stock(item) is False:
                    fit = self.backup(index, set(self.cart))
                    notes.append(f"{item} can no longer be had (its newest offer shows it out of stock): remove {item}" + (f" and cart {fit} at quantity {line['quantity']}" if fit else self.open_more(index)))
                redirected = [r for r in self.demands(index) if any(_names(x, r["property"], set()) or _names(r["property"], x, set()) for x in self.item_redirects(item))]
                if redirected:
                    fit = self.backup(index, set(self.cart))
                    notes.append(f"the seller's note of {item} takes its {redirected[0]['property']} from another listing, so the store does not read that value from {item}: remove {item}" + (f" and cart {fit}" if fit else self.open_more(index)))
        if self.budget_now is not None:
            total = 0.0
            known = True
            for item, qty in self.cart.items():
                price = self.latest_price(item)
                if price is None:
                    known = False
                    break
                total += price * qty
            if known and total > self.budget_now + 1e-9:
                notes.append(f"the basket totals {total:g}, over the current budget of {self.budget_now:g}: replace the dearest line with a cheaper verified fit")
        if notes:
            return self.hold_once(f"lines|{version}|{_compact(notes)}", "Not run yet (no step used). The basket does not match the request yet: " + "; ".join(notes) + ".")
        for item in self.cart:
            text = self.rule_check(item, False) or self.cheaper_note(item)
            held = self.hold_once(f"rule|{item}|{version}|{text}", text)
            if held:
                return "Not run yet (no step used). " + held
        for item in self.cart:
            verdict = self.verify_item(item, "ORDER")
            held = self.hold_once(f"verify|{item}|{version}", verdict)
            if held:
                return "Not run yet (no step used). " + held
        return self.hold_once(f"checklist|{self.refusals}", "Not run yet (no step used). Pre-order check: (1) the basket holds one listing per requested line, each at its quantity, and nothing else; (2) each listing's own properties meet every requirement of its line, every need the shopper revealed and every change announced; (3) if the cheapest or best was asked for, no better fitting item exists among everything you could find; (4) every procedural rule in the request has been followed. If anything is unchecked, check it now; otherwise call the order tool again.")

    def decline_note(self) -> str:
        key = f"decline|{self.ledger_version}"
        if key in self.holds_shown or self.steps_left() <= 3 or self.time_left() < WRAP_UP_SECONDS:
            return ""
        chunks = []
        for index in range(len(self.lines)):
            fits = self.proven(index)
            if fits:
                chunks.append(f"{self.line_label(index)}: " + ", ".join(f"{i} ({p:g})" if p is not None else i for i, p in fits[:4]))
        if len(chunks) == len(self.lines):
            self.holds_shown.add(key)
            return "By the store's own facts every line has opened listings that state every current requirement and are within the budget and not shown out of stock: " + " | ".join(chunks) + ". Cart one per line and order; decline only if each one truly fails."
        notes = []
        if self.steps_left() > 6:
            unread = self.unread_candidates()
            if unread:
                notes.append("these listings seen in results were never opened: " + ", ".join(unread) + "; open them, since their facts decide and their titles do not")
            unseen = [f"'{c['label']}' ({c['total']} matched, {len(c['seen'])} seen)" for c in self.coverage.values() if c["label"] and len(c["seen"]) < c["total"] <= 60][:3]
            if unseen:
                notes.append("these searches have matches you never saw: " + ", ".join(unseen) + "; go through their further pages")
        if not notes:
            return ""
        self.holds_shown.add(key)
        return "Some line has no listing that states every current requirement yet, but before declining: " + "; ".join(notes) + ". Decline only if each one fails."

    def open_more(self, index: int) -> str:
        """No verified replacement is known for a line: name the listings of that line still to open."""
        unread = [i for i in self.unread_candidates(index) if i]
        if unread:
            return f"; no verified replacement is known yet, so open these unread listings of {self.line_label(index)} first: " + ", ".join(unread)
        return f"; no verified replacement is known yet: search {self.line_label(index)} again (further pages or other words) and open more listings"

    def unread_candidates(self, only: int | None = None) -> list[str]:
        return [f"{i} ({p:g})" if p != float("inf") else i for _, p, i in self.ranked_unread(only)[:5]]

    def ranked_unread(self, only: int | None = None) -> list[tuple[int, float, str]]:
        """Listings seen in results and never opened, those whose own words show a required value first, then the cheaper."""
        pool = []
        for ident, row in self.rows.items():
            if ident in self.sheets:
                continue
            index = self.line_of(ident)
            if index is None or (only is not None and index != only) or not self.affordable(row, self.lines[index]["quantity"]):
                continue
            text = " ".join(str(v) for v in row.values() if isinstance(v, str))
            hits = sum(1 for r in self.demands(index) if r["relation"] in ("is", "one_of") and any(_stated(v, text) for v in r["values"]))
            price = self.price_of(row)
            pool.append((-hits, price if price is not None else float("inf"), ident))
        return sorted(pool)

    def page_note(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """Pages left unseen on a search, and a price limit that this search mode did not honour."""
        if name != self.roles.get("search"):
            return ""
        inner = _unwrap(observation)
        if not isinstance(inner, dict):
            return ""
        roles = self.arg_roles.get(name) or {}
        notes = []
        rows = inner.get(self.f("rows")) if self.f("rows") and isinstance(inner.get(self.f("rows")), list) else (_rows_in(inner) or [])
        limit_arg = roles.get("price_limit")
        if limit_arg and isinstance(args.get(limit_arg), (int, float)) and not isinstance(args.get(limit_arg), bool):
            over = [r for r in rows if isinstance(r, dict) and (self.price_of(r) or 0) > args[limit_arg] + 1e-9]
            if over:
                other = self.search_modes.get("shelf")
                hint = (" Price limits are honoured by the shelf mode: " + ", ".join(f"{k}={v}" for k, v in other.items()) + f" with {roles.get('shelf') or 'the shelf argument'} set.") if other and not all(args.get(k) == v for k, v in other.items()) else ""
                notes.append(f"This search ignored the price limit ({len(over)} rows above it came back).{hint}")
        total_key = self.f("total_count")
        total = inner.get(total_key) if total_key else None
        if isinstance(total, int) and not isinstance(total, bool):
            page_arg = roles.get("page")
            free = [str(v) for k, v in args.items() if k != page_arg and isinstance(v, str) and not ((self.schemas.get(name) or {}).get("properties", {}).get(k) or {}).get("enum")]
            entry = self.coverage.setdefault(name + _compact({k: v for k, v in args.items() if k != page_arg}), {"label": " ".join(free), "total": total, "seen": set(),
                                                                                                         "tool": name, "args": {k: v for k, v in args.items() if k != page_arg}, "page": 0})
            entry["total"] = total
            page_now = args.get(page_arg) if page_arg else None
            entry["page"] = max(entry["page"], page_now if isinstance(page_now, int) and not isinstance(page_now, bool) else 1)
            # the result's own pointer to the next page (a page number or a row offset, whichever the store uses): the one
            # integer field, besides the total, that is above the value just asked for
            here = page_now if isinstance(page_now, int) and not isinstance(page_now, bool) else 0
            pointers = [k for k, v in inner.items() if k != total_key and isinstance(v, int) and not isinstance(v, bool) and v > here and v != total]
            if len(pointers) == 1 and not entry.get("next_key"):
                entry["next_key"] = pointers[0]
            key = entry.get("next_key")
            if key and key in inner:
                value = inner.get(key)
                entry["next"] = value if isinstance(value, int) and not isinstance(value, bool) and value > here else None
                entry["done"] = entry["next"] is None
            for row in rows:
                ident = self.id_of(row) if isinstance(row, dict) else None
                if ident:
                    entry["seen"].add(ident)
            left = total - len(entry["seen"])
            if 0 < left and total <= 60:
                notes.append(f"This search matched {total} listings; {len(entry['seen'])} of them seen so far, {left} more on its further pages.")
        return " ".join(notes)

    # ------------------------------------------------------------------ helpers that read the shopper and the store
    def interpret(self, lines: list[str], question: str | None, asked_line: int | None) -> str:
        fresh = [line for line in lines if line not in self.heard]
        if not fresh:
            return ""
        self.heard.update(fresh)
        if self.time_left() < WRAP_UP_SECONDS:
            return ""
        said = "\n".join(fresh)
        prompt = INTERPRET_PROMPT + "\n\nTHE SHOPPER'S REQUEST (for context):\n" + str(self.policy.get("query") or "")
        prompt += "\n\nPRODUCTS:\n" + "\n".join(f"{i + 1}. {l['product']}" for i, l in enumerate(self.lines))
        prompt += "\n\nREQUIREMENTS SO FAR:\n" + self.ledger()
        if self.said:
            prompt += "\n\nEARLIER EXCHANGES WITH THE SHOPPER (oldest first):\n" + "\n".join(self.said[-12:])
        if question:
            prompt += "\n\nTHE ASSISTANT ASKED" + (f" (about product {asked_line + 1})" if asked_line is not None else "") + ":\n" + question
        prompt += "\n\nTHE SHOPPER NOW SAID:\n" + said
        self.said.append((f"asked: {question} -> " if question else "") + "shopper: " + " / ".join(fresh))
        result = self.judge(prompt, 1500, strong=False)
        if not result:
            return ""
        notes = []

        asked_prop = next((a["property"] for a in reversed(self.asked) if question and a.get("question") == question), None)
        reply_words = " " + " ".join(_words(said, False)) + " "

        def mentioned(label: str) -> int | None:
            # the whole label, as written in the store, on word boundaries (no near-word matching)
            words = " ".join(_words(label, False))
            at = reply_words.find(" " + words + " ") if words else -1
            return at if at >= 0 else None

        def named_property(prop: str, index: int) -> str:
            """A need or reference belongs to the property the shopper's words name: a reply that names another listing property
            of the line, and not the one asked, moves it to the first property named."""
            if not asked_prop or not (_names(prop, asked_prop, set()) or _names(asked_prop, prop, set())) or mentioned(asked_prop) is not None:
                return prop
            named = [(mentioned(k), -len(k), k) for k, _, _ in self.property_menu(index)[0]
                     if not (_names(k, asked_prop, set()) or _names(asked_prop, k, set())) and mentioned(k) is not None]
            if not named:
                return prop
            self.trace.append({"kind": "need_moved", "asked": asked_prop, "named": min(named)[2]})
            return min(named)[2]

        def line_index(value: Any) -> int | None:
            if isinstance(value, (int, float)) and not isinstance(value, bool) and 1 <= int(value) <= len(self.lines):
                return int(value) - 1
            if asked_line is not None:
                return asked_line
            return 0 if len(self.lines) == 1 else None

        for drop in result.get("dropped") or []:
            prop = str(drop.get("property") if isinstance(drop, dict) else drop or "").strip().lower()
            if not prop or not any(_stated(w, said) for w in _plain(prop) if len(w) > 2):
                continue
            given = line_index(drop.get("line") if isinstance(drop, dict) else None) if isinstance(drop, dict) and drop.get("line") is not None else None
            targets = [given] if given is not None else list(range(len(self.lines)))
            for index in targets:
                line = self.lines[index]
                if any(_names(r["property"], prop, set()) or _names(prop, r["property"], set()) for r in line["reqs"]) and prop not in line["dropped"]:
                    line["dropped"].append(prop)
                    notes.append(f"dropped for {self.line_label(index)}: {prop}")
            for ref in self.refs:
                if _names(ref["property"], prop, set()) and (given is None or ref["line"] == given):
                    ref["status"] = "dropped"
        for need in result.get("needs") or []:
            req = _req(need)
            index = line_index(need.get("line") if isinstance(need, dict) else None)
            if not req or index is None:
                continue
            grounded = any(_stated(v, said) for v in req["values"]) or any(f"{n:g}" in said.replace(",", "") for n in req["numbers"])
            if not grounded:
                self.trace.append({"kind": "ungrounded_need", "need": need})
                continue
            req["property"] = named_property(req["property"], index)
            req["source"] = "revealed by the shopper"
            line = self.lines[index]
            same = lambda a, b: _names(a, b, set()) or _names(b, a, set())  # noqa: E731
            replaced = [d for d in line["dropped"] if same(d, req["property"])]
            if replaced:
                # a value replaced by the shopper: the new one stands, the old ones go
                line["dropped"] = [d for d in line["dropped"] if d not in replaced]
                line["reqs"] = [r for r in line["reqs"] if not same(r["property"], req["property"])]
            else:
                line["reqs"] = [r for r in line["reqs"] if not (same(r["property"], req["property"]) and r.get("source") != "stated")]
            line["reqs"].append(req)
            notes.append(f"new requirement for {self.line_label(index)}: {_req_text(req)}")
        for ref in result.get("references") or []:
            if not isinstance(ref, dict):
                continue
            index = line_index(ref.get("line"))
            prop = str(ref.get("property") or "").strip().lower()
            listing = str(ref.get("listing") or "").strip()
            if index is None or not prop or not listing:
                continue
            prop = named_property(prop, index)
            if any(r["line"] == index and _names(r["property"], prop, set()) for r in self.refs):
                continue
            self.refs.append({"line": index, "property": prop, "relation": "same" if ref.get("relation") == "same" else "different",
                              "listing": listing, "said": said, "status": "pending", "value": None, "calls": 0})
            notes.append(f"{self.line_label(index)}: the shopper defines its {prop} through another listing ({listing}); the code will look it up")
        for item in result.get("no_preference") or []:
            prop = str(item.get("property") if isinstance(item, dict) else item or "").strip().lower()
            index = line_index(item.get("line") if isinstance(item, dict) else None)
            if prop and index is not None and prop not in self.lines[index]["free"]:
                self.lines[index]["free"].append(prop)
        budget = _num(result.get("new_budget")) if result.get("new_budget") is not None else None
        if budget is not None and budget > 0:
            figures = [f for f, _ in _figures(said)]
            if any(abs(f - budget) < 1e-6 for f in figures):
                store = budget * self.money_factor
                if store != self.budget_now:
                    self.budget_now = store
                    notes.append(f"new budget for the whole basket: {store:g}")
        if result.get("unavailable"):
            self.unavailable_heard = True
            notes.append("an item became unavailable; the code re-reads the basket lines and replaces what can no longer be had")
        moved = any(n.startswith(("dropped", "new budget")) for n in notes)
        if moved and any(l["priority"] == "cheapest" for l in self.lines):
            notes.append("the set of fitting items has changed: items excluded before may fit now; re-pick the cheapest that fits before ordering")
        if notes:
            self.ledger_version += 1
        reply = str(result.get("reply") or "").strip()
        if reply and self.roles.get("message") and any("?" in line for line in fresh):
            self.pending_reply = reply
        meaning = str(result.get("meaning") or "")
        return "Meaning: " + meaning + (" (" + "; ".join(notes) + ")" if notes else "")

    def read_notes(self) -> None:
        """Ask the light model which seller notes hand a property to another listing (batched, once per note)."""
        fresh = [(i, o["note"]) for i, o in self.offers.items() if o.get("note") and i not in self.notes_read]
        if not fresh or self.time_left() < WRAP_UP_SECONDS + 10:
            return
        batch = fresh[:8]
        self.notes_read.update(i for i, _ in batch)
        prompt = NOTES_PROMPT + "\n\n" + "\n".join(f"LISTING {i}: {note[:500]}" for i, note in batch)
        result = self.judge(prompt, 600, strong=False) or {}
        added = False
        for item in result.get("redirects") or []:
            if not isinstance(item, dict):
                continue
            ident, prop = str(item.get("listing") or ""), str(item.get("property") or "").strip().lower()
            if ident in dict(batch) and prop:
                self.redirects.setdefault(ident, set()).add(prop)
                added = True
        if added:
            self.ledger_version += 1

    def resolve_refs(self) -> bool:
        """Work on the first pending reference: ask the resolver what it needs, read it (code-run searches and offer/detail
        reads, a capped number of steps), and turn the final value into a requirement of the line."""
        pending = [r for r in self.refs if r["status"] in ("pending", "searching")]
        if not pending or self.ref_calls >= 7 or self.ref_steps >= REF_STEP_CAP or self.steps_left() <= self.scaled(ORDER_RESERVE) + 4:
            for ref in pending:
                if self.steps_left() <= self.scaled(ORDER_RESERVE) + 4 or self.ref_calls >= 7 or self.ref_steps >= REF_STEP_CAP:
                    ref["status"] = "failed"
            return False
        if self.time_left() < WRAP_UP_SECONDS + 40 or len(self.records) == self.records_at_resolve:
            return False
        ref = pending[0]
        self.ref_calls += 1
        self.records_at_resolve = len(self.records)
        blocks, total = [], 0
        for ident in list(self.offers) + [i for i in self.sheets if i not in self.offers] + [i for i in self.rows if i not in self.sheets and i not in self.offers]:
            record = {"id": ident, **{k: v for k, v in (self.rows.get(ident) or {}).items()}}
            if ident in self.sheets:
                facts = next((v for v in self.sheets[ident].values() if isinstance(v, dict)), None)
                if facts:
                    record["properties"] = facts
            note = (self.offers.get(ident) or {}).get("note")
            if note:
                record["seller_note"] = note
            text = _compact(_brief(record, 300))
            if total + len(text) > 26000:
                break
            blocks.append(text)
            total += len(text)
        prompt = RESOLVE_PROMPT + f"\n\nTHE PROPERTY: {ref['property']}\nTHE SHOPPER'S WORDS: {ref['said']}\nTHE DESCRIBED LISTING: {ref['listing']}"
        prompt += "\n\nSHELF LABELS SEEN: " + ", ".join(sorted({self.shelf_of(r) for r in self.rows.values()} - {""}))
        prompt += "\n\nSTORE RECORDS:\n" + "\n".join(blocks)
        result = self.judge(prompt, 700, strong=False) or {}
        status = result.get("status")
        self.trace.append({"kind": "resolve", "ref": ref["property"], "result": result})
        if status == "resolved" and str(result.get("value") or "").strip():
            value = str(result["value"]).strip().lower()
            req = _req({"property": ref["property"], "relation": "not" if ref["relation"] == "different" else "is", "values": [value],
                        "source": "resolved from the shopper's reference"})
            if req:
                self.lines[ref["line"]]["reqs"].append(req)
                ref["status"], ref["value"] = "resolved", value
                self.ledger_version += 1
                self.add_user(f"[reference resolved] {self.line_label(ref['line'])}: {_req_text(req)} (from {ref['listing']}). Re-check the picks of this line against it.\n" + self.status())
            return True
        if status == "give_up":
            ref["status"] = "failed"
            return False
        actions = []
        if status == "open":
            view, details = self.roles.get("view"), self.roles.get("details")
            for ident in [str(x) for x in result.get("open") or []][:2]:
                if ident not in self.seen_ids:
                    continue
                for tool in (view, details):
                    arg = (self.arg_roles.get(tool) or {}).get("listing") or self._single_string_arg(tool) if tool else None
                    if tool and arg and not (tool == view and ident in self.offers) and not (tool == details and ident in self.sheets):
                        actions.append({"name": tool, "args": {arg: self._typed(tool, arg, ident)}})
        elif status == "search":
            search = self.roles.get("search")
            roles = self.arg_roles.get(search or "") or {}
            words = str(result.get("search_words") or "").strip()
            shelf = str(result.get("shelf") or "").strip()
            if search and roles.get("text") and words:
                args: dict[str, Any] = {}
                if shelf and roles.get("shelf") and self.search_modes.get("shelf"):
                    args.update(self.search_modes["shelf"])
                    args[roles["shelf"]] = shelf
                elif self.search_modes.get("text"):
                    args.update(self.search_modes["text"])
                args[roles["text"]] = words[:60]
                if not _check(args, self.schemas[search], "args")[1]:
                    actions.append({"name": search, "args": args})
        ref["status"] = "searching"
        if not actions:
            ref["calls"] += 1
            if ref["calls"] >= 2:
                ref["status"] = "failed"
            return False
        room = min(len(actions), REF_STEP_CAP - self.ref_steps, self.steps_left() - self.scaled(ORDER_RESERVE) - 2)
        if room <= 0:
            ref["status"] = "failed"
            return False
        self.ref_steps += room
        text = self.auto_calls(actions[:room], "reference lookup")
        if text:
            self.add_user(text + "\n" + self.status())
        return True

    def add_user(self, text: str) -> None:
        """A note for the driver between turns (merged into a preceding note so roles keep alternating)."""
        if self.messages and self.messages[-1].get("role") == "user" and isinstance(self.messages[-1].get("content"), str):
            self.messages[-1]["content"] += "\n" + text
        else:
            self.messages.append({"role": "user", "content": text})

    def auto_calls(self, actions: list[dict[str, Any]], why: str) -> str:
        """Code-run calls; returns one summary of what they showed, for the caller to place where the driver will read it."""
        checked = []
        for action in actions:
            args, problems = _check(action["args"], self.schemas.get(action["name"]) or {}, "args")
            if not problems:
                checked.append({"name": action["name"], "args": args})
        if not checked or self.finished or self.dead:
            return ""
        before = self.step
        reply = self.env_call(checked)
        self.trace.append({"kind": "auto", "why": why, "step": before + 1, "actions": checked, "reply": reply})
        if reply is None:
            return ""
        observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
        shown = []
        for action, observation in zip(checked, observations):
            self.records.append(observation)
            self.last_args = action["args"]
            cart_before = dict(self.cart)
            self.remember(action["name"], observation)
            if action["name"] == self.roles.get("cart"):
                # the code's own basket calls change the basket exactly as the driver's do
                if self.cart == cart_before:
                    self.track_cart_call(action["args"])
                self.cart_changed_at = self.step
                self.cart_used = True
            if action["name"] == self.roles.get("details"):
                self.searches_since_open = 0
            note = " ".join(x for x in (self.note_observation(action["name"], observation), self.page_note(action["name"], action["args"], observation)) if x)
            heard: list[str] = []
            if isinstance(observation, dict):
                for value in observation.values():
                    if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                        _sentences(value, heard)
                    elif isinstance(value, str) and len(value.split()) >= 4 and _unwrap(observation) is not observation:
                        heard.append(value)
            if heard:
                meaning = self.interpret(heard, None, None)
                note = (note + " " if note else "") + meaning
            shown.append(f"{action['name']} {_compact(action['args'])} -> {_compact(observation)[:3000]}" + (f" [note] {note}" if note else ""))
        return f"[the code ran {len(shown)} call(s) for you: {why}]\n" + "\n".join(shown)

    def item_records(self, item: str) -> list[str]:
        found: list[str] = []

        def walk(value: Any, depth: int) -> None:
            if depth > 6 or len(found) >= 8:
                return
            if isinstance(value, dict):
                if any(isinstance(v, (str, int)) and str(v) == item for v in value.values()):
                    text = _compact(_brief(value, 600))[:2500]
                    if text not in found:
                        found.append(text)
                    return
                for v in value.values():
                    walk(v, depth + 1)
            elif isinstance(value, list):
                for v in value:
                    walk(v, depth + 1)

        for record in self.records:
            walk(record, 0)
        return found[-4:]

    def verify_item(self, item: str, purpose: str) -> str:
        if self.time_left() < WRAP_UP_SECONDS + 20:
            return ""
        index = self.line_of(item)
        if index is None:
            return ""
        key = f"{item}|{self.ledger_version}"
        if key in self.verdicts:
            return self.verdicts[key]
        records = self.item_records(item)
        if not records:
            return ""
        prompt = VERIFY_PROMPT + "\n\nTHE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or "")
        prompt += f"\n\nTHE LINE: {self.line_label(index)}"
        prompt += "\n\nCURRENT REQUIREMENTS OF THIS LINE (stated, revealed and changed):\n" + "\n".join(_req_text(r) for r in self.demands(index))
        prompt += f"\n\nTHE ITEM TO {purpose}: {item}\nRECORDS OF THIS ITEM SEEN IN THE STORE (oldest first):\n" + "\n".join(records)
        result = self.judge(prompt, 1200, strong=True)
        self.trace.append({"kind": "verify", "item": item, "result": result})
        if isinstance(result, dict) and result.get("fits") is True:
            self.verified_fit.add(key)
        if not result or result.get("fits") is not False:
            self.verdicts[key] = ""
            return ""
        problems = [str(p) for p in result.get("problems") or []][:5]
        verdict = f"An independent check says {item} does NOT meet every requirement of {self.line_label(index)}: " + "; ".join(problems) + ". Unless you are certain the check is wrong, choose another fully verified fit."
        self.verdicts[key] = verdict
        return verdict

    def tools_for_turn(self) -> list[dict[str, Any]]:
        left = self.steps_left()
        order, decline, cart = self.roles.get("order"), self.roles.get("decline"), self.roles.get("cart")
        names: set[str] | None = None
        if left <= 1:
            names = {order, decline}
        elif left <= 3:
            names = {order, decline, cart}
        elif left <= self.scaled(7) and (self.order_attempts == 0 or self.refusals > 0):
            names = {order, decline, cart, self.roles.get("cart_view"), self.roles.get("view") or self.roles.get("details")}
        tools = self.tools
        if names is not None and order and cart:
            narrowed = [t for t in self.tools if t["function"]["name"] in names]
            if narrowed:
                tools = narrowed
        if self.planner_on and self.roles.get("message"):
            tools = [t for t in tools if t["function"]["name"] != self.roles.get("message")]
        return tools

    # ------------------------------------------------------------------ questions
    def property_menu(self, index: int) -> tuple[list[tuple[str, int, list[str]]], int]:
        counts: dict[str, int] = {}
        samples: dict[str, list[str]] = {}
        sheets = [s for i, s in self.sheets.items() if self.on_line(i, index)]
        for sheet in sheets:
            facts = next((v for v in sheet.values() if isinstance(v, dict)), {})
            for key, value in facts.items():
                if not _scalar(value) or not str(value).strip():
                    continue
                name = re.sub(r"[_.\-]+", " ", str(key)).strip().lower()
                counts[name] = counts.get(name, 0) + 1
                bucket = samples.setdefault(name, [])
                if str(value).lower() not in bucket and len(bucket) < 5:
                    bucket.append(str(value).lower()[:40])
        merged: dict[str, tuple[int, list[str]]] = {}
        for name in sorted(counts, key=lambda k: -counts[k]):
            twin = next((m for m in merged if set(_plain(m)) == set(_plain(name))), None)
            if twin:
                continue
            merged[name] = (counts[name], samples.get(name, []))
        ranked = sorted(merged.items(), key=lambda kv: (-kv[1][0], -len(set(kv[1][1]))))[:24]
        return [(k, c, s) for k, (c, s) in ranked], len(sheets)

    def taken(self, index: int) -> list[str]:
        line = self.lines[index]
        out = [r["property"] for r in self.demands(index)] + list(line["free"]) + list(line["dropped"])
        out += [a["property"] for a in self.asked if a["line"] == index]
        out += [r["property"] for r in self.refs if r["line"] == index]
        return out

    def core_labels(self, index: int) -> list[str]:
        menu, sheets = self.property_menu(index)
        floor = max(2, (sheets + 1) // 2)
        taken = self.taken(index)
        out = []
        for name, count, values in menu:
            if count < floor or len(set(values)) < 2:
                continue
            if any(_names(name, t, set()) or _names(t, name, set()) for t in taken):
                continue
            out.append(name)
        return out[:8]

    def message_args(self, text: str) -> dict[str, Any] | None:
        name = self.roles.get("message")
        schema = self.schemas.get(name or "") or {}
        properties = schema.get("properties") or {}
        required = list(schema.get("required") or [])
        strings = [k for k, v in properties.items() if isinstance(v, dict) and (v.get("type") == "string" or "string" in (v.get("type") or [])) and "enum" not in v]
        target = next((k for k in required if k in strings), None) or (strings[0] if len(strings) == 1 else None)
        if not target:
            return None
        if any(k != target for k in required):
            return None
        return {target: text}

    def next_question_line(self, least: int = 2) -> int | None:
        """The line to ask about next: lines without a revealed need first, fewest questions first, only once two of its
        listings have been opened (or the first quarter of the steps is spent)."""
        ready = []
        for index in range(len(self.lines)):
            if index in self.ask_done and len(self.property_menu(index)[0]) <= self.ask_done[index]:
                continue                     # nothing new to ask about this line since its menu was used up
            _, sheets = self.property_menu(index)
            asked = sum(1 for a in self.asked if a["line"] == index)
            found = any(a["line"] == index and a.get("found") for a in self.asked) or any(r["line"] == index for r in self.refs)
            ready.append((found, asked, -sheets, index, sheets))
        remaining = (self.message_budget if self.message_budget is not None else 3) - self.messages_used
        untouched = {r[3] for r in ready if r[1] == 0}
        # every line not yet asked about keeps one message in reserve, and while one is waiting no line takes more than its share
        share = -(-(self.message_budget if self.message_budget is not None else 3) // max(1, len(self.lines)))
        ready = [r for r in ready if r[1] == 0 or (remaining > len(untouched - {r[3]}) and (not (untouched - {r[3]}) or r[1] < share))]
        candidates = [r for r in ready if r[4] >= least]
        if not candidates and self.step >= max(6, self.max_steps // 4):
            candidates = ready
        if not candidates:
            return None
        return sorted(candidates)[0][3]

    def ranked_properties(self, index: int) -> list[str]:
        """The line's listing properties in the order the ranking model gave (asked once per line, again when its list is used
        up), without what is settled or asked; the most widely carried labels when no ranking is available."""
        menu, _ = self.property_menu(index)
        taken = self.taken(index)

        def free(label: str) -> bool:
            return not any(_names(label, t, set()) or _names(t, label, set()) for t in taken)

        ranked = [k for k in self.rank_cache.get(index, []) if free(k)]
        if not ranked and menu and self.rank_calls.get(index, 0) < 2 and self.cost < HARD_COST and self.time_left() > WRAP_UP_SECONDS + 40:
            self.rank_calls[index] = self.rank_calls.get(index, 0) + 1
            line = self.lines[index]
            prompt = RANK_PROMPT + "\n\nTHE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or "")
            prompt += f"\n\nTHE PRODUCT: {line['product']}"
            prompt += "\n\nSETTLED BY THE REQUEST: " + ("; ".join(_req_text(r) for r in self.demands(index)) or "nothing stated")
            hints = self.hints(index)
            if hints:
                prompt += "\n\nSTORY HINTS: " + "; ".join(f"{p} (likely {v})" if v else p for p, v in hints)
            wants = [str(a) for a in self.plan.get("ask_first") or [] if a and not str(a).startswith("the most the shopper wants to spend")]
            if wants:
                prompt += "\n\nTHINGS ONLY THE SHOPPER CAN TELL: " + "; ".join(wants)
            asked = [a["property"] for a in self.asked if a["line"] == index]
            if asked:
                prompt += "\n\nALREADY ASKED: " + ", ".join(asked)
            prompt += "\n\nPROPERTIES IN THE LISTINGS' DETAILS (name, number of listings, example values):\n" + "\n".join(
                f"- {k} (in {c} listings): " + " | ".join(v) for k, c, v in menu)
            result = self.judge(prompt, 500, strong=True) or {}
            labels = [k for k, _, _ in menu]
            ordered: list[str] = []
            for name in result.get("properties") or []:
                name = str(name).strip().lower()
                match = next((k for k in labels if k == name or _names(k, name, set()) or _names(name, k, set())), None)
                if match and match not in ordered:
                    ordered.append(match)
            # labels the ranking left out follow in the menu's order, so a short ranking never ends the questions early
            ordered += [k for k in labels if k not in ordered]
            self.rank_cache[index] = ordered
            ranked = [k for k in ordered if free(k)]
        if not ranked:
            ranked = [k for k in self.core_labels(index) if free(k)] or [k for k, _, _ in menu if free(k)]
        return ranked

    def ask_planned(self, least: int = 2) -> bool:
        tool = self.roles.get("message")
        limit = self.message_budget if self.message_budget is not None else 3
        if not tool or self.messages_used >= limit:
            self.planner_on = False
            return False
        if self.steps_left() <= self.scaled(10) or self.time_left() < WRAP_UP_SECONDS + 40:
            self.planner_on = False
            return False
        # only a budget the request leaves open is asked before anything else
        urgent = self.budget_now is None and not any(a["property"] == "budget" for a in self.asked)
        index = self.next_question_line(least)
        if index is None and not urgent:
            return False
        if urgent:
            index = 0 if index is None else index
            prop, question = "budget", "What is the most you want to spend in total?"
        else:
            ranked = self.ranked_properties(index)
            if not ranked:
                if self.property_menu(index)[0]:
                    # every listed property of THIS line is settled or asked; the other lines keep their questions
                    self.ask_done[index] = len(self.property_menu(index)[0])
                    if len(self.ask_done) >= len(self.lines):
                        self.planner_on = False
                return False                     # no listing of this line opened yet: ask later
            prop = ranked[0]
            product = self.lines[index]["product"] or "item"
            question = f"Which {prop} would you like the {product} to have?"
        args = self.message_args(question)
        if not args:
            self.planner_on = False
            return False
        args, problems = _check(args, self.schemas[tool], "args")
        if problems:
            self.planner_on = False
            return False
        call = {"id": f"ask_{self.messages_used + 1}_{self.step}", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}
        record = {"line": index, "property": prop, "question": question, "reply": "", "found": False}
        self.asked.append(record)
        version = self.ledger_version
        refs = len(self.refs)
        self.messages.append({"role": "assistant", "content": f"I will ask the shopper about the {prop} of {self.line_label(index)}.", "tool_calls": [call]})
        replies = self.run_calls([call], planned=True, asked_line=index)
        for call_id, text in replies:
            self.messages.append({"role": "tool", "tool_call_id": call_id, "content": text + "\n" + self.status()})
            record["reply"] = text.split("\n[note]")[0][:300]
        record["found"] = self.ledger_version != version and (len(self.refs) > refs or any(r.get("source") == "revealed by the shopper" for r in self.lines[index]["reqs"]))
        if self.messages_used >= limit:
            self.planner_on = False
        return True

    def send_reply(self, text: str) -> bool:
        tool = self.roles.get("message")
        limit = self.message_budget if self.message_budget is not None else 3
        if not tool or self.messages_used >= limit or self.steps_left() <= 4 or self.time_left() < WRAP_UP_SECONDS:
            return False
        args = self.message_args(text)
        if not args:
            return False
        args, problems = _check(args, self.schemas[tool], "args")
        if problems:
            return False
        call = {"id": f"reply_{self.step}", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}
        self.messages.append({"role": "assistant", "content": "I will answer the shopper's question.", "tool_calls": [call]})
        replies = self.run_calls([call], planned=True)
        for call_id, reply_text in replies:
            self.messages.append({"role": "tool", "tool_call_id": call_id, "content": reply_text + "\n" + self.status()})
        return True

    def quantity_warning(self, name: str, args: dict[str, Any]) -> str:
        if not self.cart_add or not self.cart_add.get("qty_arg"):
            return ""
        item = args.get(self.cart_add["item_arg"])
        fixed = self.cart_add.get("fixed") or {}
        if item is None or (fixed and not all(args.get(k) == v for k, v in fixed.items())):
            return ""
        index = self.line_of(str(item))
        if index is None:
            return ""
        value = args.get(self.cart_add["qty_arg"])
        if self.cart_remove.get("qty_value") is not None and value == self.cart_remove.get("qty_value"):
            return ""
        wanted = self.lines[index]["quantity"]
        if isinstance(value, int) and value != wanted:
            return f"{self.line_label(index)} needs a quantity of {wanted}, but this call asks for {value}."
        return ""

    def audit_decline(self) -> str:
        if self.audited or self.time_left() < WRAP_UP_SECONDS + 30:
            return ""
        self.audited = True
        blocks: list[str] = []
        total = 0
        for ident in reversed(list(self.sheets)):
            text = _compact(self.sheets[ident])
            if total + len(text) > 30000:
                continue
            blocks.append(text)
            total += len(text)
        if not blocks:
            return ""
        prompt = AUDIT_PROMPT + "\n\nTHE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or "")
        prompt += "\n\nCURRENT REQUIREMENTS:\n" + self.ledger()
        prompt += "\n\nLISTING RECORDS SEEN (newest first):\n" + "\n".join(blocks)
        result = self.judge(prompt, 1200, strong=True)
        self.trace.append({"kind": "audit", "result": result})
        fits = [str(x) for x in (result or {}).get("possible_fits") or [] if isinstance(x, (str, int))][:5]
        if not fits:
            return ""
        return "An independent check thinks these listings may meet every requirement of their line: " + ", ".join(fits) + (f" ({result.get('reason')})" if result.get("reason") else "") + ". Verify them (details, stock, price) and buy the right ones; decline only if some line truly has nothing."

    def neutral_args(self, name: str, text: str, kind: str | None = None) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        properties = schema.get("properties") or {}
        args: dict[str, Any] = dict(self.finish_args.get(kind) or {}) if kind else {}
        for key in schema.get("required") or []:
            if key in args:
                continue
            spec = properties.get(key) or {}
            if spec.get("type") == "string" or "string" in (spec.get("type") or []):
                args[key] = text[: spec.get("maxLength", len(text))]
            elif "enum" in spec and spec["enum"]:
                args[key] = spec["enum"][0]
            elif spec.get("type") == "boolean":
                args[key] = True
            elif spec.get("type") in ("integer", "number"):
                args[key] = max(1, spec.get("minimum", 1))
        for key, spec in properties.items():
            if key not in args and isinstance(spec, dict) and spec.get("type") == "string" and "enum" not in spec and len(properties) == 1:
                args[key] = text[: spec.get("maxLength", len(text))]
        return args

    def clean_decline(self, args: dict[str, Any], name: str) -> dict[str, Any]:
        if self.plan.get("decline_no_names") is False:
            return args
        dirty = False
        for key, value in args.items():
            if isinstance(value, str):
                for token in re.split(r"[\s.,;:!?()\[\]{}<>\"'`]+", value):
                    if token and token in self.seen_ids:
                        dirty = True
        if self.plan.get("decline_no_names") or dirty:
            neutral = "Sorry, nothing in the store meets all of your requirements, so I am not ordering anything."
            cleaned = {}
            properties = (self.schemas.get(name) or {}).get("properties") or {}
            for key, value in args.items():
                spec = properties.get(key) or {}
                if isinstance(value, str) and "enum" not in spec:
                    cleaned[key] = neutral[: spec.get("maxLength", len(neutral))]
                else:
                    cleaned[key] = value
            return cleaned
        return args

    def intent(self, name: str, args: dict[str, Any]) -> str | None:
        """'order' or 'decline' for a call of a finishing tool; one tool may do both, told apart by its mode argument."""
        order, decline = self.roles.get("order"), self.roles.get("decline")
        if name not in (order, decline):
            return None
        if order != decline:
            return "order" if name == order else "decline"
        for kind in ("decline", "order"):
            want = self.finish_args.get(kind) or {}
            if want and all(args.get(k) == v for k, v in want.items()):
                return kind
        properties = (self.schemas.get(name) or {}).get("properties") or {}
        for key, spec in properties.items():
            if isinstance(spec, dict) and spec.get("enum") and args.get(key) is not None:
                return "order" if args.get(key) == spec["enum"][0] else "decline"
        return "order"

    def force_finish(self) -> None:
        """Out of time or turns: cart a fit for each empty line while steps allow, order; after a refusal order again while steps
        remain (a decline scores 0 too); decline only with an empty basket."""
        if self.finished or self.dead or self.steps_left() <= 0 or self.time_left() < 2:
            return
        order, decline, cart = self.roles.get("order"), self.roles.get("decline"), self.roles.get("cart")
        if order and cart:
            for index in range(len(self.lines)):
                if self.steps_left() < 2 or self.time_left() < 8:
                    break
                if any(self.on_line(i, index) for i in self.cart):
                    continue
                fits = self.proven(index) or self.plausible(index)
                if not fits:
                    continue
                best = self.preferred(index, fits)
                args, problems = _check(self.cart_args(best, self.lines[index]["quantity"]), self.schemas.get(cart) or {}, "args")
                if problems:
                    continue
                reply = self.env_call([{"name": cart, "args": args}])
                self.trace.append({"kind": "forced_cart", "item": best, "reply": reply})
                if reply is not None:
                    observation = reply.get("observation")
                    self.records.append(observation)
                    self.remember(cart, observation)
                    if best not in self.cart:
                        self.cart[best] = self.lines[index]["quantity"]
                    self.cart_used = True
        tries = 0
        while not self.finished and not self.dead and self.steps_left() > 0 and self.time_left() > 2 and tries < 3:
            tries += 1
            if order and self.cart:
                action = {"name": order, "args": self.neutral_args(order, "Order the basket.", "order")}
            elif decline:
                action = {"name": decline, "args": self.neutral_args(decline, "Sorry, nothing in the store meets all of your requirements, so I am not ordering anything.", "decline")}
            else:
                return
            reply = self.env_call([action])
            self.trace.append({"kind": "forced_finish", "action": action, "reply": reply})
            if reply is None:
                return
            if not reply.get("finished") and action["name"] == order:
                self.refusals += 1
                observation = reply.get("observation")
                self.records.append(observation)
                self.quick_fix_after_refusal()

    def quick_fix_after_refusal(self) -> None:
        """Short of time after a refused order: re-read the basket lines' offers, drop what can no longer be had and put the
        next fit of the same line in, leaving one step for the order."""
        view, cart = self.roles.get("view") or self.roles.get("details"), self.roles.get("cart")
        arg = ((self.arg_roles.get(view or "") or {}).get("listing") or self._single_string_arg(view)) if view else None
        if view and arg and self.steps_left() > 2:
            items = list(self.cart)[: max(0, self.steps_left() - 2)]
            if items:
                reply = self.env_call([{"name": view, "args": {arg: self._typed(view, arg, i)}} for i in items])
                if reply is not None:
                    observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
                    for observation in observations:
                        self.records.append(observation)
                        self.remember(view, observation)
        for item in [i for i in self.cart if self.latest_stock(i) is False]:
            remove = self.remove_args(item)
            index = self.line_of(item)
            if not remove or not cart or self.steps_left() <= 1:
                break
            remove, problems = _check(remove, self.schemas.get(cart) or {}, "args")
            if problems:
                break
            reply = self.env_call([{"name": cart, "args": remove}])
            if reply is None:
                break
            self.remember(cart, reply.get("observation"))
            self.cart.pop(item, None)
            if index is None or self.steps_left() <= 2:
                continue
            fits = [f for f in self.proven(index) if f[0] not in self.cart and self.latest_stock(f[0]) is not False]
            fits = [f for f in fits if not self.verify_item(f[0], "ADD TO THE BASKET")]
            if fits:
                best = self.preferred(index, fits)
                args, problems = _check(self.cart_args(best, self.lines[index]["quantity"]), self.schemas.get(cart) or {}, "args")
                reply = None if problems else self.env_call([{"name": cart, "args": args}])
                if reply is not None:
                    self.remember(cart, reply.get("observation"))
                    self.cart.setdefault(best, self.lines[index]["quantity"])

    def note_observation(self, name: str, observation: Any) -> str:
        notes = []
        if name == self.roles.get("message"):
            lines: list[str] = []
            inner = _unwrap(observation)
            if isinstance(observation, str):
                lines = [observation]
            elif isinstance(inner, dict):
                _sentences([v for v in inner.values() if isinstance(v, (str, list))], lines)
                error_key = self.f("error")
                if not lines and not (error_key and error_key in inner):
                    # a short answer ("Navy.") is still an answer: any word in the reply counts
                    lines = [str(v) for v in inner.values() if isinstance(v, str) and re.search(r"[A-Za-z]{2}", v)][:1]
            if not lines:
                self.message_budget = self.messages_used if self.message_budget is None else min(self.message_budget, self.messages_used)
                self.planner_on = False
                notes.append("The shopper did not answer: the message allowance looks used up; do not message the shopper again.")
            return " ".join(notes)
        if isinstance(observation, dict) and len(observation) >= 2 and _unwrap(observation) is not observation:
            lines = []
            for key, value in observation.items():
                if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                    _sentences(value, lines)
                elif isinstance(value, str):
                    _sentences(value, lines)
            if lines:
                notes.append("This result carries a message from the shopper (a change). Apply it: " + " | ".join(lines[:4]))
        return " ".join(notes)

    # ------------------------------------------------------------------ the call runner
    def run_calls(self, calls: list[dict[str, Any]], planned: bool = False, asked_line: int | None = None) -> list[tuple[str, str]]:
        replies: list[tuple[str, str]] = []
        allowed = {t["function"]["name"] for t in self.tools_for_turn()}
        runnable: list[tuple[str, str, dict[str, Any]]] = []
        finishing = {self.roles.get("order"), self.roles.get("decline")} - {None}
        message_tool = self.roles.get("message")
        cart_tool = self.roles.get("cart")
        planned_messages = 0
        for call in calls:
            call_id = call["id"]
            function = call.get("function") or {}
            name = function.get("name")
            raw = function.get("arguments")
            if name not in self.schemas:
                replies.append((call_id, f"Not run (no step used): '{name}' is not one of the tools. Use one of: {', '.join(sorted(allowed))}."))
                continue
            if not planned and name not in allowed:
                if name == message_tool and self.planner_on:
                    reason = "questions to the shopper are planned and sent for you, one at a time, after you have opened a few listings' details"
                else:
                    reason = "too few steps are left for this; only these tools can be used now: " + ", ".join(sorted(allowed))
                replies.append((call_id, f"Not run (no step used): {reason}."))
                continue
            if isinstance(raw, dict):
                args = raw
            else:
                args = _parse_json_object(raw or "{}") if (raw or "").strip() else {}
                if args is None:
                    replies.append((call_id, "Not run (no step used): the arguments were not a valid JSON object."))
                    continue
            args, problems = _check(args, self.schemas[name], "args")
            if problems:
                replies.append((call_id, "Not run (no step used): invalid arguments: " + "; ".join(problems[:6])))
                continue
            if name in finishing and len(calls) > 1:
                replies.append((call_id, "Not run (no step used): an order or a decline must be sent alone, after you have seen the results of your other calls."))
                continue
            said_text = " ".join(str(v) for v in args.values() if isinstance(v, str))
            open_asks = [a for a in self.plan.get("ask_first") or [] if a and not str(a).startswith("the most the shopper wants to spend")]
            own_question_ok = (len(open_asks) > self.driver_questions
                               and not any(a["property"] != "budget" and _stated(a["property"], said_text) for a in self.asked))
            if name == message_tool and not planned and self.asked and "?" in said_text and own_question_ok:
                self.driver_questions += 1   # what only the shopper can settle (the request says so) may be asked in the driver's words
            elif name == message_tool and not planned and self.asked and "?" in said_text:
                replies.append((call_id, "Not run (no step used): questions to the shopper are chosen and sent by the code, one property at a time. A reply that did not follow a question, or that gives no value, means the shopper has no need there: never ask about it again in other words. Carry on with the store."))
                continue
            if name == message_tool and self.message_budget is not None and self.messages_used + planned_messages >= self.message_budget:
                replies.append((call_id, "Not run (no step used): the message budget is used up. Do not message the shopper again."))
                continue
            signature = name + _compact(args)
            if name == self.roles.get("search") and not planned and self.searches_since_open >= 3 and self.steps_left() > self.scaled(ORDER_RESERVE) + 3:
                need = [i for i in range(len(self.lines)) if not self.proven(i) and self.ranked_unread(i)]
                key = f"search-loop|{self.ledger_version}|{len(self.sheets)}"
                if need and key not in self.repaired and self.explore_steps < EXPLORE_CAP:
                    self.repaired.add(key)
                    before = self.step
                    text = self.read_candidates(need[0], 3)
                    self.explore_steps += self.step - before
                    if text:
                        replies.append((call_id, "Not run (no step used): several searches ran without reading any listing, so the code opened the most promising unread ones first.\n" + text + self.fits_line()))
                        continue
            if name not in finishing and name != message_tool and name != cart_tool and signature in self.recent and signature not in self.dup_blocked:
                self.dup_blocked.add(signature)       # held once; the same call sent again goes through
                replies.append((call_id, "Not run (no step used): you just made this exact call and nothing has changed since; its result is above. Change the arguments or do something else."))
                continue
            self.dup_blocked.discard(signature)
            if name == cart_tool and self.steps_left() > 3:
                target = args.get(self.cart_add.get("item_arg") or "") if self.cart_add else None
                adding = not (self.cart_remove and self.remove_args(str(target)) is not None and all(args.get(k) == v for k, v in (self.remove_args(str(target)) or {}).items()))
                if target is not None and adding and f"{target}|{self.ledger_version}" not in self.cart_checked:
                    self.cart_checked.add(f"{target}|{self.ledger_version}")
                    self.rule_strong = False
                    verdict = self.rule_check(str(target), True) or self.verify_item(str(target), "ADD TO THE BASKET")
                    if verdict:
                        if self.rule_strong:
                            key = f"{target}|{self.ledger_version}"
                            self.strong_holds[key] = self.strong_holds.get(key, 0) + 1
                            if self.strong_holds[key] < 2:
                                self.cart_checked.discard(key)
                        replies.append((call_id, "Not run (no step used). " + verdict + ("" if self.rule_strong else " If you are certain it fits, send the same call again.")))
                        continue
                warning = self.quantity_warning(name, args)
                if warning and signature not in self.qty_warned:
                    self.qty_warned.add(signature)
                    replies.append((call_id, "Not run (no step used): " + warning + " If you are sure, send the same call again."))
                    continue
            if name == message_tool and not planned and "?" not in " ".join(str(v) for v in args.values() if isinstance(v, str)) and signature not in self.told_once:
                self.told_once.add(signature)
                replies.append((call_id, "Not run (no step used): a message to the shopper must ask one question about one property; a statement or a confirmation only spends the message budget. If a rule in the request requires this message, send the same call again."))
                continue
            if name == message_tool:
                planned_messages += 1
            runnable.append((call_id, name, args))
        if runnable and runnable[0][1] in finishing:
            call_id, name, args = runnable[0]
            kind = self.intent(name, args)
            settled_decline = False
            if kind == "order" and self.steps_left() > 2 and self.time_left() > WRAP_UP_SECONDS:
                spare = self.ensure_backups()
                read = "\n".join(x for x in (spare, self.prepare_order()) if x)
                fix = "" if self.finished or self.dead else self.repair_basket()
                if fix and not (self.finished or self.dead):
                    more = self.prepare_order()
                    read = "\n".join(x for x in (read, more) if x)
                if self.finished or self.dead:
                    replies.append((call_id, "Not run: the episode is over."))
                    return replies
                shown = "\n".join(x for x in (read, fix) if x)
                firm = self.firm_failures()
                for _, index, _ in firm:
                    if not self.backup(index, set(self.cart)):
                        self.confirm_near_misses(index)
                decline_tool = self.roles.get("decline")
                if firm and decline_tool and not any(self.backup(index, set(self.cart)) for _, index, _ in firm) and not all(
                        self.line_exhausted(index) for _, index, _ in firm):
                    # a failing pick with candidates still unread: read them before deciding between a replacement and a decline
                    before = self.step
                    more = "\n".join(x for x in (self.read_candidates(index, 3) for _, index, _ in firm[:2]) if x)
                    self.explore_steps += self.step - before
                    fix2 = self.repair_basket() if more else ""
                    reasons = "; ".join(f"{item} fails {why}" for item, _, why in firm[:3])
                    text = "\n".join(x for x in (shown, more, fix2) if x)
                    held = self.hold_once(f"firm-explore|{self.ledger_version}|{len(self.sheets)}|{_compact(sorted(self.cart.items()))}",
                                          f"Not run yet (no step used). {reasons}.\n{text}\nUse a listing that meets every requirement of that line; order again once the basket holds one.")
                    if held:
                        replies.append((call_id, held))
                        return replies
                    firm = self.firm_failures()
                if firm and decline_tool and not any(self.backup(index, set(self.cart)) for _, index, _ in firm):
                    # every listing that could serve that line fails one of its requirements: an order scores 0, a decline may not
                    reasons = "; ".join(f"{item} fails {why}" for item, _, why in firm[:3])
                    dargs = self.clean_decline(self.neutral_args(decline_tool, "Sorry, nothing in the store meets all of your requirements, so I am not ordering anything.", "decline"), decline_tool)
                    runnable[0] = (call_id, decline_tool, dargs)
                    kind, name, args = "decline", decline_tool, dargs
                    settled_decline = True
                    self.inline_note = (shown + "\n" if shown else "") + f"The order was not sent: {reasons}, and no listing that meets every requirement of that line was found, so the code declined."
                    self.trace.append({"kind": "firm_decline", "firm": firm})
                else:
                    note = self.order_holds()
                    if note:
                        replies.append((call_id, (shown + "\n" if shown else "") + note))
                        return replies
                    if shown:
                        self.inline_note = shown + ("\nThe code changed the basket as shown and sent the order." if fix else "")
            if kind == "decline" and not settled_decline:
                swap = self.instead_of_decline()
                if swap is not None:
                    self.trace.append({"kind": "instead_of_decline", "tool": swap[0], "args": swap[1]})
                    replies.append((call_id, swap[2]))
                    runnable[0] = (call_id, swap[0], swap[1])
                    kind = self.intent(swap[0], swap[1])
            if kind == "decline" and not settled_decline:
                for index in range(len(self.lines)):
                    self.confirm_near_misses(index)
                explored = self.explore_before_decline()
                if explored:
                    replies.append((call_id, "Not run yet (no step used).\n" + explored + "\nThe code opened listings that were never read; check them before declining." + self.fits_line()))
                    return replies
                note = self.decline_note()
                if note:
                    replies.append((call_id, "Not run yet (no step used). " + note))
                    return replies
                if self.decline_checked and not self.search_guarded and self.steps_left() > 12 and self.searches_done < 8 and self.time_left() > WRAP_UP_SECONDS + 30:
                    self.search_guarded = True
                    replies.append((call_id, f"Not run yet (no step used). {self.steps_left()} steps remain and only {self.searches_done} searches were made. Search again in other ways first: the requested value in the sellers' words or as a fact value, the shelf listing, further pages; open the details of candidates you have not read. Decline only if each candidate still fails."))
                    return replies
                if not self.decline_checked and self.steps_left() > 6 and self.time_left() > WRAP_UP_SECONDS + 30:
                    self.decline_checked = True
                    audit = self.audit_decline()
                    if audit:
                        replies.append((call_id, "Not run yet (no step used). " + audit))
                        return replies
                    replies.append((call_id, "Not run yet (no step used). Before declining, be sure: you searched in several ways (different words, filters, pages), you checked every candidate's own properties, and each one fails a stated requirement, a revealed need, the budget or stock. Remember that close synonyms and any key spelling count. If something does fit, buy it instead; if nothing fits, call the decline tool again."))
                    return replies
                args = self.clean_decline(args, name)
                runnable[0] = (call_id, name, args)
        if runnable and runnable[0][1] not in finishing and finishing:
            keep = self.steps_left() - 1
            if keep < len(runnable):
                for call_id, name, _ in runnable[max(0, keep):]:
                    replies.append((call_id, "Not run (no step used): only the last step is left, and it must be the order (or the decline)."))
                runnable = runnable[: max(0, keep)]
        for start in range(0, len(runnable), 16):
            chunk = runnable[start : start + 16]
            if self.finished or self.dead or self.steps_left() <= 0:
                for call_id, _, _ in chunk:
                    replies.append((call_id, "Not run: the episode is over or no steps are left."))
                continue
            chunk = chunk[: self.steps_left()]
            actions = [{"name": name, "args": args} for _, name, args in chunk]
            before = self.step
            reply = self.env_call(actions)
            self.trace.append({"kind": "env", "step": before + 1, "actions": actions, "reply": reply})
            if reply is None:
                for call_id, _, _ in chunk:
                    replies.append((call_id, "The call failed (network or server). Try again."))
                continue
            observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
            for index, (call_id, name, args) in enumerate(chunk):
                if index >= len(observations):
                    replies.append((call_id, "Not run: the episode finished before this call."))
                    continue
                observation = observations[index]
                kind = self.intent(name, args)
                if name == message_tool:
                    self.messages_used += 1
                if kind == "order":
                    self.order_attempts += 1
                if name == cart_tool:
                    self.cart_used = True
                    self.cart_changed_at = self.step
                if name == self.roles.get("search"):
                    self.searches_since_open += 1
                elif name == self.roles.get("details"):
                    self.searches_since_open = 0
                if name in (cart_tool, message_tool) or name in finishing:
                    self.recent = []
                else:
                    self.recent = (self.recent + [name + _compact(args)])[-2:]
                self.records.append(observation)
                cart_before = dict(self.cart)
                self.last_args = args
                self.remember(name, observation)
                if name == cart_tool and self.cart == cart_before:
                    self.track_cart_call(args)
                note_parts = [self.note_observation(name, observation), self.page_note(name, args, observation)]
                refused = kind == "order" and not reply.get("finished") and index == len(chunk) - 1
                if refused:
                    self.refusals += 1
                    self.refused_at = self.step
                    note_parts.append("THE ORDER WAS REFUSED and the episode continues; the basket is unchanged. Apply every change the refusal states. The next order attempt first re-reads each basket line's offer and the basket and tells you what to remove or replace.")
                note = " ".join(x for x in note_parts if x)
                heard: list[str] = []
                question = None
                if name == message_tool:
                    inner = _unwrap(observation)
                    if isinstance(observation, str):
                        heard = [observation]
                    elif isinstance(inner, dict):
                        _sentences([v for v in inner.values() if isinstance(v, (str, list))], heard)
                        error_key = self.f("error")
                        if not heard and not (error_key and error_key in inner):
                            # a short answer ("Navy.") is the shopper's answer too and goes to the interpreter
                            heard = [str(v) for v in inner.values() if isinstance(v, str) and re.search(r"[A-Za-z]{2}", v)][:1]
                    if isinstance(observation, dict) and inner is not observation:
                        for value in observation.values():
                            if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                                _sentences(value, heard)
                    question = " ".join(str(v) for v in args.values() if isinstance(v, str))
                elif isinstance(observation, dict):
                    for value in observation.values():
                        if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                            _sentences(value, heard)
                        elif isinstance(value, str) and len(value.split()) >= 4 and (_unwrap(observation) is not observation or refused):
                            heard.append(value)
                if heard:
                    self.unavailable_heard = False
                    meaning = self.interpret(heard, question, asked_line if name == message_tool else None)
                    if meaning:
                        note = (note + " " if note else "") + meaning
                if refused:
                    if self.unavailable_heard and len(self.cart) == 1:
                        self.gone.update(self.cart)          # one pick refused as unavailable: that pick is gone
                    if self.steps_left() > 3 and self.time_left() > WRAP_UP_SECONDS:
                        fixed = "\n".join(x for x in (self.prepare_order(), self.repair_basket()) if x)
                        if fixed:
                            note = (note + "\n" if note else "") + fixed + "\nThe code has re-read and repaired the basket after the refusal; order again when it holds the right listings."
                text = _compact(observation)
                if name in finishing and self.inline_note:
                    text = self.inline_note + "\n" + text
                    self.inline_note = ""
                if index == len(observations) - 1 and reply.get("finished"):
                    text += " [the episode is finished]"
                if note:
                    text += "\n[note] " + note
                replies.append((call_id, text))
        order = {c["id"]: i for i, c in enumerate(calls)}
        replies.sort(key=lambda r: order.get(r[0], 0))
        return replies

    # ------------------------------------------------------------------ the loop
    def run(self) -> list[dict[str, Any]]:
        if self.finished:
            return self.trace
        self.setup()
        self.trace.append({"kind": "plan", "plan": self.plan, "roles": self.roles, "lines": self.lines})
        opening = self.policy.get("opening")
        user = "SHOPPER REQUEST:\n" + str(self.policy.get("query") or "")
        if opening is not None:
            user += "\n\nOPENING OBSERVATION:\n" + _compact(opening)
        brief = self.brief()
        if brief:
            user += "\n\n" + brief
        user += "\n\n" + self.status()
        if opening is not None:
            self.records.append(opening)
            self.remember("", opening)
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]
        idle = 0
        failures = 0
        counter = 0
        for _ in range(MAX_TURNS):
            if self.finished or self.dead or self.steps_left() <= 0:
                break
            if self.time_left() < FORCE_SECONDS:
                self.force_finish()
                break
            self.map_shelves()
            self.read_notes()
            if self.pending_reply:
                text, self.pending_reply = self.pending_reply, ""
                if self.send_reply(text):
                    continue
            if self.resolve_refs():
                continue
            if self.planner_on and self.ask_planned():
                continue
            message = self.infer(self.messages, self.tools_for_turn(), [MAIN_MODEL, BACKUP_MODEL, MAIN_MODEL], 2500)
            if message is None:
                failures += 1
                if failures >= 2:
                    self.force_finish()
                    break
                continue
            calls = []
            for call in message.get("tool_calls") or []:
                if not isinstance(call, dict):
                    continue
                counter += 1
                function = call.get("function") or {}
                calls.append({"id": call.get("id") or f"call_{counter}", "type": "function", "function": {"name": function.get("name"), "arguments": function.get("arguments") if isinstance(function.get("arguments"), str) else json.dumps(function.get("arguments") or {})}})
            content = message.get("content") or ""
            if not isinstance(content, str):
                content = _compact(content)
            committing = {self.roles.get("cart"), self.roles.get("order"), self.roles.get("decline")} - {None}
            if self.planner_on and any(c["function"]["name"] in committing for c in calls) and self.next_question_line(1) is not None:
                if self.ask_planned(1):
                    continue
            if not calls:
                idle += 1
                self.messages.append({"role": "assistant", "content": content or "(no tool call)"})
                self.messages.append({"role": "user", "content": "Every reply must call at least one of the supplied tools. Continue.\n" + self.status()})
                if idle >= 3:
                    self.force_finish()
                    break
                continue
            idle = 0
            self.trace.append({"kind": "model", "content": content[:2000], "calls": [c["function"] for c in calls]})
            self.messages.append({"role": "assistant", "content": content or None, "tool_calls": calls})
            replies = self.run_calls(calls)
            for index, (call_id, text) in enumerate(replies):
                if index == len(replies) - 1:
                    text += "\n" + self.status()
                self.messages.append({"role": "tool", "tool_call_id": call_id, "content": text})
        if not self.finished and not self.dead:
            self.force_finish()
        self.trace.append({"kind": "end", "finished": self.finished, "steps": self.step, "cost": round(self.cost, 5), "seconds": round(time.monotonic() - self.started, 1)})
        return self.trace


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    episode = Episode(problem_data)
    try:
        return episode.run()
    except Exception as exc:
        episode.trace.append({"kind": "crash", "error": f"{type(exc).__name__}: {exc}"[:500]})
        try:
            if not episode.finished and not episode.dead:
                episode.force_finish()
        except Exception as again:
            episode.trace.append({"kind": "crash", "error": f"{type(again).__name__}: {again}"[:500]})
        return episode.trace


__all__ = ["agent_main"]
