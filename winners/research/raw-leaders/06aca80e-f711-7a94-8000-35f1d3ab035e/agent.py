"""ORO shopping agent: plans from the request, asks for withheld needs, searches widely, verifies listings,
inspects the final candidates independently, follows shopper and market changes, then orders."""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from os import getenv
from time import monotonic
from typing import Any

from src.agent.proxy_client import ProxyClient

MODELS = {
    "chutes": ["zai-org/GLM-5.2-TEE", "moonshotai/Kimi-K2.6-TEE"],
    "openrouter": ["z-ai/glm-5.2", "moonshotai/kimi-k2.6"],
}
SPEND_CAP_USD = 0.05
CALLS_PER_TURN = 16
OPEN_BATCH = 5
OPEN_LIMIT = 250
SEARCH_LIMIT = 80
JUDGE_CARDS = 18
JUDGE_LIMIT = 120
EPISODE_SECONDS = 150.0
TURN_RESERVE = 6
OVER_REACH = 1.35
OPEN_REACH = 1.6
QUERY_LENGTH = 200
THINK_TOKENS = 3000
MIN_TOKENS = 900
SAID_NEEDED = r"(?:(?:a|an|is|be|it|the)\s+)*(?:required|requirement|needed|necessary|essential|must|need|included|present|chosen|selected|provided)"
NOT_A_PROPERTY = re.compile(r"categor|budget|price|\bstock|availab")
PLAIN_QUESTION = "What will you use it for?"
USE_WORDS = "what you will use it for"
ASK_ALONE = "What {} do you need?"
ASK_BY_USE = "You want {it} for {purpose}. Used that way, what do you need it to have?"
ASK_BY_USE_AGAIN = "Thinking of {purpose}: what should {it} be like?"
ASK_WIDE = 4
ASK_AFTER_PAIR = 2
ASK_AFTER_USE = 1
ASK_AFTER_BOTH = 2
ASK_NARROW = 3
TO_SHOPPER = {"i": "you", "me": "you", "my": "your", "mine": "yours", "myself": "yourself", "we": "you", "us": "you", "our": "your",
              "i'm": "you're", "i've": "you've", "i'll": "you'll", "i'd": "you'd", "am": "are"}
ASK_LIMIT = 10
ASK_MORE = 6
ASK_TURNS = 10
ASK_SHELF = 14
BEST_ROUNDS = 3
FIGURE_LIMIT = 150
FIRM_FIT, SURE_FIT, LIKELY_FIT, UNSURE_FIT, FAINT_FIT = 1.0, 0.85, 0.5, 0.3, 0.1

_proxy = ProxyClient(timeout=90, max_retries=2)


def lowered(text: Any) -> str:
    plain = re.sub(r"(?<=\d)\s?(?:''|\u2033|\u201d|\")(?=[\s,;:/)\]x\u00d7*-]|$)", " inch", str(text or "").lower())
    return " ".join(plain.split())


def word_list(text: Any) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", lowered(text))


def singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        word = word[:-1]
    if len(word) > 4 and word.endswith("ie"):
        return word[:-2] + "y"
    if len(word) > 4 and word.endswith(("ve", "fe")):
        return word[:-2] + "f"
    return word


def closed_up(text: Any) -> str:
    return re.sub(r"(\d)\s+(?=[a-z]{1,4}\b)", r"\1", lowered(text))


def same_word(one: str, other: str) -> bool:
    if one == other:
        return True
    short, long = sorted((one, other), key=len)
    return len(short) >= 4 and not short[0].isdigit() and long.startswith(short) and len(long) - len(short) <= 2


def stems(text: Any) -> set[str]:
    return {singular(w) for w in word_list(closed_up(text))}


def label_key(text: Any) -> str:
    return " ".join(singular(w) for w in word_list(str(text).replace("&", " and ")) if w != "and")


def money(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def tool_spec(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {"type": "function", "function": {"name": name, "description": description,
                                             "parameters": {"type": "object", "properties": properties, "required": required}}}


def strings(description: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": description}


def act(name: str, **args: Any) -> dict:
    return {"name": name, "args": {k: v for k, v in args.items() if v is not None}}


PLAN_TOOL = tool_spec("plan", "Structured reading of the buyer's request.", {
    "item": {"type": "string", "description": "The product kind exactly as the buyer wrote it (no article, no attributes)."},
    "category": {"type": "string", "description": "A catalog category, filled only if the buyer explicitly names one as a category; else empty."},
    "requirements": {"type": "array", "description": "Attributes of the product itself that the request demands.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "Attribute name in the buyer's wording (colour, material, pattern, style, capacity, ...)."},
            "value": {"type": "string", "description": "Demanded value as written, unit included."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Alternative notations of exactly this value (other spelling, equal amount in another unit). Empty if none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Seller synonyms for this value (not a component, not a broader class). Empty if none."}},
        "required": ["property", "value"]}},
    "budget": {"type": "number", "description": "Maximum spend; 0 if no limit is given."},
    "brand": {"type": "string", "description": "A brand that is mandatory. Empty when no brand is given or when one is merely preferred."},
    "priority": {"type": "string", "description": "The buyer's tie-breaker among acceptable products (most/least of something, or cheapest), in their words. Almost every request has one; re-read before leaving it blank."},
    "queries": strings("Six short catalog queries (2-5 words) likely to surface the product: product words plus demanded values, some using a synonym or alternative spelling."),
    "priority_queries": strings("If a tie-breaker exists: up to four extra queries aimed at products that rank best by it; else empty."),
    "doubted_pair": {"type": "array", "items": {"type": "string"}, "maxItems": 2,
                     "description": "If the buyer wishes for two extras and doubts one product offers both: the two wishes, each as value plus what it describes (e.g. 'a leather strap', 'the Acme brand'). Else empty."},
    "purposes": {"type": "array", "items": {"type": "string"}, "maxItems": 3,
                 "description": "Every use or recipient mentioned, one per entry, in the buyer's words. Empty if none."},
    "invitation": {"type": "string", "description": "Verbatim words in which the buyer instructs the assistant to ask them (whether the use changes what is needed) before deciding; empty if there is no such instruction."},
    "look_at": {"type": "integer", "description": "If the buyer demands that at least N suitable options be examined before choosing: N; else 0."},
    "open_properties": {"type": "array", "items": {"type": "string"}, "maxItems": 6,
                        "description": "Attributes of this product kind left unspecified that the buyer might still require, most likely first, each in one to three plain words."},
}, ["item", "requirements", "budget", "priority", "queries", "doubted_pair", "purposes", "invitation", "look_at", "open_properties"])

HEAR_TOOL = tool_spec("hear", "Effect of the buyer's latest message.", {
    "adds": {"type": "array", "description": "Each product attribute the message demands that was not known yet.", "items": {
        "type": "object", "properties": {
            "property": {"type": "string", "description": "Full attribute name as the buyer said it (a part's material keeps the part's name)."},
            "value": {"type": "string", "description": "Only the value as said (an amount with unit); never the attribute name itself, never a word that merely means 'required'."},
            "written": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Alternative notations of exactly this value (other spelling, equal amount in another unit). Empty if none."},
            "alike": {"type": "array", "items": {"type": "string"}, "maxItems": 6, "description": "Seller synonyms for this value (not a component, not a broader class). Empty if none."}},
        "required": ["property", "value"]}},
    "drops": strings("Attributes whose previous demand this message cancels or swaps out."),
    "budget": {"type": "number", "description": "New maximum spend stated in the message; 0 if none."},
    "priority": {"type": "string", "description": "New tie-breaker between acceptable products stated in the message; empty if none."},
    "asks": {"type": "boolean", "description": "True if the message asks the assistant something or awaits a reply."},
    "about": {"type": "string", "description": "Only if the assistant just asked about several attributes and the message supplies a value: which of those attributes it answers, copied as the assistant wrote it. Empty otherwise."},
    "about_change": {"type": "boolean", "description": "True if the message merely reacts to the selected product's price or availability changing."},
    "queries": strings("Up to six short catalog queries using what the message added (include a synonym or alternative spelling); empty if nothing was added."),
}, ["adds", "drops", "budget", "asks", "queries"])

ASK_TOOL = tool_spec("ask_about", "Which product attributes to question the buyer about.", {
    "properties": {"type": "array", "items": {"type": "string"}, "maxItems": 8,
                   "description": "Attributes to ask about next, those most likely to hide a demand first, each in one to three plain words a buyer would use."},
    "measures": strings("One entry per unit listed under 'Amounts': the unit exactly as listed, a colon, then what it measures as a one- or two-word noun "
                        "a buyer would use for that product attribute (for a mass unit: weight) - or 'none' if it is not a measure of the product "
                        "(a piece of a code, a word that just follows a number, a duration). Order: counts and quantities first, lengths and sizes last.")},
    ["properties"])

JUDGE_TOOL = tool_spec("judge", "Per-listing check against every requirement.", {
    "marks": strings("Exactly one short entry per listing, in the given order: the number, then K if it is the requested kind of product or X if not, "
                     "then one letter per requirement in order - Y if the listing's own text states that value, N otherwise. Two requirements example: '3 K YN'."),
    "proof": {"type": "array", "description": "Only for K listings with all requirements Y: where each requirement is stated.", "items": {
        "type": "object", "properties": {
            "n": {"type": "integer", "description": "Listing number."},
            "where": strings("Per requirement in order: title, options, or the fact label exactly as shown."),
            "words": strings("Per requirement in order: the listing's exact text that states it."),
            "rank_value": {"type": "number", "description": "The listing's figure for the buyer's tie-breaker if one is given, else 0."}},
        "required": ["n", "where", "words"]}},
    "queries": strings("If no listing satisfies every requirement: up to five other short queries worth trying; else empty."),
}, ["marks"])

NAMES_TOOL = tool_spec("names", "Which value each text gives for one attribute.", {
    "marks": {"type": "array", "items": {"type": "string"}, "description": "One per text, in order: '<number> <only|among|other|none>'."}},
    ["marks"])

WORDS_TOOL = tool_spec("words", "Seller wording for a value.", {
    "words": {"type": "array", "items": {"type": "string"}, "description": "Up to six, most common first; empty if there are none."}},
    ["words"])

RANK_TOOL = tool_spec("rank", "The tie-breaker figure of each listing.", {
    "values": {"type": "array", "items": {"type": "string"}, "description": "One per listing, in order: '<number> <figure>' with the figure as a bare number in a single unit across listings, or '<number> none' if the listing gives no figure."},
    "better": {"type": "string", "enum": ["higher", "lower"], "description": "Whether higher or lower figures win for this tie-breaker."},
    "unit": {"type": "string", "description": "The single unit all figures use (empty for a plain count)."}},
    ["values", "better", "unit"])

BEST_TOOL = tool_spec("search_better", "Catalog queries aimed at listings that rank higher on the tie-breaker.", {
    "queries": strings("Up to eight new queries of two to six words, none already tried."),
}, ["queries"])

SEARCH_TOOL = tool_spec("search_plan", "Fresh catalog queries.", {
    "queries": strings("Six new queries of two to five words, none already tried."),
}, ["queries"])

PLAN_GUIDE = """Turn a buyer's shopping request into the plan tool, using only what the request says.

item - Copy the buyer's words for the product kind in full and unchanged, keeping words like 'other' and any '&' or '/' (catalog shelves carry such names). Never shorten it or swap it for a broader or narrower kind.

requirements - Any detail the request gives about the product itself is a requirement: material, colour, an amount with its unit (capacity, size, weight, length, piece count, strength), pattern, shape, style, kind or type, an occasion or use stated together with the product, what it must fit or be compatible with, and similar. A type or kind named for the product ('of the ... type') counts too. Requests for one kind of product almost always include such a detail, so re-read before returning an empty list. Use the buyer's name for the attribute; if only the value is given, use the ordinary name for that kind of detail. Keep the value minimal: just the word or the amount (unit in letters), without the attribute name and without the product kind. One phrase yields one requirement; do not split it. Budget, being in stock and category are not requirements, and neither is the reason for buying, which is stated in its own sentence.

doubted_pair - Sometimes the buyer names two extras on top of the hard requirements (typically an attribute value and a brand) and doubts, or leaves open, that a single product has both - said directly, or with the second wish tacked on as something that may not work out. The buyer will say which matters more if asked. Return both wishes. Leave empty when fewer than two such wishes appear: one merely preferred thing (a single preferred brand) is neither a requirement nor a pair, and two words of the product's own name are not two wishes.

purposes - Each use or recipient mentioned (what it is for, who it is for); each may hide a need not yet stated. Requests often give two - in separate sentences, or joined in one sentence, the second sometimes only as an added clause (it is for one thing 'and also' must suit another). Give each as its own entry in the buyer's words, without the linking words, phrased so it can follow 'for' (a camping trip; a child's room; a friend who is moving house). Never split a single purpose into two entries.

invitation - Some requests explicitly tell the assistant to ask the buyer before deciding - to ask, check or confirm whether the purpose changes what the product needs. Copy those exact words. A sentence that only states the purpose, says the purpose might matter, or states what the product must be (in stock, within budget) is not such an instruction: leave empty.

priority - What the buyer wants most or least of among acceptable products - the most or least of some measurable quantity, or the lowest price - in their words. Most requests state one, either in its own sentence or next to the budget; do not miss it.

brand - Only a mandatory brand. A brand that is preferred, or wanted only if available, is not mandatory: leave empty.

look_at - Some requests demand that at least a certain number of suitable options (listings, choices) be opened, compared, checked or reviewed before choosing. Give that number; 0 if none is set.

open_properties - What the request leaves open about the product, in the order to ask. A buyer who holds back a requirement holds back something ordinary for any product - do not judge whether it seems typical for this one. If a stated purpose itself points at an attribute (how it must look, what it must hold, weigh or work with for that use), put that attribute first. Then always follow this order, skipping only what the request already fixes: colour; then which type of the product it is, written as 'type of' plus the product's main word or two (for a kettle: 'type of kettle'; never with 'and' or '&'); then piece count (how many pieces come together); then material; then the amounts this kind of product is sold by, each named by the measure, never by its unit. Nothing else goes before these. Name each in one to four plain words, never as a vague single word that leaves the measure or kind unclear (a bare 'size' is vague). Omit the tie-breaker quantity, the brand, the budget, the category and stock.

priority_queries - If there is a tie-breaker, queries that reach the products ranking best by it (product words plus the kind of amount such listings show).

written / alike - written: the same value in another notation - another spelling (grey: gray) or an equal amount in another unit or wording (1 kg: 1000g, 1 kilo). alike: other words sellers use for that same value (navy: dark blue; sofa: couch), never a component or a broader class.

queries - Searches the way a buyer types them, two to five words, built from the product words and the demanded values. Write amounts as listings do (number joined to unit)."""

HEAR_GUIDE = """You track a conversation between a buyer and a shopping assistant. Given what is known so far and the buyer's newest message, fill the hear tool with what that message changes.
- adds: a product attribute the message demands (attribute plus value), with the attribute in the buyer's words and the value kept minimal (just the word or amount). A purpose by itself is not an attribute; the attribute that purpose calls for is. Budget, category and being in stock are not attributes. written: the same value in another notation (another spelling; an equal amount in another unit: 1 kg is 1000g or 1 kilo). alike: seller synonyms for the same value (navy: dark blue; sofa: couch), never a component or a broader class.
- If the message gives a value without saying which attribute, name the attribute from the value itself (a colour word is a colour, what it is made of is its material, an amount is whatever its unit measures). The buyer may answer about an attribute other than the one just asked about: use the asked attribute's name only when the value can belong to it.
- drops: an attribute whose earlier demand the message swaps out or cancels.
- A message may contain several sentences or lines; read them in order, and for the same attribute the later statement wins.
- A message that swaps one value for another, cancels one, or adds one changes what the buyer wants, even if it is phrased as a question or a request for confirmation (for example ending in 'right?'). Only a swap or a cancellation (instead of, change, switch, forget, no longer, rather than) puts the old attribute into drops. A value added on top of what is known ('it also has to have', 'too', 'as well', 'one more thing') keeps every earlier value, even one for the same attribute: put it in adds and leave drops empty.
- budget: only when the message states a new limit.
- asks: true when the message poses a question to the assistant or expects a reply; a remark needing no reply is false.
- about_change: true when the message reacts to the selected product's availability or price having just changed (the assistant responds by choosing again). Such a message can also change a demand: then fill adds and drops as well.
- queries: two-to-five-word searches combining the product words with the newly added value."""

ASK_GUIDE = """The buyer withholds one product requirement and reveals it only when the assistant asks about that single attribute by name. Decide which attributes to ask about next, in order.
Input: the request, what is known, what has been asked and how the buyer replied, some store listings matching everything known so far, and the fact labels the store uses for this kind of product.
Withheld requirements are ordinary for any product - do not judge whether an attribute seems typical here. Build the list in exactly this order, skipping only what is already known or already asked:
1. colour;
2. the product's own fact labels, in the order shown (the label most listings have comes first), at most six, each named after its label in plain words (a label like 'xyz_type' or 'types_of_xyz' becomes 'xyz type'). Walk down the list and skip only labels about the seller or the offer rather than the product (maker, seller, condition, warranty, shipping), labels holding only the listing's own text or layout, and the colour label;
3. material;
4. which type of the product it is, written as 'type of' plus the product's main word or two (for a kettle: 'type of kettle'; never with 'and' or '&');
5. any other product attribute on which the listings differ.
Amounts never go in this list; fill measures instead, saying what each unit under 'Amounts' measures.
Never list seller or offer details, the tie-breaker quantity, the budget, the category or stock.
Name each attribute in one to three plain words as a buyer would. One attribute per entry: never two combined, never a name containing 'and', 'or' or '&' (for a product named after two things, name the kind after one of them), never a vague single word that leaves the measure or kind unclear (a bare 'size' is vague) - say which measure or kind.
Give at most eight."""

JUDGE_GUIDE = """You compare store listings with a buyer's requirements. For each listing, state whether it is the requested kind of product and, for each requirement in order, whether the listing's own text gives that value.
- A requirement is satisfied when the listing's own text gives the value: the identical word, an ordinary synonym or alternative spelling, or the same amount in another unit.
- Where to read: colour and size come from the options, which describe the exact variant sold (if the options give a different colour or amount, the requirement fails regardless of the title); material and amounts can come from the title, the options or a fact; any other attribute the store keeps as its own fact comes from the fact whose label names that attribute.
- If a listing shows 'the fact named for requirement N', that fact decides requirement N: satisfied if it gives the value, failed if it gives something else - unless the options give the value.
- A fact that gives the value decides it even when the title seems to say otherwise. A value that is missing is not satisfied; never assume it.
- An amount counts if it is one of several measures given for the variant (40*30*5cm gives 5 cm; a range such as 4-6cm includes 5 cm). An amount filed under a fact for a different quantity does not count.
- marks: one entry per listing, in order: '<number> <K or X> <Y or N per requirement>'.
- proof: only for K listings with every requirement Y - the location (title, options, or the fact label exactly as shown) and the exact text giving each value; rank_value is the listing's figure for the buyer's tie-breaker if one exists.
Mark all listings, in order."""

NAMES_GUIDE = """You read what a listing's text says about a single attribute of the product (its colour, or its material). Answer each numbered text with one word:
- only: the text names the wanted value - the same word or another seller word for that same value - and no other value of that attribute.
- among: the text names the wanted value alongside another value of that attribute (two colours, two materials), so it is unclear which applies.
- other: the text names a value of that attribute, but not the wanted one.
A shade or tint of the wanted colour (dark, light, off-, or a describing word in front) counts as the wanted colour; a name combining two different colours is another colour.
The variant text describes the exact product sold: a material it names is the product's material, whatever the title says.
- none: the text names no value of that attribute.
Consider only the attribute asked about; sizes, codes, counts and other details are not its values. Answer every text, in order."""

WORDS_GUIDE = """A buyer wants a specific value for a product attribute. List other words or notations sellers put in listing titles and variant names for that same value: synonyms and alternative spellings of a word, or the same amount in other units and notations. Only words meaning that exact value - not a component, a shade or a broader class of it."""

RANK_GUIDE = """A buyer stated what makes one acceptable product better than another. For each listing, find in its own text (options first, then facts, then title) the figure this tie-breaker concerns, and write it as a bare number in one shared unit across all listings (convert as needed). The options describe the exact variant sold: if they give the figure, that is the figure regardless of the title (titles often list amounts for every variant). Write none if the listing gives no such figure; never guess. One entry per listing: its number, then the figure."""

BEST_GUIDE = """Among store listings that satisfy every requirement, a buyer wants the one ranking best by their tie-breaker (most of something, largest, longest, ...). The assistant already has some acceptable listings. Write catalog queries that could surface acceptable listings ranking even higher.
Input: the request, the requirements, the tie-breaker, the best figures found so far with the text of the listings holding them, and the queries already tried.
- Listings show such figures in the title or variant name. A query containing a figure written as listings write it surfaces listings that show it - and sellers write it both attached to its unit and separated, which the catalog treats as different words. So build queries from the product words, the demanded values and a tie-breaker figure better than the best so far: several steps beyond it, one figure per query, some attached and some separated.
- A title listing several amounts covers the variants sold under it: if such a title shows an amount better than the best found, query that title's main words with that amount and the demanded values.
- Add one query using the words sellers use for the better end of that tie-breaker.
- Keep queries short and never repeat one already tried."""

SEARCH_GUIDE = """The assistant has not yet found a store listing that satisfies all of the buyer's requirements. From the request, the requirements, the queries already tried and the titles seen so far, write new short catalog queries likely to reach a listing satisfying all of them: combine the demanded values with each other and with words such listings use in their titles, use other seller words for a value, and try the values without the product words. Never repeat a query already tried."""

class Reader:

    def __init__(self) -> None:
        provider = getenv("INFERENCE_PROVIDER", "chutes")
        self.models = MODELS.get(provider, MODELS["chutes"])
        self.spent = 0.0
        self.calls = 0

    def out_of_budget(self) -> bool:
        return self.spent >= SPEND_CAP_USD

    def fill(self, guide: str, text: str, tool: dict, max_tokens: int, second: bool = False, think: bool = False) -> dict | None:
        name = tool["function"]["name"]
        for model in (self.models[1:] if second else self.models):
            body = {"model": model, "temperature": 0, "max_tokens": max(max_tokens, MIN_TOKENS) + (THINK_TOKENS if think else 0),
                    "messages": [{"role": "system", "content": guide}, {"role": "user", "content": text}],
                    "tools": [tool], "tool_choice": {"type": "function", "function": {"name": name}}}
            body["reasoning"] = {"enabled": think} if re.search(r"glm|kimi", model, re.I) else {"effort": "low"}
            reply = _proxy.post("/inference/chat/completions", json_data=body)
            self.calls += 1
            if not isinstance(reply, dict):
                continue
            usage = reply.get("usage") or {}
            cost = usage.get("cost")
            if isinstance(cost, (int, float)):
                self.spent += float(cost)
            else:
                self.spent += (int(usage.get("prompt_tokens") or 0) + 4 * int(usage.get("completion_tokens") or 0)) * 1e-6
            parsed = self._arguments(reply, name)
            if parsed is not None:
                return parsed
        return None

    @staticmethod
    def _closed(raw: str) -> dict | None:
        cuts = [i + 1 for i, ch in enumerate(raw) if ch in "]}\""]
        for cut in reversed(cuts[-400:]):
            head, stack, quoted, escaped = raw[:cut].rstrip().rstrip(","), [], False, False
            for ch in head:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    quoted = not quoted
                elif not quoted and ch in "[{":
                    stack.append("]" if ch == "[" else "}")
                elif not quoted and ch in "]}" and stack:
                    stack.pop()
            if quoted:
                continue
            try:
                parsed = json.loads(head + "".join(reversed(stack)))
            except ValueError:
                continue
            if isinstance(parsed, dict):
                return parsed
        return None

    @staticmethod
    def _arguments(reply: dict, name: str) -> dict | None:
        try:
            message = reply["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            return None
        for call in message.get("tool_calls") or []:
            raw = (call.get("function") or {}).get("arguments")
            try:
                parsed = json.loads(raw) if isinstance(raw, str) else raw
            except (TypeError, ValueError):
                parsed = Reader._closed(raw) if isinstance(raw, str) else None
            if isinstance(parsed, dict):
                return parsed
        content = message.get("content")
        if isinstance(content, str) and "{" in content:
            try:
                parsed = json.loads(content[content.index("{"): content.rindex("}") + 1])
            except ValueError:
                return None
            if isinstance(parsed, dict):
                return parsed.get(name) if isinstance(parsed.get(name), dict) else parsed
        return None


class Counter:

    def __init__(self, problem: dict) -> None:
        environment = problem["environment"]
        self.binding = dict(environment["binding"])
        policy = environment["policy_view"]
        self.request = str(policy.get("query") or "")
        self.tools = {t["function"]["name"]: t["function"] for t in policy.get("tools") or [] if isinstance(t, dict) and "function" in t}
        self.turn_limit = int(policy.get("max_steps") or 20)
        self.group_size = max(1, min(CALLS_PER_TURN, int(policy.get("max_calls_per_turn") or 1)))
        self.task = str(problem.get("problem_id") or problem.get("id") or "task")
        self.turn = 0
        self.over = False
        self.dialogue: list[dict] = []
        self.rows: dict[tuple[str, str], dict] = {}
        self.row_order: list[tuple[str, str]] = []
        self.shown_at: dict[tuple[str, str], int] = {}
        self.shelf: dict[tuple[str, str], str] = {}
        self.pages: dict[str, dict] = {}
        self.stock: dict[tuple[str, str], dict] = {}
        self.cart: list[tuple[str, str]] = []
        self.adds = 0
        self.heard: list[str] = []

    def turns_left(self) -> int:
        return self.turn_limit - self.turn

    def has(self, tool: str) -> bool:
        return tool in self.tools

    def send(self, actions: list[dict]) -> list[dict]:
        actions = [a for a in actions if a["name"] in self.tools][: self.group_size]
        if not actions or self.over or self.turns_left() <= 0:
            return []
        self.turn += 1
        group = f"{self.task}-turn-{self.turn}"
        envelope = {**self.binding, "call_id": group, "idempotency_key": group, "turn": self.turn,
                    "calls": [{"call_id": f"{group}-{i}", "action": {"name": a["name"], "args": a["args"]}} for i, a in enumerate(actions, start=1)]}
        result = _proxy.post("/environment/call", json_data=envelope)
        if not isinstance(result, dict) or not isinstance(result.get("calls"), list):
            self.over = True
            self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": None})
            return []
        self.dialogue.append({"role": "assistant", "content": "", "tool_calls": actions, "environment_result": result})
        observations = []
        for action, call in zip(actions, result["calls"]):
            step = call.get("observation") if isinstance(call, dict) else None
            step = step if isinstance(step, dict) else {}
            observation = step.get("observation") if isinstance(step.get("observation"), dict) else {}
            if step.get("done") is True:
                self.over = True
            self._learn(action, observation)
            observations.append(observation)
        said = result.get("user_message")
        if isinstance(said, dict) and str(said.get("content") or "").strip():
            self.heard.append(str(said["content"]).strip())
        return observations

    def _note(self, product_id: Any, sku: Any, price: Any, in_stock: Any) -> None:
        if product_id is None or sku is None:
            return
        entry = self.stock.setdefault((str(product_id), str(sku)), {})
        entry["turn"] = self.turn
        if isinstance(price, (int, float)) and not isinstance(price, bool):
            entry["price"] = float(price)
        if isinstance(in_stock, bool):
            entry["in_stock"] = in_stock

    def _learn(self, action: dict, observation: dict) -> None:
        name = action["name"]
        if name in ("search", "filter"):
            for row in observation.get("results") or []:
                if isinstance(row, dict) and row.get("product_id") and row.get("sku"):
                    key = (str(row["product_id"]), str(row["sku"]))
                    if key not in self.rows:
                        self.rows[key] = row
                        self.row_order.append(key)
                        self.shown_at[key] = self.turn
                    if name == "filter" and action["args"].get("category"):
                        self.shelf.setdefault(key, str(action["args"]["category"]))
                    self._note(key[0], key[1], row.get("price"), row.get("in_stock"))
        elif name in ("view", "compare"):
            for page in ([observation] if name == "view" else observation.get("compared") or []):
                if isinstance(page, dict) and page.get("product_id"):
                    self.pages[str(page["product_id"])] = page
                    for variant in page.get("variants") or []:
                        if isinstance(variant, dict):
                            self._note(page["product_id"], variant.get("sku"), variant.get("price"), variant.get("in_stock"))
        elif name == "inspect_stock":
            self._note(observation.get("product_id"), observation.get("sku"), observation.get("price"), observation.get("in_stock"))
        elif name == "add_to_cart":
            added = observation.get("added") if isinstance(observation.get("added"), dict) else None
            if added:
                key = (str(added.get("product_id")), str(added.get("sku")))
                if key not in self.cart:
                    self.cart.append(key)
                    self.adds += 1
                self._note(key[0], key[1], added.get("price"), added.get("in_stock"))


INSPECT_WIDTH = 8
INSPECT_CALLS = 4
INSPECT_SPEND_USD = 0.10
INSPECT_GRACE = 45.0
FACTS_CHARS = 900

INSPECT_TOOL = tool_spec("inspect", "Requirement-by-requirement reading of store listings.", {
    "marks": strings("One entry per listing, in the order shown: the listing's number, a space, then one letter per "
                     "requirement in order - S when the listing's text states that value for the variant on sale, C when "
                     "it states a different value, A when it says nothing that settles it. Example for three "
                     "requirements: '2 SAS'."),
}, ["marks"])

INSPECT_GUIDE = """You check store listings for a buyer before money is spent. You get the buyer's requirements and, for each listing, its title, catalog category, brand, recorded facts, and the option text of the exact variant that would be bought.

For every listing and every requirement, in order, write one letter:
S - the listing's own text gives the required value for this variant. Accept the same value in another spelling, singular or plural, a common seller synonym, or an exact unit conversion (1 l = 1000 ml, 1 kg = 1000 g, 1 in = 2.54 cm).
C - the text gives a different value for that property: a neighbouring shade or size (off white is not beige; 1.5 cm is not 1.6 cm), the same figure with another unit that shares its letters (5 layer is not 5 l), another type of the thing (a measuring tape is not a level), or a value that only a different variant of the listing has.
A - nothing in the text settles the requirement either way.

Rules:
- The variant's options describe what is actually sold. When the title lists several choices (3/5/6 layer, S/M/L), only the variant's options decide which one this is.
- A product that is only an accessory for, or compatible with, the required thing does not state the required thing's values.
- Judge each requirement on its own. Do not guess, and do not mark S because a listing looks suitable overall."""


class Inspector:

    def __init__(self, errand: "Errand") -> None:
        self.errand = errand
        self.marks: dict[tuple, str] = {}
        self.calls = 0
        self.widened = False

    def signature(self) -> tuple:
        e = self.errand
        return tuple((lowered(r["property"]), lowered(r["value"])) for r in e.requirements)

    def card(self, number: int, key: tuple[str, str]) -> str:
        e = self.errand
        page = e.counter.pages.get(key[0]) or {}
        facts = json.dumps(page.get("facts") or {}, ensure_ascii=False)[:FACTS_CHARS]
        path = " > ".join(str(p) for p in (page.get("category_path") or [])[-2:])
        return (f"Listing {number}\n  title: {str(page.get('title') or '')[:220]}\n  category: {path}\n"
                f"  brand: {page.get('brand') or ''}\n  facts: {facts}\n  variant options: {e.variant_of(key).get('options') or ''}")

    def read(self, keys: list[tuple[str, str]], second: bool = False) -> dict[tuple[str, str], str]:
        e = self.errand
        sig = self.signature()
        if not sig:
            return {}
        known = {k: self.marks[(k, sig)] for k in keys if (k, sig) in self.marks and not second}
        todo = [k for k in keys if k not in known and k[0] in e.counter.pages][:INSPECT_WIDTH]
        if not todo or self.calls >= INSPECT_CALLS or e.reader.spent >= INSPECT_SPEND_USD:
            return known
        self.calls += 1
        wanted = "\n".join(f"{i}. {r['property']}: {r['value']}" for i, r in enumerate(e.requirements, 1))
        text = (f"What the buyer asked for: {e.counter.request}\nKind of item: {e.item}\n\nRequirements, in order:\n{wanted}\n\n"
                + "\n\n".join(self.card(i, k) for i, k in enumerate(todo, 1)))
        answer = e.reader.fill(INSPECT_GUIDE, text, INSPECT_TOOL, 700, second=second) or {}
        marks = answer.get("marks")
        if isinstance(marks, str):
            marks = re.split(r"[\n;,]+", marks)
        size = len(sig)
        for entry in marks if isinstance(marks, list) else []:
            found = re.match(r"\s*(?:listing\s*)?(\d+)\D*?([SCAsca]+)\s*$", str(entry))
            if not found:
                continue
            number, letters = int(found.group(1)), found.group(2).upper()
            if 1 <= number <= len(todo) and len(letters) == size:
                known[todo[number - 1]] = letters
                if not second:
                    self.marks[(todo[number - 1], sig)] = letters
        return known

    @staticmethod
    def score(letters: str | None) -> tuple[int, int]:
        if letters is None:
            return (0, 99)
        return (letters.count("C"), letters.count("A"))

    def choose(self, order: list[tuple[str, str]]) -> tuple[tuple[str, str] | None, bool]:
        e = self.errand
        leader = order[0]
        try:
            marks = self.read(order[: INSPECT_WIDTH * 2])
        except Exception as exc:
            e.note(f"inspection failed: {type(exc).__name__}: {exc}")
            return leader, False
        if leader not in marks:
            return leader, False
        lead_score = self.score(marks[leader])
        if lead_score == (0, 0):
            return leader, False
        clean = [k for k in order if self.score(marks.get(k)) == (0, 0)]
        if clean:
            again = self.read([leader, clean[0]], second=True)
            if self.score(again.get(leader, marks[leader])) != (0, 0) and self.score(again.get(clean[0], "S" * len(self.signature()))) == (0, 0):
                e.note(f"inspection: {leader} {marks[leader]} passed over for {clean[0]}")
                return clean[0], False
            return leader, False
        if not self.widened and e.counter.turns_left() > TURN_RESERVE + 4:
            self.widened = True
            e.grace = INSPECT_GRACE
            e.search_asks = min(e.search_asks, 1)
            e.search_room = max(e.search_room, len(e.sent) + 16)
            e.open_room = max(e.open_room, len(e.counter.pages) + 40)
            e.judge_room = max(e.judge_room, e.judged_count + 36)
            e.add_queries(e.value_queries(), first=True)
            e.note(f"inspection: no clean candidate among {len(marks)} ({marks[leader]} for the leader): searching again")
            if not e.rethink_searches():
                e.look(rounds=2, enough=1)
            return None, True
        best = min((k for k in order if k in marks), key=lambda k: (self.score(marks[k]), order.index(k)))
        if self.score(marks[best])[0] < lead_score[0]:
            e.note(f"inspection: {leader} {marks[leader]} conflicts; {best} {marks[best]} conflicts less")
            return best, False
        return leader, False


class Errand:
    def __init__(self, problem: dict) -> None:
        self.counter = Counter(problem)
        self.reader = Reader()
        self.started = monotonic()
        self.grace = 0.0
        self.inspector = Inspector(self)
        self.item = ""
        self.category = ""
        self.requirements: list[dict] = []
        self.budget: float | None = None
        self.brand = ""
        self.listed: list[tuple[str, str]] = []
        self.priority = ""
        self.queries: list[str] = []
        self.sent: set[str] = set()
        self.shelf_words_used = 0
        self.questions_asked = 0
        self.verdicts: dict[tuple[str, str], dict] = {}
        self.judged_under = ""
        self.judged_count = 0
        self.search_room = SEARCH_LIMIT
        self.open_room = OPEN_LIMIT
        self.judge_room = JUDGE_LIMIT
        self.gone: set[tuple[str, str]] = set()
        self.pending_line = ""
        self.owed_reaction = False
        self.reader_asked = False
        self.own_cache: dict = {}
        self.part_cache: dict = {}
        self.widened = False
        self.named_as: dict[tuple, str] = {}
        self.name_checks = 0
        self.awaiting_answer = False
        self.probed: set[str] = set()
        self.lenient = False
        self.shelf_cache: tuple[int, str] = (-1, "")
        self.shelf_said = ""
        self.kin_done: set[str] = set()
        self.pair_fallback = ""
        self.pair_chosen = False
        self.told_to_ask = False
        self.pair_question = ""
        self.pair_wishes: list[str] = []
        self.pair_open = False
        self.pair_again = False
        self.filed_cache: dict[str, tuple[int, set[str]]] = {}
        self.use_asked: set[int] = set()
        self.use_again: set[int] = set()
        self.use_twice: set[int] = set()
        self.by_use: set[str] = set()
        self.use_drew_nothing = False
        self.property_asks = 0
        self.set_aside: list[dict] = []
        self.pending_filters: list[dict] = []
        self.search_asks = 0
        self.rank_asks = 0
        self.figures: dict[tuple[str, str], float | None] = {}
        self.kin_swept: set[str] = set()
        self.figure_unit = ""
        self.counted_cache: dict[tuple, tuple[bool, float | None]] = {}
        self.figure_room = FIGURE_LIMIT
        self.better = ""
        self.lost_titles: set[str] = set()
        self.changed_at = 0
        self.unanswered: list[str] = []
        self.added_on: set[str] = set()
        self.purposes: list[str] = []
        self.invited = False
        self.to_ask: list[str] = []
        self.first_thoughts: list[str] = []
        self.asked: list[str] = []
        self.asked_log: list[tuple[str, str]] = []
        self.current_ask = ""
        self.current_other = ""
        self.current_names: list[str] = []
        self.asked_wide: list[str] = []
        self.narrow = 0
        self.alone = 0
        self.early_tries = 0
        self.again: list[str] = []
        self.held_back = 0
        self.fresh_rounds = 0
        self.measure_units: dict[str, set[str]] = {}
        self.needs_found = 0
        self.needs_expected = 1
        self.shelf_reads = 0
        self.first_found_at = 0
        self.reasked: set[str] = set()
        self.last_question = ""
        self.plain_pending = False
        self.plain_asked = False
        self.use_unheard = False
        self.led: list[int] = []
        self.leading: int | None = None
        self.purposes_met: set[int] = set()
        self.fresh: dict[str, list[str]] = {}
        self.answers: list[str] = []
        self.fresh_limit: set[str] = set()
        self.took_back: dict[str, str] = {}
        self.opening: list[dict] = []
        self.opening_budget: float | None = None
        self.stand_in: tuple[str, str] | None = None
        self.named_nearest: tuple[str, str] | None = None
        self.over_noted = False
        self.went_ahead = False
        self.changed_early = False
        self.moved_on = False
        self.reply_sent: tuple[int, str] | None = None
        self.replies_again = 0
        self.spoke_of_use = False
        self.look_at = 0
        self.looked_under = ""

    def note(self, text: str) -> None:
        self.counter.dialogue.append({"role": "assistant", "content": f"note: {text}"})

    def late(self) -> bool:
        return monotonic() - self.started > EPISODE_SECONDS + self.grace

    def can_think(self) -> bool:
        return not self.reader.out_of_budget()

    def read_request(self) -> str:
        request = self.counter.request
        plan = self.reader.fill(PLAN_GUIDE, f"The shopper's request:\n{request}", PLAN_TOOL, 900) or {}
        if not [r for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]:
            again = self.reader.fill(PLAN_GUIDE, f"The shopper's request:\n{request}", PLAN_TOOL, 700, second=True) or {}
            if again.get("requirements"):
                plan = {**plan, **{k: v for k, v in again.items() if v}} if plan else again
        self.item = str(plan.get("item") or "").strip()
        self.category = str(plan.get("category") or "").strip()
        self.requirements = [self.requirement(r) for r in plan.get("requirements") or [] if isinstance(r, dict) and str(r.get("value") or "").strip()]
        self.requirements = [dict(r, stated=True) for r in self.requirements if not NOT_A_PROPERTY.search(lowered(f"{r['property']} {r['value']}"))]
        uses = [lowered(" ".join(str(w).split())) for w in plan.get("purposes") or [] if str(w).strip()]
        whole = lowered(" ".join(request.split()))
        rest = whole
        for use in uses:
            rest = rest.replace(use, " ")

        def same_root(a: str, b: str) -> bool:
            shared = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            return shared >= 5 and shared * 10 >= 7 * min(len(a), len(b))

        def only_the_use(value: str) -> bool:
            words = [w for w in word_list(lowered(value)) if len(w) >= 4]
            if not words or re.search(r"\d", value) or rest == whole:
                return False
            in_use = all(any(w == u or same_root(w, u) for use in uses for u in word_list(use)) for w in words)
            return in_use and not any(w == u or same_root(w, u) for w in words for u in word_list(rest))

        self.requirements = [r for r in self.requirements if not only_the_use(r["value"])]
        self.beside: list[str] = []
        for r in list(self.requirements):
            use = self.beside_a_purpose(request, r, uses)
            if use:
                self.requirements.remove(r)
                self.beside.append(use)
        self.budget = money(plan.get("budget"))
        if self.budget is None:
            amounts = [float(m.replace(",", "")) for m in re.findall(r"(\d[\d,]*\.\d{2})", request)]
            self.budget = max(amounts) if amounts else None
        self.brand = str(plan.get("brand") or "").strip()
        self.listed = [(m.group(1), m.group(2)) for m in re.finditer(r"(\d{6,})::([\w-]+)", request)]
        self.priority = self.grounded_priority(plan.get("priority"), request)
        if self.priority:
            most = self.name_words(self.priority)
            self.requirements = [r for r in self.requirements if re.search(r"\d", r["value"])
                                 or not (self.name_words(r["value"]) - {"the", "a", "an"} <= most and self.name_words(r["property"]) & most)]
        self.add_queries(self.value_queries() + list(plan.get("queries") or []))
        if self.priority:
            self.add_queries([q for q in plan.get("priority_queries") or [] if isinstance(q, str)][:4])
        pair = [" ".join(str(w).split()) for w in plan.get("doubted_pair") or [] if str(w).strip()][:2]
        purposes = ([" ".join(str(w).split()) for w in plan.get("purposes") or [] if str(w).strip()] + self.beside)[:3]
        self.note(f"plan item={self.item!r} requirements={self.requirements} budget={self.budget} pair={pair} purposes={purposes} "
                  f"priority={self.priority!r} invitation={plan.get('invitation')!r} open={plan.get('open_properties')}")
        if not self.queries:
            self.add_queries([" ".join(word_list(request)[:5])])
        purposes = [p for i, p in enumerate(purposes) if not any(i != j and self.within(p, q) and (not self.within(q, p) or j < i)
                                                                for j, q in enumerate(purposes))]
        self.purposes = purposes
        try:
            self.look_at = max(0, min(8, int(plan.get("look_at") or 0)))
        except (TypeError, ValueError):
            self.look_at = 0
        quoted = " ".join(str(plan.get("invitation") or "").split()).strip(" .\"'")
        asking = [w for w in word_list(lowered(quoted)) if len(w) >= 4]
        of_a_purpose = sum(any(same_root(w, u) or w == u for p in purposes for u in word_list(lowered(p))) for w in asking)
        apart = (len(quoted.split()) >= 2 and self.plain_quotes(quoted) in self.plain_quotes(request)
                 and lowered(quoted.split()[0]) not in ("who", "whom", "whose", "which", "that")
                 and not any(self.within(quoted, p) or self.within(p, quoted) for p in purposes)
                 and of_a_purpose * 2 < max(1, len(asking)))
        asks_me = r"\b(?:ask|check|confirm|consult|tell)\b[^.?!]{0,24}\bme\b|\blet me know\b|\bif that\b|\bjust say\b"
        self.told_to_ask = bool(re.search(asks_me, self.plain_quotes(request)))
        of_the_pair = any(self.content_words(w) and self.content_words(w) <= self.content_words(quoted) for w in pair)
        if apart and len(purposes) < 2 and not re.search(asks_me, self.plain_quotes(quoted)) and not of_the_pair:
            words = quoted.split()
            start = next((i for i, w in enumerate(words) if lowered(w) in ("a", "an", "the", "my", "our") or (lowered(w).endswith("ing") and len(w) > 5)), None)
            if start is not None and len(words) - start >= 3:
                purposes = purposes + [" ".join(words[start:])]
                self.purposes = purposes
                apart = False
        if len(purposes) < 2:
            purposes = purposes + self.unread_purposes(request, purposes, pair)[: 2 - len(purposes)]
            self.purposes = purposes
        self.invited = apart and not purposes
        self.needs_expected = max(1, min(2, len(purposes)))
        self.queue_properties(["colour"] + [w for w in plan.get("open_properties") or [] if isinstance(w, str)])
        self.to_ask.sort(key=lambda name: not re.search(r"colou?r", name))
        self.first_thoughts = self.to_ask[:4]
        said = set(word_list(request))
        wishes = [[x for x in word_list(w) if x not in ("the", "a", "an", "of", "as", "its", "it", "to", "be", "with")] for w in pair]
        spoken = all(words and sum(x in said for x in words) * 2 >= len(words)
                     and any(x in said and (len(x) >= 3 or x[0].isdigit()) for x in words) for words in wishes)
        if len(pair) == 2 and spoken and len(" ".join(pair).split()) <= 16 and not self.mistaken_pair(pair, purposes):
            wished = lowered(" ".join(pair))
            self.set_aside = [r for r in self.requirements if lowered(r["value"]) in wished]
            self.requirements = [r for r in self.requirements if lowered(r["value"]) not in wished]
            self.pair_fallback = PLAIN_QUESTION
            if self.brand and set(word_list(self.brand)) <= set(word_list(wished)):
                self.brand = ""
            self.pair_wishes = list(pair)
            self.pair_question = f"Which matters more to you: {pair[0]} or {pair[1]}?"
            return self.pair_question
        if self.invited or not self.to_ask:
            return PLAIN_QUESTION
        return self.next_question()

    def beside_a_purpose(self, request: str, requirement: dict, uses: list[str]) -> str:
        words = [w for w in word_list(lowered(requirement["value"])) if len(w) >= 4]
        if not words or re.search(r"\d", requirement["value"]) or not uses:
            return ""
        named = {singular(w) for w in word_list(self.item) if len(w) >= 3}
        found = ""
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("\u2019", "'").split())):
            said = word_list(sentence)
            if not all(w in said for w in words):
                continue
            if (re.search(r"\d", sentence) or {singular(w) for w in said} & named
                    or not any(len(self.content_words(use) & self.content_words(sentence)) >= 2 for use in uses)):
                return ""
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*", sentence):
                if not all(w in word_list(clause) for w in words):
                    continue
                tokens = clause.strip(" .!").split()
                start = next((i for i, w in enumerate(tokens) if lowered(w).endswith("ing") and len(w) > 5), None)
                position = next((i for i, w in enumerate(tokens) if words[0] in lowered(w)), None)
                if start is None or position is None or start >= position:
                    return ""
                found = " ".join(tokens[start:])
        return found

    def unread_purposes(self, request: str, purposes: list[str], pair: list[str]) -> list[str]:
        known = [self.content_words(p) for p in purposes]
        taken = [self.content_words(r["value"]) for r in self.requirements] + [self.content_words(w) for w in pair]
        priority = self.content_words(self.priority)
        named = self.content_words(self.item) | self.content_words(self.category) | {singular(w) for w in word_list(self.item) if len(w) >= 3}
        out: list[str] = []
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(str(request).replace("\u2019", "'").split())):
            lead = re.match(r"(?:since|because|as)\s+(?:i'm|i am|we're|we are)\s+([^,]{8,80}),", lowered(sentence))
            if lead and lowered(lead.group(1)).split()[0].endswith("ing"):
                found = lead.group(1).strip()
                words = self.content_words(found)
                if words and not words & named and not any(len(k & words) >= 2 for k in known) and not any(t and t <= words for t in taken):
                    out.append(found)
                    known.append(words)
            if re.search(r"\d", sentence) or sentence.rstrip().endswith("?"):
                continue
            for clause in re.split(r",\s*(?:and|but|while)\s+|;\s*", sentence):
                said = self.content_words(clause)
                if (NOT_A_PROPERTY.search(lowered(clause)) or any(len(k & said) >= 2 or (k and k <= said) for k in known)
                        or any(t and t <= said for t in taken) or len(priority & said) >= 2
                        or re.search(r"\b(?:ask|check|confirm|justify|order|choose|pick|select|find)\b", lowered(clause))):
                    continue
                for link in re.finditer(r"\b(?:for|match(?:es|ing)?|follow(?:s|ing)?|correspond(?:s|ing)?|based on|goal is|purpose is|use is|meant|intended)\b", lowered(clause)):
                    words = clause[link.end():].strip(" .!").split()
                    start = next((i for i, w in enumerate(words) if lowered(w) in ("a", "an", "the", "my", "our")
                                  or (lowered(w).endswith("ing") and len(w) > 5)), None)
                    if start is None or len(words) - start < 3:
                        continue
                    found = " ".join(words[start:])
                    if self.content_words(found) & named:
                        continue
                    if not any(self.within(found, o) for o in out):
                        out.append(found)
                        known.append(self.content_words(found))
                    break
        if out:
            self.note(f"purposes the request gives besides: {out}")
        return out

    def queue_properties(self, names: list[str], first: bool = False, compared: bool = False) -> None:
        fresh: list[str] = []
        settled = [self.name_words(r["property"]) for r in self.requirements + self.set_aside]
        taken = [self.name_words(p) for p in self.asked + ([] if first else self.to_ask)]
        for name in names:
            raw = lowered(str(name).replace("_", " "))
            if re.search(r"[&/,+]|\b(?:and|or)\b", raw):
                continue
            text = " ".join(word_list(raw))
            words = self.name_words(text)
            if not words or len(text.split()) > 4 or NOT_A_PROPERTY.search(text) or "brand" in words:
                continue
            if any(len(self.content_words(text) & self.content_words(purpose)) >= 2 for purpose in self.purposes):
                continue
            if not compared and self.content_words(text) & self.content_words(self.priority):
                continue
            if any(words == other for other in taken + [self.name_words(f) for f in fresh]):
                continue
            if any(words <= other or other <= words for other in settled if other):
                continue
            beside = next((i for i, f in enumerate(fresh) if len(words) >= 2 and len(self.name_words(f)) >= 2
                           and (words < self.name_words(f) or self.name_words(f) < words)), None)
            if beside is None:
                fresh.append(text)
            else:
                fresh.insert(beside + 1, text)
        if first:
            kept = [p for p in self.to_ask if not any(self.name_words(p) == self.name_words(f) for f in fresh)]
            self.to_ask = fresh + kept
        else:
            self.to_ask += fresh

    def open_names(self) -> list[str]:
        known = self.asked + [r["property"] for r in self.requirements + self.set_aside]
        return [n for n in self.to_ask if not any(self.name_words(n) == self.name_words(other) for other in known)]

    def next_property(self, plain: bool = False) -> str:
        open_names = self.open_names()
        short = [n for n in open_names if len(n.split()) <= 2 or n.split()[0] == "type"] if plain else []
        name = (short or open_names or [""])[0]
        self.to_ask = [n for n in self.to_ask if n in open_names and n != name]
        if name:
            self.asked.append(name)
        return name

    def next_question(self) -> str:
        by_use = self.use_question()
        if by_use:
            return by_use
        name = self.next_property()
        self.current_names, self.leading = ([name] if name else []), None
        self.property_asks += bool(name)
        self.current_ask, self.current_other = name, ""
        return ASK_ALONE.format(self.spoken(name)) if name else ""

    def use_question_left(self) -> bool:
        return any(i not in self.purposes_met and (i not in self.use_asked or i in self.use_again) and self.said_back(i)
                   for i in range(min(2, len(self.purposes))))

    def use_question(self) -> str:
        indices = range(min(2, len(self.purposes)))
        for again in (False, True):
            for index in indices:
                said = self.said_back(index)
                if index in self.purposes_met or not said or (index not in self.use_again if again else index in self.use_asked):
                    continue
                self.use_asked.add(index)
                if again:
                    self.use_again.discard(index)
                    self.use_twice.add(index)
                self.current_names, self.leading = [], index
                self.current_ask = self.current_other = ""
                plain = bool(self.item) and len(self.item.split()) <= 3 and not re.search(r"[&/,+]|\b(?:and|or)\b", self.item)
                question = (ASK_BY_USE_AGAIN if again else ASK_BY_USE).format(it=f"the {self.item}" if plain else "it", purpose=said)
                self.by_use.add(question)
                return question
        return ""

    @staticmethod
    def spoken(name: str) -> str:
        words = str(name).split()
        last = words[-1] if words else ""
        if last.endswith(("series", "species")):
            pass
        elif len(last) > 4 and last.endswith("ies"):
            last = last[:-3] + "y"
        elif len(last) > 4 and last.endswith(("ches", "shes", "sses", "xes")):
            last = last[:-2]
        elif len(last) > 3 and last.endswith("s") and not last.endswith(("ss", "us", "is")):
            last = last[:-1]
        return " ".join(words[:-1] + [last])

    def go_over(self) -> bool:
        again = [n for n in dict.fromkeys(self.asked_wide) if n in self.asked][: 2 * ASK_NARROW]
        if self.narrow or not again or self.needs_found:
            return False
        self.narrow = 1
        self.asked = [p for p in self.asked if p not in again]
        self.to_ask = again + [n for n in self.to_ask if n not in again]
        return True

    def said_back(self, index: int) -> str:
        text = " ".join(str(self.purposes[index]).replace("\u2019", "'").split()).strip(" .\"")
        head = text.split(",")[0]
        text = head if len(head.split()) >= 3 else text
        words = text.split()
        while words and lowered(words[0]) in ("for", "to", "as", "it's", "its"):
            words = words[1:]
        out = [TO_SHOPPER.get(lowered(w), w) for w in words[:16]]
        return " ".join(out) if len(out) >= 2 else ""

    def purpose_of(self, line: str, asked_for: int | None = None) -> int | None:
        open_ones = [i for i in range(min(2, len(self.purposes))) if i not in self.purposes_met]
        said = self.content_words(line)
        shared = {i: len(self.content_words(self.purposes[i]) & said) for i in open_ones}
        ranked = sorted(open_ones, key=lambda i: (-shared[i], i != asked_for))
        if ranked and not shared[ranked[0]] and asked_for in open_ones:
            return asked_for
        return ranked[0] if ranked else None

    def put(self, question: str) -> dict:
        self.last_question = question
        self.pair_open = bool(self.pair_question) and question == self.pair_question
        self.plain_asked = self.plain_asked or question == PLAIN_QUESTION
        self.spoke_of_use = question == PLAIN_QUESTION or USE_WORDS in question
        self.questions_asked += 1
        self.awaiting_answer = True
        return act("message", content=question[:400])

    def listen(self) -> tuple[bool, bool]:
        if self.awaiting_answer and not self.counter.heard:
            self.awaiting_answer = False
            self.answered("", 0, spoke_of_else=False)
        return self.hear()

    def wants_to_ask(self) -> bool:
        counter = self.counter
        if self.needs_found and self.questions_asked >= self.first_found_at + ASK_MORE:
            return False
        if self.narrow > ASK_NARROW:
            return False
        if self.pair_chosen and not self.needs_found and self.questions_asked > ASK_AFTER_PAIR:
            return False
        if (self.use_drew_nothing and self.property_asks >= (0 if self.pair_chosen else ASK_AFTER_USE) and not self.use_question_left()
                and not self.plain_pending):
            return False
        if self.needs_found and self.use_asked and self.property_asks >= ASK_AFTER_BOTH and not self.use_question_left():
            return False
        return (self.needs_found < self.needs_expected and self.questions_asked < ASK_LIMIT and counter.has("message")
                and not counter.over and counter.turns_left() > ASK_TURNS and not self.late()
                and not [k for k in counter.cart if k != self.stand_in])

    def shelf_properties(self) -> str:
        counter = self.counter
        pages = [p for p in counter.pages.values() if self.in_category(p)] or list(counter.pages.values())
        fitting = [k for k in self.verdicts if self.fits_words(k) and self.affordable(k)]
        shown, titles = [], set()
        for key in fitting + [k for k in self.verdicts if k not in fitting and (self.verdicts[k] or {}).get("kind_ok")]:
            title = lowered((counter.pages.get(key[0]) or {}).get("title"))
            if (title, self.variant_of(key).get("options")) in titles or len(shown) >= 12:
                continue
            if len(shown) >= 4 and key not in fitting:
                break
            titles.add((title, self.variant_of(key).get("options")))
            shown.append(key)
        labels: dict[str, dict[str, int]] = {}
        for page in pages:
            for label, value in (page.get("facts") or {}).items():
                seen = labels.setdefault(str(label), {})
                for entry in self.entries(value)[:4]:
                    seen[entry] = seen.get(entry, 0) + 1
        lines = []
        ranked = sorted(labels.items(), key=lambda kv: (-(len(kv[1]) > 1), -sum(kv[1].values()), kv[0]))
        for label, values in ranked[:ASK_SHELF]:
            top = sorted(values.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
            lines.append(f"- {label} ({sum(values.values())} listings): " + ", ".join(v[:24] for v, _ in top))
        cards = "\n".join(self.card(i, key) for i, key in enumerate(shown, start=1)) or "(none read yet)"
        units = "\n".join(f"- {unit} ({count} listings, {figures} different figures)" for unit, count, figures in self.shelf_units()) or "(none)"
        return (f"Listings that meet what is known so far:\n{cards}\n\n"
                f"Fact labels on the {len(pages)} listings of this kind read:\n" + ("\n".join(lines) or "(none)")
                + f"\n\nAmounts the names and options of these listings state, by unit:\n{units}")

    def shelf_units(self) -> list[tuple[str, int, int]]:
        counter = self.counter
        pages = [p for p in counter.pages.values() if self.in_category(p)] or list(counter.pages.values())
        known = {self.unit_word(m.group(2)) for r in self.requirements + self.set_aside for form in self.forms(r)
                 for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        seen: dict[str, tuple[set[int], set[float]]] = {}
        for index, page in enumerate(pages):
            text = " / ".join([lowered(page.get("title"))] + [lowered(v.get("options")) for v in page.get("variants") or []])
            for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s?([a-z]{1,10})\b", text):
                unit = self.unit_word(m.group(2))
                listings, figures = seen.setdefault(unit, (set(), set()))
                listings.add(index)
                figures.add(float(m.group(1)))
        rows = [(unit, len(listings), len(figures)) for unit, (listings, figures) in seen.items()
                if unit not in known and len(listings) >= 3 and len(figures) >= 2]
        return sorted(rows, key=lambda row: (-row[1], row[0]))[:8]

    @staticmethod
    def unit_word(word: str) -> str:
        return word[:-1] if len(word) == 3 and word.endswith("s") else singular(word)

    def read_shelf(self) -> None:
        if self.shelf_reads >= 4 or not self.counter.pages or not self.can_think() or (self.shelf_reads and len(self.open_names()) >= ASK_WIDE):
            return
        self.shelf_reads += 1
        self.judge()
        asked = "\n".join(f"- {question} -> {result}" for question, result in self.asked_log) or "(nothing yet)"
        still = "\n".join(f"- {name}" for name in self.to_ask) or "(none)"
        text = (f"{self.state_text()}\nPurposes named in the request: {'; '.join(self.purposes) or '(none)'}\n\n"
                f"Already asked:\n{asked}\n\nThought of before the listings were read, not asked yet:\n{still}\n\n{self.shelf_properties()}")
        answer = self.reader.fill(ASK_GUIDE, text, ASK_TOOL, 300) or {}
        names = answer.get("properties")
        names = re.split(r"[\n;,]+", names) if isinstance(names, str) else (names or [])
        shown = {unit for unit, _, _ in self.shelf_units()}
        measures: list[str] = []
        for entry in answer.get("measures") or [] if isinstance(answer.get("measures"), list) else []:
            unit, _, measure = str(entry).partition(":")
            measure = " ".join(word_list(measure))
            unit = self.unit_word((re.findall(r"[a-z]+", lowered(unit)) or [""])[0])
            if unit in shown and measure and measure != "none" and measure.split()[0] != "how" and len(measure.split()) <= 3:
                self.measure_units.setdefault(measure, set()).add(unit)
                if measure not in measures:
                    measures.append(measure)
        self.note(f"ask about: {names} measures: {measures}")
        if measures or [n for n in names if isinstance(n, str) and n.strip()]:
            first = [n for n in self.to_ask if n in self.first_thoughts]
            colour = [n for n in first if re.search(r"colou?r", n)]
            listed = [n for n in names if isinstance(n, str)]
            mixed: list[str] = []
            for index in range(max(len(listed), 3)):
                mixed += measures[index: index + 1] if index < 3 else []
                mixed += listed[index: index + 1]
            self.to_ask = colour
            self.queue_properties(mixed[:4])
            self.queue_properties([n for n in first if n not in colour])
            self.queue_properties(mixed[4:] + measures[3:])
            self.queue_properties(measures, compared=True)

    def find_out(self) -> None:
        counter = self.counter
        opening = True
        while self.wants_to_ask():
            if self.cart_early() or self.reply_early():
                opening = True
                continue
            if counter.pages:
                self.read_shelf()
            if self.questions_asked and not counter.pages and counter.rows and self.held_back < 2:
                self.held_back += 1
                question = ""
            elif self.plain_pending or (not self.needs_found and not self.plain_asked and not self.use_unheard
                                        and not self.purposes and self.questions_asked >= ASK_LIMIT - 1):
                question, self.plain_pending = PLAIN_QUESTION, False
            else:
                question = self.next_question()
                if not question and counter.pages and self.shelf_reads < 4:
                    self.read_shelf()
                    question = self.next_question()
                if not question and counter.pages and self.go_over():
                    question = self.next_question()
            if not question and counter.pages and not self.needs_found and not self.plain_asked and not self.use_unheard and not self.purposes:
                question = PLAIN_QUESTION
            if not question:
                if counter.pages or not counter.rows:
                    break
                question = ""
            work: list[dict] = []
            room = counter.group_size - (1 if question else 0)
            if opening:
                work = self.to_open(room * OPEN_BATCH)[:room]
            if not work:
                work = self.shelf_filters(room // 2)
                work += self.next_searches(room - len(work))
                if not work:
                    work = self.to_open(room * OPEN_BATCH)[:room]
            opening = not opening
            if not question and not work:
                break
            calls = ([self.put(question)] if question else []) + work
            counter.send(calls)
            self.listen()

    def cart_early(self) -> bool:
        counter = self.counter
        if (counter.cart or self.early_tries >= 3 or not counter.pages or counter.over or self.late()
                or not counter.has("add_to_cart") or counter.turns_left() < ASK_TURNS + 4):
            return False
        if self.pair_fallback or self.pair_chosen or self.set_aside:
            return False
        self.early_tries += 1
        self.judge()
        meeting = [k for k in self.verdicts if self.affordable(k) and self.meets_opening(k)]
        keys = [k for k in meeting if all(self.reliance(k, r) >= FIRM_FIT for r in self.opening)]
        if not keys and self.early_tries >= 2:
            keys = meeting
        if not keys:
            return False

        shelf = [p for p in counter.pages.values() if self.in_category(p)] or list(counter.pages.values())
        seen_in: dict[str, int] = {}
        for page in shelf:
            for word in self.content_words(str(page.get("title") or "")):
                seen_in[word] = seen_in.get(word, 0) + 1

        def plainly(key: tuple[str, str]) -> tuple:
            price = (counter.stock.get(key) or {}).get("price") or 0.0
            words = self.content_words(str((counter.pages.get(key[0]) or {}).get("title") or ""))
            usual = sum(seen_in.get(w, 0) for w in words) / max(1, len(words))
            return (-sum(self.plain(key, r) + self.exact(key, r) for r in self.opening), -round(usual, 1), price)
        wanted_now = set(self.ranked())
        key = min(keys, key=lambda k: plainly(k)[:1] + (k in wanted_now,) + plainly(k)[1:])
        title = str((counter.pages.get(key[0]) or {}).get("title") or "")[:50]
        self.note(f"early cart: {key} {title!r} {self.variant_of(key).get('options')!r} turn={counter.turn} of {len(keys)} meeting the request as written")
        group = [act("add_to_cart", product_id=key[0], sku=key[1])]
        if counter.has("inspect_stock"):
            group.append(act("inspect_stock", product_id=key[0], sku=key[1]))
        group += self.next_searches(counter.group_size - len(group))
        counter.send(group)
        if key not in counter.cart:
            return True
        self.stand_in = key
        seen = counter.stock.get(key) or {}
        price = seen.get("price")
        self.hear()
        if seen.get("in_stock") is False or (self.budget is not None and isinstance(price, float) and price > self.budget + 1e-9):
            self.gone.add(key)
            self.owed_reaction = True
            self.pending_line = ""
        return True

    def settle_early(self) -> None:
        counter = self.counter
        for _ in range(3):
            if counter.cart or counter.over or self.early_tries >= 3 or counter.turns_left() < ASK_TURNS + 4 or self.late():
                break
            if not counter.pages or self.early_tries:
                more = self.to_open(counter.group_size * OPEN_BATCH)[: counter.group_size] or self.next_searches(counter.group_size)
                if not more:
                    break
                counter.send(more)
                self.hear_quietly()
            self.cart_early()
        self.reply_early()

    def reply_early(self) -> bool:
        counter = self.counter
        if not self.unanswered or not counter.cart or counter.over or not counter.has("message") or counter.turns_left() <= ASK_TURNS:
            return False
        lines = self.unanswered[-4:]
        said = "\n".join(f"- {line}" for line in lines)
        if not self.holds_now(said)[0]:
            return False
        self.unanswered = []
        room = counter.group_size - 1
        work = self.to_open(room * OPEN_BATCH)[:room] or self.next_searches(room)
        turn = counter.turn
        self.answer(said, beside=work)
        if counter.turn == turn:
            return False
        self.pending_line = ""
        self.hear()
        return True

    @staticmethod
    def content_words(text: str) -> set[str]:
        return {singular(w) for w in word_list(text) if len(w) >= 4} - {"that", "what", "with", "this", "from", "have", "them", "they", "their"}

    def grounded_priority(self, priority: Any, source: str) -> str:
        text = " ".join(str(priority or "").split())
        words, have = self.content_words(text), self.content_words(source)
        if not words:
            return ""
        if re.search(r"\b(cheap|price|cost|expensive|afford)", lowered(text)):
            return text if words <= have else ""
        return text if words & have else ""

    def mentions(self, line: str, requirement: dict) -> bool:
        said = stems(line) | self.name_words(line)
        named = self.name_words(requirement["property"])
        if named and named <= said:
            return True
        return any(set(form.split()) <= said for form in self.forms(requirement) if form)

    @staticmethod
    def plain_quotes(text: Any) -> str:
        return lowered(text).replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')

    def within(self, inner: str, outer: str) -> bool:
        words = self.content_words(inner)
        return bool(words) and words <= self.content_words(outer)

    def is_wish(self, value: str) -> bool:
        words = {singular(w) for w in word_list(value)}
        return bool(words) and any(words <= {singular(w) for w in word_list(wish)} for wish in self.pair_wishes)

    def mistaken_pair(self, pair: list[str], purposes: list[str]) -> bool:
        said = [self.content_words(p) for p in purposes]
        priority = self.content_words(self.priority)
        named = self.content_words(self.item) | self.content_words(self.category)
        if all(self.content_words(w) and self.content_words(w) <= named for w in pair):
            return True
        return any(any(self.content_words(w) & s for s in said) or len(self.content_words(w) & priority) >= 2 for w in pair)

    @staticmethod
    def requirement(raw: dict) -> dict:
        def texts(name: str) -> list[str]:
            return [str(w).strip() for w in raw.get(name) or [] if str(w).strip()][:6] if isinstance(raw.get(name), list) else []
        value = re.sub(r"(\d)\s*(?:\"|\u201d|\u2033|'')", r"\1 inch", str(raw.get("value") or "").strip())
        name = lowered(raw.get("property"))
        if re.fullmatch(r"\d+(?:\.\d+)?", value) and re.fullmatch(r"[a-z]{1,3}", name.strip()):
            value = f"{value} {name.strip()}"
        filed = not re.search(r"\d", value) and not re.search(r"colou?r|material", name)
        written = texts("written")
        written += [form for form in Errand.turned(value) if closed_up(form) not in {closed_up(w) for w in written}]
        return {"filed": filed, "property": str(raw.get("property") or "").strip(), "value": value,
                "written": written, "alike": texts("alike")}

    @staticmethod
    def turned(value: str) -> list[str]:
        found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([cmk]?[lgm])", lowered(value).strip())
        if not found:
            return []
        number, unit = float(found.group(1)), found.group(2)
        if len(unit) == 2 and unit[0] == "m" and number >= 1000:
            number, unit = number / 1000, unit[1]
        elif len(unit) == 2 and unit[0] == "k":
            number, unit = number * 1000, unit[1]
        elif unit in ("l", "g") and number != int(number):
            number, unit = number * 1000, "m" + unit
        else:
            return []
        if abs(number * 100 - round(number * 100)) > 1e-6:
            return []
        return [f"{number:g}{unit}"]

    def state_text(self) -> str:
        lines = [f"Request: {self.counter.request}", f"Item: {self.item}",
                 "Requirements: " + ("; ".join(f"{r['property']} = {r['value']}" for r in self.requirements) or "(none)"),
                 f"Budget: {self.budget if self.budget is not None else 'none'}"]
        if self.changed_at:
            lines.insert(1, "The shopper has changed some of this since: where the request and the lines below differ, only the "
                            "requirements and the budget below hold now.")
        if self.priority:
            lines.append(f"Priority between fitting items: {self.priority}")
        return "\n".join(lines)

    def add_queries(self, queries: list, first: bool = False) -> None:
        fresh = []
        for query in queries:
            text = lowered(" ".join(str(query or "").split())[:QUERY_LENGTH])
            if text and text not in self.sent and text not in self.queries and text not in fresh:
                fresh.append(text)
        self.queries = fresh + self.queries if first else self.queries + fresh

    def values(self) -> list[str]:
        out = []
        for requirement in self.requirements:
            named = self.name_words(requirement["property"])
            words = word_list(closed_up(requirement["value"]))
            if re.search(r"\d[.,]\d", requirement["value"]):
                words = [w.strip(".,;:()") for w in closed_up(requirement["value"]).split() if w.strip(".,;:()")]
            kept = [w for w in words if singular(w) not in named]
            if kept and not re.search(r"\d", " ".join(kept)) and all(len(w) <= 3 for w in kept):
                kept = []
            out.append(" ".join(kept or words))
        return out

    def item_words(self) -> list[str]:
        return [w for w in word_list(self.category or self.item) if len(w) >= 3 and w not in ("and", "the", "for", "with", "other")]

    def value_queries(self) -> list[str]:
        values, item = self.values(), self.category or self.item
        label = self.store_label()
        if label and values and lowered(label) != lowered(item):
            self.add_queries([f"{' '.join(values)} {label}", f"{values[-1]} {label}"])
        if not values or not item:
            return [item] if item else []
        every, newest = " ".join(values), values[-1]
        out = [f"{every} {item}", f"{newest} {item}", f"{values[0]} {item}"]
        head = (self.item_words() or [""])[-1]
        for requirement in self.requirements:
            for other in (requirement.get("written") or [])[:3]:
                if closed_up(other) != closed_up(requirement["value"]):
                    turned = " ".join(closed_up(other if r is requirement else r["value"]) for r in self.requirements)
                    out.append(f"{turned} {item}")
                    if head and len(item.split()) > 1 and re.search(r"\d", other) and other in self.turned(requirement["value"]):
                        out.append(f"{turned} {head}")
        out += [f"{every} {w}" for w in self.item_words()[:3]]
        if len(values) >= 2:
            out.append(every)
        out += [f"{newest} {w}" for w in self.item_words()[:2]]
        earlier = " ".join(values[:-1])
        whole = " ".join(word_list(closed_up(self.requirements[-1]["value"])))
        if whole and not re.search(r"\d", whole):
            head, _, tail = whole.rpartition(" ")
            turned = tail[:-1] if tail.endswith("s") and len(tail) > 3 else tail + "s"
            forms = ([whole] if whole != newest else []) + [f"{head} {turned}".strip()]
            out[3:3] = [" ".join(f"{earlier} {form} {item}".split()) for form in forms]
        for other in (self.requirements[-1].get("alike") or [])[:2]:
            if closed_up(other) != closed_up(self.requirements[-1]["value"]):
                out.append(" ".join(f"{earlier} {closed_up(other)} {item}".split()))
        return out

    def shelf_queries(self, count: int) -> list[str]:
        titles = [self.counter.rows[k].get("title") for k in self.counter.shelf if k in self.counter.rows]
        titles += [p.get("title") for p in self.counter.pages.values() if self.in_category(p)]
        if len(titles) < 3 or not self.requirements:
            return []
        known = set(self.item_words()) | {w for v in self.values() for w in word_list(closed_up(v))}
        counts: dict[str, int] = {}
        for title in titles:
            for word in set(word_list(title)):
                if len(word) >= 4 and not word.isdigit() and word not in known:
                    counts[word] = counts.get(word, 0) + 1
        common = [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2]
        chosen = common[self.shelf_words_used: self.shelf_words_used + count]
        self.shelf_words_used += len(chosen)
        every, newest = " ".join(self.values()), self.values()[-1]
        head = (self.item_words() or [""])[-1]
        out = ([f"{w} {every}" for w in chosen] + [f"{w} {every} {head}" for w in chosen[: count // 2]]
               + [f"{w} {newest}" for w in chosen[: count // 2]])
        apart = re.sub(r"(\d)([a-z])", r"\1 \2", every)
        if apart != every:
            out[1:1] = [f"{w} {apart}" for w in chosen[:3]]
        return out

    def kin_titles(self) -> list[str]:
        return list(dict.fromkeys(lowered((self.counter.pages.get(k[0]) or {}).get("title")) for k in self.verdicts if self.fits_words(k)))

    def kin_pending(self) -> bool:
        return len(self.kin_done) < 4 and any(title not in self.kin_done for title in self.kin_titles())

    def kin_queries(self) -> list[str]:
        every = " ".join(self.values())
        out = []
        for key in [k for k in self.verdicts if self.fits_words(k)]:
            page = self.counter.pages.get(key[0]) or {}
            title = lowered(page.get("title"))
            if title in self.kin_done or len(self.kin_done) >= 4:
                continue
            self.kin_done.add(title)
            words = word_list(title)
            if len(words) < 2:
                continue
            out += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.item} {' '.join(words[:3])}"]
            if len(words) > 10:
                out.append(f"{every} {' '.join(words)}")
            options = " ".join(word_list(self.variant_of(key).get("options")))
            if options:
                out.append(f"{options} {' '.join(words[:10])}")
            brand = lowered(page.get("brand"))
            if brand and brand not in ("none", "no brand", "oem"):
                out.append(f"{every} {brand} {self.item}")
            out.append(f"{every} {' '.join(words[:2])}")
            elsewhere = {w for row in self.counter.rows.values() if lowered(row.get("title")) != title for w in word_list(row.get("title"))}
            own = sorted((w for w in dict.fromkeys(words) if len(w) >= 5 and not w[0].isdigit() and w not in elsewhere), key=len, reverse=True)
            if own:
                out.append(own[0])
        return out

    def variant_queries(self) -> list[str]:
        out = []
        for key, verdict in list(self.verdicts.items()):
            if len(self.probed) >= 4:
                break
            if not verdict.get("kind_ok") or verdict.get("by") != "words" or not self.requirements:
                continue
            levels = [self.plain(key, r) for r in self.requirements]
            off = [r for r, level in zip(self.requirements, levels) if level < 1]
            rest = [level for r, level in zip(self.requirements, levels) if level >= 1]
            if not off or len(rest) != len(self.requirements) - len(off):
                continue
            if any(self.kind(r) not in ("colour", "amount") for r, level in zip(self.requirements, levels) if level < 1):
                continue
            title = lowered((self.counter.pages.get(key[0]) or {}).get("title"))
            if not title or title in self.probed:
                continue
            self.probed.add(title)
            words = " ".join(word_list(title)[:10])
            for requirement in off:
                for word in [closed_up(requirement["value"])] + list(requirement.get("alike") or [])[:2]:
                    out.append(f"{word} {words}")
        return out

    def label_guesses(self) -> list[str]:
        base = self.category or self.item
        if not base:
            return []

        def plural(word: str) -> str:
            if word.endswith("s"):
                return word
            if re.search(r"(x|ch|sh)$", word):
                return word + "es"
            if re.search(r"ife$", word):
                return word[:-2] + "ves"
            if re.search(r"(?:[lr]f|[oe]af)$", word):
                return word[:-1] + "ves"
            if re.search(r"[^aeiou]y$", word):
                return word[:-1] + "ies"
            return word + "s"

        out = []
        parts = base.split()
        for skip in range(min(3, len(parts))):
            phrase = " ".join(parts[skip:])
            if skip and not re.match(r"[A-Za-z]{3}", phrase):
                continue
            last = re.sub(r"([A-Za-z]+)(\W*)$", lambda m: plural(m.group(1)) + m.group(2), phrase)
            every = re.sub(r"([A-Za-z]+)(?=\s*(?:&|/|,|\band\b)|\W*$)", lambda m: plural(m.group(1)), phrase)
            out += [phrase, last, every] if not skip else [last]
        return list(dict.fromkeys(out))

    def store_label(self) -> str:
        named = self.named_shelf()
        if named:
            return named
        if self.counter.shelf:
            return next(iter(self.counter.shelf.values()))
        wanted = {label_key(self.category), label_key(self.item)} - {""}
        for page in self.counter.pages.values():
            for label in page.get("category_path") or []:
                if label_key(label) in wanted:
                    return str(label)
        return ""

    def shelf_filters(self, count: int = 4) -> list[dict]:
        label = self.store_label()
        if not label or not self.counter.has("filter") or self.budget is None:
            return []
        out = []
        for share in (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.08, 0.04):
            tag = f"filter|{lowered(label)}|{share}"
            if tag not in self.sent and len(out) < count and len(self.sent) < self.search_room:
                self.sent.add(tag)
                out.append(act("filter", category=label, max_price=round(self.budget * share, 2), in_stock=True, k=10))
        return out

    def queue_filters(self) -> None:
        brand = next((r["value"] for r in self.requirements if "brand" in lowered(r["property"])), None)
        label = self.store_label()
        for category in ([label] if label else self.label_guesses()[:2]):
            self.pending_filters.append(act("filter", category=category, brand=brand, max_price=self.budget, in_stock=True, k=10))
        if brand:
            self.pending_filters.append(act("filter", brand=brand, max_price=self.budget, in_stock=True, k=10))

    def next_searches(self, room: int) -> list[dict]:
        out = self.pending_filters[:room] if self.counter.has("filter") else []
        self.pending_filters = self.pending_filters[len(out):] if out else []
        while self.queries and len(out) < room and len(self.sent) < self.search_room:
            query = self.queries.pop(0)
            if query in self.sent:
                continue
            self.sent.add(query)
            out.append(act("search", query=query, k=10, in_stock=True))
        return out

    @staticmethod
    def listed_fields(answer: dict | None) -> dict:
        answer = dict(answer or {})
        for name in ("adds", "drops", "queries"):
            if isinstance(answer.get(name), str):
                try:
                    answer[name] = json.loads(answer[name])
                except ValueError:
                    answer[name] = []
            if not isinstance(answer.get(name), list):
                answer[name] = []
        return answer

    def hear(self) -> tuple[bool, bool]:
        changed = asks = False
        while self.counter.heard:
            line = self.counter.heard.pop(0)
            parts = [part.strip() for part in line.split("\n") if part.strip()]
            if len(parts) > 1:
                self.counter.heard[:0] = parts
                continue
            before = [(r["property"], r["value"]) for r in self.requirements]
            held, changed_so_far = list(self.requirements), changed
            limit_before = self.budget
            said = f"{self.state_text()}\n\n"
            if self.awaiting_answer and self.last_question:
                said += f"The assistant had just asked: {self.last_question}\n"
            said += f"The shopper's new line:\n{line}"
            if self.awaiting_answer and self.restates_budget(line):
                heard = self.listed_fields(None)
                if line != self.shelf_said:
                    self.shelf_said, self.shelf_cache = line, (-1, "")
            else:
                heard = self.listed_fields(self.reader.fill(HEAR_GUIDE, said, HEAR_TOOL, 1500))

                swap = re.search(r"\binstead of\b", lowered(line))

                def real_adds(reading: dict) -> list[dict]:
                    kept = []
                    for a in reading.get("adds") or []:
                        value = lowered(a.get("value")) if isinstance(a, dict) else ""
                        if not isinstance(a, dict):
                            continue
                        if re.fullmatch(SAID_NEEDED, value):
                            continue
                        named = {w for n in self.asked[-4:] for w in self.name_words(n)}
                        if self.awaiting_answer and value and (self.name_words(value) <= named or self.name_words(value) == self.name_words(self.item)):
                            continue
                        if swap and value and value in lowered(line)[swap.end():] and value not in lowered(line)[:swap.start()]:
                            continue
                        kept.append(a)
                    return kept
                found = [a for a in heard.get("adds") or [] if isinstance(a, dict)]
                if len(real_adds(heard)) < len(found) or (self.awaiting_answer and not found):
                    again = self.listed_fields(self.reader.fill(HEAR_GUIDE, said, HEAR_TOOL, 1500, second=True))
                    if real_adds(again):
                        heard = again
                if any(isinstance(a, dict) and re.fullmatch(SAID_NEEDED, lowered(a.get("value"))) for a in heard.get("adds") or []):
                    mended = []
                    for a in heard["adds"]:
                        words = str(a.get("property") or "").split() if isinstance(a, dict) else []
                        if words and re.fullmatch(SAID_NEEDED, lowered(a.get("value"))) and len(words) >= 2 and self.says_value(line, words[-1]):
                            a = dict(a, property=" ".join(words[:-1]), value=words[-1])
                        mended.append(a)
                    heard["adds"] = mended
                if heard.get("adds") and not real_adds(heard) and self.awaiting_answer:
                    said_so = re.search(r"\bthe ([a-z0-9 \-]+?) (?:is|are) (?:required|needed|necessary|essential|a must)\b", lowered(line))
                    named = self.name_words(self.item) | {w for n in self.asked[-4:] for w in self.name_words(n)}
                    left = [w for w in word_list(said_so.group(1)) if singular(w) not in named and w not in ("of", "a", "an")] if said_so else []
                    asked_for = next((n for n in reversed(self.asked[-4:]) if self.name_words(n) & self.name_words(said_so.group(1))), "") if said_so else ""
                    if left and len(left) <= 3 and asked_for:
                        heard["adds"] = [{"property": asked_for, "value": " ".join(left)}]
                if heard.get("adds"):
                    heard["adds"] = real_adds(heard)
            answering, self.awaiting_answer = self.awaiting_answer, False
            nothing = answering and not any(heard.get(k) for k in ("adds", "drops", "budget", "priority", "about_change"))
            if nothing and len(self.current_names) == 2:
                heard["asks"] = False
            given = replaced = 0
            withdrawn = []
            if heard.get("about_change") is True:
                heard["budget"] = 0
            adds_on = self.adds_on(line)
            if adds_on:
                heard["drops"] = []
            for name in heard.get("drops") or []:
                kept = [r for r in self.requirements if lowered(r["property"]) != lowered(name) or not self.mentions(line, r)]
                changed = changed or len(kept) != len(self.requirements)
                replaced += len(self.requirements) - len(kept)
                withdrawn += [r for r in self.requirements if r not in kept]
                self.requirements = kept
            added = [lowered(a.get("value")) for a in heard.get("adds") or [] if isinstance(a, dict) and str(a.get("value") or "").strip()
                     and not NOT_A_PROPERTY.search(lowered(f"{a.get('property')} {a.get('value')}"))]
            if heard.get("drops") and added and not withdrawn:
                said = stems(line)
                gone = [r for r in self.requirements if lowered(r["value"]) not in added and stems(r["value"])
                        and stems(r["value"]) <= said and self.says_value(line, r["value"])
                        and not re.search(r"\bstill\b[^.!?]*" + re.escape(lowered(r["value"])), lowered(line))]
                if len(gone) == 1:
                    self.requirements = [r for r in self.requirements if r is not gone[0]]
                    withdrawn += gone
                    replaced += 1
                    changed = True
            if withdrawn and not added:
                for old in withdrawn:
                    was = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(old["value"]).strip())
                    if not was:
                        continue
                    others = [m for m in re.finditer(r"(?<![a-z0-9.,])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(line))
                              if self.same_unit(self.unit_word(m.group(2)), self.unit_word(was.group(2))) and float(m.group(1)) != float(was.group(1))]
                    if len({float(m.group(1)) for m in others}) == 1:
                        heard["adds"] = list(heard.get("adds") or []) + [{"property": old["property"], "value": f"{others[0].group(1)} {was.group(2)}"}]
                        self.note(f"the line's own new amount for {old['property']!r}: {others[0].group(1)} {was.group(2)}")
            for add in heard.get("adds") or []:
                if not isinstance(add, dict) or not str(add.get("value") or "").strip():
                    continue
                new = self.requirement(add)
                if NOT_A_PROPERTY.search(lowered(f"{new['property']} {new['value']}")):
                    continue
                if not self.says_value(line, new["value"]):
                    continue
                if not re.search(r"\d", new["value"]) and any(self.within(new["value"], purpose) for purpose in self.purposes):
                    continue
                stands_now = next((now for now, before in self.took_back.items() if lowered(before) == lowered(new["value"])), None)
                if stands_now is not None and not self.says_value(line, stands_now):
                    continue
                same = next((r for r in self.requirements if lowered(r["property"]) == lowered(new["property"])), None)
                if same is not None and lowered(same["value"]) == lowered(new["value"]):
                    continue
                if same is None and any(lowered(r["value"]) == lowered(new["value"]) for r in self.requirements):
                    continue
                if same is not None and answering and not self.mentions(line, same):
                    new["property"], same = "requirement", None
                if (same is not None and answering and same.get("stated")
                        and not re.search(r"\b(?:instead|chang\w+|switch\w*|swap\w*|forget|no longer|rather than|replac\w+)\b", lowered(line))):
                    self.requirements.remove(same)
                    self.opening = [r for r in self.opening if lowered(r["value"]) != lowered(same["value"])]
                    same = None
                on_top = same is not None and adds_on
                if on_top:
                    self.added_on.add(lowered(new["value"]))
                    same = None
                if same is not None:
                    self.requirements.remove(same)
                    replaced += 1
                    withdrawn.append(same)
                elif not on_top or answering:
                    given += 1
                old = {closed_up(w) for r in withdrawn for w in [r["value"]] + list(r.get("written") or []) + list(r.get("alike") or [])}
                for kind in ("written", "alike"):
                    if isinstance(new.get(kind), list):
                        new[kind] = [w for w in new[kind] if closed_up(str(w)) not in old]
                if answering and self.pair_open and self.is_wish(new["value"]):
                    new["chosen"] = True
                instead_of = [r for r in withdrawn if lowered(r["property"]) == lowered(new["property"])] or (withdrawn if len(withdrawn) == 1 else [])
                unit_before = re.fullmatch(r"\d+(?:\.\d+)?\s*([a-z][a-z ]*)", lowered(instead_of[0]["value"]).strip()) if instead_of else None
                if unit_before and re.fullmatch(r"\d+(?:\.\d+)?", new["value"].strip()):
                    new["value"] = f"{new['value'].strip()} {unit_before.group(1).strip()}"
                    new["filed"] = False
                if instead_of and lowered(instead_of[0]["value"]) != lowered(new["value"]):
                    self.took_back[lowered(new["value"])] = instead_of[0]["value"]
                self.requirements.append(new)
                changed = True
                if "brand" in lowered(new["property"]):
                    self.queue_filters()
                    self.add_queries([f"{new['value']} {self.item}", new["value"]], first=True)
            if sorted((lowered(p), lowered(v)) for p, v in before) == sorted((lowered(r["property"]), lowered(r["value"])) for r in self.requirements):
                self.requirements, changed, given, replaced = held, changed_so_far, 0, 0
            else:
                self.fresh[line] = [r["value"] for r in self.requirements if r not in held]
            budget = money(heard.get("budget"))
            if budget is not None and not self.says_amount(line, budget):
                budget = None
            if budget is not None and any(abs(budget - float((self.counter.stock.get(k) or {}).get("price") or -1.0)) < 0.005 for k in self.counter.cart):
                budget = None
            if budget is not None and budget != self.budget:
                lowered_limit = self.budget is None or budget < self.budget
                self.budget, changed = budget, True
                self.fresh_limit.add(line)
                if lowered_limit:
                    self.queue_filters()
            if self.grounded_priority(heard.get("priority"), line):
                self.priority, changed = self.grounded_priority(heard.get("priority"), line), True
                self.figures, self.figure_unit = {}, ""
            moved = [(r["property"], r["value"]) for r in self.requirements] != before or self.budget != limit_before
            wants_reply = heard.get("asks") is True and heard.get("about_change") is not True and not self.owed_reaction
            spoke_of_else = replaced > 0 or self.budget != limit_before or heard.get("about_change") is True
            if (replaced > 0 or self.budget != limit_before) and not self.counter.cart:
                self.changed_early = True
            if replaced > 0 or self.budget != limit_before or (moved and not answering):
                self.moved_on = True
            was_answer = answering and not spoke_of_else
            if (wants_reply or (moved and not was_answer)) and line not in self.unanswered:
                self.unanswered.append(line)
            if answering:
                self.answered(line, given, spoke_of_else=spoke_of_else, about=" ".join(word_list(lowered(heard.get("about")))), nothing=nothing)
            if changed:
                self.changed_at = self.counter.turn
                gone_words = [set(word_list(closed_up(r["value"]))) for r in withdrawn if r not in self.requirements]
                kept_words = {w for v in self.values() for w in word_list(v)}
                gone_words = [words - kept_words for words in gone_words if words - kept_words]
                if gone_words:
                    self.queries = [q for q in self.queries if not any(words <= set(q.split()) for words in gone_words)]
                if given or replaced:
                    self.fresh_rounds = 2
                    self.shelf_words_used = 0
                self.add_queries(self.value_queries() + list(heard.get("queries") or []), first=True)
                self.search_room = max(self.search_room, len(self.sent) + 16)
                self.search_asks = 0
                self.open_room = max(self.open_room, len(self.counter.pages) + 40)
                self.figure_room = max(self.figure_room, len(self.figures) + 3 * JUDGE_CARDS)
                self.judge_room = max(self.judge_room, self.judged_count + 36)
            self.note(f"heard {line[:80]!r} -> adds={heard.get('adds')} drops={heard.get('drops')} budget={heard.get('budget')} asks={heard.get('asks')}"
                      + (f" about={heard.get('about')!r}" if heard.get("about") else ""))
            if heard.get("asks") and not heard.get("about_change"):
                if self.owed_reaction:
                    self.owed_reaction = False
                else:
                    asks = True
                    self.pending_line = line
            elif heard.get("about_change"):
                self.owed_reaction = False
            if heard.get("about_change") is True and self.reply_sent and self.reply_sent[0] == self.counter.turn and self.replies_again < 2:
                self.replies_again += 1
                for said_line in self.reply_sent[1].split("\n"):
                    text = said_line[2:] if said_line.startswith("- ") else said_line
                    if text.strip() and text not in self.unanswered:
                        self.unanswered.append(text)
                self.reply_sent = None
        return changed, asks

    @staticmethod
    def adds_on(line: str) -> bool:
        text = lowered(line)
        if re.search(r"\b(?:instead|replac\w*|switch\w*|swap\w*|chang\w*|forget|no longer|rather than|drop\w*|remov\w*|withdraw\w*)\b", text):
            return False
        return bool(re.search(r"\b(?:also|too|as well|in addition|additionally|on top|one more thing)\b", text))

    def restates_budget(self, line: str) -> bool:
        if self.budget is None or f"{self.budget:.2f}" not in line.replace(",", ""):
            return False
        figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", line.replace(",", ""))]
        if any(abs(figure - self.budget) > 0.005 for figure in figures):
            return False
        return not any(self.mentions(line, r) for r in self.requirements + self.set_aside)

    def answered(self, line: str, given: int, spoke_of_else: bool, about: str = "", nothing: bool = False) -> None:
        question, name, other = self.last_question, self.current_ask, self.current_other
        named = list(self.current_names) or [n for n in (name, other) if n]
        self.current_ask = self.current_other = ""
        self.current_names = []
        if line and line in self.answers:
            self.asked_log.append((question, "the same answer as before"))
            self.use_unheard = True
            if question in self.by_use and self.leading is not None and self.leading not in self.use_twice and self.leading not in self.purposes_met:
                self.use_again.add(self.leading)
            return
        if given and not spoke_of_else:
            self.answers.append(line)
            said = self.name_words(line)
            told = self.requirements[-given:]
            kinds = {self.kind(r) for r in told}
            units = {self.unit_word(m.group(2)) for r in told for form in self.forms(r) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}

            def about_this(n: str) -> bool:
                words = self.name_words(n)
                if words <= said or any(words <= self.name_words(r["property"]) or self.name_words(r["property"]) <= words for r in self.requirements):
                    return True
                if ("colour" in kinds and re.search(r"colou?r", n)) or ("material" in kinds and "material" in n):
                    return True
                return bool(self.measure_units.get(n, set()) & units) or " ".join(word_list(n)) == about

            group = named if len(named) >= 2 else []
            unsaid = [n for n in group if not about_this(n)]
            by_the_use = bool(group) and len(unsaid) == len(group) and self.spoke_of_use
            apart = bool(group) and len(unsaid) == len(group) and not by_the_use
            for n in unsaid:
                self.asked = [p for p in self.asked if p != n]
                self.again.append(n)
            if self.spoke_of_use:
                self.use_unheard = True
            met = self.purpose_of(line, self.leading)
            asked_for = self.leading if question in self.by_use else None
            if asked_for is not None and asked_for < len(self.purposes):
                mine, spoken = self.content_words(self.purposes[asked_for]), self.content_words(line)
                reasoned = bool(re.search(r"^\s*as\b|\b(?:because|since|given that|given)\b", lowered(line)))
                others = [self.content_words(p) for i, p in enumerate(self.purposes[:2]) if i != asked_for]
                another = any(o and len(o & spoken) * 5 >= len(o) * 3 for o in others)
                if mine and (reasoned or another) and len(mine & spoken) * 5 < len(mine) * 3 and asked_for not in self.use_twice:
                    self.use_again.add(asked_for)
                    self.needs_expected = max(self.needs_expected, 2)
                    met = None if met == asked_for else met
            choice = self.pair_open and any(r.get("chosen") for r in told)
            if self.pair_open and not choice and not self.pair_again and not self.pair_chosen:
                self.pair_again = True
            if met is not None and not choice:
                self.purposes_met.add(met)
            self.asked_log.append((question, f"the shopper said: {line[:160]}"))
            if choice:
                self.pair_chosen = True
            else:
                self.needs_found += 1
                self.first_found_at = self.first_found_at or self.questions_asked
            rest = [n for n in self.to_ask if n not in self.again]
            if by_the_use:
                self.to_ask = self.again + rest
            elif apart:
                half = (len(self.again) + 1) // 2
                self.to_ask = rest[:1] + self.again[:half] + rest[1:2] + self.again[half:] + rest[2:]
            else:
                self.to_ask = rest[:2] + self.again + rest[2:]
            self.again = []
            return
        if question in self.by_use and line and not spoke_of_else:
            self.use_drew_nothing = True
            if self.needs_found and self.leading is not None and self.leading not in self.use_twice and self.leading not in self.purposes_met:
                self.use_again.add(self.leading)
            if self.told_to_ask and not self.plain_asked and not self.needs_found:
                self.plain_pending = True
            self.asked_log.append((question, "no requirement"))
            return
        if spoke_of_else and question and (name or question) not in self.reasked:
            self.reasked.add(name or question)
            if name:
                for again in reversed(named):
                    self.asked = [p for p in self.asked if p != again]
                    self.to_ask.insert(0, again)
            elif question == PLAIN_QUESTION:
                self.plain_pending, self.plain_asked = True, False
            elif question in self.by_use:
                self.use_asked = {i for i in self.use_asked if self.said_back(i) not in question}
            return
        if line and nothing and len(named) == 2 and question not in self.reasked and not self.restates_budget(line):
            self.reasked.add(question)
            self.asked_log.append((question, "not answered"))
            self.asked = [p for p in self.asked if p not in named]
            self.to_ask = named + [n for n in self.to_ask if n not in named]
            self.alone, self.use_unheard = len(named), True
            return
        self.asked_log.append((question, "no requirement"))
        if len(named) >= 3:
            self.asked_wide += named
        elif self.narrow and named:
            self.narrow += 1
        if line and self.spoke_of_use:
            self.use_unheard = True

    def affordable(self, key: tuple[str, str]) -> bool:
        seen = self.counter.stock.get(key) or {}
        price = seen.get("price")
        if seen.get("in_stock") is False or key in self.gone:
            return False
        return self.budget is None or not isinstance(price, float) or price <= self.budget + 1e-9

    def just_over(self, key: tuple[str, str], reach: float = OVER_REACH) -> bool:
        seen = self.counter.stock.get(key) or {}
        price = seen.get("price")
        if self.budget is None or not isinstance(price, float) or seen.get("in_stock") is False or key in self.gone:
            return False
        return self.budget + 1e-9 < price <= self.budget * reach

    def only_over(self) -> list[tuple[str, str]]:
        if self.moved_on:
            return []
        any_shelved = any(self.in_category(p) for p in self.counter.pages.values())
        out = []
        for key in self.verdicts:
            page = self.counter.pages.get(key[0]) or {}
            if not self.just_over(key) or not self.fits_words(key) or (any_shelved and not self.in_category(page)):
                continue
            if self.brand and not set(word_list(self.brand)) <= set(word_list(page.get("brand"))):
                continue
            out.append(key)
        return sorted(out, key=lambda k: (-self.trust(k), (self.counter.stock.get(k) or {}).get("price") or 0.0))

    def named_shelf(self) -> str:
        pages = self.counter.pages
        if self.shelf_cache[0] == len(pages):
            return self.shelf_cache[1]
        request = f" {label_key(self.counter.request)} "
        said = f" {label_key(self.shelf_said)} " if self.shelf_said else ""
        seen: dict[str, int] = {}
        told: dict[str, int] = {}
        for page in pages.values():
            path = [str(label) for label in page.get("category_path") or []]
            if path and label_key(path[-1]) and f" {label_key(path[-1])} " in request:
                seen[path[-1]] = seen.get(path[-1], 0) + 1
            if path and said and label_key(path[-1]) and f" {label_key(path[-1])} " in said:
                told[path[-1]] = told.get(path[-1], 0) + 1
        own = {label_key(self.category), label_key(self.item)} - {""}
        best = max(seen, key=lambda label: (len(label_key(label).split()), label_key(label) in own, seen[label]), default="")
        if told:
            best = max(told, key=lambda label: (len(label_key(label).split()), told[label]))
        self.shelf_cache = (len(pages), best)
        return best

    def in_category(self, page: dict) -> bool:
        named = self.named_shelf()
        wanted = {label_key(named)} if named else {label_key(self.category), label_key(self.item)} - {""}
        labels = {label_key(label) for label in page.get("category_path") or []}
        return bool(wanted & labels)

    def variant_of(self, key: tuple[str, str]) -> dict:
        page = self.counter.pages.get(key[0]) or {}
        return next((v for v in page.get("variants") or [] if str(v.get("sku")) == key[1]), {})

    @staticmethod
    def name_words(text: Any) -> set[str]:
        words = {singular(w) for w in word_list(str(text).replace("_", " "))} - {"of"}
        return {"color" if w == "colour" else w for w in words}

    @staticmethod
    def forms(requirement: dict, loose: bool = False) -> set[str]:
        spellings = list(requirement.get("written") or [])
        if requirement.get("filed"):
            written = spellings + list(requirement.get("alike") or []) if loose else [requirement["value"]]
        elif re.search(r"\d", requirement["value"]):
            if re.search(r"\d\s*[a-z]", lowered(requirement["value"])):
                spellings = [form for form in spellings if not re.fullmatch(r"[\d.,\s]+", str(form).strip())
                             and Errand.same_amount(requirement["value"], form)]
            written = list(requirement.get("alike") or []) if loose else [requirement["value"]] + spellings
        else:
            close = [form for form in spellings if SequenceMatcher(None, lowered(form), lowered(requirement["value"])).ratio() >= 0.75]
            written = [form for form in spellings if form not in close] + list(requirement.get("alike") or []) if loose else [requirement["value"]] + close
        return {" ".join(singular(w) for w in word_list(closed_up(form))) for form in written} - {""}

    @staticmethod
    def same_amount(value: str, form: Any) -> bool:
        def figures(text: Any) -> list[tuple[float, str]]:
            return [(float(m.group(1)), Errand.unit_word(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(text))]
        wanted, found = figures(value), figures(form)
        if not wanted:
            return True
        for number, name in found:
            same = any(number == n and Errand.same_unit(name, u) for n, u in wanted)
            turned = any(Errand.scaled(u, name) and abs(n * (Errand.scaled(u, name) or 0.0) - number) < 1e-6 for n, u in wanted)
            if not same and not turned:
                return False
        return True

    def forms_under(self, requirement: dict, label: str) -> set[str]:
        named = self.name_words(label) | {"at", "the", "of", "a", "an", "in", "on", "for", "with", "its"}
        out = set(self.forms(requirement))
        if out & self.filed_under(label):
            return out
        for form in list(out):
            words = form.split()
            kept = [w for w in words if not any(same_word(w, n) for n in named)]
            if kept and len(kept) < len(words):
                out.add(" ".join(kept))
        return out

    def filed_under(self, label: str) -> set[str]:
        pages = self.counter.pages
        cached = self.filed_cache.get(label)
        if cached and cached[0] == len(pages):
            return cached[1]
        found = {entry for page in pages.values() for entry in self.entries((page.get("facts") or {}).get(label))}
        self.filed_cache[label] = (len(pages), found)
        return found

    def states(self, text: Any, requirement: dict, label: str = "") -> bool:
        entries = {" ".join(singular(w) for w in word_list(reading(part))) for part in re.split(r"[,;/|]+", lowered(text)) for reading in (lowered, closed_up)}
        if not label:
            return bool(entries & self.forms(requirement))
        named = self.name_words(label)
        for entry in list(entries):
            kept = [w for w in entry.split() if not any(same_word(w, n) for n in named)]
            if kept:
                entries.add(" ".join(kept))
        return bool(entries & self.forms_under(requirement, label))

    def kind(self, requirement: dict) -> str:
        if re.search(r"\d", requirement["value"]):
            return "amount"
        name = lowered(requirement["property"])
        if re.search(r"colou?r", name):
            return "colour"
        if "material" in name:
            return "fact" if self.part_labels(requirement) else "material"
        return "fact"

    def part_labels(self, requirement: dict) -> set[str]:
        stamp = (requirement["property"], len(self.counter.pages))
        cached = self.part_cache.get(requirement["property"])
        if cached and cached[0] == stamp:
            return cached[1]
        wanted = self.name_words(requirement["property"])
        part = wanted - self.name_words("material type")
        found: set[str] = set()
        if part:
            for page in self.counter.pages.values():
                for label in page.get("facts") or {}:
                    have = self.name_words(label)
                    if have and have <= wanted and have & part:
                        found.add(str(label))
        self.part_cache[requirement["property"]] = (stamp, found)
        return found

    @staticmethod
    def entries(text: Any) -> list[str]:
        parts = (" ".join(singular(w) for w in word_list(closed_up(part))) for part in re.split(r"[,;/|]+", lowered(text)))
        return [part for part in parts if part]

    def entry_says(self, entry: str, requirement: dict, label: str, loose: bool = False) -> bool:
        forms = self.forms(requirement, loose=True) if loose else self.forms_under(requirement, label)
        have = entry.split()
        return any(all(any(same_word(n, h) for h in have) for n in form.split()) for form in forms)

    def entry_is(self, entry: str, requirement: dict, label: str) -> bool:
        named = self.name_words(label)
        kept = " ".join(w for w in entry.split() if not any(same_word(w, n) for n in named)) or entry
        forms = self.forms_under(requirement, label)
        return entry in forms or kept in forms

    def own_labels(self, requirement: dict) -> tuple[set[str], set[str], set[str]]:
        pages = self.counter.pages
        stamp = (requirement["property"], requirement["value"], len(requirement.get("written") or []), len(pages), self.named_shelf())
        cached = self.own_cache.get(requirement["property"])
        if cached and cached[0] == stamp:
            return cached[1]
        wanted = self.name_words(requirement["property"])
        kind = self.kind(requirement)
        shelf = [page for page in pages.values() if self.in_category(page)] or list(pages.values())
        written = " ".join(word_list(requirement["property"]))
        tiers: list[set[str]] = [set(), set(), set(), set()]
        units = {m.group(2) for form in self.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        stated: dict[str, int] = {}
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                have = self.name_words(label)
                if wanted and have:
                    if " ".join(word_list(str(label).replace("_", " "))) == written:
                        tiers[0].add(str(label))
                    elif have == wanted:
                        tiers[1].add(str(label))
                    elif have <= wanted or wanted <= have:
                        tiers[2 if (have ^ wanted) <= units else 3].add(str(label))
                entries = self.entries(value)
                if len(entries) == 1 and self.entry_is(entries[0], requirement, str(label)):
                    stated[str(label)] = stated.get(str(label), 0) + 1
        related = next((tier for tier in tiers if tier), set())
        if kind != "amount":
            related = set().union(*tiers)
            if "material" in lowered(requirement["property"]) and self.part_labels(requirement):
                related = self.part_labels(requirement)
        most = max(stated.values(), default=0)
        inferred: set[str] = set()
        if kind != "colour" and not any(stated.get(label) for label in related):
            inferred = {label for label, count in stated.items() if count >= 2 and 3 * count >= most}
        words: set[str] = set()
        for page in shelf:
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    words |= {entry for entry in self.entries(value) if " " not in entry}
            if kind == "colour":
                for variant in page.get("variants") or []:
                    words |= {entry for entry in self.entries(variant.get("options")) if re.fullmatch(r"[a-z]{3,}", entry)}
        answer = (related, inferred, words)
        self.own_cache[requirement["property"]] = (stamp, answer)
        return answer

    def named_facts(self, page: dict, requirement: dict) -> list[tuple[str, str]]:
        related, inferred, _ = self.own_labels(requirement)
        return [(str(label), str(value)) for label, value in (page.get("facts") or {}).items() if str(label) in related or str(label) in inferred]

    def says(self, text: Any, requirement: dict, whole: bool = False, loose: bool = False) -> bool:
        if whole:
            have = {singular(w) for reading in (lowered(text), closed_up(text)) for w in re.split(r"[\s/,;()\[\]|+]+", reading) if w}
            return any(set(form.split()) <= have for form in self.forms(requirement, loose))
        have = {singular(w) for reading in (lowered(text), closed_up(text)) for w in word_list(reading)}
        return any(all(any(same_word(n, h) for h in have) for n in form.split()) for form in self.forms(requirement, loose))

    def amounts(self, text: Any, requirement: dict) -> tuple[set[tuple[float, str]], set[tuple[float, str]]]:
        unit = self.unit_word
        wanted: set[tuple[float, str]] = set()
        for form in self.forms(requirement):
            wanted |= {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        found = {(float(m.group(1)), unit(m.group(2))) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", lowered(text))}
        for number, name in list(wanted):
            for seen in {u for _, u in found}:
                scale = self.scaled(name, seen)
                if scale:
                    wanted.add((round(number * scale, 6), seen))
        units = {name for _, name in wanted}
        found = {pair for pair in found if any(self.same_unit(pair[1], name) for name in units)}
        same = {pair for pair in found if any(pair[0] == number and self.same_unit(pair[1], name) for number, name in wanted)}
        return same, found - same

    @staticmethod
    def other_words(tokens: set[str]) -> set[str]:
        return {w for w in tokens if re.fullmatch(r"[a-z]{3,}", w) and not re.fullmatch(r"x*[sml]|x+l", w)}

    def unit_in_label(self, label: str, requirement: dict) -> bool:
        units = {m.group(2) for form in self.forms(requirement) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form)}
        return bool(units & self.name_words(label))

    def named_otherwise(self, options: Any, requirement: dict) -> bool:
        named = [w for w in self.name_words(requirement["property"]) if len(w) >= 5]
        for part in re.split(r"[/,;|]+", lowered(options)):
            if not re.search(r"\d", part) or self.has_amount(part, requirement):
                continue
            if any(SequenceMatcher(None, word, name).ratio() >= 0.8 for word in re.findall(r"[a-z]{4,}", part) for name in named):
                return True
        return False

    def has_amount(self, text: Any, requirement: dict) -> bool:
        same, others = self.amounts(text, requirement)
        if same or (not others and self.says(text, requirement)):
            return True
        bare = re.fullmatch(r"\d+(?:\.\d+)?", requirement["value"].strip())
        if not bare:
            return False
        named = [w for w in word_list(requirement["property"]) if len(w) >= 3]
        return any(float(m.group(1)) == float(bare.group(0)) and any(self.same_unit(m.group(2), w) for w in named)
                   for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+)", lowered(text)))

    @staticmethod
    def same_unit(one: str, other: str) -> bool:
        unit = Errand.unit_word
        a, b = sorted((unit(lowered(one)), unit(lowered(other))), key=len)
        if not a or a[0] != b[0] or len(b) <= 3 or (len(a) == 1 and len(b) > 6):
            return bool(a) and a == b
        rest = iter(b)
        return all(letter in rest for letter in a)

    @staticmethod
    def scaled(unit: str, other: str, any_step: bool = False) -> float | None:
        prefixes = {"milli": 1e-3, "centi": 1e-2, "deci": 1e-1, "kilo": 1e3, "m": 1e-3, "c": 1e-2, "d": 1e-1, "k": 1e3}

        def readings(name: str) -> list[tuple[float, str]]:
            return [(1.0, name)] + [(size, name[len(p):]) for p, size in prefixes.items() if name.startswith(p) and len(name) > len(p)]
        for size, base in readings(unit):
            for other_size, other_base in readings(other):
                if size != other_size and (base == other_base or (len(base) > 1 and len(other_base) > 1 and Errand.same_unit(base, other_base))):
                    ratio = size / other_size
                    if any_step or abs(ratio - 1000.0) < 1e-6 or abs(ratio - 0.001) < 1e-9:
                        return ratio
        return None

    def other_amount(self, text: Any, requirement: dict) -> bool:
        same, others = self.amounts(text, requirement)
        return bool(others) and not same

    def plain(self, key: tuple[str, str], requirement: dict) -> int:
        page = self.counter.pages.get(key[0]) or {}
        options = str(self.variant_of(key).get("options") or "")
        title = page.get("title")
        kind = self.kind(requirement)
        if kind == "amount":
            for token in {w for w in word_list(page.get("brand")) if re.fullmatch(r"\d+[a-z]{1,2}", w)}:
                options = re.sub(rf"(?i)(?<![a-z0-9.]){token}(?![a-z0-9])", " ", options)
                title = re.sub(rf"(?i)(?<![a-z0-9.]){token}(?![a-z0-9])", " ", str(title or ""))
        related, inferred, words = self.own_labels(requirement)
        own = [(label, self.entries(value)) for label, value in self.named_facts(page, requirement)]
        singles = [(label, entries[0]) for label, entries in own if len(entries) == 1]
        lists = [(label, entry) for label, entries in own if len(entries) > 1 for entry in entries]
        stated = any(self.entry_says(entry, requirement, label) for label, entry in singles)
        listed = any(self.entry_says(entry, requirement, label) for label, entry in lists)
        value_words = {w for form in self.forms(requirement) for w in form.split()}
        elsewhere = any(self.says(value, requirement) for value in (page.get("facts") or {}).values())

        if kind == "amount":
            if self.other_amount(options, requirement) or self.named_otherwise(options, requirement):
                return -1
            number = re.search(r"\d+(?:\.\d+)?", requirement["value"])
            if self.has_amount(options, requirement):
                return 3
            bare = [label for label, entry in singles if number and re.fullmatch(r"\d+(?:\.\d+)?", entry) and float(entry) == float(number.group(0))]
            if any(self.unit_in_label(label, requirement) for label in bare) or any(self.has_amount(entry, requirement) for _, entry in singles):
                return 3
            if bare:
                return 2 if self.has_amount(title, requirement) else 1
            if any(re.search(r"\d", entry) for _, entry in singles):
                return -1
            if self.has_amount(title, requirement):
                return 1 if self.amounts(title, requirement)[1] else 2
            if self.other_amount(title, requirement) and not self.amounts(options, requirement)[0]:
                return -1
            for value in (page.get("facts") or {}).values():
                if self.amounts(value, requirement)[1]:
                    continue
                for entry in self.entries(value):
                    if self.amounts(entry, requirement)[0] and len(re.findall(r"\d+(?:\.\d+)?", entry)) == 1:
                        return 2
            return 1 if listed or any(self.has_amount(value, requirement) for value in (page.get("facts") or {}).values()) else 0

        named_as = self.named_as.get((key, requirement["property"], requirement["value"]))
        if kind == "colour":
            wanted = self.forms(requirement)
            parts = [{singular(w) for reading in (lowered(part), closed_up(part)) for w in re.split(r"[\s()\[\]+]+", reading) if w}
                     for part in re.split(r"[/,;|]+", options)]
            parts = [part | {singular(piece) for w in part if "-" in w and re.search(r"\d", w) for piece in w.split("-") if piece} for part in parts]
            named = [part for part in parts if any(set(form.split()) <= part for form in wanted)]
            if named:
                alone = any(not ((part & words) - value_words) and not self.other_words(part - value_words) for part in named)
                return 3 if alone and named_as not in ("among", "other") else 1
            joined = [{singular(w) for reading in (lowered(part), closed_up(part)) for w in re.split(r"[^a-z0-9.\-]+", reading) if w}
                      for part in re.split(r"[/,;|]+", options)]
            if any(set(form.split()) <= part for form in wanted for part in joined):
                return 1
            if any(form.replace(" ", "") in lowered(options).replace(" ", "") for form in wanted):
                return -1
            if stated:
                return 1 if options.strip() else 3
            before = self.took_back.get(lowered(requirement["value"]))
            if before and any(set(form.split()) <= part for form in self.forms(dict(requirement, value=before, written=[], alike=[])) for part in parts):
                return -1
            alike = any(set(form.split()) <= part for form in self.forms(requirement, loose=True) for part in parts)
            if alike or named_as in ("only", "among"):
                return 1
            if options.strip():
                return -1
            return 1 if listed else 0

        if kind == "material":
            exactly = any(self.entry_is(entry, requirement, label) and not re.search(r"[+&]", str(raw))
                          for (label, entry), raw in zip(singles, [value for label, value in self.named_facts(page, requirement)
                                                                 if len(self.entries(value)) == 1]))
            if stated and exactly:
                return 3
            if stated:
                return 1
            if named_as in ("among", "other"):
                return 1 if named_as == "among" else -1
            contrary = bool(singles)
            if named_as == "only":
                return 2
            if self.says(title, requirement):
                named_too = ({singular(w) for w in word_list(title)} & words) - value_words
                return 1 if named_too else 2
            if listed or self.says(title, requirement, loose=True):
                return 1
            if contrary:
                return -1
            return 1 if elsewhere else 0

        if stated:
            return 3 if any(self.entry_is(entry, requirement, label) for label, entry in singles) else 1
        if listed or any(self.entry_says(entry, requirement, label, loose=True) for label, entry in singles):
            return 1
        if own:
            if self.filed_alike(page, requirement):
                return 1
            return -1
        if self.filed_elsewhere(page, requirement):
            return 1
        if related:
            return -1
        if inferred:
            return 0
        return 1 if elsewhere or self.says(title, requirement) else 0

    def exact(self, key: tuple[str, str], requirement: dict) -> int:
        page = self.counter.pages.get(key[0]) or {}
        options = str(self.variant_of(key).get("options") or "")
        score = 0
        for label, value in self.named_facts(page, requirement):
            entries = self.entries(value)
            if len(entries) == 1:
                score += 1 if self.entry_is(entries[0], requirement, label) else (0 if self.entry_says(entries[0], requirement, label) else -1)
        return score + int(self.states(options, requirement))

    def filed_elsewhere(self, page: dict, requirement: dict) -> bool:
        mine = {label for label, _ in self.named_facts(page, requirement)}
        for label, value in (page.get("facts") or {}).items():
            entries = self.entries(value)
            if str(label) not in mine and len(entries) == 1 and self.entry_is(entries[0], requirement, str(label)):
                return True
        return False

    def filed_alike(self, page: dict, requirement: dict) -> bool:
        mine = {label for label, _ in self.named_facts(page, requirement)}
        wanted = self.name_words(requirement["property"]) - {"type"}
        for label, value in (page.get("facts") or {}).items():
            entries = self.entries(value)
            if (str(label) not in mine and wanted & self.name_words(label) and len(entries) == 1
                    and self.entry_is(entries[0], requirement, str(label))):
                return True
        return False

    def label_nearness(self, label: str, requirement: dict) -> tuple[int, int, int]:
        wanted, have = self.name_words(requirement["property"]), self.name_words(label)
        shelf = self.name_words(self.named_shelf() or self.category or self.item)
        other = have - wanted
        departments = bool(other) and other <= shelf
        return (len(wanted & have) - (0 if departments else len(other)), int(departments), len(wanted & have))

    def nearest_label(self, key: tuple[str, str], requirement: dict) -> int:
        page = self.counter.pages.get(key[0]) or {}
        mine = {label for label, _ in self.named_facts(page, requirement)}
        wanted = self.name_words(requirement["property"])
        agree: tuple[int, int, int] | None = None
        differ: tuple[int, int, int] | None = None
        for label, value in (page.get("facts") or {}).items():
            label, entries = str(label), self.entries(value)
            if not entries:
                continue
            is_value = len(entries) == 1 and self.entry_is(entries[0], requirement, label)
            if not is_value and label not in mine and len(wanted & self.name_words(label)) < 2:
                continue
            near = self.label_nearness(label, requirement)
            if not is_value and len(entries) == 1 and self.entry_says(entries[0], requirement, label):
                is_value = True
            if is_value:
                agree = near if agree is None else max(agree, near)
            else:
                differ = near if differ is None else max(differ, near)
        if agree is None:
            return -1 if differ is not None else 0
        if differ is None:
            return 1
        return (agree > differ) - (differ > agree)

    def gainsaid(self, key: tuple[str, str], requirement: dict) -> bool:
        page = self.counter.pages.get(key[0]) or {}
        for label, value in self.named_facts(page, requirement):
            entries = self.entries(value)
            if len(entries) == 1 and not self.entry_says(entries[0], requirement, label):
                return True
        return False

    def level_needed(self, requirement: dict) -> int:
        return 2 if self.kind(requirement) in ("amount", "material") else 3

    def settled(self, key: tuple[str, str], requirement: dict) -> bool:
        return self.plain(key, requirement) >= 1

    def row_score(self, key: tuple[str, str]) -> float:
        row = self.counter.rows.get(key) or {}
        title = stems(row.get("title"))
        score = 4.0 if key in self.counter.shelf else 0.0
        for requirement in self.requirements:
            need = stems(requirement["value"])
            others = [stems(form) for form in list(requirement.get("written") or []) + list(requirement.get("alike") or [])]
            if need and need <= title or any(other and other <= title for other in others):
                score += 3
            elif need & title:
                score += 1
        score += sum(1 for w in {singular(w) for w in self.item_words()} if w in title)
        if lowered(row.get("title")) in self.kin_titles() or lowered(row.get("title")) in self.probed:
            score += 20
        elif "-" in key[1] and key[1].rsplit("-", 1)[0] in {k[1].rsplit("-", 1)[0] for k in self.verdicts if "-" in k[1] and self.fits_words(k)}:
            score += 20
        return score + (50 if self.listed and key in self.listed else 0)

    def to_open(self, limit: int, allowance: int | None = None) -> list[dict]:
        allowance = self.open_room if allowance is None else allowance
        unopened = [k for k in self.counter.row_order if k[0] not in self.counter.pages and (self.affordable(k) or self.just_over(k, OPEN_REACH))]
        if self.listed:
            unopened = [k for k in self.listed if k[0] not in self.counter.pages] + [k for k in unopened if k in self.listed]
        fresh = (lambda k: self.counter.shown_at.get(k, 0) >= self.changed_at) if self.changed_at else (lambda k: False)
        ranked = sorted(dict.fromkeys(unopened), key=lambda k: (not fresh(k), -(self.row_score(k) - (0 if self.affordable(k) else 2))))
        ids = list(dict.fromkeys(k[0] for k in ranked))[: max(0, min(limit, allowance - len(self.counter.pages)))]
        if self.counter.has("compare"):
            return [act("compare", product_ids=ids[i:i + OPEN_BATCH]) for i in range(0, len(ids), OPEN_BATCH)]
        return [act("view", product_id=i) for i in ids]

    def candidates(self) -> list[tuple[str, str]]:
        out = []
        any_shelved = any(self.in_category(p) for p in self.counter.pages.values())
        for product_id, page in self.counter.pages.items():
            if any_shelved and not self.in_category(page):
                continue
            for variant in page.get("variants") or []:
                key = (product_id, str(variant.get("sku")))
                if (self.affordable(key) or self.just_over(key)) and (not self.listed or key in self.listed):
                    out.append(key)
        return out

    def card(self, number: int, key: tuple[str, str]) -> str:
        page = self.counter.pages[key[0]]
        named_words = {w for r in self.requirements for w in self.name_words(r["property"])}
        value_words = {w for r in self.requirements for w in stems(r["value"])}
        close, other = [], []
        for label, value in (page.get("facts") or {}).items():
            if self.name_words(label) & named_words or stems(value) & value_words:
                close.append(f"{label} = {str(value)[:110]}")
            else:
                other.append(f"{label} = {str(value)[:36]}")
        facts = "; ".join(close + other[:5])
        for position, requirement in enumerate(self.requirements, start=1):
            named = self.named_facts(page, requirement)
            if named:
                facts += f" || the fact named for requirement {position}: " + "; ".join(f"{label} = {value[:110]}" for label, value in named)
        price = (self.counter.stock.get(key) or {}).get("price")
        return (f"[{number}] title: {str(page.get('title') or '')[:150]} | options: {self.variant_of(key).get('options') or '-'} | price: {price} | "
                f"category: {' > '.join(str(x) for x in (page.get('category_path') or [])[-2:])} | brand: {page.get('brand') or '-'} | facts: {facts or '-'}")

    def judge(self) -> None:
        shelf_words = set(label_key(self.named_shelf()).split())

        def the_shelf_itself(r: dict) -> bool:
            return bool(r.get("stated") and shelf_words and set(label_key(r["value"]).split()) <= shelf_words)
        self.requirements = [r for r in self.requirements if not the_shelf_itself(r)]
        self.opening = [r for r in self.opening if not the_shelf_itself(r)]
        self.name_check()
        stamp = json.dumps([self.requirements, self.priority, self.lenient, len(self.named_as)], sort_keys=True)
        if stamp != self.judged_under:
            self.verdicts, self.judged_under = {}, stamp
        for key in self.candidates():
            if key not in self.verdicts:
                in_shelf = self.in_category(self.counter.pages[key[0]])
                met = [self.settled(key, r) or (self.lenient and self.plain(key, r) >= 1) for r in self.requirements]
                self.verdicts[key] = {"kind_ok": in_shelf, "met": met, "by": "words"}

    def ask_reader(self) -> None:
        open_keys = [k for k in self.verdicts if self.affordable(k) and self.verdicts[k].get("by") == "words" and self.verdicts[k].get("kind_ok")
                     and not self.fits_words(k) and not any(self.plain(k, r) == -1 for r in self.requirements)]
        open_keys.sort(key=lambda k: -sum(self.plain(k, r) for r in self.requirements))
        batch = open_keys[:JUDGE_CARDS]
        if not batch or not self.can_think() or self.judged_count >= self.judge_room:
            return
        self.judged_count += len(batch)
        wanted = "\n".join(f"{i}. {r['property']}: {r['value']}" for i, r in enumerate(self.requirements, start=1)) or "(none beyond the kind of thing)"
        text = (f"The shopper wants: {self.item}\nRequirements, in order:\n{wanted}\n"
                + (f"Priority between fitting items: {self.priority}\n" if self.priority else "")
                + "\nListings:\n" + "\n".join(self.card(i, key) for i, key in enumerate(batch, start=1)))
        answer = self.reader.fill(JUDGE_GUIDE, text, JUDGE_TOOL, 1400) or {}
        marks = answer.get("marks")
        marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
        for mark in marks:
            found = re.match(r"\s*\[?(\d+)\]?\W+([KkXx])\W*([YyNn\s,]*)", str(mark))
            if not found or not 1 <= int(found.group(1)) <= len(batch):
                continue
            key = batch[int(found.group(1)) - 1]
            said = [x in "Yy" for x in re.findall(r"[YyNn]", found.group(3))]
            said += [False] * (len(self.requirements) - len(said))
            met = [self.settled(key, r) or (said[i] and self.plain(key, r) != -1 and not re.search(r"\d", r["value"]) and self.kind(r) != "colour")
                   for i, r in enumerate(self.requirements)]
            self.verdicts[key] = {"kind_ok": found.group(2) in "Kk", "met": met, "by": "reader"}
        for key in batch:
            if self.verdicts[key].get("by") == "words":
                self.verdicts[key]["by"] = "reader"
        for proof in answer.get("proof") or []:
            if isinstance(proof, dict) and isinstance(proof.get("n"), int) and 1 <= proof["n"] <= len(batch):
                self.verdicts[batch[proof["n"] - 1]].update({k: proof.get(k) for k in ("where", "words", "rank_value")})
        self.note(f"reader judged {len(batch)}: " + " | ".join(str(m)[:12] for m in marks)[:260])
        self.add_queries(answer.get("queries") or [])

    def fits_words(self, key: tuple[str, str]) -> bool:
        verdict = self.verdicts.get(key) or {}
        met = verdict.get("met") or []
        return bool(verdict.get("kind_ok")) and len(met) >= len(self.requirements) and all(met[: len(self.requirements)])

    def fits(self, key: tuple[str, str]) -> bool:
        if not self.fits_words(key) or not self.affordable(key):
            return False
        page = self.counter.pages.get(key[0]) or {}
        shelved = self.in_category(page) or not any(self.in_category(p) for p in self.counter.pages.values())
        brand = not self.brand or set(word_list(self.brand)) <= set(word_list(page.get("brand")))
        return shelved and brand

    def ranked(self) -> list[tuple[str, str]]:
        if self.better in ("higher", "lower"):
            higher = self.better == "higher"
        else:
            higher = not re.search(r"\b(low|least|small|short|few|min|light)", lowered(self.priority))
        by_price = self.priced_priority()
        by_figure = bool(self.priority) and not by_price
        fitting = [k for k in self.verdicts if self.fits(k)]

        def number(key: tuple[str, str]) -> float | None:
            value = self.figure(key)
            return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

        figures = {k: number(k) for k in fitting} if by_figure else {}
        trust = {k: self.trust(k) for k in fitting}
        fixed = self.fixed_figure() if by_figure else None
        if fixed is not None and any(v is not None and abs(v - fixed) < 1e-9 for v in figures.values()):
            for key in fitting:
                if figures[key] is not None and abs(figures[key] - fixed) >= 1e-9:
                    trust[key] = round(trust[key] * FAINT_FIT, 4)

        weight = {k: (1.0 if self.figure_stated(k, figures[k]) else UNSURE_FIT) for k in fitting if figures.get(k) is not None}
        named: dict[str, tuple[float, float]] = {}
        for k in weight:
            title = lowered((self.counter.pages.get(k[0]) or {}).get("title")) or k[0]
            value = figures[k] if higher else -figures[k]
            if title not in named or (value, trust[k] * weight[k]) > named[title]:
                named[title] = (value, trust[k] * weight[k])
        rivals = sorted(named.items(), key=lambda item: -item[1][0])
        sure = {k for k in fitting if trust[k] >= SURE_FIT - 1e-9}

        def standing(key: tuple[str, str]) -> float:
            own = lowered((self.counter.pages.get(key[0]) or {}).get("title")) or key[0]
            mine = None if figures[key] is None else (figures[key] if higher else -figures[key])
            expected, left = 0.0, 1.0
            for title, (value, chance) in rivals:
                if title == own or (mine is not None and value <= mine):
                    continue
                if mine is not None and chance > 0:
                    share = (mine / value) if higher else (value / mine)
                    expected += left * chance * max(0.0, min(1.0, share))
                left *= 1.0 - chance
            if mine is None:
                return left
            none = 1.0
            for title, (_, chance) in rivals:
                if title != own:
                    none *= 1.0 - chance
            return (expected + left) * weight[key] + (1.0 - weight[key]) * none

        def order(key: tuple[str, str]) -> tuple:
            price = (self.counter.stock.get(key) or {}).get("price") or 0.0
            plainly = sum(self.plain(key, r) for r in self.requirements) + sum(self.exact(key, r) for r in self.requirements)
            twin = lowered((self.counter.pages.get(key[0]) or {}).get("title")) in self.lost_titles
            rest = (0 if self.firm(key) else 1, 0 if self.solid(key) else 1, 0 if self.verdicts[key].get("by") == "words" else 1, -plainly,
                    0 if twin else 1, price)
            if by_price:
                return (0, -trust[key], price) + rest
            if not by_figure:
                return (0, -trust[key]) + rest
            value = figures[key]
            worth = trust[key] * standing(key)
            in_options = value is not None and any(abs(float(n) - value) < 1e-9 for n in re.findall(r"\d+(?:\.\d+)?", str(self.variant_of(key).get("options") or "")))
            ahead = key in sure and (value is not None or not rivals)
            return (0, 0 if ahead else 1, -round(worth, 6), -trust[key], 1 if value is None else 0,
                    -((value if higher else -value) if value is not None else 0.0), 0 if in_options else 1) + rest

        return sorted(fitting, key=order)

    def counted_unit(self) -> str:
        if re.search(r"\bpieces?\b", lowered(self.priority)):
            return "pc"
        return self.unit_word((re.findall(r"[a-z]+", lowered(self.figure_unit)) or [""])[0])

    def counted_figure(self, key: tuple[str, str]) -> tuple[bool, float | None]:
        unit = self.counted_unit()
        if not unit:
            return (False, None)
        stamp = (unit, key)
        if stamp in self.counted_cache:
            return self.counted_cache[stamp]
        page = self.counter.pages.get(key[0]) or {}

        def written(text: Any) -> set[float]:
            out: set[float] = set()
            for m in re.finditer(r"(?<![a-z0-9.,])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(text)):
                word = self.unit_word(m.group(2))
                if self.same_unit(word, unit):
                    out.add(float(m.group(1)))
                elif self.scaled(word, unit, any_step=True):
                    out.add(round(float(m.group(1)) * (self.scaled(word, unit, any_step=True) or 0.0), 6))
            return out
        facts: set[float] = set()
        for label, fact in (page.get("facts") or {}).items():
            facts |= written(fact)
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            if bare and unit != "pc" and any(self.same_unit(word, unit) for word in word_list(str(label).replace("_", " "))):
                facts.add(float(bare.group(1)))
        answer: tuple[bool, float | None] = (False, None)
        for found in (written(self.variant_of(key).get("options")), facts, written(page.get("title"))):
            if found:
                answer = (True, next(iter(found)) if len(found) == 1 else None)
                break
        self.counted_cache[stamp] = answer
        return answer

    def figure_stated(self, key: tuple[str, str], value: float) -> bool:
        unit = self.counted_unit()
        if not unit:
            return True
        settled, counted = self.counted_figure(key)
        if settled:
            return counted is not None and abs(counted - float(value)) < 1e-9

        def alike(found: str) -> bool:
            return self.same_unit(found, unit)

        def stands_in(text: Any) -> bool | None:
            found = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s?([a-z]+)(?![a-z0-9])", lowered(text))]
            same = {number for number, word in found if alike(word)}
            if same:
                return same == {float(value)}
            other = [word for number, word in found if number == float(value) and self.scaled(self.unit_word(word), unit, any_step=True)]
            if other:
                return len({number for number, word in found if word == other[0]}) == 1
            return None
        options, title = self.variant_of(key).get("options"), (self.counter.pages.get(key[0]) or {}).get("title")
        for text in (options, title):
            stated = stands_in(text)
            if stated is not None:
                return stated
        for label, fact in ((self.counter.pages.get(key[0]) or {}).get("facts") or {}).items():
            if stands_in(fact) is True:
                return True
            bare = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", str(fact))
            if bare and float(bare.group(1)) == float(value) and any(self.same_unit(word, unit) for word in word_list(str(label).replace("_", " "))):
                return True
        return False

    def fixed_figure(self) -> float | None:
        unit = self.unit_word((re.findall(r"[a-z]+", lowered(self.figure_unit)) or [""])[0])
        if not unit:
            return None
        for requirement in self.requirements:
            for form in self.forms(requirement):
                for found in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]+)", form):
                    if self.unit_word(found.group(2)) == unit:
                        return float(found.group(1))
        return None

    def trust(self, key: tuple[str, str]) -> float:
        worth = 1.0
        for requirement in self.requirements:
            worth *= self.reliance(key, requirement)
        return round(worth, 4)

    def reliance(self, key: tuple[str, str], requirement: dict) -> float:
        level, kind = self.plain(key, requirement), self.kind(requirement)
        if kind == "fact":
            nearest = self.nearest_label(key, requirement)
            if level >= 3:
                if nearest < 0:
                    return FAINT_FIT
                if nearest > 0 and self.exact(key, requirement) > 0 and not self.gainsaid(key, requirement):
                    return FIRM_FIT
                return SURE_FIT if nearest > 0 else LIKELY_FIT
            if level >= 1 and nearest < 0:
                return FAINT_FIT
            if level >= 1:
                page = self.counter.pages.get(key[0]) or {}
                within = any(len(self.entries(value)) == 1 and self.entry_says(self.entries(value)[0], requirement, label)
                             for label, value in self.named_facts(page, requirement))
                if within or self.filed_elsewhere(page, requirement):
                    return SURE_FIT
            return FAINT_FIT
        if kind == "amount":
            return FIRM_FIT if level >= 2 else LIKELY_FIT if level == 1 else FAINT_FIT
        if kind == "colour":
            if level >= 3:
                own_word = dict(requirement, written=[], alike=[])
                if self.second_colour(key, requirement) or (self.fused_colour(key, requirement) and self.exact(key, requirement) <= 0):
                    return LIKELY_FIT
                return FIRM_FIT if self.states(self.variant_of(key).get("options"), own_word) or self.exact(key, requirement) > 0 else SURE_FIT
            own = self.says(self.variant_of(key).get("options"), requirement) or self.exact(key, requirement) > 0
            if level >= 1 and own and (self.second_colour(key, requirement) or self.fused_colour(key, requirement)) and self.exact(key, requirement) <= 0:
                return LIKELY_FIT
            return SURE_FIT if level >= 1 and own else UNSURE_FIT if level >= 1 else FAINT_FIT
        return FIRM_FIT if level >= 3 else SURE_FIT if level >= 1 else UNSURE_FIT

    def fused_colour(self, key: tuple[str, str], requirement: dict) -> bool:
        options = lowered(self.variant_of(key).get("options"))
        wanted = self.forms(requirement)
        alone = [{singular(w) for w in re.split(r"[\s()\[\]+]+", part) if w} for part in re.split(r"[/,;|]+", options)]
        if any(set(form.split()) <= part for form in wanted for part in alone):
            return False
        pieces = {singular(piece) for word in re.split(r"[\s/,;|()\[\]+]+", options) if "-" in word for piece in word.split("-") if piece}
        return any(set(form.split()) <= pieces for form in wanted)

    def second_colour(self, key: tuple[str, str], requirement: dict) -> bool:
        wanted = {w for form in self.forms(requirement) for w in form.split()}
        related, inferred, _ = self.own_labels(requirement)
        known: set[str] = set()
        for page in self.counter.pages.values():
            for label, value in (page.get("facts") or {}).items():
                if str(label) in related or str(label) in inferred:
                    known |= {entry for entry in self.entries(value) if re.fullmatch(r"[a-z]{3,}", entry)}
        known -= wanted
        options = str(self.variant_of(key).get("options") or "")
        parts = [{singular(w) for w in re.split(r"[^a-z0-9]+", lowered(part)) if w} for part in re.split(r"[/,;|]+", options)]
        named = any(set(form.split()) <= words for form in self.forms(requirement) for words in parts)
        return named and any(words & known for words in parts)

    def keeps_request(self, key: tuple[str, str]) -> bool:
        stated = [r for r in self.requirements if r.get("stated")]
        return bool((self.verdicts.get(key) or {}).get("kind_ok")) and all(self.plain(key, r) >= self.level_needed(r) for r in stated)

    def meets_opening(self, key: tuple[str, str]) -> bool:
        counter = self.counter
        page = counter.pages.get(key[0]) or {}
        seen = counter.stock.get(key) or {}
        price = seen.get("price")
        if key in self.gone or seen.get("in_stock") is False or not isinstance(price, float):
            return False
        if any(limit is not None and price > limit + 1e-9 for limit in (self.opening_budget, self.budget)):
            return False
        if not (self.verdicts.get(key) or {}).get("kind_ok"):
            return False
        if not self.in_category(page) and any(self.in_category(p) for p in counter.pages.values()):
            return False
        if self.brand and not set(word_list(self.brand)) <= set(word_list(page.get("brand"))):
            return False
        return all(self.plain(key, r) >= self.level_needed(r) for r in self.opening)

    def pick_stand_in(self) -> tuple[str, str] | None:
        ranked = [k for k in self.ranked() if k not in self.gone]
        best = ranked[0] if ranked else None
        best_title = lowered((self.counter.pages.get(best[0]) or {}).get("title")) if best else ""

        def other(key: tuple[str, str]) -> bool:
            return key != best and lowered((self.counter.pages.get(key[0]) or {}).get("title")) != best_title
        fitting = [k for k in ranked if other(k) and self.meets_opening(k)]
        if fitting:
            more_is_better = self.better != "lower" and not re.search(r"\b(low|least|small|short|few|min|light|cheap)", lowered(self.priority))

            def worth(key: tuple[str, str]) -> tuple:
                value, price = self.figure(key), (self.counter.stock.get(key) or {}).get("price") or 0.0
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    return (0, float(value) if more_is_better else -float(value), price)
                return (1, price if more_is_better else -price, 0.0)
            surest = max(self.trust(k) for k in fitting)
            return min([k for k in fitting if self.trust(k) >= surest], key=worth)
        if best is not None and self.meets_opening(best) and not self.changed_early:
            return None
        spare = [k for k in self.verdicts if other(k) and k not in ranked and self.affordable(k) and self.meets_opening(k)]

        def plainness(key: tuple[str, str]) -> tuple:
            price = (self.counter.stock.get(key) or {}).get("price") or 0.0
            return (sum(self.plain(key, r) + self.exact(key, r) for r in self.opening), -price)
        return max(spare, key=plainness) if spare else None

    def second_stand_in(self, choice: tuple[str, str]) -> tuple[str, str] | None:
        counter = self.counter
        title = lowered((counter.pages.get(choice[0]) or {}).get("title"))

        def usable(key: tuple[str, str]) -> bool:
            page = counter.pages.get(key[0]) or {}
            return (key != choice and key[0] != choice[0] and key not in counter.cart and key not in self.gone and self.on_sale(key)
                    and bool((self.verdicts.get(key) or {}).get("kind_ok")) and lowered(page.get("title")) != title)
        keys = [k for k in self.verdicts if usable(k)]
        if not keys or not counter.has("add_to_cart") or not counter.has("remove_from_cart") or counter.turns_left() < 3:
            return None
        wanted_now = set(self.ranked())
        return min(keys, key=lambda k: (k in wanted_now, not self.meets_opening(k), -sum(self.plain(k, r) for r in self.requirements),
                                        (counter.stock.get(k) or {}).get("price") or 0.0))

    def cart_stand_in(self) -> None:
        counter = self.counter
        if counter.cart or counter.over or counter.turns_left() < 9 or self.late() or not counter.has("add_to_cart"):
            return
        self.judge()
        self.rank_by_priority(every=True)
        key = self.pick_stand_in()
        if key is None:
            return
        title = str((counter.pages.get(key[0]) or {}).get("title") or "")[:50]
        self.note(f"stand-in: {key} {title!r} {self.variant_of(key).get('options')!r} turn={counter.turn} fits now={self.fits(key)}")
        group = [act("add_to_cart", product_id=key[0], sku=key[1])]
        if counter.has("inspect_stock"):
            group.append(act("inspect_stock", product_id=key[0], sku=key[1]))
        counter.send(group)
        if key not in counter.cart:
            return
        self.stand_in = key
        seen = counter.stock.get(key) or {}
        price = seen.get("price")
        changed, _ = self.hear()
        if seen.get("in_stock") is False or (self.budget is not None and isinstance(price, float) and price > self.budget + 1e-9):
            self.gone.add(key)
            self.owed_reaction = True
            self.pending_line = ""
        if changed and counter.turns_left() > TURN_RESERVE and not self.late():
            fresh = self.next_searches(counter.group_size)
            if fresh:
                counter.send(fresh)
                self.hear_quietly()
            opens = self.to_open(counter.group_size * OPEN_BATCH, allowance=len(counter.pages) + 60)
            if opens and not counter.over:
                counter.send(opens[: counter.group_size])
                self.hear_quietly()
            self.judge()
            self.look(rounds=4)

    def meets_chosen(self, key: tuple[str, str]) -> bool:
        met = ((self.verdicts.get(key) or {}).get("met") or [])[: len(self.requirements)]
        marks = [x for x, r in zip(met, self.requirements) if r.get("chosen")]
        return bool(marks) and all(marks)

    def priced_priority(self) -> bool:
        text = lowered(self.priority)
        paid = r"(?:price|cost|expensive|afford\w*|pay\w*|spend\w*)"
        return bool(re.search(r"\bcheap|\bbest (?:price|value|deal)\b|\bmost afford", text)
                    or re.search(rf"\b(?:low\w*|least|less|small\w*|minim\w*)\b(?:\s+\w+){{0,2}}?\s+{paid}", text)
                    or re.search(rf"\b{paid}\s+(?:\w+\s+)?(?:as\s+)?(?:low|little|less|least)\b", text))

    def figure(self, key: tuple[str, str]) -> Any:
        settled, counted = self.counted_figure(key) if key[0] in self.counter.pages else (False, None)
        if settled:
            return counted
        if key in self.figures:
            return self.figures[key]
        return (self.verdicts.get(key) or {}).get("rank_value")

    def rank_by_priority(self, every: bool = False) -> None:
        if not self.priority or self.priced_priority():
            return
        for _ in range(4 if every else 1):
            fitting = self.ranked()
            keys = [k for k in fitting if k not in self.figures][:JUDGE_CARDS]
            if not keys or not self.can_think() or len(self.figures) >= self.figure_room or (len(fitting) < 2 and not every):
                return
            self.rank_asks += 1
            text = (f"Item: {self.item}\nThe shopper's priority: {self.priority}\n"
                    + (f"Write every figure in this unit, as for the listings read before: {self.figure_unit}\n" if self.figure_unit else "")
                    + "\nListings:\n" + "\n".join(self.card(i, key) for i, key in enumerate(keys, start=1)))
            answer = self.reader.fill(RANK_GUIDE, text, RANK_TOOL, 400) or {}
            if str(answer.get("better") or "").lower() in ("higher", "lower"):
                self.better = str(answer["better"]).lower()
            if not self.figure_unit and isinstance(answer.get("unit"), str):
                self.figure_unit = " ".join(answer["unit"].split())[:20]
            values = answer.get("values")
            values = re.split(r"[\n;]+", values) if isinstance(values, str) else (values or [])
            entries = [str(entry) for entry in values]
            numbered = [re.match(r"\s*\[?(\d+)\]?\W+(-?\d+(?:\.\d+)?)", entry) for entry in entries]
            if not any(numbered) and len(entries) == len(keys):
                for key, entry in zip(keys, entries):
                    bare = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*", entry)
                    if bare:
                        self.figures[key] = float(bare.group(1))
            else:
                for found in numbered:
                    if found and 1 <= int(found.group(1)) <= len(keys):
                        self.figures[keys[int(found.group(1)) - 1]] = float(found.group(2))
            for key in keys:
                self.figures.setdefault(key, None)
            self.note(f"ranked by {self.priority!r}: " + " ".join(entry[:14] for entry in entries)[:200])

    def best_figures(self) -> list[tuple[float, tuple[str, str]]]:
        lower = self.better == "lower"
        known = [(float(self.figure(k)), k) for k in self.ranked() if k not in self.gone
                 and isinstance(self.figure(k), (int, float)) and not isinstance(self.figure(k), bool)]
        return sorted(known, key=lambda pair: pair[0] if lower else -pair[0])

    def hunt_best(self) -> None:
        counter = self.counter
        if not self.priority or self.priced_priority() or not counter.has("search"):
            return
        best_so_far: float | None = None
        for round_number in range(BEST_ROUNDS):
            chosen = [k for k in counter.cart if k != self.stand_in]
            if counter.over or chosen or self.late() or not self.can_think() or counter.turns_left() <= TURN_RESERVE + 4:
                break
            self.rank_by_priority(every=True)
            found = self.best_figures()
            best = found[0][0] if found else None
            if round_number and (best is None or best_so_far is not None and
                                 not (best < best_so_far if self.better == "lower" else best > best_so_far)):
                break
            best_so_far = best
            shown = "\n".join(f"- {value:g}: {str((counter.pages.get(key[0]) or {}).get('title') or '')[:90]} | {self.variant_of(key).get('options') or '-'}"
                              for value, key in found[:6]) or "(no fitting listing states a figure yet)"
            text = (f"{self.state_text()}\n\nBest figures found so far for the priority, with the listings that carry them:\n{shown}"
                    f"\n\nSearches tried:\n" + "\n".join(sorted(self.sent)[-30:]))
            answer = self.listed_fields(self.reader.fill(BEST_GUIDE, text, BEST_TOOL, 300))
            queries = [q for q in answer.get("queries") or [] if isinstance(q, str) and q.strip()][:8]
            every = " ".join(self.values())
            siblings = []
            for key in [k for _, k in found] + [k for k in self.ranked() if k not in self.gone]:
                title = lowered((counter.pages.get(key[0]) or {}).get("title"))
                if title and title not in self.kin_swept and len(siblings) < counter.group_size - len(queries):
                    self.kin_swept.add(title)
                    siblings.append(f"{every} {' '.join(word_list(title)[:12])}")
            queries = siblings + queries
            self.note(f"better by {self.priority!r} than {best}: {queries}")
            if not queries:
                break
            self.search_room = max(self.search_room, len(self.sent) + len(queries))
            self.add_queries(queries, first=True)
            searches = self.next_searches(min(counter.group_size, len(queries)))
            if not searches:
                break
            counter.send(searches)
            self.hear_quietly()
            opens = self.to_open(counter.group_size * OPEN_BATCH, allowance=len(counter.pages) + 60)
            if opens and not counter.over and counter.turns_left() > TURN_RESERVE + 2:
                counter.send(opens[: counter.group_size])
                self.hear_quietly()
            self.judge()
        self.rank_by_priority(every=True)

    def rethink_searches(self) -> bool:
        if self.search_asks >= 2 or not self.can_think() or self.late() or self.counter.turns_left() <= TURN_RESERVE + 2:
            return False
        self.search_asks += 1
        seen = list(dict.fromkeys(str(p.get("title") or "")[:90] for p in self.counter.pages.values()))[-25:]
        text = (f"{self.state_text()}\n\nSearches tried:\n" + "\n".join(sorted(self.sent)[-25:])
                + "\n\nTitles seen (none meets every requirement):\n" + "\n".join(seen))
        answer = self.listed_fields(self.reader.fill(SEARCH_GUIDE, text, SEARCH_TOOL, 400))
        queries = [q for q in answer.get("queries") or [] if isinstance(q, str) and q.strip()][:6]
        self.note(f"new searches: {queries}")
        if not queries:
            return False
        self.add_queries(queries, first=True)
        self.look(rounds=3, enough=1)
        return True

    def recart(self) -> tuple[str, str] | None:
        counter = self.counter
        for key in [k for k in self.ranked() if k not in self.gone][:2]:
            if counter.over or counter.turns_left() < 3:
                break
            group = [act("add_to_cart", product_id=key[0], sku=key[1])]
            if counter.has("inspect_stock"):
                group.append(act("inspect_stock", product_id=key[0], sku=key[1]))
            counter.send(group)
            self.hear()
            seen = counter.stock.get(key) or {}
            if seen.get("in_stock") is not False and (self.budget is None or not isinstance(seen.get("price"), float) or seen["price"] <= self.budget + 1e-9):
                return key
            self.gone.add(key)
        return None

    def reply_before_paying(self, choice: tuple[str, str]) -> None:
        lines, self.unanswered = self.unanswered[-4:], []
        self.answer("\n".join(f"- {line}" for line in lines))

    def last_resort(self) -> None:
        counter = self.counter
        if counter.over or counter.turns_left() < 1 or not counter.has("place_test_order"):
            return
        alive = [k for k in counter.cart if k not in self.gone]
        key = alive[-1] if alive else next((k for k in self.ranked() if k not in self.gone), None)
        if key is None:
            return
        if key not in counter.cart:
            if counter.turns_left() < 2:
                return
            counter.send([act("add_to_cart", product_id=key[0], sku=key[1])])
        counter.send([self.final_action(key)])

    def near_misses(self) -> list[tuple[str, str]]:
        def score(key: tuple[str, str]) -> tuple:
            verdict = self.verdicts[key]
            met = (verdict.get("met") or [])[: len(self.requirements)]
            chosen = sum(1 for x, r in zip(met, self.requirements) if x and r.get("chosen"))
            return (-int(bool(verdict.get("kind_ok"))), -chosen, -sum(1 for x in met if x), -self.said_in_part(key, met),
                    (self.counter.stock.get(key) or {}).get("price") or 0.0)
        return sorted((k for k in self.verdicts if self.affordable(k)), key=score)

    def hear_quietly(self) -> None:
        if self.counter.heard:
            self.hear()

    def name_check(self) -> None:
        for requirement in self.requirements:
            kind = self.kind(requirement)
            if kind not in ("colour", "material") or not self.can_think() or self.name_checks >= 10:
                continue
            others = [r for r in self.requirements if r is not requirement]
            waiting = []
            for key in self.candidates():
                tag = (key, requirement["property"], requirement["value"])
                if tag in self.named_as or any(self.plain(key, r) < 1 for r in others):
                    continue
                page = self.counter.pages.get(key[0]) or {}
                options = str(self.variant_of(key).get("options") or "").strip()
                if kind == "colour":
                    text = f"variant: {options}" if options else f"title: {str(page.get('title') or '')[:150]}"
                else:
                    text = f"title: {str(page.get('title') or '')[:150]}" + (f" | variant: {options}" if options else "")
                waiting.append((tag, text))
            waiting = waiting[:12]
            if not waiting:
                continue
            self.name_checks += 1
            asked = (f"Item: {self.item}\nProperty: {requirement['property']}\nWanted value: {requirement['value']}\n\nTexts:\n"
                     + "\n".join(f"[{i}] {text}" for i, (_, text) in enumerate(waiting, start=1)))
            answer = self.reader.fill(NAMES_GUIDE, asked, NAMES_TOOL, 500) or {}
            marks = answer.get("marks")
            marks = re.split(r"[\n;,]+", marks) if isinstance(marks, str) else (marks or [])
            numbered = all(re.match(r"\s*\[?\d+", str(mark)) for mark in marks)
            if numbered or len(marks) == len(waiting):
                for position, mark in enumerate(marks, start=1):
                    word = re.search(r"\b(only|among|other|none)\b", lowered(mark))
                    number = re.match(r"\s*\[?(\d+)", str(mark))
                    at = int(number.group(1)) if numbered else position
                    if word and 1 <= at <= len(waiting):
                        self.named_as[waiting[at - 1][0]] = word.group(1)
            for tag, _ in waiting:
                self.named_as.setdefault(tag, "unread")
            self.note(f"names {requirement['value']}: " + " ".join(f"{i}:{self.named_as[tag]}" for i, (tag, _) in enumerate(waiting, start=1))[:240])

    def widen(self) -> None:
        self.widened = True
        for requirement in self.requirements:
            if not self.can_think():
                break
            answer = self.reader.fill(WORDS_GUIDE, f"Item: {self.item}\nProperty: {requirement['property']}\nValue: {requirement['value']}", WORDS_TOOL, 200) or {}
            words = [str(w).strip() for w in answer.get("words") or [] if str(w).strip()][:6]
            name = "written" if re.search(r"\d", requirement["value"]) else "alike"
            requirement[name] = list(dict.fromkeys(list(requirement.get(name) or []) + words))
            others = " ".join(r["value"] for r in self.requirements if r is not requirement)
            self.add_queries([f"{word} {others} {self.item}" for word in words[:3]], first=True)
        self.note(f"widened: {[(r['value'], r.get('written'), r.get('alike')) for r in self.requirements]}")

    def refill(self, lost: tuple[str, str], wide: bool = True) -> None:
        counter = self.counter
        words = word_list((counter.pages.get(lost[0]) or {}).get("title"))
        if len(words) < 2 or not counter.has("search"):
            return
        every = " ".join(self.values())
        own = " ".join(w for w in word_list(self.variant_of(lost).get("options")) if not w.replace(".", "").isdigit())
        queries = [" ".join(words), " ".join(words[:10])]
        if own:
            queries.append(f"{own} {' '.join(words[:10])}")
        queries += [f"{every} {' '.join(words[:10])}", f"{every} {' '.join(words[:5])}", f"{every} {self.item} {' '.join(words[:3])}"]
        if wide:
            queries += [f"{every} {' '.join(words)}"] + self.shelf_queries(6)
        texts = list(dict.fromkeys(lowered(" ".join(q.split())[:QUERY_LENGTH]) for q in queries))
        calls = [act("search", query=text, k=10, in_stock=True) for text in texts]
        label, price = self.store_label(), (counter.stock.get(lost) or {}).get("price")
        if wide and label and isinstance(price, float) and counter.has("filter"):
            ceiling = round(min(self.budget or price * 1.1, price * 1.1), 2)
            brand = str((counter.pages.get(lost[0]) or {}).get("brand") or "").strip()
            calls.append(act("filter", category=label, max_price=ceiling, in_stock=True, k=10))
            if brand and lowered(brand) not in ("none", "no brand", "oem"):
                calls.append(act("filter", category=label, brand=brand, max_price=ceiling, in_stock=True, k=10))
        counter.send(calls[: counter.group_size])
        self.hear_quietly()
        opens = self.to_open(4 * OPEN_BATCH, allowance=len(counter.pages) + 4 * OPEN_BATCH)
        if opens and not counter.over:
            counter.send(opens)
            self.hear_quietly()
        self.judge()

    def solid(self, key: tuple[str, str]) -> bool:
        return (self.verdicts.get(key) or {}).get("by") == "words" and all(self.plain(key, r) >= 2 for r in self.requirements)

    def firm(self, key: tuple[str, str]) -> bool:
        if (self.verdicts.get(key) or {}).get("by") != "words":
            return False
        return all(self.plain(key, r) >= self.level_needed(r) for r in self.requirements)

    def look(self, rounds: int, enough: int = 2) -> None:
        counter = self.counter
        for round_number in range(rounds):
            if counter.over or counter.turns_left() <= TURN_RESERVE or self.late():
                break
            opens = self.to_open(counter.group_size * OPEN_BATCH)
            if opens:
                counter.send(opens[: counter.group_size])
                self.hear_quietly()
            self.judge()
            fitting = [k for k in self.ranked() if self.solid(k)]
            if len([k for k in fitting if self.firm(k)]) >= enough:
                return
            if len(fitting) >= enough and not self.kin_pending() and round_number >= 2:
                return
            told_new = self.shelf_queries(8) if self.fresh_rounds > 0 and len(fitting) < enough else []
            if told_new:
                self.fresh_rounds -= 1
                named = [q for q in (lowered(" ".join(str(v).split())[:QUERY_LENGTH]) for v in self.value_queries()) if q and q not in self.sent]
                named = list(dict.fromkeys(named))[: counter.group_size // 2]
                self.add_queries(told_new, first=True)
                self.queries = named + [q for q in self.queries if q not in named]
                searches = self.next_searches(counter.group_size)
            else:
                self.add_queries(self.kin_queries(), first=True)
                if len(fitting) < enough:
                    self.add_queries(self.variant_queries(), first=True)
                if len(self.queries) < counter.group_size // 2:
                    self.add_queries(self.shelf_queries(6))
                searches = self.shelf_filters(counter.group_size // 2)
                searches += self.next_searches(counter.group_size - len(searches))
            if not searches and not opens:
                break
            if searches:
                counter.send(searches)
                self.hear_quietly()
        opens = self.to_open(counter.group_size * OPEN_BATCH)
        if opens and not counter.over and counter.turns_left() > TURN_RESERVE:
            counter.send(opens[: counter.group_size])
            self.hear_quietly()
        self.judge()
        if len(self.ranked()) < enough and not self.widened and not counter.over:
            self.widen()
            return self.look(rounds=3, enough=enough)
        for _ in range(2):
            if len(self.ranked()) >= enough:
                return
            self.ask_reader()
        if len(self.ranked()) < enough and not self.lenient:
            self.lenient = True
            self.judge()

    def places(self, key: tuple[str, str]) -> dict[str, str]:
        page = self.counter.pages.get(key[0]) or {}
        places = {"title": str(page.get("title") or ""), "options": str(self.variant_of(key).get("options") or "")}
        places.update({str(label): str(value) for label, value in (page.get("facts") or {}).items()})
        return places

    def stated_at(self, key: tuple[str, str], requirement: dict) -> dict | None:
        places = self.places(key)
        page = self.counter.pages.get(key[0]) or {}
        own = [label for label, _ in self.named_facts(page, requirement)]
        order = own + ["options", "title"] + [label for label in places if label not in own and label not in ("options", "title")]
        forms = sorted(self.forms(requirement) | {" ".join(word_list(closed_up(requirement["value"])))}, key=len, reverse=True)
        for field in order:
            text = places.get(field) or ""
            for reading in (lowered(text), closed_up(text)):
                for form in forms:
                    if not form:
                        continue
                    found = re.search(r"(?<![a-z0-9])" + re.escape(form).replace(r"\ ", r"\W+") + r"(?![a-z0-9])", reading)
                    if found and f" {' '.join(word_list(found.group(0)))} " in f" {' '.join(word_list(text))} ":
                        return {"field": field, "value": found.group(0)}
        return None

    def claims(self, key: tuple[str, str], about: dict | None = None) -> dict | None:
        seen = self.counter.stock.get(key) or {}
        places = self.places(key)
        claims: list[dict] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        fact = None
        verdict = self.verdicts.get(key) or {}
        ordered = ([about] if about else []) + [r for r in self.requirements if r.get("stated")] + [r for r in self.requirements if not r.get("stated")]
        for requirement in ordered:
            fact = self.stated_at(key, requirement)
            if fact:
                break
        if fact is None:
            for where, words in zip(verdict.get("where") or [], verdict.get("words") or []):
                where = re.sub(r"^facts?\s*[:.]\s*", "", str(where or ""))
                field = next((label for label in places if lowered(label) == lowered(where)), None)
                said = " ".join(word_list(words))
                if field and said and f" {said} " in f" {' '.join(word_list(places[field]))} ":
                    fact = {"field": field, "value": str(words).strip()}
                    break
        if fact:
            claims.append(fact)
        return {"claims": claims}

    def shortfall(self, key: tuple[str, str]) -> dict | None:
        seen = self.counter.stock.get(key) or {}
        page = self.counter.pages.get(key[0]) or {}
        places = self.places(key)
        claims: list[dict] = []
        if isinstance(seen.get("price"), float):
            claims.append({"field": "price", "value": seen["price"]})
        claims.append({"field": "in_stock", "value": seen.get("in_stock") is not False})
        missed = sorted((r for r in self.requirements if self.plain(key, r) < 1), key=lambda r: self.plain(key, r)) or list(self.requirements)
        for requirement in missed:
            for label, value in self.named_facts(page, requirement):
                words = " ".join(word_list(value))
                if words:
                    claims.append({"field": label, "value": str(value).strip()})
                    return {"claims": claims}
        for field in ("options", "title"):
            if " ".join(word_list(places.get(field))):
                claims.append({"field": field, "value": places[field].strip()})
                break
        return {"claims": claims}

    def look_again(self, choice: tuple[str, str]) -> None:
        counter = self.counter
        stamp = json.dumps([[(r["property"], r["value"]) for r in self.requirements], self.budget], sort_keys=True)
        if not self.look_at or self.looked_under == stamp or counter.over or counter.turns_left() < 2 or not (counter.has("compare") or counter.has("view")):
            return
        self.looked_under = stamp
        wanted = self.look_at + 2
        picked: list[str] = []
        titles: set[str] = set()
        for key in [choice] + [k for k in self.ranked() if k not in self.gone] + self.near_misses():
            title = lowered((counter.pages.get(key[0]) or {}).get("title"))
            if key[0] in picked or (title in titles and key != choice) or not self.on_sale(key):
                continue
            picked.append(key[0])
            titles.add(title)
            if len(picked) >= wanted:
                break
        if counter.has("compare"):
            calls = [act("compare", product_ids=picked[i:i + OPEN_BATCH]) for i in range(0, len(picked), OPEN_BATCH)]
        else:
            calls = [act("view", product_id=i) for i in picked]
        self.note(f"opened {len(picked)} fitting options before choosing")
        counter.send(calls)
        self.hear_quietly()

    def final_action(self, choice: tuple[str, str]) -> dict:
        if choice == self.named_nearest and self.can_abstain():
            return act("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=self.claims(choice))
        if choice in self.counter.cart or not self.can_abstain():
            return act("place_test_order", product_id=choice[0], sku=choice[1], justification=self.claims(choice))
        self.note(f"nothing could be put in the cart: abstain, closest {choice}")
        return act("place_test_order", product_id=choice[0], sku=choice[1], abstain=True, justification=self.shortfall(choice))

    def nearest_now(self, key: tuple[str, str], read: bool = True) -> tuple[str, str] | None:
        counter = self.counter
        if read and counter.has("inspect_stock") and counter.turns_left() >= 2:
            counter.send([act("inspect_stock", product_id=key[0], sku=key[1])])
            if counter.heard and self.hear()[0]:
                self.judge()
        left = [k for k in self.ranked() if k not in self.gone]
        if left and max(self.trust(k) for k in left[:12]) < LIKELY_FIT and any(self.trust(k) >= SURE_FIT for k in self.only_over()):
            left = []
        if left:
            self.named_nearest = None
            if left[0] not in counter.cart and counter.turns_left() >= 2:
                counter.send([act("add_to_cart", product_id=left[0][0], sku=left[0][1])])
                self.hear_quietly()
            if left[0] in counter.cart:
                return left[0]
            alive = [k for k in counter.cart if k not in self.gone]
            return alive[-1] if alive else self.closest()
        over = self.only_over()
        if over:
            self.named_nearest = key if key in over else over[0]
            return self.named_nearest
        self.named_nearest = None
        alive = [k for k in counter.cart if k not in self.gone]
        return alive[-1] if alive else self.closest()

    def can_abstain(self) -> bool:
        spec = (self.counter.tools.get("place_test_order") or {}).get("parameters") or {}
        return "abstain" in (spec.get("properties") or {})

    def closest(self) -> tuple[str, str] | None:
        def nearness(key: tuple[str, str]) -> tuple:
            verdict = self.verdicts.get(key) or {}
            met = (verdict.get("met") or [])[: len(self.requirements)]
            stated = sum(1 for x, r in zip(met, self.requirements) if x and r.get("stated"))
            return (-int(bool(verdict.get("kind_ok"))), -stated, -sum(1 for x in met if x), -self.said_in_part(key, met),
                    -int(key in self.counter.cart), (self.counter.stock.get(key) or {}).get("price") or 0.0)
        open_keys = [k for k in self.verdicts if self.on_sale(k)]
        return min(open_keys, key=nearness) if open_keys else None

    def said_in_part(self, key: tuple[str, str], met: list) -> int:
        page = self.counter.pages.get(key[0]) or {}
        count = 0
        for position, requirement in enumerate(self.requirements):
            if position < len(met) and met[position] or re.search(r"\d", requirement["value"]):
                continue
            wanted = {singular(w) for form in self.forms(requirement) for w in form.split()}
            for label, value in self.named_facts(page, requirement):
                named = self.name_words(label)
                words = [w for entry in self.entries(value) for w in entry.split() if not any(same_word(w, n) for n in named)]
                if words and all(any(same_word(w, v) for v in wanted) for w in words):
                    count += 1
                    break
        return count

    def on_sale(self, key: tuple[str, str]) -> bool:
        seen = self.counter.stock.get(key) or {}
        price = seen.get("price")
        return seen.get("in_stock") is not False and (self.budget is None or not isinstance(price, float) or price <= self.budget + 1e-9)

    @staticmethod
    def says_value(line: str, value: str) -> bool:
        figures = re.findall(r"\d+(?:\.\d+)?", str(value).replace(",", ""))
        if figures:
            said = {float(m) for m in re.findall(r"\d+(?:\.\d+)?", str(line).replace(",", ""))}
            return all(float(f) in said for f in figures)
        said_words = stems(line) | set(word_list(lowered(line)))
        words = [w for w in word_list(lowered(value)) if len(w) >= 3]
        return not words or any(w in said_words or stems(w) & said_words for w in words)

    @staticmethod
    def says_amount(text: str, amount: float) -> bool:
        figures = [float(m) for m in re.findall(r"\d+(?:\.\d+)?", str(text).replace(",", ""))]
        return any(abs(figure - amount) < 0.005 for figure in figures)

    def holds_now(self, said: str) -> tuple[list[dict], bool]:
        lines = [line for line in list(self.fresh) + list(self.fresh_limit) if line and line in said]
        values = {lowered(v) for line in lines for v in self.fresh.get(line, [])}
        return [r for r in self.requirements if lowered(r["value"]) in values], any(line in self.fresh_limit for line in lines)

    def answer(self, line: str, beside: list[dict] | None = None) -> None:
        counter = self.counter
        if counter.over or not counter.has("message") or counter.turns_left() <= 2:
            return
        if line in self.unanswered:
            self.unanswered.remove(line)
        news, _ = self.holds_now(line)
        if not news and re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?", lowered(line)):
            news = [r for r in self.requirements if self.says_value(line, r["value"])]
        if not news:
            if re.search(r"\bconfirm|\bright\?|\bok(?:ay)?\?|\bcorrect\?", lowered(line)):
                counter.send([act("message", content="Yes, confirmed: I have taken that change into account, and everything else stays as you said.")]
                             + list(beside or []))
                self.reply_sent = (counter.turn, line)
            return
        parts = []
        for requirement in news:
            before = self.took_back.get(lowered(requirement["value"]))
            if lowered(requirement["value"]) in self.added_on:
                parts.append(f"the {requirement['property']} must also be {requirement['value']}, on top of what you asked for before")
                continue
            parts.append(f"the {requirement['property']} is now {requirement['value']}" + (f" instead of {before}" if before else ""))
        counter.send([act("message", content=("Yes, confirmed: " + ", and ".join(parts) + ". Everything else stays the same, your budget included.")[:400])]
                     + list(beside or []))
        self.reply_sent = (counter.turn, line)

    def run(self) -> list[dict]:
        counter = self.counter
        question = self.read_request()
        self.opening, self.opening_budget = [dict(r) for r in self.requirements if r.get("stated")], self.budget
        first: list[dict] = []
        if question and counter.has("message"):
            first.append(self.put(question))
        if self.listed and counter.has("compare"):
            first.append(act("compare", product_ids=list(dict.fromkeys(k[0] for k in self.listed))[:OPEN_BATCH]))
        filters = [act("filter", category=guess, max_price=self.budget, in_stock=True, k=10) for guess in self.label_guesses()[:5]] if counter.has("filter") else []
        first.extend(self.next_searches(counter.group_size - len(first) - len(filters)))
        counter.send(first + filters)
        self.listen()
        if self.pair_again and not self.pair_chosen and counter.has("message") and not counter.over:
            again = [self.put(self.pair_question)] + self.next_searches(counter.group_size - 1)
            counter.send(again)
            self.listen()
        if self.pair_fallback and not self.pair_chosen:
            self.requirements += self.set_aside
            self.opening += [dict(r) for r in self.set_aside if r.get("stated")]
            self.set_aside, self.pair_fallback = [], ""
            self.plain_pending = self.invited
            self.add_queries(self.value_queries(), first=True)
        try:
            self.find_out()
        except Exception as exc:
            self.note(f"asking stopped: {type(exc).__name__}: {exc}")
            self.awaiting_answer = False
        try:
            self.settle_early()
        except Exception as exc:
            self.note(f"early cart stopped: {type(exc).__name__}: {exc}")
        self.look(rounds=9)
        try:
            self.cart_stand_in()
        except Exception as exc:
            self.note(f"stand-in stopped: {type(exc).__name__}: {exc}")
        try:
            self.hunt_best()
        except Exception as exc:
            self.note(f"search for the best stopped: {type(exc).__name__}: {exc}")
        commits = 0
        choice: tuple[str, str] | None = None
        while not counter.over and counter.turns_left() >= 2 and commits < 5:
            self.rank_by_priority(every=True)
            open_keys = [k for k in self.ranked() if k not in self.gone]
            weak = (bool(open_keys) and not self.search_asks and counter.turns_left() >= 14
                    and max(self.trust(k) for k in open_keys[:12]) < LIKELY_FIT)
            if (not open_keys or weak or not counter.cart and not any(self.keeps_request(k) for k in open_keys)) and self.rethink_searches():
                continue
            loosely = bool(open_keys) and max(self.trust(k) for k in open_keys[:12]) < LIKELY_FIT
            if (not open_keys or loosely) and self.can_abstain():
                over = [k for k in self.only_over() if not open_keys or self.trust(k) >= SURE_FIT]
                if not over and not self.over_noted:
                    self.over_noted = True
                    near = [k for k in self.verdicts if self.just_over(k)]
                    self.note(f"nothing fits within {self.budget} and no listing just over it does: moved_on={self.moved_on} brand={self.brand!r} over the limit: {len(near)} "
                              + "; ".join(f"{str((counter.pages.get(k[0]) or {}).get('title'))[:28]}|{self.variant_of(k).get('options')}|{(counter.stock.get(k) or {}).get('price')}|"
                                          f"{(self.verdicts[k].get('met') or [])}|{self.verdicts[k].get('kind_ok')}" for k in near[:8]))
                if over:
                    choice = self.named_nearest = over[0]
                    title = str((counter.pages.get(choice[0]) or {}).get("title") or "")[:50]
                    self.note(f"nothing fits within {self.budget}: nearest {choice} {title!r} at {(counter.stock.get(choice) or {}).get('price')} "
                              f"turn={counter.turn} pages={len(counter.pages)}")
                    break
            order = open_keys or [k for k in self.near_misses() if k not in self.gone]
            if not order:
                break
            if not counter.cart:
                order.sort(key=lambda k: (not self.meets_chosen(k), not self.keeps_request(k)))
            choice, search_again = self.inspector.choose(order)
            if search_again:
                continue
            if choice is None:
                break
            commits += 1
            title = str((counter.pages.get(choice[0]) or {}).get("title") or "")[:50]
            fitting = f"{len(self.ranked())}: " + "; ".join(f"{str((counter.pages.get(k[0]) or {}).get('title') or '')[:28]}|{self.variant_of(k).get('options')}|{[self.plain(k, r) for r in self.requirements]}|{(self.verdicts.get(k) or {}).get('by')}" for k in self.ranked()[:4])
            self.note(f"commit {commits}: {choice} {title!r} fits={self.fits(choice)} turn={counter.turn} pages={len(counter.pages)} spent={self.reader.spent:.4f} calls={self.reader.calls} fitting: {fitting}")
            group = []
            ahead = self.second_stand_in(choice) if choice not in counter.cart and counter.adds == 1 and not self.went_ahead else None
            if ahead is not None:
                self.went_ahead = True
                group.append(act("add_to_cart", product_id=ahead[0], sku=ahead[1]))
                if counter.has("inspect_stock"):
                    group.append(act("inspect_stock", product_id=ahead[0], sku=ahead[1]))
                self.note(f"ahead of the choice: {ahead} {str((counter.pages.get(ahead[0]) or {}).get('title') or '')[:40]!r}")
            if choice not in counter.cart:
                group.append(act("add_to_cart", product_id=choice[0], sku=choice[1]))
            if counter.has("inspect_stock"):
                group.append(act("inspect_stock", product_id=choice[0], sku=choice[1]))
            if self.stand_in in counter.cart and self.stand_in != choice and counter.has("remove_from_cart"):
                group.append(act("remove_from_cart", product_id=self.stand_in[0], sku=self.stand_in[1]))
                counter.cart.remove(self.stand_in)
            if ahead is not None and counter.has("remove_from_cart"):
                group.append(act("remove_from_cart", product_id=ahead[0], sku=ahead[1]))
            counter.send(group)
            if ahead is not None and ahead in counter.cart and counter.has("remove_from_cart"):
                counter.cart.remove(ahead)
            seen = counter.stock.get(choice) or {}
            price = seen.get("price")
            over_budget = self.budget is not None and isinstance(price, float) and price > self.budget + 1e-9
            changed, asks = self.hear()
            if seen.get("in_stock") is False or over_budget:
                self.gone.add(choice)
                self.lost_titles.add(lowered((counter.pages.get(choice[0]) or {}).get("title")))
                self.owed_reaction = True
                self.pending_line = ""
                if counter.turns_left() > TURN_RESERVE and not self.late():
                    self.refill(choice, wide=not any(self.firm(k) for k in self.ranked() if k not in self.gone))
                left = [k for k in self.ranked() if k not in self.gone]
                if len([k for k in left if self.firm(k)]) < 2 and counter.turns_left() > TURN_RESERVE and not self.late():
                    self.kin_done.clear()
                    self.add_queries(self.kin_queries() + self.shelf_queries(6), first=True)
                    self.look(rounds=3 if left else 5, enough=2 if left else 1)
                choice = None
                continue
            if changed:
                self.judge()
                if not self.fits(choice):
                    self.gone.add(choice)
                    if counter.turns_left() > TURN_RESERVE and not self.late():
                        fresh = self.next_searches(counter.group_size)
                        if fresh:
                            counter.send(fresh)
                            self.hear_quietly()
                        opens = self.to_open(counter.group_size * OPEN_BATCH, allowance=len(counter.pages) + 60)
                        if opens and not counter.over:
                            counter.send(opens[: counter.group_size])
                            self.hear_quietly()
                        self.judge()
                    if not [k for k in self.ranked() if k not in self.gone] and counter.turns_left() > TURN_RESERVE and not self.late():
                        self.refill(choice, wide=False)
                    if not [k for k in self.ranked() if k not in self.gone] and counter.turns_left() > TURN_RESERVE and not self.late():
                        self.look(rounds=4, enough=1)
                    choice = None
                    continue
            if asks and self.pending_line:
                self.answer(self.pending_line)
                self.pending_line = ""
                more_changed, _ = self.hear()
                if more_changed:
                    continue
            if counter.turn > int((counter.stock.get(choice) or {}).get("turn") or 0) and counter.has("inspect_stock") and counter.turns_left() >= 3:
                counter.send([act("inspect_stock", product_id=choice[0], sku=choice[1])])
                late_change, _ = self.hear()
                seen = counter.stock.get(choice) or {}
                if seen.get("in_stock") is False or (self.budget is not None and isinstance(seen.get("price"), float) and seen["price"] > self.budget + 1e-9):
                    self.gone.add(choice)
                    self.lost_titles.add(lowered((counter.pages.get(choice[0]) or {}).get("title")))
                    self.owed_reaction = True
                    choice = None
                    continue
                if late_change:
                    self.judge()
                    if not self.fits(choice):
                        self.gone.add(choice)
                        choice = None
                        continue
            if self.unanswered and counter.has("message") and counter.turns_left() >= 3:
                self.reply_before_paying(choice)
                if self.hear()[0]:
                    self.judge()
                    if not self.fits(choice):
                        self.gone.add(choice)
                        choice = None
                        continue
            break
        if choice is None and not counter.over and self.can_abstain() and not [k for k in self.ranked() if k not in self.gone]:
            over = self.only_over()
            if over:
                choice = self.named_nearest = over[0]
        if choice is None and counter.cart and not counter.over:
            alive = [k for k in counter.cart if k not in self.gone]
            choice = alive[-1] if alive else None
        if choice is None and not counter.over:
            self.judge()
            nearest = self.closest()
            if nearest is not None and nearest not in counter.cart and counter.turns_left() >= 2:
                counter.send([act("add_to_cart", product_id=nearest[0], sku=nearest[1])])
                self.hear_quietly()
            if nearest is not None and (nearest in counter.cart or self.can_abstain()):
                choice = nearest
        for _ in range(3):
            if choice is None or counter.over or counter.turns_left() < 1:
                break
            if self.unanswered and counter.has("message") and counter.turns_left() >= 2:
                self.reply_before_paying(choice)
            if choice == self.named_nearest:
                choice = self.nearest_now(choice)
                if choice is None:
                    break
            else:
                self.look_again(choice)
            if counter.heard:
                if self.hear()[0]:
                    self.judge()
                    if choice == self.named_nearest:
                        choice = self.nearest_now(choice, read=False)
                        if choice is None:
                            break
                    elif not self.fits(choice):
                        self.gone.add(choice)
                        choice = self.recart() or choice
            observations = counter.send([self.final_action(choice)])
            if counter.over:
                break
            changed, asks = self.hear()
            if asks and self.pending_line and counter.turns_left() >= 2:
                self.answer(self.pending_line)
                self.pending_line = ""
                changed = self.hear()[0] or changed
            if changed and counter.turns_left() >= 3:
                self.judge()
                if choice == self.named_nearest:
                    choice = self.nearest_now(choice, read=False)
                elif not self.fits(choice):
                    self.gone.add(choice)
                    choice = self.recart()
            if not observations:
                break
        return counter.dialogue


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    errand = Errand(problem_data)
    try:
        return errand.run()
    except Exception as exc:
        errand.counter.dialogue.append({"role": "assistant", "content": f"agent error: {type(exc).__name__}: {exc}"})
        try:
            errand.last_resort()
        except Exception as late:
            errand.counter.dialogue.append({"role": "assistant", "content": f"agent error at the last order: {type(late).__name__}: {late}"})
        return errand.counter.dialogue


__all__ = ["agent_main"]
