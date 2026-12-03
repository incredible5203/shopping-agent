"""World shopper: one visit, tools taken from the policy view, one shop call at a time.

A model chooses the tool calls. The visit keeps the episode inside the step budget and the
clock, reads the request once, checks arguments against each tool schema, and finishes on its
own when steps or time are about to run out.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

EPISODE_BUDGET_S = 265
WRAP_AT = 70.0
LAST_WINDOW = 28.0
OBS_CAP = 16000
ROUND_CAP = 80

LOOP_MODEL = "anthropic/claude-haiku-5.5"
BACKUP_MODEL = "openai/gpt-6-luna"
READER_MODEL = "anthropic/claude-sonnet-5.5"
JUDGE_MODEL = "anthropic/claude-sonnet-5.5"
QUICK_MODEL = "anthropic/claude-haiku-5.5"

EMPTY_NOTE = "Nothing available meets every condition you set, so I will not buy anything."
ORDER_NOTE = "Please check out whatever is in the basket."

_IDENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\-:.]{3,63}$")
_WORD = re.compile(r"[a-z0-9]{2,}")
_TOKEN = re.compile(r"[\s.,;:!?()\[\]{}<>\"'`]+")

_model = ProxyClient(timeout=30, max_retries=1, retry_delay=1)
_shop = ProxyClient(timeout=30, max_retries=2, retry_delay=1)

SHOP_GUIDE = """Tools are the only way you act. You serve one buyer in a single store session. The session is fully successful only when the ending is right in every part. Any miss scores nothing. Right means all of these together: the row you check out meets every must the buyer wrote, every must they disclose after a question, and every change they send later; the unit count and the spend cap both hold; if they asked for the lowest price, or for the extreme of a named measure, that extreme is what you check out; and every method instruction is carried out. If no row can meet the full set, stop without a checkout, in the form the request itself describes.

Steps
A tool call spends one step even when it fails or is rejected. Thinking is free. The step count is a hard cap.
Independent calls may be grouped and they run in the order listed. A checkout, and a stop with no checkout, each go alone.
Names of tools, arguments, and result fields change from store to store. Follow each description and each JSON schema. From the earliest results, learn which tool shows price, which shows whether a row is on hand, and which shows the full field record.
Identify the aisle label this store uses for the product kind the buyer wants. When labels are similar, choose the one that fits the request wording taken as a whole, and both search and checkout stay inside it. Phrasing like "A or B" fits a label such as "A & B", not a narrower label that names only B.

Searching
Query with the words of a required value, not with the field's name. Field names are often not indexed, so a value plus a product word finds rows that a "field: value" phrase misses. Lead with the value words and keep the query short. Two words is the safe length: many stores keep only the opening two or three words, and they drop single-letter tokens and numbers written with a decimal point or a slash. Zero rows does not prove the value is absent. Try the value by itself, a different spelling, or a synonym, then read what comes back.
A query for a required value also returns rows whose displayed name never says that value, because the hit can sit in the detail record. Open those rows when they are in the requested aisle and under the spend cap, in the shown order, several together, before you try other words.
Search is partial. You may see a slice, rows may be sorted by identifier instead of by relevance or by price, every token may be required, and a filter may work in only one mode. Compare the reported total with the rows you can reach. Narrow the query, add an aisle or a price filter, or open another page, until the relevant set has been seen.

Musts the buyer did not write
Some musts are withheld until a message names that field. Naming several fields in one message can yield no real answer, so each message names a single field, in a short friendly question. One or two sample values are acceptable. Do not give commands. Do not mention menus, aisle names, ranks, or rules. Do not ask two things.
"No preference", "do not mind", or "anything is fine" leaves that field open. A stated preference or a numeric bound becomes a firm must immediately, in the buyer's words.
Prepared questions are sent for you after detail records of three or four rows of the requested kind are open. Early on, open rows returned by a lookup of the stated values, rather than random aisle rows. Answers then appear in the thread with their meaning. Treat each disclosed must as firm. Re-check rows already open, since one may already qualify, then search the revealed value first, together with the product word.
If you choose the question: open two or three detail records, then ask what the story implies (who it is for, the look it needs, the setting, or the way it gets used), then ask about fields the rows carry that differ across candidates. Never ask a field the request already settles. Never exceed the message allowance.

Method
Instructions about how to work score like musts: how many rows to inspect or compare, what to verify, what to tell the buyer, what a remark must say, how to stop with no checkout. Carry each one out literally. If they say to inspect or open N rows, that means N rows which already pass every must, each one opened through the details tool.
If the buyer asks you something, such as confirming a change, answer while messages remain. The change itself binds either way.
A wish (ideally, nice to have, if possible) is not a must. Use it only to break a tie among rows that already qualify, never when a cheapest ranking is in force.
If only the buyer can supply a fact (no spend cap was given, or two wishes may conflict and they must say which wins), ask before choosing.
A fact no row could store, such as arrival time, shipping speed, or who sells it, is ignored. It never knocks a row out and never grounds a no-checkout stop.

Updates while you work
The buyer may move the spend cap up or down, drop a must, replace one, add one, raise a price, or report a sell-out. One line can carry several updates. They may sit inside any tool result, often as an extra field of sentences, or ride along with a checkout attempt. Apply each update at once. Re-check the choice and the backups. If a lowest-price or best-measure rule is active, choose again on the new set.
A checkout can be turned down. The result then has a refusal field even when the inner payload looks acceptable. The session goes on and the basket stays untouched. Parse the refusal and apply each update inside it, remove rows that no longer qualify, add the next verified row, re-read availability and price, and try again.
Rows can also disappear or change price without warning. Re-read availability and price immediately before every checkout. If current price times the unit count is over the current spend cap, that row no longer qualifies.

How a row passes
Pass a must only when the row's own field for it shows the value. Labels differ (prefixes, underscores, dots, or spaces) and one attribute may be stored under several labels. Any name that refers to the attribute counts. Compare by meaning. One entry of a comma list, a slash list, or a list joined by "and" is enough. Singular matches plural. Near synonyms match. A tint of a named color is still that color. Case is ignored. A token that only shares a prefix does not match. A wider class does not match a narrower one, and a narrower class does not match a wider one. An ungendered value does not stand in for a stated audience. If the store lists more than one different value on that field, only the named value counts, not a nearby one. A tint of the named color still counts.
The row name or its blurb counts only if the row has no field for that must. If the field says something else, the row fails even when the name mentions the value.
A value on a different attribute does not count. If the row lacks a field in the must's own name, a field that names the same part in other words does count, and so does a field of the same kind on a main part (another material field for a material must, a fit field for a fit must).
Compare numbers after converting units. A bound includes its edge value. A range passes only when the entire range respects the bound.
Honour exclusions and closed sets. A field that includes a permitted value beside others still matches, unless a different listed value is excluded.
The aisle label alone decides product kind. Do not require some field to repeat the aisle name. Do not reject a row in the right aisle because the name sounds like an accessory, a holder, a multipack, or a sale offer. The row must be the requested kind. When rows carry aisle labels, the label must match the request wording as a whole. The row must be on hand when the request wants available goods. Price times units must stay within the spend cap, and equality is allowed.
Several options on one field, including the wanted one, are a match rather than a clash. A clash exists only when the row's own fields for that attribute disagree, for example maple on one and walnut on another. That row fails the must at any price. Placeholder text such as default, other, or n/a does not count as a clash. With no lowest-price rule and no best-measure rule, prefer a row whose own field states each wanted value over a row that shows the value only in the name or blurb.

Lowest price, or best on a measure
When the request wants the lowest price, check out the cheapest row among all rows that meet every must. One qualifying row is not enough. If a tool can filter by price, lower that filter until the page includes every row still in range. Follow a value lookup through its final page, because hits that live only in the detail record tend to arrive late. Order the rows you can see from low price to high on your own, then test in that order. The first full pass, after every cheaper candidate was tested and rejected, settles the choice. Keep later passes as backups.
When the request wants the extreme of a measure (highest, longest, largest, most, and similar), compare every qualifying row on that measure and take the winner. A row that omits the measure cannot win.

Finish
Keep verified rows in rank order and keep at least one backup, because the first choice may be gone at checkout.
Before each checkout the basket holds one line only: the chosen row, at the required unit count, and nothing else. Availability and price were read again after the last basket edit, and the row is on hand and inside the spend cap.
Stop with no checkout only after a broad search found nothing that meets every must. Obey the request's own procedure for that stop. If alternatives must not be suggested, the note must not identify, depict, or gesture toward any row. No identifiers, no names, no prices.
Send the first checkout while seven or more steps are still left, so a refusal can be repaired. At seven steps left, only basket edits, availability reads, and ending tools remain. Decide once. Do not trade rows in and out of the basket. Each edit spends a step.
Every reply includes a tool call. Keep the text short: current musts, verified rows with price and availability, and the next step."""

REQUEST_CARD = """The buyer's request and the store's tools are below. Return one compact JSON object and no surrounding text. Keys:

"goods": product kind, using the request's own words.
"units": how many units of one row to buy, an integer. Use 1 unless the request clearly says to buy several units of that same item. Headcount, visitors, chairs, rooms, or household size are not a unit count. A pair or a set sold as one item is 1.
"musts": one string per firm must the request treats as firm about the item, written "field => rule" with the buyer's exact value, bound, exclusion, or allowed set. Leave out price, availability, quantity, spend caps, and mere wishes. Do not copy the product kind or the aisle into a must. Words that sit inside the aisle name, such as a season, an event, or an audience, are already handled by the aisle. Only attributes a product row can store belong here. Facts a row cannot store go under "uncheckable".
"uncheckable": conditions no row could display, such as when it arrives, shipping, the seller, returns, or service. They never select the row. Empty list if none.
"story_props": at most four field names the story suggests without giving a value, strongest first, named the way a catalog would label them. Read the situation: a place it must fit suggests a dimension; something it must work with or match suggests a type or a standard; who it is for, and the look others will notice, suggests appearance (color, pattern, collar, style); how it should feel or last suggests material or build. Skip fields already fixed in musts, and skip the measure used by a cheapest or best ranking. A generic field (size, color, fit, material) belongs here only if a particular scene requires it. Empty if the story suggests nothing.
"ceiling": maximum total as a number in the request's own unit. Forty dollars means 40 with money_unit "dollars". Do not rescale. Null if no cap is stated.
"money_unit": the price unit written in the request, or null.
"stock_required": true only when the request limits you to rows that are actually available.
"ranking": "cheapest" only if the request directly wants the lowest-priced qualifying row. A cap, or a remark about saving money, is not that request. "best" only if the request directly wants the best on some measure. Otherwise "none".
"rank_measure": for "best", the measure. Otherwise "".
"note_limit": integer count of messages allowed, or null if unstated.
"move_limit": integer count of steps allowed, or null if unstated.
"standing_orders": method instructions, quoted verbatim. Include how many rows to inspect, what to verify or report, how to stop without buying, what is forbidden, and what a note must contain. Plans the buyer says they will handle themselves are story, not instructions.
"preferences": likes that are not strict, including if possible, would be nice, ideally, and preferably. Keep them out of musts.
"learn_before": facts only the buyer can give, to be asked before a choice. Include the spend cap when none was stated. If two wishes may not both be possible and the buyer must pick, put both wishes in preferences (not musts) and record the choice here. Include anything the request says to confirm with the buyer. Empty if nothing.
Every sentence lands in a must, the ranking, a preference, a standing order, a cap, a story field, or plain story. If a sentence might be an instruction, store it in standing_orders.
"forbid_names": true if a no-purchase ending must not offer, name, or suggest other products; false if the request asks you to name one; null if the request never says.
"tool_jobs": copy each tool name from the list, or null, for "find", "inspect", "glance", "tell", "basket", "basket_look", "purchase", and "walkaway". tell messages the buyer. basket adds or removes. purchase checks out. walkaway stops with no purchase. inspect opens the full record. glance is a lighter look. basket_look reads the basket. find searches.
"walk_mode": when purchase and walkaway name one tool, {"argument": that parameter, "value": the enum member that stops without buying}. Otherwise null.
"""

SPEECH_CARD = """Interpret the buyer's newest line. Return a single JSON object, with no extra text.
"gist": one short sentence of the meaning.
"fresh_musts": new firm product musts, each "field => rule", using the exact value, bound, exclusion, or allowed set they gave.
"indifferent": fields they said do not matter.
"released": earlier musts they gave up.
"ceiling_now": the replacement spend cap as a number, or null.
"gone": true when they say a row can no longer be purchased (sold out, gone, unavailable, or a disabled control). Otherwise false.
"musts_now": every firm product must after the original request, earlier lines, and this line, each "field => rule". Keep prior musts unless this line drops or replaces them. On a replacement keep only the new value. Add every newly disclosed must. Omit price, availability, quantity, and the aisle.
"answer_back": if they asked a question or asked for confirmation, a short plain reply that answers and states the change, for example by restating the new value. Otherwise "".
Report every change in the line. A replacement releases the old must and adds the new one. If they choose which of two wishes matters, that wish is a fresh must. A spend figure they name is ceiling_now. A mere wish is not a fresh must. Take informal or indirect wording that names a value as a firm want. Treat a value as forbidden only when they explicitly tell you to stay away from it. A number tied to a comparison (under, over, at least, at most, or no more than) is a bound and keeps its unit. Any newly named spend figure overwrites the previous cap, upward or downward, even when they call it good news. If they only say anything works, that they have no preference, or that they do not mind, put the field that was asked about into indifferent. That reply does not drop a must from the request and does not drop the measure used for ranking."""

_JUDGE_RULES = """Reading rules for the records below:
- Pass a must only from the row's own field. Field names may use prefixes, underscores, dots, or spaces, and one attribute may have several names. Any name that means that attribute counts. One item inside a comma list, a slash list, or an "and" list is enough. Singular and plural match. Near synonyms match. A tint of a named color is that color. Ignore case. A shared prefix is not a match. A wider class is not a narrower one. An ungendered value does not replace a stated audience. If more than one different value exists for the field, only the named value counts, not a nearby one. A tint of that color still counts.
- Use the row name or blurb only when no field exists for that must. If the field disagrees, the row fails even if the name mentions the value.
- A value on some other attribute does not count. Lacking a field in the must's own name, accept a field that names the same part in different words, and a same-kind field on a main part (another material field for a material must, a fit field for a fit must).
- Convert units before comparing numbers. Bounds include the edge. A range passes only if the whole range does.
- Two of the row's own fields for one attribute, stating incompatible values, fail that must. A single field listing several values is not a clash. Placeholder text (n/a, other, or default) does not count as a clash.
- Honour exclusions and closed sets. Including a permitted value beside others still matches unless a different value is excluded.
- Ignore facts no row could store, such as arrival time, shipping, or the seller. Never fail a row for those.
- The aisle or category label decides product kind, and it must match the request wording as a whole rather than a narrower neighbour. Do not fail a row in the right aisle because the name describes something else, and do not demand that a field repeat the aisle word.
- Price times the unit count must sit within the spend cap, equality included. Compare price numbers directly. They share the cap's unit unless a record states a different unit. Shown as unavailable means a fail.
- A wish (ideally, nice to have) is not a must.
- If records disagree, for example on price or availability, trust the newest one.
"""

BUY_CHECK = """Final check before a row is put in the basket or checked out. Success requires the row to meet every must below. Use only the records shown.
""" + _JUDGE_RULES + """Set ok to false only when a must is clearly failed, or when no record addresses it at all. Do not fail a row merely because availability or price was not shown.
Return a single JSON object, with no extra text: {"sku": the row id, "ok": true or false, "gaps": [short strings naming each must that failed or never appeared]}.
"""

ASK_CARD = """Pick questions for the buyer. Some musts are hidden: each is the value of one field, and the buyer reveals it only after a message names that field. Naming several fields can get no answer. A field they have no opinion on draws a short "either is fine". Few messages are allowed, so the field choice matters. Choose up to <<SLOTS>> different fields, best first.
0. Start with anything listed as MUST ASK THE BUYER that has not been asked. Ask it plainly. For the spend cap, ask the highest total they will pay. When two wishes compete, mention both values together with their fields, for example "If one row cannot have both, do you want the <value> <field> or the <value> <field>?".
1. Next, the field the story clearly points at. A fit or a place to stand suggests a dimension. Something it must pair with, sit inside, or correspond to suggests a type or a standard. Who it is for, and the look others notice, suggests appearance (style, neckline, collar, pattern, color). Feel, sound, or durability suggests material or build. Among field names the rows below actually carry, pick the best fit. A first guess from the story is given below. Trust it only when the story describes a specific scene that limits that field. A broad guess such as color or size weighs less than a field most rows carry with many different values.
2. After that, prefer the field most rows carry, with the most distinct values, that changes how the item appears or functions: a type, a configuration, a material, a dimension, or a variant. Skip logistics such as delivery, years, warranty, pack size, and condition. Skip quantity, budget, and intended use. Size, color, or fit is a poor pick unless the story indicates it.
Use answers already received. "Either is fine" means the field is open, so move on, often to a close sibling of a story field. If they ask for one question at a time, the previous message named several of their fields, so ask again about only the single most likely one. A stated preference means one must was found, so look for a different second one.
Never pick a field the request already settles, including stated musts, the measure a cheapest or best ranking uses, price, availability, or quantity. Do not repeat an answered field. Do not ask two questions about nearly the same field. Avoid fields no row carries. Each question is one short plain sentence using the field name from the rows, with one or two example values if useful. No commands, no lists, no second question.
Return a single JSON object, with no extra text: {"asks": [{"facet": "...", "wording": "..."}]}.
"""

EMPTY_CHECK = """The assistant is about to say that no row qualifies. Judge the records with the rules below.
""" + _JUDGE_RULES + """Return a single JSON object, with no extra text: {"maybe_ok": [ids whose opened records meet every must, strongest first, at most 5], "still_closed": [ids from the unopened rows that might meet every must: right aisle, inside the spend cap, not shown unavailable, and their own text does not already contradict a must. Search can hit values inside a detail record, so a hit on a required value may still pass when the displayed name never mentions it. Prefer those rows, in the order shown. At most 5], "why": "one sentence"}.
"""

RANK_CHECK = """The assistant is about to check out the row below as the <<RANK>> row that meets every must. Look for a better row that was missed.
1. From the opened records, list rows that beat the chosen row on that ranking and meet every must.
""" + _JUDGE_RULES + """2. From the unopened rows, list ones that could beat the chosen row: right aisle, not shown unavailable, better on the ranking, and their own text does not already contradict a must. Search hits values inside detail records, so a hit on a required value ranks first even if the displayed name never mentions it. Put those ahead of the others, low price before high price. The aisle label decides product kind even if the name sounds like something else, so do not drop a row of the requested aisle for that reason.
Return a single JSON object, with no extra text: {"opened_better": [ids from part 1, strongest first, at most 3], "closed_better": [ids from part 2, strongest first, at most 5], "why": "one sentence"}.
"""

def _pack(value: Any) -> str:
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        text = str(value)
    if len(text) > OBS_CAP:
        return text[:OBS_CAP] + "...(cut)"
    return text


def _clip(value: Any, limit: int, depth: int = 0) -> Any:
    if depth > 8:
        return None
    kind = type(value)
    if kind is str:
        return value if len(value) <= limit else value[:limit] + "..."
    if kind is dict:
        return {key: _clip(item, limit, depth + 1) for key, item in value.items()}
    if kind is list:
        return [_clip(item, limit, depth + 1) for item in value]
    return value


def _unwrap_fence(text: str) -> str:
    if not text.startswith("```"):
        return text
    text = re.sub(r"^```[A-Za-z]*", "", text).strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return text


def _load_dict(text: str) -> tuple[bool, dict | None]:
    try:
        value = json.loads(text)
    except ValueError:
        return False, None
    if isinstance(value, dict):
        return True, value
    return True, None


def _object_from(text: str) -> dict | None:
    if not isinstance(text, str):
        return None
    cleaned = _unwrap_fence(text.strip())
    parsed, value = _load_dict(cleaned)
    if parsed:
        return value
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        return None
    parsed, value = _load_dict(cleaned[start : end + 1])
    return value if parsed else None


def _sentences(value: Any, out: list[str], depth: int = 0) -> None:
    if depth > 4:
        return
    if isinstance(value, str):
        if len(value.split()) >= 4:
            out.append(value)
        return
    if isinstance(value, list):
        for item in value[:10]:
            _sentences(item, out, depth + 1)


def _page_cursor(node: Any, depth: int = 0) -> int | None:
    if depth > 3 or not isinstance(node, dict):
        return None
    for key, item in node.items():
        label = str(key).lower()
        if isinstance(item, bool) or not isinstance(item, int):
            continue
        if "next" in label or "continue" in label:
            return item
    for child in node.values():
        found = _page_cursor(child, depth + 1)
        if found is not None:
            return found
    return None


def _take_ids(value: Any, out: set[str], keys: set[str] | frozenset[str], depth: int = 0) -> None:
    if depth > 6:
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str) and ("id" in str(key).lower() or key in keys) and _IDENT.match(item):
                out.add(item)
            else:
                _take_ids(item, out, keys, depth + 1)
        return
    if isinstance(value, list):
        for item in value:
            _take_ids(item, out, keys, depth + 1)


def _query_gap(old: str, new: str) -> int | None:
    stems: list[list[str]] = []
    for text in (old, new):
        row = []
        for word in _WORD.findall(text.lower()):
            if len(word) > 3 and word.endswith("s"):
                word = word[:-1]
            row.append(word)
        stems.append(row)
    shared = 0
    while shared < min(len(stems[0]), len(stems[1])) and stems[0][shared] == stems[1][shared]:
        shared += 1
    if 0 < shared < max(len(stems[0]), len(stems[1])):
        return shared
    return None


def _lone_text(schema: dict) -> str | None:
    properties = schema.get("properties") or {}
    required = list(schema.get("required") or [])
    strings = [
        key
        for key, spec in properties.items()
        if isinstance(spec, dict)
        and (spec.get("type") == "string" or "string" in (spec.get("type") or []))
        and "enum" not in spec
    ]
    target = next((key for key in required if key in strings), None)
    if target is None and len(strings) == 1:
        target = strings[0]
    if not target or any(key != target for key in required):
        return None
    return target


def _pin_cache(dialogue: list[dict[str, Any]]) -> list[dict[str, Any]]:
    copied = [dict(message) for message in dialogue]
    for index in (0, len(copied) - 1):
        content = copied[index].get("content")
        if isinstance(content, str) and content:
            copied[index]["content"] = [{"type": "text", "text": content, "cache_control": {"type": "ephemeral"}}]
    return copied


class ArgFit:
    """Coerce one argument tree and collect schema problems without dropping the call's shape."""

    def apply(self, value: Any, schema: dict, path: str) -> tuple[Any, list[str]]:
        if not isinstance(schema, dict):
            return value, []
        problems: list[str] = []
        value = self._coerce(value, schema)
        kinds = self._kinds(schema)
        if kinds and not any(self._ok(value, kind) for kind in kinds):
            return value, [f"{path}: expected {'/'.join(kinds)}"]
        value = self._enum(value, schema, path, problems)
        self._const(value, schema, path, problems)
        value = self._text(value, schema, path, problems)
        self._span(value, schema, path, problems)
        if isinstance(value, list):
            value = self._seq(value, schema, path, problems)
        if isinstance(value, dict):
            value = self._map(value, schema, path, problems)
        return value, problems

    def _kinds(self, schema: dict) -> list:
        raw = schema.get("type")
        if isinstance(raw, str):
            return [raw]
        if isinstance(raw, list):
            return raw
        return []

    def _ok(self, value: Any, kind: str) -> bool:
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

    def _coerce(self, value: Any, schema: dict) -> Any:
        kinds = self._kinds(schema)
        if not kinds:
            return value
        if any(self._ok(value, kind) for kind in kinds):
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

    def _enum(self, value: Any, schema: dict, path: str, problems: list[str]) -> Any:
        if "enum" not in schema or value in schema["enum"]:
            return value
        if isinstance(value, str):
            for option in schema["enum"]:
                if isinstance(option, str) and option.lower() == value.strip().lower():
                    value = option
                    break
        if value not in schema["enum"]:
            problems.append(f"{path}: must be one of {schema['enum']}")
        return value

    def _const(self, value: Any, schema: dict, path: str, problems: list[str]) -> None:
        if "const" in schema and value != schema["const"]:
            problems.append(f"{path}: must equal {schema['const']!r}")

    def _text(self, value: Any, schema: dict, path: str, problems: list[str]) -> Any:
        if not isinstance(value, str):
            return value
        if "minLength" in schema and len(value) < schema["minLength"]:
            problems.append(f"{path}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            value = value[: schema["maxLength"]]
        return value

    def _span(self, value: Any, schema: dict, path: str, problems: list[str]) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return
        if "minimum" in schema and value < schema["minimum"]:
            problems.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            problems.append(f"{path}: above maximum {schema['maximum']}")
        low = schema.get("exclusiveMinimum")
        high = schema.get("exclusiveMaximum")
        if isinstance(low, (int, float)) and value <= low:
            problems.append(f"{path}: must be above {low}")
        if isinstance(high, (int, float)) and value >= high:
            problems.append(f"{path}: must be below {high}")

    def _seq(self, value: list, schema: dict, path: str, problems: list[str]) -> list:
        if "minItems" in schema and len(value) < schema["minItems"]:
            problems.append(f"{path}: needs at least {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append(f"{path}: allows at most {schema['maxItems']} items")
        item_schema = schema.get("items")
        if not isinstance(item_schema, dict):
            return value
        fixed = []
        for index, item in enumerate(value):
            item, sub = self.apply(item, item_schema, f"{path}[{index}]")
            fixed.append(item)
            problems.extend(sub)
        return fixed

    def _map(self, value: dict, schema: dict, path: str, problems: list[str]) -> dict:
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
                item, sub = self.apply(item, properties[name], f"{path}.{name}")
                problems.extend(sub)
            fixed[name] = item
        return fixed


class Hit:
    def __init__(self, pos: int, line: str, price: float | None) -> None:
        self.pos = pos
        self.line = line
        self.price = price


class PageRun:
    def __init__(self) -> None:
        self.seen: set[Any] = set()
        self.nxt: int | None = None


class Basket:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.modes: dict[str, str] = {}
        self.stamp: str | None = None
        self.used = False
        self.tracked = False
        self.moved_at = 0
        self.snapshot: Any = None

    def note(self, args: dict[str, Any], properties: dict, moves: int) -> None:
        signature = _pack({key: value for key, value in args.items() if isinstance(properties.get(key), dict) and "enum" in properties[key]})
        if self.stamp is None:
            self.stamp = signature
        for key, value in args.items():
            spec = properties.get(key) if isinstance(properties.get(key), dict) else {}
            if isinstance(value, str) and "enum" not in spec and value.strip() and " " not in value.strip():
                self.tracked = True
                self.modes[value] = signature
                if signature == self.stamp:
                    self.lines = [item for item in self.lines if item != value] + [value]
                else:
                    self.lines = [item for item in self.lines if item != value]
        self.moved_at = moves


class Catalog:
    """Ids, search rows, and page cursors gathered during the visit."""

    def __init__(self) -> None:
        self.ids: set[str] = set()
        self.id_fields: set[str] = set()
        self.rows: dict[str, Hit] = {}
        self.origin: dict[str, dict[str, Any]] = {}
        self.pages: dict[str, PageRun] = {}
        self.echoes: dict[str, str] = {}
        self.query_window: int | None = None

    def is_id(self, key: Any, value: Any) -> bool:
        return isinstance(value, str) and ("id" in str(key).lower() or key in self.id_fields) and bool(_IDENT.match(value))

    def absorb(self, value: Any) -> None:
        _take_ids(value, self.ids, self.id_fields)

    def learn(self, name: str, args: dict[str, Any], schemas: dict, records: list) -> None:
        properties = (schemas.get(name) or {}).get("properties") or {}
        wanted = {
            value
            for key, value in args.items()
            if isinstance(value, str) and "enum" not in (properties.get(key) or {}) and _IDENT.match(value) and value not in self.ids
        }
        if not wanted:
            return
        found: set[str] = set()

        def mark(value: Any, depth: int) -> None:
            if depth > 6:
                return
            if isinstance(value, dict):
                for key, item in value.items():
                    if isinstance(item, str) and item in wanted:
                        found.add(key)
                    elif isinstance(item, (dict, list)):
                        mark(item, depth + 1)
                return
            if isinstance(value, list):
                for item in value:
                    mark(item, depth + 1)

        for record in records:
            mark(record, 0)
        seen: dict[str, list[str]] = {}

        def collect(value: Any, depth: int) -> None:
            if depth > 6:
                return
            if isinstance(value, dict):
                for key, item in value.items():
                    if key in found and isinstance(item, str):
                        seen.setdefault(key, []).append(item)
                    elif isinstance(item, (dict, list)):
                        collect(item, depth + 1)
                return
            if isinstance(value, list):
                for item in value:
                    collect(item, depth + 1)

        for record in records:
            collect(record, 0)
        fresh = {key for key in found if len(seen.get(key, [])) >= 2 and len(set(seen[key])) >= 0.8 * len(seen[key])}
        if not fresh - self.id_fields:
            return
        self.id_fields |= fresh
        for record in records:
            self.absorb(record)

    def echo(self, args: dict[str, Any], observation: Any, page_key: str | None) -> str:
        rows, numbers = _search_rows(observation, self.is_id)
        if not rows:
            return ""
        offset = args.get(page_key, 0) if page_key and isinstance(args.get(page_key), int) else 0
        base = _pack({key: value for key, value in args.items() if key != page_key}) if page_key else _pack(
            {key: value for key, value in args.items() if not (isinstance(value, int) and not isinstance(value, bool))}
        )
        run = self.pages.get(base)
        if run is None:
            run = PageRun()
            self.pages[base] = run
        run.seen.add(offset)
        run.nxt = _page_cursor(observation)
        for position, (ident, row) in enumerate(rows):
            self.origin.setdefault(ident, dict(args))
            if ident in self.rows:
                continue
            price = next(
                (value for key, value in row.items() if "price" in str(key).lower() and isinstance(value, (int, float)) and not isinstance(value, bool)),
                None,
            )
            line = f"{ident} :: query {_pack(args)} slot {offset + position + 1} :: " + _pack(_clip(row, 90))[:500]
            self.rows[ident] = Hit(offset + position + 1, line, price)
        key = _pack([[ident for ident, _row in rows], sorted(numbers)])
        earlier = self.echoes.get(key)
        if earlier is None:
            self.echoes[key] = _pack(args)
            return ""
        before = _object_from(earlier) or {}
        if before == args:
            return ""
        ignored: list[str] = []
        window = self.query_window
        for name in sorted(set(before) | set(args)):
            old, new = before.get(name), args.get(name)
            if old == new:
                continue
            if isinstance(old, str) and isinstance(new, str):
                shared = _query_gap(old, new)
                if shared is None:
                    ignored.append(f"editing {name}")
                    continue
                if shared >= 2:
                    window = shared if window is None else min(window, shared)
                ignored.append(f"query words past position {shared}")
            else:
                ignored.append(f"the {name} control")
        self.query_window = window
        text = f"Rows and totals match an earlier lookup {earlier}, so {', '.join(ignored)} had no effect."
        if window:
            text += (
                f" This store seems to keep only the first {window} word(s). Lead with the sharpest distinguishing word."
                " To look for something else, change those opening words, or advance a page on the earlier lookup."
            )
        return text


def _search_rows(observation: Any, is_id) -> tuple[list[tuple[str, dict]], list[int]]:
    rows: list[tuple[str, dict]] = []
    numbers: list[int] = []

    def walk(node: Any, depth: int) -> None:
        if depth > 4:
            return
        if isinstance(node, dict):
            for item in node.values():
                if isinstance(item, bool):
                    continue
                if isinstance(item, int):
                    numbers.append(item)
                    continue
                if isinstance(item, (dict, list)):
                    walk(item, depth + 1)
            return
        if not isinstance(node, list):
            return
        for item in node:
            ident = None
            if isinstance(item, dict):
                ident = next((value for key, value in item.items() if is_id(key, value)), None)
            if ident:
                rows.append((ident, item))
                continue
            walk(item, depth + 1)

    walk(observation, 0)
    return rows, numbers


def _facet_menu(records: list, is_id) -> tuple[str, int]:
    counts: dict[str, int] = {}
    samples: dict[str, list[str]] = {}
    values: dict[str, set[str]] = {}
    groups = 0

    def short(value: Any) -> bool:
        return isinstance(value, str) and 0 < len(value) <= 70

    def walk(node: Any, depth: int, parent: str = "") -> None:
        nonlocal groups
        if depth > 6:
            return
        if isinstance(node, dict):
            strings = [(key, value) for key, value in node.items() if short(value)]
            record = any(is_id(key, value) for key, value in node.items())
            nested = parent == "record" and not record and len(strings) >= 2
            flat = record and parent != "row" and len(strings) >= 5 and not any(isinstance(value, dict) for value in node.values())
            if nested or flat:
                groups += 1
                for key, item in strings:
                    if re.search(r"\d", item) and re.fullmatch(r"[A-Za-z0-9_\-]+", item) and ("-" in item or "_" in item):
                        continue
                    name = re.sub(r"[_.]+", " ", str(key)).strip().lower()
                    counts[name] = counts.get(name, 0) + 1
                    values.setdefault(name, set()).add(item.lower())
                    bucket = samples.setdefault(name, [])
                    if item.lower() not in bucket and len(bucket) < 5:
                        bucket.append(item.lower())
            for item in node.values():
                if isinstance(item, (dict, list)):
                    walk(item, depth + 1, "record" if record else "")
            return
        if isinstance(node, list):
            for item in node:
                walk(item, depth + 1, "row")

    for record in records:
        walk(record, 0)
    ranked = sorted(counts, key=lambda key: (-counts[key], -len(values.get(key, ()))))[:28]
    lines = [
        f"{key}: seen {counts[key]} time(s), {len(values.get(key, ()))} distinct: " + ", ".join(samples.get(key, []))
        for key in ranked
    ]
    return "\n".join(lines), groups


def _label_block(records: list) -> str:
    counts: dict[str, dict[str, int]] = {}

    def walk(node: Any, depth: int) -> None:
        if depth > 6:
            return
        if isinstance(node, dict):
            if len(node) >= 4:
                for key, item in node.items():
                    if isinstance(item, str) and 0 < len(item) <= 40 and not (re.search(r"\d", item) and re.fullmatch(r"[A-Za-z0-9_\-]+", item)):
                        bucket = counts.setdefault(str(key), {})
                        bucket[item] = bucket.get(item, 0) + 1
            for item in node.values():
                if isinstance(item, (dict, list)):
                    walk(item, depth + 1)
            return
        if isinstance(node, list):
            for item in node:
                walk(item, depth + 1)

    for record in records:
        walk(record, 0)
    lines = []
    for key, bucket in counts.items():
        total = sum(bucket.values())
        if total >= 4 and 2 <= len(bucket) <= 8 and max(bucket.values()) >= 2:
            shown = " | ".join(f"{value} (x{count})" for value, count in sorted(bucket.items(), key=lambda pair: -pair[1]))
            lines.append(f"{key}: {shown}")
    return "\n".join(lines[:12])


def _snippets(item: str, records: list) -> list[str]:
    found: list[str] = []

    def walk(node: Any, depth: int) -> None:
        if depth > 6 or len(found) >= 8:
            return
        if isinstance(node, dict):
            if any(isinstance(value, str) and value == item for value in node.values()):
                text = _pack(_clip(node, 400))[:2500]
                if text not in found:
                    found.append(text)
                return
            for value in node.values():
                walk(value, depth + 1)
            return
        if isinstance(node, list):
            for value in node:
                walk(value, depth + 1)

    for record in records:
        walk(record, 0)
    return found[-4:]


def _detail_text(item: str, records: list) -> str:
    found: list[Any] = []

    def walk(node: Any, depth: int) -> None:
        if depth > 6:
            return
        if isinstance(node, dict):
            owns = any(isinstance(value, str) and value == item for value in node.values())
            nested = any(isinstance(value, dict) for value in node.values())
            if owns and nested:
                found.append(node)
                return
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value, depth + 1)
            return
        if isinstance(node, list):
            for value in node:
                walk(value, depth + 1)

    for record in records:
        walk(record, 0)
    if not found:
        for record in records:
            candidates = [record] + [value for value in record.values() if isinstance(value, dict)] if isinstance(record, dict) else []
            for candidate in candidates:
                if any(isinstance(value, str) and value == item for value in candidate.values()):
                    found.append(candidate)
    if not found:
        return ""
    return _pack(_clip(found[-1], 160))[:2500]


def _latest_price(item: str, records: list) -> float | None:
    price: float | None = None

    def walk(node: Any, depth: int) -> None:
        nonlocal price
        if depth > 6:
            return
        if isinstance(node, dict):
            if any(isinstance(value, str) and value == item for value in node.values()):
                found = next(
                    (
                        value
                        for key, value in node.items()
                        if "price" in str(key).lower() and isinstance(value, (int, float)) and not isinstance(value, bool)
                    ),
                    None,
                )
                if found is not None:
                    price = found
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value, depth + 1)
            return
        if isinstance(node, list):
            for value in node:
                walk(value, depth + 1)

    for record in records:
        walk(record, 0)
    return price


def _latest_stock(item: str, records: list) -> bool | None:
    state: bool | None = None

    def walk(node: Any, depth: int) -> None:
        nonlocal state
        if depth > 6:
            return
        if isinstance(node, dict):
            if any(isinstance(value, str) and value == item for value in node.values()):
                flag = next(
                    (value for key, value in node.items() if isinstance(value, bool) and ("stock" in str(key).lower() or "avail" in str(key).lower())),
                    None,
                )
                if flag is not None:
                    state = flag
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value, depth + 1)
            return
        if isinstance(node, list):
            for value in node:
                walk(value, depth + 1)

    for record in records:
        walk(record, 0)
    return state


def _detailed_ids(records: list, is_id) -> set[str]:
    found: set[str] = set()

    def walk(node: Any, depth: int) -> None:
        if depth > 6:
            return
        if isinstance(node, dict):
            ident = next((value for key, value in node.items() if is_id(key, value)), None)
            if ident and any(isinstance(value, dict) and len(value) >= 3 for value in node.values()):
                found.add(ident)
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value, depth + 1)
            return
        if isinstance(node, list):
            for value in node:
                walk(value, depth + 1)

    for record in records:
        walk(record, 0)
    return found


_FIT = ArgFit()


class RoundMark:
    def __init__(self) -> None:
        self.quiet = 0
        self.misses = 0
        self.seq = 0


class CallCtx:
    def __init__(self, allowed: set[str], finishing: set[str], planned: bool, tell: str | None, basket: str | None, count: int) -> None:
        self.allowed = allowed
        self.finishing = finishing
        self.planned = planned
        self.tell = tell
        self.basket = basket
        self.count = count
        self.queued = 0


class Visit:
    def __init__(self, problem_data: dict[str, Any]) -> None:
        self.started = time.monotonic()
        environment = problem_data["environment"]
        self.binding = dict(environment["binding"])
        self.policy = environment["policy_view"]
        self.tools = [tool for tool in self.policy.get("tools") or [] if isinstance(tool, dict) and isinstance(tool.get("function"), dict)]
        self.schemas = {
            tool["function"]["name"]: tool["function"].get("parameters") or {"type": "object", "properties": {}}
            for tool in self.tools
        }
        self.step_cap = int(self.policy.get("max_steps") or 30)
        self.spent_steps = 0
        self.closed = bool(self.policy.get("finished"))
        self.stopped = False
        self.notes_sent = 0
        self.note_cap: int | None = None
        self.purchases = 0
        self.refusals = 0
        self.buy_checked = False
        self.empty_checked = False
        self.catalog = Catalog()
        self.basket = Basket()
        self.stated: list[str] = []
        self.revealed: list[str] = []
        self.waived: list[str] = []
        self.released: list[str] = []
        self.ceiling: Any = None
        self.heard: set[str] = set()
        self.records: list[Any] = []
        self.asked: list[str] = []
        self.asked_mark = (0, 0)
        self.probing = True
        self.empty_scanned = False
        self.unit_warned: set[str] = set()
        self.pending_reply = ""
        self.musts_live: list[str] | None = None
        self.judgements: dict[str, str] = {}
        self.must_rev = 0
        self.basket_checked: set[str] = set()
        self.talk: list[str] = []
        self.recent: list[str] = []
        self.jobs: dict[str, str] = {}
        self.walk_choice: tuple[str, Any] | None = None
        self.buy_choice: tuple[str, Any] | None = None
        self.find_streak = 0
        self.rank_checked = False
        self.passed: dict[str, int] = {}
        self.inbox: list[str] = []
        self.opened: set[str] = set()
        self.card: dict[str, Any] = {}
        self.cost = 0.0
        self.trace: list[dict[str, Any]] = []
        self.thread: list[dict[str, Any]] = []

    def seconds_left(self) -> float:
        return EPISODE_BUDGET_S - (time.monotonic() - self.started)

    def moves_left(self) -> int:
        return self.step_cap - self.spent_steps

    def _ends_empty(self, name: str | None, args: dict[str, Any]) -> bool:
        if not name or name != self.jobs.get("walkaway"):
            return False
        if self.jobs.get("purchase") != name:
            return True
        if self.walk_choice:
            return str(args.get(self.walk_choice[0])).strip().lower() == str(self.walk_choice[1]).strip().lower()
        return not self.basket.lines

    def _buys(self, name: str | None, args: dict[str, Any]) -> bool:
        return bool(name) and name == self.jobs.get("purchase") and not self._ends_empty(name, args)

    def complete(self, dialogue: list[dict[str, Any]], tool_defs: list[dict[str, Any]] | None, models: list[str], budget_tokens: int) -> dict[str, Any] | None:
        for model in models:
            left = self.seconds_left()
            if left < LAST_WINDOW - 10:
                return None
            _model.timeout = int(max(8, min(75, left - LAST_WINDOW + 15)))
            sent = dialogue
            if model.startswith("anthropic/") and len(dialogue) > 2:
                sent = _pin_cache(dialogue)
            body: dict[str, Any] = {"model": model, "messages": sent, "temperature": 0}
            body["max_tokens"] = budget_tokens
            if tool_defs:
                body["tools"] = tool_defs
                body["tool_choice"] = "auto"
            result = _model.post_verbose("/inference/chat/completions", body)
            data = result.data
            if isinstance(data, dict) and data.get("choices"):
                usage = data.get("usage") or {}
                if isinstance(usage.get("cost"), (int, float)):
                    self.cost += float(usage["cost"])
                message = data["choices"][0].get("message") or {}
                if message.get("content") or message.get("tool_calls"):
                    return message
            self.trace.append({"kind": "miss", "model": model, "error": str(result.error)[:300] if result.error else "empty"})
        return None

    def act(self, actions: list[dict[str, Any]]) -> dict[str, Any] | None:
        payload: dict[str, Any] = dict(self.binding)
        payload["step"] = self.spent_steps + 1
        if len(actions) == 1:
            payload["action"] = actions[0]
        else:
            payload["actions"] = actions
        for _attempt in range(3):
            left = self.seconds_left()
            if left < 2:
                return None
            _shop.timeout = int(max(3, min(95, left - 1)))
            result = _shop.post_verbose("/environment/call", payload)
            if isinstance(result.data, dict):
                data = result.data
                if isinstance(data.get("step"), int):
                    self.spent_steps = data["step"]
                else:
                    self.spent_steps += len(actions)
                if data.get("finished"):
                    self.closed = True
                return data
            error = result.error or {}
            status = error.get("status")
            body = str(error.get("body") or "")
            self.trace.append({"kind": "shop_miss", "status": status, "body": body[:300]})
            if status == 402:
                self.stopped = True
                return None
            if status == 409:
                if "finished" in body:
                    self.closed = True
                    return None
                match = re.search(r"expected (\d+)", body)
                if match:
                    self.spent_steps = int(match.group(1)) - 1
                    payload["step"] = self.spent_steps + 1
                    continue
                return None
            if status in (403, 422, 500, 503, 504):
                return None
        return None

    def _read_request(self) -> None:
        lines = []
        for tool in self.tools:
            function = tool["function"]
            lines.append(f"- {function['name']}: {function.get('description', '')} | arguments: {_pack(function.get('parameters') or {})}")
        static = REQUEST_CARD + "\n\nTOOLS:\n" + "\n".join(lines)
        variable = "REQUEST:\n" + str(self.policy.get("query") or "")
        if self.policy.get("opening") is not None:
            variable += "\n\nWHAT THE STORE SHOWED AT THE START:\n" + _pack(self.policy.get("opening"))
        content = [
            {"type": "text", "text": static, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": variable},
        ]
        message = self.complete([{"role": "user", "content": content}], None, [READER_MODEL, BACKUP_MODEL], 3000)
        card = _object_from((message or {}).get("content") or "") or {}
        self.card = card
        jobs = card.get("tool_jobs") if isinstance(card.get("tool_jobs"), dict) else {}
        self.jobs = {key: value for key, value in jobs.items() if isinstance(value, str) and value in self.schemas}
        mode = card.get("walk_mode") if isinstance(card.get("walk_mode"), dict) else {}
        shared = self.jobs.get("purchase") and self.jobs.get("purchase") == self.jobs.get("walkaway")
        if shared and isinstance(mode.get("argument"), str):
            spec = ((self.schemas[self.jobs["purchase"]].get("properties") or {}).get(mode["argument"]) or {})
            options = spec.get("enum") if isinstance(spec.get("enum"), list) else None
            if options and mode.get("value") in options and len(options) >= 2:
                self.walk_choice = (mode["argument"], mode["value"])
                if len(options) == 2:
                    self.buy_choice = (mode["argument"], next(option for option in options if option != mode["value"]))
        budget = card.get("note_limit")
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget >= 0:
            self.note_cap = int(budget)
        self.stated = [str(item) for item in card.get("musts") or [] if item]
        self.ceiling = card.get("ceiling")
        if card and self.ceiling is None and self.jobs.get("tell"):
            ask = [str(item) for item in card.get("learn_before") or [] if item]
            card["learn_before"] = ["ask the highest total they will pay, because no spend cap was given (omit this if it is already listed)"] + ask
        steps = card.get("move_limit")
        if isinstance(steps, (int, float)) and not isinstance(steps, bool) and 0 < steps < self.step_cap:
            self.step_cap = int(steps)

    def _digest(self) -> str:
        card = self.card
        if not card:
            return ""
        lines = ["Parsed request (verify it against the original wording):"]
        if card.get("goods"):
            lines.append(f"- kind: {card.get('goods')}")
        lines.append(f"- unit count: {card.get('units') or 1}")
        for must in card.get("musts") or []:
            lines.append(f"- stated must: {must}")
        if card.get("ceiling") is not None:
            lines.append(f"- spend cap (total): {card.get('ceiling')} {card.get('money_unit') or ''}".rstrip())
        if card.get("stock_required"):
            lines.append("- on-hand rows only")
        if card.get("ranking") in ("cheapest", "best"):
            detail = f" ({card.get('rank_measure')})" if card.get("rank_measure") else ""
            lines.append(f"- ranking {card.get('ranking')}{detail}: apply it to every row that qualifies")
        else:
            lines.append("- neither a lowest-price ranking nor a best-measure ranking: any row that meets every must inside the cap is fine. Do not burn steps chasing a lower price unless the request says to.")
        for wish in card.get("preferences") or []:
            lines.append(f"- wish only, never a must (tie-break alone): {wish}")
        for item in card.get("learn_before") or []:
            lines.append(f"- learn this from the buyer before choosing: {item}")
        for rule in card.get("standing_orders") or []:
            lines.append(f"- method instruction: {rule}")
        for item in card.get("uncheckable") or []:
            lines.append(f"- a row cannot display this, so ignore it when judging rows: {item}")
        if self.note_cap is not None:
            lines.append(f"- message allowance: {self.note_cap}")
        lines.append(f"- step allowance: {self.step_cap}")
        hints = [hint for hint in card.get("story_props") or [] if isinstance(hint, str)]
        if hints:
            lines.append("- story may point at these fields (ask them first, one field per message): " + ", ".join(hints))
        return "\n".join(lines)

    def _musts(self) -> str:
        if self.musts_live is not None:
            items = list(self.musts_live)
        else:
            items = [f"{item} (from the request)" for item in self.stated if item not in self.released]
            items += [f"{item} (from the shopper later)" for item in self.revealed if item not in self.released]
        text = "; ".join(items) if items else "whatever the request itself requires"
        if self.ceiling is not None:
            text += f"; total price no more than {self.ceiling} {self.card.get('money_unit') or ''}".rstrip()
        text += f"; units {self.card.get('units') or 1}"
        if self.released:
            text += "; no longer required: " + "; ".join(self.released)
        if self.waived:
            text += "; the shopper does not mind: " + ", ".join(self.waived)
        return text

    def board(self) -> str:
        left = self.moves_left()
        parts = [f"[board] moves used {self.spent_steps} of {self.step_cap}, {left} left"]
        if self.note_cap is not None:
            parts.append(f"messages used {self.notes_sent} of {self.note_cap}")
        else:
            parts.append(f"messages used {self.notes_sent}")
        parts.append(f"about {int(max(0, self.seconds_left() - LAST_WINDOW))} s left")
        text = "; ".join(parts) + "."
        text += "\n[requirements now] " + self._musts()
        if self.catalog.query_window:
            text += f"\n[search] Only the opening {self.catalog.query_window} word(s) are used. Lead with the sharpest distinguishing word."
        if self.inbox:
            text += "\n[aside] " + " ".join(self.inbox)
            self.inbox = []
        if left <= 2:
            text += " Final steps: check out now if the basket holds a row that already passed; otherwise stop with no checkout."
        elif left <= 5 or self.seconds_left() < WRAP_AT:
            text += " Wrap up: keep one verified line in the basket, re-read its availability, then check out. If nothing qualifies, stop with no checkout."
        elif self.purchases == 0 and left <= 14 and self.basket.lines:
            text += " Few steps remain and the basket already holds the pick: attempt checkout now. On a lowest-price or best-measure request, better candidates already found are reviewed before that attempt. A refused checkout needs about 4 steps to repair."
        elif self.purchases == 0 and left <= 14:
            text += " Few steps remain: within the next few, put the best verified row in the basket and check it out. Lookup and detail reads stop once 7 steps are left, and a refused checkout needs about 4 steps to repair."
        return text

    def _judge(self, prompt: str, budget_tokens: int = 700, models: list[str] | None = None) -> dict[str, Any] | None:
        message = self.complete([{"role": "user", "content": prompt}], None, models or [JUDGE_MODEL, LOOP_MODEL], budget_tokens)
        return _object_from((message or {}).get("content") or "")

    def _interpret(self, lines: list[str], question: str | None) -> str:
        fresh = [line for line in lines if line not in self.heard]
        if not fresh:
            return ""
        self.heard.update(fresh)
        if self.seconds_left() < WRAP_AT:
            return ""
        prompt = SPEECH_CARD + "\n\nBUYER REQUEST (context):\n" + str(self.policy.get("query") or "")
        prompt += "\n\nMUSTS SO FAR:\n" + self._musts()
        if self.talk:
            prompt += "\n\nPRIOR BUYER REPLIES, OLDEST FIRST:\n" + "\n".join(self.talk[-12:])
        if question:
            prompt += "\n\nASSISTANT ASKED:\n" + question
        prompt += "\n\nNEW BUYER LINE:\n" + "\n".join(fresh)
        self.talk.append((f"asked: {question} -> " if question else "") + "shopper: " + " / ".join(fresh))
        result = self._judge(prompt, 2500, [QUICK_MODEL, JUDGE_MODEL])
        if not result:
            return ""
        notes = []
        current = result.get("musts_now")
        if isinstance(current, list) and all(isinstance(item, str) for item in current):
            self.musts_live = [item for item in current if item.strip()]
        for need in result.get("fresh_musts") or []:
            if isinstance(need, str) and need and need not in self.revealed:
                self.revealed.append(need)
                notes.append(f"added requirement: {need}")
        for prop in result.get("indifferent") or []:
            if isinstance(prop, str) and prop and prop not in self.waived:
                self.waived.append(prop)
        for drop in result.get("released") or []:
            if isinstance(drop, str) and drop and drop not in self.released:
                self.released.append(drop)
                notes.append(f"no longer required: {drop}")
                if self.card.get("ranking") in ("cheapest", "best"):
                    notes.append(
                        "The dropped must no longer filters rows, so the previous pick may no longer be the "
                        + str(self.card.get("ranking"))
                        + ". Search the requested aisle again without that must and choose again. Rows that lack the dropped field now qualify."
                    )
        budget = result.get("ceiling_now")
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 and budget != self.ceiling:
            self.ceiling = budget
            notes.append(f"new ceiling: {budget}")
        if result.get("gone"):
            notes.append("that row is no longer for sale; remove it from the basket and do not check it out")
        if notes:
            self.must_rev += 1
        reply = str(result.get("answer_back") or "").strip()
        if reply and self.jobs.get("tell") and any("?" in line for line in fresh):
            self.pending_reply = reply
        gist = str(result.get("gist") or "")
        return "Reading: " + gist + (" (" + "; ".join(notes) + ")" if notes else "")

    def _review_listing(self, item: str, purpose: str) -> str:
        if self.seconds_left() < WRAP_AT + 20:
            return ""
        key = f"{item}|{self.must_rev}"
        if key in self.judgements:
            return self.judgements[key]
        seen = _snippets(item, self.records)
        if not seen:
            return ""
        prompt = BUY_CHECK + "\n\nBUYER REQUEST:\n" + str(self.policy.get("query") or "")
        prompt += "\n\nMUSTS RIGHT NOW:\n" + self._musts()
        prompt += f"\n\nROW TO {purpose}: {item}\nRECORDS FOR THIS ROW, OLDEST FIRST:\n" + "\n".join(seen)
        if self.basket.snapshot is not None:
            prompt += "\n\nLATEST BASKET:\n" + _pack(self.basket.snapshot)[:3000]
        labels = _label_block(self.records)
        if labels:
            prompt += "\n\nRECURRING LABELS ON ROWS (counts included). The aisle label must match the request wording taken as a whole, never a nearby label:\n" + labels
        result = self._judge(prompt, 2400)
        self.trace.append({"kind": "check", "item": item, "result": result})
        if result and result.get("ok") is True:
            self.passed[item] = self.must_rev
        if not result or result.get("ok") is not False:
            self.judgements[key] = ""
            return ""
        self.passed.pop(item, None)
        gaps = [str(item) for item in result.get("gaps") or []][:5]
        verdict = f"Checker rejects {item}: " + "; ".join(gaps) + ". Unless you are sure the checker is wrong, choose another row that already passed."
        self.judgements[key] = verdict
        return verdict

    def _band(self) -> set[str] | None:
        left = self.moves_left()
        purchase = self.jobs.get("purchase")
        walkaway = self.jobs.get("walkaway")
        basket = self.jobs.get("basket")
        if left <= 1:
            return {purchase, walkaway}
        if left <= 3:
            return {purchase, walkaway, basket}
        short = (left <= 7 and (self.purchases == 0 or self.refusals > 0)) or (left <= 9 and self.purchases == 0 and self.basket.lines)
        if short:
            return {purchase, walkaway, basket, self.jobs.get("basket_look"), self.jobs.get("glance"), self.jobs.get("inspect")}
        return None

    def _usable(self) -> list[dict[str, Any]]:
        names = self._band()
        tool_defs = self.tools
        if names is not None and self.jobs.get("purchase") and self.jobs.get("basket"):
            narrowed = [tool for tool in self.tools if tool["function"]["name"] in names]
            if narrowed:
                tool_defs = narrowed
        tell = self.jobs.get("tell")
        if self.probing and tell:
            tool_defs = [tool for tool in tool_defs if tool["function"]["name"] != tell]
        return tool_defs

    def _page_key(self, tool: str | None, args: dict[str, Any]) -> str | None:
        properties = (self.schemas.get(tool or "") or {}).get("properties") or {}
        numeric = [key for key, spec in properties.items() if isinstance(spec, dict) and spec.get("type") == "integer"]
        named = [key for key in numeric if any(word in key.lower() for word in ("page", "offset", "first", "start", "skip", "cursor", "from"))]
        if len(named) == 1:
            return named[0]
        if len(numeric) == 1:
            return numeric[0]
        return None

    def _search_base(self, args: dict[str, Any], page_key: str | None) -> str:
        if page_key:
            return _pack({key: value for key, value in args.items() if key != page_key})
        return _pack({key: value for key, value in args.items() if not (isinstance(value, int) and not isinstance(value, bool))})

    def pose_question(self, force: bool = False) -> bool:
        tool = self.jobs.get("tell")
        limit = self.note_cap if self.note_cap is not None else 3
        if not tool or self.notes_sent >= limit:
            self.probing = False
            return False
        menu, groups = _facet_menu(self.records, self.catalog.is_id)
        urgent = bool(self.card.get("learn_before")) and not self.asked
        if groups < 4 and self.spent_steps < 8 and not urgent and not force:
            return False
        if self.asked and not force and not urgent and groups < self.asked_mark[0] + 2 and self.spent_steps < self.asked_mark[1] + 5:
            return False
        if force:
            urgent = False
        if self.moves_left() <= 10 or self.seconds_left() < WRAP_AT + 40:
            self.probing = False
            return False
        count = limit - self.notes_sent
        prompt = ASK_CARD.replace("<<SLOTS>>", str(count)) + "\n\nBUYER REQUEST:\n" + str(self.policy.get("query") or "")
        prompt += "\n\nREQUIREMENTS UP TO NOW:\n" + self._musts()
        if self.asked:
            prompt += "\n\nASKED ALREADY (with answers):\n" + "\n".join(self.asked)
        if self.card.get("learn_before"):
            prompt += "\n\nMUST ASK THE BUYER: " + "; ".join(str(item) for item in self.card.get("learn_before") or [])
        hints = [str(item) for item in self.card.get("story_props") or [] if isinstance(item, str) and item.strip()]
        if hints:
            prompt += "\n\nSTORY GUESSES, STRONGEST FIRST: " + "; ".join(hints)
        prompt += "\n\nFIELDS ON OPENED ROWS (name, count, samples):\n" + (menu or "(none yet)")
        ladder = [JUDGE_MODEL, QUICK_MODEL] if not self.asked else [QUICK_MODEL, JUDGE_MODEL]
        result = self._judge(prompt, 3000, ladder)
        planned = [item for item in (result or {}).get("asks") or [] if isinstance(item, dict) and str(item.get("wording") or "").strip()]
        planned = planned[:1]
        calls = []
        labels = []
        for index, item in enumerate(planned):
            field = _lone_text(self.schemas[tool])
            if not field:
                continue
            args, problems = _FIT.apply({field: str(item.get("wording")).strip()}, self.schemas[tool], "args")
            if problems:
                continue
            calls.append({"id": f"ask_{self.notes_sent + index + 1}_{self.spent_steps}", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}})
            labels.append((str(item.get("facet")), str(item.get("wording")).strip()))
        if not calls:
            self.probing = False
            return False
        self.thread.append({"role": "assistant", "content": "Checking with the shopper about " + " and ".join(label[0] for label in labels) + ".", "tool_calls": calls})
        replies = self.perform(calls, planned=True)
        for index, (call_id, text) in enumerate(replies):
            if index == len(replies) - 1:
                text += "\n" + self.board()
            self.thread.append({"role": "tool", "tool_call_id": call_id, "content": text})
            if index < len(labels):
                self.asked.append(f"- {labels[index][0]}: asked \"{labels[index][1]}\" -> {text.split(chr(10) + '[status]')[0][:400]}")
        self.probing = self.notes_sent < limit
        self.asked_mark = (groups, self.spent_steps)
        return True

    def answer(self, text: str) -> bool:
        tool = self.jobs.get("tell")
        limit = self.note_cap if self.note_cap is not None else 3
        if not tool or self.notes_sent >= limit or self.moves_left() <= 4 or self.seconds_left() < WRAP_AT:
            return False
        field = _lone_text(self.schemas[tool])
        if not field:
            return False
        args, problems = _FIT.apply({field: text}, self.schemas[tool], "args")
        if problems:
            return False
        call = {"id": f"reply_{self.spent_steps}", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}
        self.thread.append({"role": "assistant", "content": "Replying to what the shopper just asked.", "tool_calls": [call]})
        replies = self.perform([call], planned=True)
        for index, (call_id, reply_text) in enumerate(replies):
            if index == len(replies) - 1:
                reply_text += "\n" + self.board()
            self.thread.append({"role": "tool", "tool_call_id": call_id, "content": reply_text})
        return True

    def _unit_warning(self, name: str, args: dict[str, Any]) -> str:
        wanted = self.card.get("units")
        if not isinstance(wanted, int) or isinstance(wanted, bool) or wanted < 1:
            return ""
        properties = self.schemas[name].get("properties") or {}
        signature = _pack({key: value for key, value in args.items() if isinstance(properties.get(key), dict) and "enum" in properties[key]})
        if self.basket.stamp is not None and signature != self.basket.stamp:
            return ""
        for key, spec in properties.items():
            if isinstance(spec, dict) and spec.get("type") == "integer" and "enum" not in spec:
                value = args.get(key, spec.get("default", 1))
                if isinstance(value, int) and value != wanted:
                    return f"This call sets the count to {value}, while the request wants {wanted} unit(s) of one row."
        return ""

    def _scan(self) -> dict[str, Any] | None:
        opened = _detailed_ids(self.records, self.catalog.is_id) | self.opened
        detailed = ""
        for ident in opened:
            block = _detail_text(ident, self.records)
            if len(detailed) + len(block) > 16000:
                break
            detailed += block + "\n"
        rows = ""
        ordered = sorted(self.catalog.rows.items(), key=lambda pair: pair[1].pos)
        for ident, hit in ordered:
            if ident in opened:
                continue
            if len(rows) + len(hit.line) > 20000:
                break
            rows += hit.line + "\n"
        if not detailed and not rows:
            return None
        prompt = EMPTY_CHECK + "\n\nBUYER REQUEST:\n" + str(self.policy.get("query") or "")
        prompt += "\n\nMUSTS IN FORCE:\n" + self._musts()
        prompt += "\n\nOPENED ROWS:\n" + (detailed or "(none)")
        prompt += "\n\nUNOPENED ROWS (first lookup and slot):\n" + (rows or "(none)")
        result = self._judge(prompt, 3000)
        self.trace.append({"kind": "scan", "result": result})
        return result

    def _open_closed(self, ids: list[str]) -> str:
        tool = self.jobs.get("inspect")
        key = _lone_text(self.schemas.get(tool or "") or {})
        if not tool or not key:
            return ""
        actions = []
        for ident in ids:
            args, problems = _FIT.apply({key: ident}, self.schemas[tool], "args")
            if not problems:
                actions.append({"name": tool, "args": args})
        actions = actions[: max(0, min(4, self.moves_left() - 4))]
        if not actions:
            return ""
        reply = self.act(actions)
        self.trace.append({"kind": "fetch", "actions": actions, "reply": reply})
        if not isinstance(reply, dict):
            return ""
        observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
        texts = []
        for action, observation in zip(actions, observations):
            self.records.append(observation)
            self._mark_open(action["args"], observation)
            note = self._side(tool, action["args"], observation)
            texts.append(f"{action['args'][key]}: " + _pack(observation)[:3000] + (f" [aside] {note}" if note else ""))
        return "\n".join(texts)

    def _mark_open(self, args: dict[str, Any], observation: Any) -> None:
        text = _pack(observation)
        self.opened |= {value for value in args.values() if isinstance(value, str) and _IDENT.match(value) and value in text}

    def _read_rest(self, pick: str) -> None:
        tool = self.jobs.get("find")
        source = self.catalog.origin.get(pick)
        if not tool or not source:
            return
        page_key = self._page_key(tool, source)
        if not page_key:
            return
        base = self._search_base(source, page_key)
        for _page in range(3):
            run = self.catalog.pages.get(base)
            following = None if run is None else run.nxt
            seen = set() if run is None else run.seen
            if following is None or following in seen or self.moves_left() < 14 or self.seconds_left() < WRAP_AT + 90:
                return
            args, problems = _FIT.apply(dict(source, **{page_key: following}), self.schemas[tool], "args")
            if problems:
                return
            reply = self.act([{"name": tool, "args": args}])
            self.trace.append({"kind": "pages", "args": args})
            if not isinstance(reply, dict):
                return
            observation = reply.get("observation")
            self.records.append(observation)
            self.catalog.absorb(observation)
            before = None if run is None else run.nxt
            self.catalog.echo(args, observation, page_key)
            change = self._side(tool, args, observation)
            if change:
                self.inbox.append(change)
                return
            later = self.catalog.pages.get(base)
            nxt = None if later is None else later.nxt
            if nxt == before == following:
                return

    def _rank_guard(self) -> str:
        if self.card.get("ranking") not in ("cheapest", "best") or self.rank_checked or not self.basket.lines:
            return ""
        if self.moves_left() < 10 or self.seconds_left() < WRAP_AT + 60:
            return ""
        self.rank_checked = True
        pick = self.basket.lines[-1]
        if self.card.get("ranking") == "cheapest":
            self._read_rest(pick)
        opened_now = _detailed_ids(self.records, self.catalog.is_id) | self.opened
        pick_price = _latest_price(pick, self.records)
        listed = [(hit.price, hit.pos, hit.line) for ident, hit in self.catalog.rows.items() if ident not in opened_now]
        if self.card.get("ranking") == "cheapest":
            listed = sorted((row for row in listed if row[0] is None or pick_price is None or row[0] < pick_price), key=lambda row: (row[0] is None, row[0] or 0))
        else:
            listed = sorted(listed, key=lambda row: row[1])
        text = ""
        for _price, _pos, line in listed:
            if len(text) + len(line) > 16000:
                break
            text += line + "\n"
        opened = (_detailed_ids(self.records, self.catalog.is_id) | self.opened) - {pick}
        if self.card.get("ranking") == "cheapest":
            opened = sorted(opened, key=lambda ident: (_latest_price(ident, self.records) is None, _latest_price(ident, self.records) or 0))
        detailed = ""
        for ident in opened:
            block = _detail_text(ident, self.records)
            if not block:
                continue
            block += f" [newest price: {_latest_price(ident, self.records)}]"
            if len(detailed) + len(block) > 16000:
                break
            detailed += block + "\n"
        if not text and not detailed:
            return ""
        ranked = "CHEAPEST" if self.card.get("ranking") == "cheapest" else "BEST (" + str(self.card.get("rank_measure") or "by the request's measure") + ")"
        prompt = RANK_CHECK.replace("<<RANK>>", ranked) + "\n\nBUYER REQUEST:\n" + str(self.policy.get("query") or "")
        prompt += "\n\nCURRENT REQUIREMENTS:\n" + self._musts()
        prompt += f"\n\nCHOSEN ROW: {self.basket.lines[-1]}, newest price {pick_price} (compare against this)\nRECORDS:\n" + "\n".join(_snippets(self.basket.lines[-1], self.records))
        prompt += "\n\nOPENED ROWS:\n" + (detailed or "(none)")
        prompt += "\n\nUNOPENED ROWS:\n" + (text or "(none)")
        result = self._judge(prompt, 3500)
        self.trace.append({"kind": "rank", "result": result})
        better = [str(item) for item in (result or {}).get("opened_better") or [] if isinstance(item, (str, int)) and str(item) in opened][:3]
        if better:
            reason = f" ({result.get('why')})" if result.get("why") else ""
            return (
                "Before checkout, the checker found opened rows that beat your pick on the ranking and look like they meet every must: "
                + ", ".join(better)
                + reason
                + ". Re-check aisle, every must, availability, and price. If one qualifies, swap it into the basket and remove the current pick. Otherwise check out again."
            )
        ids = [str(item) for item in (result or {}).get("closed_better") or [] if isinstance(item, (str, int)) and str(item) in self.catalog.ids][:4]
        if not ids:
            return ""
        opened_text = self._open_closed(ids)
        if not opened_text:
            return ""
        return (
            "Before checkout, unopened rows from your lookups were read:\n"
            + opened_text
            + "\nIf one meets every must, it is the better choice: swap it into the basket and remove the current pick. Otherwise check out again."
        )

    def _empty_guard(self) -> str:
        if self.empty_scanned or self.seconds_left() < WRAP_AT + 30:
            return ""
        self.empty_scanned = True
        result = self._scan()
        fits = [str(item) for item in (result or {}).get("maybe_ok") or [] if isinstance(item, (str, int))][:5]
        if fits:
            reason = f" ({result.get('why')})" if result.get("why") else ""
            return "The checker thinks these rows may meet every must: " + ", ".join(fits) + reason + ". Open them, check availability and price, and check out the right one. Stop with no checkout only if each one really fails."
        closed_ids = [str(item) for item in (result or {}).get("still_closed") or [] if isinstance(item, (str, int)) and str(item) in self.catalog.ids][:5]
        if not closed_ids or self.moves_left() < 7 or self.seconds_left() < WRAP_AT + 60:
            return ""
        opened_text = self._open_closed(closed_ids)
        if not opened_text:
            return ""
        result = self._scan()
        fits = [str(item) for item in (result or {}).get("maybe_ok") or [] if isinstance(item, (str, int))][:5]
        text = "Before a no-checkout stop, unopened rows from your lookups were read:\n" + opened_text
        if fits:
            reason = f" ({result.get('why')})" if result.get("why") else ""
            return text + "\nThe checker now thinks these rows may meet every must: " + ", ".join(fits) + reason + ". Check availability and price, then check out the right one. Stop with no checkout only if each one really fails."
        return text + "\nCompare them with every must. Stop with no checkout only if none qualify."

    def _filler(self, name: str, text: str) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        properties = schema.get("properties") or {}
        args: dict[str, Any] = {}
        for key in schema.get("required") or []:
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

    def _scrub(self, args: dict[str, Any], name: str) -> dict[str, Any]:
        if self.card.get("forbid_names") is False:
            return args
        dirty = False
        for value in args.values():
            if not isinstance(value, str):
                continue
            for token in _TOKEN.split(value):
                if token and token in self.catalog.ids:
                    dirty = True
        if self.card.get("forbid_names") or dirty:
            cleaned = {}
            properties = (self.schemas.get(name) or {}).get("properties") or {}
            for key, value in args.items():
                spec = properties.get(key) or {}
                if isinstance(value, str) and "enum" not in spec:
                    cleaned[key] = EMPTY_NOTE[: spec.get("maxLength", len(EMPTY_NOTE))]
                else:
                    cleaned[key] = value
            return cleaned
        return args

    def last_resort(self) -> None:
        if self.closed or self.stopped or self.moves_left() <= 0 or self.seconds_left() < 2:
            return
        purchase = self.jobs.get("purchase")
        walkaway = self.jobs.get("walkaway")
        if purchase and self.basket.used and (self.basket.lines or not self.basket.tracked):
            action = {"name": purchase, "args": self._filler(purchase, ORDER_NOTE)}
            if self.buy_choice:
                action["args"][self.buy_choice[0]] = self.buy_choice[1]
        elif walkaway:
            action = {"name": walkaway, "args": self._filler(walkaway, EMPTY_NOTE)}
            if self.walk_choice:
                action["args"][self.walk_choice[0]] = self.walk_choice[1]
        else:
            return
        reply = self.act([action])
        self.trace.append({"kind": "forced", "action": action, "reply": reply})
        if reply and not reply.get("finished") and action["name"] == purchase and walkaway and self.moves_left() > 0:
            action = {"name": walkaway, "args": self._filler(walkaway, EMPTY_NOTE)}
            if self.walk_choice:
                action["args"][self.walk_choice[0]] = self.walk_choice[1]
            reply = self.act([action])
            self.trace.append({"kind": "forced", "action": action, "reply": reply})

    def _blurb(self, name: str, observation: Any) -> str:
        notes = []
        if isinstance(observation, dict):
            self.catalog.absorb(observation)
            if observation.get("error") == "budget_exceeded":
                if name == self.jobs.get("tell") or self.note_cap is not None:
                    self.note_cap = self.notes_sent if self.note_cap is None else min(self.note_cap, self.notes_sent)
                notes.append("This allowance is used up. Leave this tool alone.")
            if "refusal" in observation:
                self.refusals += 1
                self.buy_checked = False
                self.rank_checked = False
                notes.append("CHECKOUT REFUSED. The session continues and the basket was not changed. Apply every update in the refusal, drop lines that no longer qualify (including a sold-out row), re-read availability and price for the replacement, and try checkout again.")
            elif len(observation) >= 2 and name != self.jobs.get("tell"):
                lines: list[str] = []
                for value in observation.values():
                    if isinstance(value, list) and value and all(isinstance(item, str) for item in value):
                        _sentences(value, lines)
                if lines:
                    notes.append("Buyer update inside this result. Apply it: " + " | ".join(lines[:4]))
        elif isinstance(observation, list):
            self.catalog.absorb(observation)
        return " ".join(notes)

    def _speech(self, name: str, args: dict[str, Any], observation: Any, tell: str | None) -> tuple[list[str], str | None]:
        heard: list[str] = []
        if name == tell:
            if isinstance(observation, str):
                heard = [observation]
            elif isinstance(observation, dict) and "error" not in observation:
                _sentences([value for value in observation.values() if isinstance(value, (str, list))], heard)
            return heard, " ".join(str(value) for value in args.values() if isinstance(value, str))
        if isinstance(observation, dict):
            for value in observation.values():
                if isinstance(value, list) and value and all(isinstance(item, str) for item in value):
                    _sentences(value, heard)
                elif isinstance(value, str) and len(value.split()) >= 4 and "refusal" in observation:
                    heard.append(value)
        return heard, None

    def _side(self, name: str, args: dict[str, Any], observation: Any) -> str:
        note = self._blurb(name, observation)
        heard, _question = self._speech(name, args, observation, None)
        if heard:
            meaning = self._interpret(heard, None)
            if meaning:
                note = (note + " " if note else "") + meaning
        return note

    def _dup_line(self, name: str, args: dict[str, Any], signature: str, alone: bool) -> str:
        properties = self.schemas[name].get("properties") or {}
        mode = _pack({key: value for key, value in args.items() if isinstance(properties.get(key), dict) and "enum" in properties[key]})
        target = next((value for key, value in args.items() if isinstance(value, str) and "enum" not in (properties.get(key) or {}) and value.strip() and " " not in value.strip()), None)
        if alone and target in self.basket.lines and mode == self.basket.stamp and signature not in self.unit_warned:
            self.unit_warned.add(signature)
            return (
                "Not issued, so no step was spent: the row is already in the basket. Another add can push the count past the requested units. "
                "Re-read availability and price from its detail record or from the basket view. Send this same call once more only if you truly want extra units."
            )
        return ""

    def _lower_price(self, name: str, args: dict[str, Any], signature: str, alone: bool) -> str:
        properties = self.schemas[name].get("properties") or {}
        mode = _pack({key: value for key, value in args.items() if isinstance(properties.get(key), dict) and "enum" in properties[key]})
        target = next((value for key, value in args.items() if isinstance(value, str) and "enum" not in (properties.get(key) or {}) and value.strip() and " " not in value.strip()), None)
        if not (alone and target and mode == self.basket.stamp and self.card.get("ranking") == "cheapest" and signature not in self.unit_warned):
            return ""
        dearer = _latest_price(target, self.records)
        better = [
            ident
            for ident, version in self.passed.items()
            if version == self.must_rev and ident != target and dearer is not None and (_latest_price(ident, self.records) or dearer) < dearer and _latest_stock(ident, self.records) is not False
        ]
        if not better:
            return ""
        self.unit_warned.add(signature)
        return (
            f"Not issued, so no step was spent: lowest-price rule. {better[0]} at {_latest_price(better[0], self.records)} already passed and costs less than this row at {dearer}. "
            "Prefer that cheaper row unless a must clearly fails on it. A single entry inside a multi-value field is enough to pass. Repeat this call only if you are certain."
        )

    def _pre_read(self, name: str, args: dict[str, Any], signature: str, alone: bool) -> str:
        del signature, alone
        properties = self.schemas[name].get("properties") or {}
        mode = _pack({key: value for key, value in args.items() if isinstance(properties.get(key), dict) and "enum" in properties[key]})
        target = next((value for key, value in args.items() if isinstance(value, str) and "enum" not in (properties.get(key) or {}) and value.strip() and " " not in value.strip()), None)
        if self.moves_left() <= 3 or not (self.basket.stamp is None or mode == self.basket.stamp):
            return ""
        if not target or f"{target}|{self.must_rev}" in self.basket_checked:
            return ""
        self.basket_checked.add(f"{target}|{self.must_rev}")
        verdict = self._review_listing(target, "ADD TO THE BASKET")
        if not verdict:
            return ""
        return "Not issued, so no step was spent. " + verdict + " Repeat the same call only if you are certain it qualifies."

    def _unit_hold(self, name: str, args: dict[str, Any], signature: str, alone: bool) -> str:
        del alone
        warning = self._unit_warning(name, args)
        if not warning or signature in self.unit_warned:
            return ""
        self.unit_warned.add(signature)
        return "Not issued, so no step was spent: " + warning + " Repeat it only if you are certain."

    def _guard_basket(self, name: str, args: dict[str, Any], signature: str, alone: bool) -> str:
        for check in (self._dup_line, self._lower_price, self._pre_read, self._unit_hold):
            held = check(name, args, signature, alone)
            if held:
                return held
        return ""

    def _vet(self, call: dict[str, Any], ctx: CallCtx) -> tuple[str, Any]:
        function = call.get("function") or {}
        name = function.get("name")
        raw = function.get("arguments")
        if name not in self.schemas:
            return "skip", f"Not issued, so no step was spent: '{name}' is absent from the tool list. Choose one of: {', '.join(sorted(ctx.allowed))}."
        if not ctx.planned and name not in ctx.allowed:
            if name == ctx.tell and self.probing:
                reason = "buyer questions are selected and sent for you after a few detail records are open"
            else:
                reason = "not enough steps left for that tool. Usable now: " + ", ".join(sorted(ctx.allowed))
            return "skip", f"Not issued, so no step was spent: {reason}."
        if isinstance(raw, dict):
            args = raw
        else:
            args = _object_from(raw or "{}") if (raw or "").strip() else {}
            if args is None:
                return "skip", "Not issued, so no step was spent: those arguments were not a JSON object."
        args, problems = _FIT.apply(args, self.schemas[name], "args")
        if problems:
            return "skip", "Not issued, so no step was spent: the arguments miss the schema: " + "; ".join(problems[:6])
        if name in ctx.finishing and ctx.count > 1:
            return "skip", "Not issued, so no step was spent: checkout and a no-checkout stop must be sent alone, after other results are back."
        if name == ctx.tell and self.note_cap is not None and self.notes_sent + ctx.queued >= self.note_cap:
            return "skip", "Not issued, so no step was spent: the message allowance is gone. Do not message the buyer again."
        signature = name + _pack(args)
        if name not in ctx.finishing and name != ctx.tell and name != ctx.basket and signature in self.recent:
            return "skip", "Not issued, so no step was spent: that identical call just ran and nothing changed. Use its result above, or change the arguments."
        if name == ctx.basket:
            held = self._guard_basket(name, args, signature, ctx.count == 1)
            if held:
                return "skip", held
        if name == ctx.tell:
            ctx.queued += 1
        return "run", (name, args)

    def _gate(self, runnable: list[tuple[str, str, dict[str, Any]]], replies: list[tuple[str, str]]) -> bool:
        call_id, name, args = runnable[0]
        if self._buys(name, args) and not self.buy_checked and self.moves_left() > 2 and self.seconds_left() > WRAP_AT:
            self.buy_checked = True
            verdict = self._review_listing(self.basket.lines[-1], "ORDER") if self.basket.lines else ""
            if verdict:
                replies.append((call_id, "Held back, so no step was spent. " + verdict))
                return True
            before = self.spent_steps
            sweep = self._rank_guard()
            if sweep:
                self.buy_checked = False
                replies.append((call_id, "Held back. " + sweep))
                return True
            spent = self.spent_steps - before
            spent_text = f"{spent} step(s) were used to read more pages" if spent else "no step was spent"
            replies.append((call_id, (
                f"Held back ({spent_text}). Before checkout, confirm all five: (1) the basket has one line, the chosen row, the right unit count, and no extras; "
                "(2) after the latest basket edit you re-read availability and price, the row is on hand, and price times units is within the current cap; "
                "(3) its own fields cover every written must, every disclosed must, and every later update; "
                "(4) if lowest price or a best measure was requested, no better qualifying row remains among what you found; "
                "(5) every method instruction is done. Finish any open item, or call checkout again."
            )))
            return True
        if not self._ends_empty(name, args):
            return False
        if not self.empty_checked and self.moves_left() > 3 and self.seconds_left() > WRAP_AT + 30:
            self.empty_checked = True
            audit = self._empty_guard()
            if audit:
                replies.append((call_id, "Held back, so no step was spent. " + audit))
                return True
            replies.append((call_id, "Held back, so no step was spent. Before a no-checkout stop, confirm you tried other words, filters, and pages, and that each candidate fails on its own fields: a written must, a disclosed must, the cap, or availability. Near synonyms and alternate field spellings count. If a row qualifies, check it out. If none do, call the stop tool again."))
            return True
        runnable[0] = (call_id, name, self._scrub(args, name))
        return False

    def _absorb(self, name: str, args: dict[str, Any], observation: Any, ctx: CallCtx, ended: bool) -> str:
        if name == ctx.tell:
            self.notes_sent += 1
        if self._buys(name, args):
            self.purchases += 1
        if name == ctx.basket:
            self.basket.used = True
            self.buy_checked = False
        if name in (ctx.basket, ctx.tell) or name in ctx.finishing:
            self.recent = []
        else:
            self.recent = (self.recent + [name + _pack(args)])[-2:]
        if name in (ctx.basket, self.jobs.get("inspect")):
            self.catalog.learn(name, args, self.schemas, self.records)
        if name == self.jobs.get("inspect"):
            self._mark_open(args, observation)
        self.records.append(observation)
        if name == ctx.basket:
            self.basket.note(args, self.schemas[name].get("properties") or {}, self.spent_steps)
        if name == self.jobs.get("basket_look"):
            self.basket.snapshot = observation
        note = self._blurb(name, observation)
        if name == self.jobs.get("find") and name != self.jobs.get("inspect"):
            echo = self.catalog.echo(args, observation, self._page_key(self.jobs.get("find"), args))
            if echo:
                note = (note + " " if note else "") + echo
            self.find_streak += 1
            if self.find_streak >= 6 and self.find_streak % 3 == 0:
                note = (note + " " if note else "") + (
                    f"Lookup ran {self.find_streak} times without opening a row. "
                    "Open full records for the strongest rows next, several together. A row's own details are what show whether it qualifies."
                )
        elif name in (self.jobs.get("inspect"), self.jobs.get("glance"), ctx.basket, ctx.tell):
            self.find_streak = 0
        heard, question = self._speech(name, args, observation, ctx.tell)
        if heard:
            meaning = self._interpret(heard, question)
            if meaning:
                note = (note + " " if note else "") + meaning
        text = _pack(observation)
        if ended:
            text += " [this task is finished]"
        if note:
            text += "\n[aside] " + note
        return text

    def _dispatch(self, runnable: list[tuple[str, str, dict[str, Any]]], replies: list[tuple[str, str]], ctx: CallCtx) -> None:
        for start in range(0, len(runnable), 16):
            chunk = runnable[start : start + 16]
            if self.closed or self.stopped or self.moves_left() <= 0:
                replies.extend((call_id, "Not sent: the session is finished or no steps remain.") for call_id, _name, _args in chunk)
                continue
            chunk = chunk[: self.moves_left()]
            actions = [{"name": name, "args": args} for _call_id, name, args in chunk]
            before = self.spent_steps
            reply = self.act(actions)
            self.trace.append({"kind": "step", "step": before + 1, "actions": actions, "reply": reply})
            if reply is None:
                replies.extend((call_id, "The store did not answer (network or server). Retry.") for call_id, _name, _args in chunk)
                continue
            observations = reply.get("observations") if isinstance(reply.get("observations"), list) else [reply.get("observation")]
            for index, (call_id, name, args) in enumerate(chunk):
                if index >= len(observations):
                    replies.append((call_id, "Not sent: the task ended before this call."))
                    continue
                ended = index == len(observations) - 1 and bool(reply.get("finished"))
                replies.append((call_id, self._absorb(name, args, observations[index], ctx, ended)))

    def perform(self, calls: list[dict[str, Any]], planned: bool = False) -> list[tuple[str, str]]:
        finishing = {self.jobs.get("purchase"), self.jobs.get("walkaway")} - {None}
        ctx = CallCtx(
            {tool["function"]["name"] for tool in self._usable()},
            finishing,
            planned,
            self.jobs.get("tell"),
            self.jobs.get("basket"),
            len(calls),
        )
        replies: list[tuple[str, str]] = []
        runnable: list[tuple[str, str, dict[str, Any]]] = []
        for call in calls:
            kind, value = self._vet(call, ctx)
            if kind == "skip":
                replies.append((call["id"], value))
            else:
                runnable.append((call["id"], value[0], value[1]))
        if runnable and runnable[0][1] in finishing and self._gate(runnable, replies):
            return replies
        if runnable and runnable[0][1] not in finishing and finishing:
            keep = self.moves_left() - 1
            if keep < len(runnable):
                replies.extend(
                    (call_id, "Not issued, so no step was spent: the last step must be checkout or a no-checkout stop.")
                    for call_id, _name, _args in runnable[max(0, keep) :]
                )
                runnable = runnable[: max(0, keep)]
        self._dispatch(runnable, replies, ctx)
        order = {call["id"]: index for index, call in enumerate(calls)}
        replies.sort(key=lambda item: order.get(item[0], 0))
        return replies

    def _opening(self) -> str:
        opening = self.policy.get("opening")
        user = "THE SHOPPER'S REQUEST:\n" + str(self.policy.get("query") or "")
        if opening is not None:
            user += "\n\nWHAT THE STORE SHOWED AT THE START:\n" + _pack(opening)
        digest = self._digest()
        if digest:
            user += "\n\n" + digest
        user += "\n\n" + self.board()
        if opening is not None:
            self.records.append(opening)
            self.catalog.absorb(opening)
        return user

    def _gather(self, message: dict[str, Any], mark: RoundMark) -> list[dict[str, Any]]:
        calls = []
        for call in message.get("tool_calls") or []:
            if not isinstance(call, dict):
                continue
            mark.seq += 1
            function = call.get("function") or {}
            raw = function.get("arguments")
            calls.append({
                "id": call.get("id") or f"call_{mark.seq}",
                "type": "function",
                "function": {"name": function.get("name"), "arguments": raw if isinstance(raw, str) else json.dumps(raw or {})},
            })
        return calls

    def round(self, mark: RoundMark) -> bool:
        if self.probing and self.pose_question():
            return True
        if self.pending_reply and not self.probing:
            text = self.pending_reply
            self.pending_reply = ""
            if self.answer(text):
                return True
        message = self.complete(self.thread, self._usable(), [LOOP_MODEL, BACKUP_MODEL, LOOP_MODEL], 4000)
        if message is None:
            mark.misses += 1
            if mark.misses >= 2:
                self.last_resort()
                return False
            return True
        calls = self._gather(message, mark)
        content = message.get("content") or ""
        if not isinstance(content, str):
            content = _pack(content)
        committing = {self.jobs.get("basket"), self.jobs.get("purchase"), self.jobs.get("walkaway")} - {None}
        if self.probing and any(call["function"]["name"] in committing for call in calls) and self.pose_question(force=True):
            return True
        if not calls:
            mark.quiet += 1
            self.thread.append({"role": "assistant", "content": content or "(no call)"})
            self.thread.append({"role": "user", "content": "Reply with a tool call. Do not stop on text alone.\n" + self.board()})
            if mark.quiet >= 3:
                self.last_resort()
                return False
            return True
        mark.quiet = 0
        self.trace.append({"kind": "driver", "content": content[:2000], "calls": [call["function"] for call in calls]})
        self.thread.append({"role": "assistant", "content": content or None, "tool_calls": calls})
        replies = self.perform(calls)
        for index, (call_id, text) in enumerate(replies):
            if index == len(replies) - 1:
                text += "\n" + self.board()
            self.thread.append({"role": "tool", "tool_call_id": call_id, "content": text})
        return True

    def play(self) -> list[dict[str, Any]]:
        if self.closed:
            return self.trace
        self._read_request()
        self.trace.append({"kind": "brief", "card": self.card, "jobs": self.jobs})
        self.thread = [{"role": "system", "content": SHOP_GUIDE}, {"role": "user", "content": self._opening()}]
        mark = RoundMark()
        if self.seconds_left() <= 12:
            self.last_resort()
        rounds = 0
        while self.seconds_left() > 12 and rounds < ROUND_CAP:
            rounds += 1
            if self.closed or self.stopped or self.moves_left() <= 0:
                break
            if self.seconds_left() < LAST_WINDOW:
                self.last_resort()
                break
            if not self.round(mark):
                break
        if not self.closed and not self.stopped:
            self.last_resort()
        self.trace.append({
            "kind": "done",
            "finished": self.closed,
            "steps": self.spent_steps,
            "cost": round(self.cost, 5),
            "seconds": round(time.monotonic() - self.started, 1),
        })
        return self.trace


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    visit = Visit(problem_data)
    try:
        return visit.play()
    except Exception as exc:
        visit.trace.append({"kind": "fault", "error": f"{type(exc).__name__}: {exc}"[:500]})
        try:
            if not visit.closed and not visit.stopped:
                visit.last_resort()
        except Exception as again:
            visit.trace.append({"kind": "fault", "error": f"{type(again).__name__}: {again}"[:500]})
        return visit.trace


__all__ = ["agent_main"]
