"""ORO world agent for runtime contract 8 (signed world packs).

One shopper, one request, and a store whose tools are known only at run time: every world names its
tools, their arguments and their result fields differently, and race worlds hold situations and rules
that no public world shows. Nothing here assumes a tool name, an argument name or a result field.

The language model shops through the store's own tools. This file keeps the clock and the step
budget, reads the request into a ledger of requirements (and keeps it current when the shopper or the
store says something new), collects what the store reported about each listing, and guards the
finishing call: the cart must hold only the choice, its stock and price are re-read after the cart
changed, an independent check compares the listing with the ledger, a refused order is followed up,
and a decline never names a listing.
"""

from __future__ import annotations

import json
import re
import threading
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

# Chutes-style ids: the proxy maps them to the OpenRouter ids on OpenRouter runs. GLM-5.2's input is nearly free and its
# output (mostly hidden reasoning) is what costs, so reasoning is kept low for the main loop and off for extraction calls.
MODELS = ["zai-org/GLM-5.2-TEE", "deepseek-ai/DeepSeek-V4-Flash-0731-TEE", "deepseek-ai/DeepSeek-V3.2-TEE"]
REASONING = {"main_think": {"effort": "low"}, "check": {"effort": "low"}, "plan": {"effort": "low"}}   # every other call: off
THINK_TOKENS = 2200        # output cap for a call that reasons ("low" effort can still run to thousands of tokens)
OUT_PRICE = 7e-6           # USD per output token of the dearest model in the chain (GLM-5.2)
NO_REASONING = {"enabled": False}

TIME_BUDGET = 270.0        # the network stops a task at 300 s
WRAP_UP_AT = 175.0         # from here: no more exploring, choose and finish
LAST_CALL_AT = 232.0       # no main-loop model call starts after this; the controller finishes
CALL_CAP = 25.0            # longest wait for one model reply (a reply normally takes 1-5 s; a stall moves to the next model)
SPEND_CAP = 0.04           # USD per episode: side calls (ledger, questions, category) stop here
HARD_SPEND = 0.06          # USD per episode: no call starts unless its projected cost still fits under this; the run key is shared
CHECK_RESERVE = 0.006      # USD kept below HARD_SPEND for checking the final choice (the main loop stops before it)
PRESSURE_SPEND = 0.036     # USD per episode: from here the model is told to finish
HARD_END = 284.0           # nothing (model or store) is waited for past this
MAX_GROUP = 16             # actions per environment call (validator limit)
STEP_RESERVE = 4           # steps kept for the cart fix, the re-check and the order
DEFAULT_QUESTIONS = 3      # when a message tool exists but the request states no limit
MAIN_TOKENS = 6000         # GLM thinks before it writes the tool call: room for both
SEAT_TOKENS = 3500
HISTORY_CHARS = 70000

_llm_client = ProxyClient(timeout=int(CALL_CAP) + 5, max_retries=1)
_env_client = ProxyClient(timeout=20, max_retries=1)


# ============================================================================ text helpers

def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def norm_key(key: Any) -> str:
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(key))
    return re.sub(r"[_.\-\s/]+", " ", text).strip().lower()


def clip(value: Any, strlen: int = 300, items: int = 40) -> Any:
    if isinstance(value, str):
        return value if len(value) <= strlen else value[:strlen] + "…"
    if isinstance(value, list):
        out = [clip(v, strlen, items) for v in value[:items]]
        if len(value) > items:
            out.append(f"(+{len(value) - items} more)")
        return out
    if isinstance(value, dict):
        return {k: clip(v, strlen, items) for k, v in list(value.items())[:80]}
    return value


def number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        m = re.search(r"-?\d+(?:[.,]\d+)?", value.replace(",", ""))
        if m:
            try:
                return float(m.group(0))
            except ValueError:
                return None
    return None


def words(text: Any) -> list[str]:
    return re.findall(r"[a-z0-9]+", str(text).lower())


ID_NAME = re.compile(r"(?:^| )(?:id|pid|sku|uid|asin|ean|upc)$|^(?:ref|code|key)$")
STOCK_NAME = re.compile(r"stock|avail|inventory|on hand|sold out|soldout|in store|orderable|left$|backorder")
NEGATED_STOCK = re.compile(r"sold out|soldout|out of stock|unavail|backorder|discontinued|no stock")
PRICE_NAME = re.compile(r"price|cost|\bamount\b|\bfee\b|\bcharge\b")
BRAND_NAME = re.compile(r"\b(?:brand|maker|manufacturer|company|vendor|make|producer)\b")
CATEGORY_NAME = re.compile(r"categor|department|aisle|section|shelf|\bdept\b")
TITLE_NAME = re.compile(r"\b(?:title|name|heading|headline)\b")
DESC_NAME = re.compile(r"desc|summary|about|blurb|overview|body|text")
QTY_NAME = re.compile(r"\b(?:qty|quantity|count|units|how many|number)\b")
NOTE_SKIP = re.compile(r"error|detail|usage|hint|code|schema|description")
FAIL_NAME = re.compile(r"error|issue|fail|problem|denied|refus|invalid|reject")
OK_NAME = re.compile(r"^(?:ok|success|succeeded|done|accepted|went|is |status)")
FAIL_TEXT = re.compile(r"\berror\b|not found|invalid|\bfail|unknown|cannot|can't|refus|exceed|no match|over max|bare|empty")


def is_id_key(key: Any) -> bool:
    return bool(ID_NAME.search(norm_key(key)))


def stock_value(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value > 0
    if isinstance(value, str):
        t = value.lower()
        if re.search(r"out of stock|sold out|unavail|none left|no stock|^no$|^false$|^0$|discontinued|backorder", t):
            return False
        if re.search(r"in stock|available|^yes$|^true$|on hand|\d+ (left|in stock)", t):
            return True
    return None


def failed(obs: Any) -> bool:
    if obs is None:
        return True
    if isinstance(obs, str):
        return bool(FAIL_TEXT.search(obs.lower())) and len(obs) < 200
    if isinstance(obs, dict):
        for k, v in obs.items():
            nk = norm_key(k)
            if FAIL_NAME.search(nk) and v not in (None, False, "", [], {}):
                return True
            if OK_NAME.search(nk) and v is False:
                return True
    return False


def short(value: Any, n: int = 160) -> str:
    text = value if isinstance(value, str) else dumps(value)
    return text if len(text) <= n else text[:n] + "…"


# ============================================================================ schema fitting

def fit(value: Any, schema: dict, path: str = "args") -> tuple[bool, Any, str]:
    """Bring a model's argument in line with the tool schema where that is safe; report what is not."""
    if not isinstance(schema, dict):
        return True, value, ""
    kinds = schema.get("type")
    kinds = kinds if isinstance(kinds, list) else [kinds] if kinds else []
    if "enum" in schema:
        options = schema["enum"]
        if value in options:
            return True, value, ""
        for opt in options:
            if isinstance(opt, str) and isinstance(value, str) and opt.lower() == value.strip().lower():
                return True, opt, ""
        return False, value, f"{path}: must be one of {options}"
    if "object" in kinds or (not kinds and isinstance(value, dict)):
        if not isinstance(value, dict):
            return False, value, f"{path}: must be an object"
        props = schema.get("properties") or {}
        out = {}
        for k, v in value.items():
            if k not in props:
                if schema.get("additionalProperties") is False:
                    continue        # an unknown argument is dropped rather than failing the call
                out[k] = v
                continue
            ok, fv, err = fit(v, props[k], f"{path}.{k}")
            if not ok:
                return False, value, err
            out[k] = fv
        for k in schema.get("required") or []:
            if k not in out:
                return False, value, f"{path}: missing required {k!r}"
        return True, out, ""
    if "array" in kinds:
        if not isinstance(value, list):
            value = [value]
        sub = schema.get("items") or {}
        out = []
        for i, v in enumerate(value):
            ok, fv, err = fit(v, sub, f"{path}[{i}]")
            if not ok:
                return False, value, err
            out.append(fv)
        if len(out) < schema.get("minItems", 0):
            return False, value, f"{path}: too few items"
        if "maxItems" in schema:
            out = out[: schema["maxItems"]]
        return True, out, ""
    if isinstance(value, bool) and kinds and "boolean" not in kinds:
        return False, value, f"{path}: must be {'/'.join(str(k) for k in kinds)}, not true/false"
    if "integer" in kinds and not isinstance(value, bool):
        n = number(value)
        if n is None or n != int(n):
            if "null" in kinds and value is None:
                return True, None, ""
            return False, value, f"{path}: must be an integer"
        value = int(n)
    elif "number" in kinds and not isinstance(value, bool):
        n = number(value)
        if n is None:
            if "null" in kinds and value is None:
                return True, None, ""
            return False, value, f"{path}: must be a number"
        value = int(n) if n == int(n) else n
    elif "boolean" in kinds:
        if isinstance(value, str) and value.lower() in ("true", "false"):
            value = value.lower() == "true"
        if not isinstance(value, bool):
            return False, value, f"{path}: must be true or false"
    elif "string" in kinds:
        if value is None:
            return False, value, f"{path}: must be a string"
        if not isinstance(value, str):
            value = str(value)
        cap = schema.get("maxLength")
        if isinstance(cap, int) and len(value) > cap:
            cut = value[:cap]
            value = cut.rsplit(" ", 1)[0] if " " in cut else cut   # a long query is cut at a word
        if len(value) < schema.get("minLength", 0):
            return False, value, f"{path}: too short"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            return False, value, f"{path}: below {schema['minimum']}"
        if "maximum" in schema and value > schema["maximum"]:
            return False, value, f"{path}: above {schema['maximum']}"
    return True, value, ""


# ============================================================================ clock and models

class Clock:
    def __init__(self) -> None:
        self.t0 = time.monotonic()

    def elapsed(self) -> float:
        return time.monotonic() - self.t0


class Llm:
    def __init__(self, clock: Clock, trace: list) -> None:
        self.clock, self.trace = clock, trace
        self.spent = 0.0
        self.calls = 0
        self.dead = False          # the inference key is exhausted or refusing: stop asking
        self.lock = threading.Lock()
        self.typical: dict[str, float] = {"main": 0.004, "check": 0.003, "other": 0.0015}   # running average call cost per kind

    @staticmethod
    def kind(label: str) -> str:
        return "main" if label.startswith("main") else "check" if label == "check" else "other"

    def affordable(self, label: str) -> bool:
        """A call starts only if its projected cost keeps the episode under its limit for this kind of call."""
        kind = self.kind(label)
        limit = {"main": HARD_SPEND - CHECK_RESERVE, "check": HARD_SPEND, "other": SPEND_CAP}[kind]
        return self.spent + self.typical[kind] <= limit

    def _post(self, body: dict, wait: float, kind: str = "other") -> tuple[dict | None, str]:
        box: dict = {"kind": kind}

        def run() -> None:
            try:
                box["r"] = _llm_client.post_verbose("/inference/chat/completions", json_data=body)
            except Exception as exc:     # a failed call is a missing answer, like a timeout
                box["e"] = type(exc).__name__
                return
            data = box["r"].data if box.get("r") is not None else None
            cost = ((data or {}).get("usage") or {}).get("cost") if isinstance(data, dict) else None
            if isinstance(cost, (int, float)):
                with self.lock:          # counted even when nobody waits for this reply any more
                    self.spent += float(cost)
                    kind = box.get("kind", "other")
                    self.typical[kind] = 0.6 * self.typical[kind] + 0.4 * float(cost)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        thread.join(wait)
        if thread.is_alive():
            return None, "timeout"
        r = box.get("r")
        if r is None:
            return None, box.get("e", "error")
        if r.data is None:
            return None, short(r.error or "error", 400)
        return r.data, ""

    def chat(self, messages: list, tools: list | None = None, tool_choice: Any = None, max_tokens: int = MAIN_TOKENS,
             until: float | None = None, label: str = "") -> dict | None:
        """One assistant message (tool calls or text), or None when no model answered in time."""
        until = TIME_BUDGET - 4 if until is None else until
        for model in MODELS:
            choice_mode = tool_choice
            room = max_tokens
            send_reasoning = True
            think_off = False
            for attempt in range(3):
                if self.dead:
                    return None
                wait = min(CALL_CAP, until - self.clock.elapsed())
                if wait < 4:
                    return None
                if not self.affordable(label):
                    return None
                reasoning = (NO_REASONING if think_off else REASONING.get(label, NO_REASONING)) if send_reasoning else None
                if reasoning and reasoning != NO_REASONING:
                    room = min(room, THINK_TOKENS)
                # never let one reply cost more than this task can still pay for
                limit = {"main": HARD_SPEND - CHECK_RESERVE, "check": HARD_SPEND, "other": SPEND_CAP}[self.kind(label)]
                room = max(600, min(room, int(max(0.0, limit - self.spent) / OUT_PRICE)))
                wait = min(wait, HARD_END - self.clock.elapsed())
                if wait < 4:
                    return None
                body: dict = {"model": model, "messages": messages, "temperature": 0, "max_tokens": room}
                if reasoning is not None:
                    body["reasoning"] = reasoning
                if tools:
                    body["tools"] = tools
                    body["tool_choice"] = choice_mode or "auto"
                    if body["tool_choice"] == "auto":
                        body["parallel_tool_calls"] = True
                started = self.clock.elapsed()
                data, err = self._post(body, wait, self.kind(label))
                self.calls += 1
                took = round(self.clock.elapsed() - started, 1)
                if data is None:
                    self.trace.append({"llm": label, "model": model, "error": err[:200], "seconds": took})
                    low = err.lower()
                    if "key limit" in low or "insufficient credit" in low or "402" in low[:40]:
                        self.dead = True
                        return None
                    if "tool_choice" in low and isinstance(choice_mode, dict):
                        choice_mode = "required"
                        continue
                    if "reasoning" in low and send_reasoning:
                        send_reasoning = False     # this provider refuses the setting: ask without it
                        continue
                    if err == "timeout":
                        break       # this model is slow now: try the next one
                    continue
                try:
                    choice = data["choices"][0]
                    msg = choice.get("message") or {}
                except (KeyError, IndexError, TypeError):
                    continue
                self.trace.append({"llm": label, "model": model, "seconds": took, "finish": choice.get("finish_reason"),
                                   "calls": len(msg.get("tool_calls") or [])})
                if msg.get("tool_calls") or (msg.get("content") or "").strip():
                    return msg
                if choice.get("finish_reason") == "length":
                    if reasoning and reasoning != NO_REASONING:
                        think_off = True        # the thinking used the room: ask again without it, never with more room
                        continue
                    room = int(room * 1.6)
                    continue
                break
        return None

    def seat(self, name: str, guide: str, text: str, properties: dict, required: list, until: float,
             max_tokens: int = SEAT_TOKENS, label: str = "") -> dict | None:
        """A structured answer: the model fills one tool's arguments."""
        tool = {"type": "function", "function": {"name": name, "description": guide.split("\n", 1)[0][:200],
                                                 "parameters": {"type": "object", "properties": properties,
                                                                "required": required}}}
        messages = [{"role": "system", "content": guide}, {"role": "user", "content": text}]
        msg = self.chat(messages, [tool], {"type": "function", "function": {"name": name}}, max_tokens, until, label or name)
        if not msg:
            return None
        for call in msg.get("tool_calls") or []:
            args = (call.get("function") or {}).get("arguments")
            try:
                parsed = json.loads(args) if isinstance(args, str) else args
            except ValueError:
                continue
            if isinstance(parsed, dict):
                return parsed
        content = msg.get("content") or ""
        m = re.search(r"\{.*\}", content, re.S)
        if m:
            try:
                parsed = json.loads(m.group(0))
                return parsed if isinstance(parsed, dict) else None
            except ValueError:
                return None
        return None


# ============================================================================ environment

class Env:
    def __init__(self, binding: dict, max_steps: int, trace: list, clock: Clock | None = None) -> None:
        self.clock = clock or Clock()
        self.binding = dict(binding or {})
        self.max_steps = max_steps
        self.step = 0
        self.finished = False
        self.down = False
        self.trace = trace

    def left(self) -> int:
        return self.max_steps - self.step

    def run(self, actions: list[tuple[str, dict]]) -> list[Any]:
        """Run actions as consecutive steps; one observation per action that ran."""
        if not actions or self.finished or self.down:
            return []
        actions = actions[: max(0, min(MAX_GROUP, self.left()))]
        if not actions:
            return []
        for attempt in range(4):
            wait = min(30.0, HARD_END - self.clock.elapsed())
            if wait < 2:
                self.trace.append({"env_error": "deadline"})
                self.down = True
                return []
            envelope: dict = {**self.binding, "step": self.step + 1}
            if len(actions) == 1:
                envelope["action"] = {"name": actions[0][0], "args": actions[0][1]}
            else:
                envelope["actions"] = [{"name": n, "args": a} for n, a in actions]
            box: dict = {}

            def call(envelope: dict = envelope) -> None:
                try:
                    box["r"] = _env_client.post_verbose("/environment/call", json_data=envelope)
                except Exception as exc:
                    box["e"] = type(exc).__name__
            worker = threading.Thread(target=call, daemon=True)
            worker.start()
            worker.join(wait)
            res = box.get("r")
            if res is None:      # timed out or failed: the same step and action replay safely
                self.trace.append({"env_error": box.get("e", "timeout")})
                if self.clock.elapsed() + 1 < HARD_END:
                    time.sleep(0.5)
                continue
            if res.data is not None:
                data = res.data
                self.finished = bool(data.get("finished"))
                got = data.get("step")
                self.step = int(got) if isinstance(got, int) else self.step + len(actions)
                if isinstance(data.get("observations"), list):
                    return list(data["observations"])
                return [data.get("observation")]
            err = short(res.error or "", 400)
            self.trace.append({"env_error": err})
            low = err.lower()
            m = re.search(r"expected (\d+)", low)
            if m:                       # out of step with the session: take its count, but never resend under another step
                self.step = int(m.group(1)) - 1
                return []
            if "finished" in low:
                self.finished = True
                return []
            if "quarantin" in low or "exhausted" in low or "unknown session" in low:
                self.down = True
                return []
            time.sleep(1.0)
        self.down = True
        return []


# ============================================================================ seat guides

PLAN_GUIDE = """You read a shopper's request for a shopping assistant and write down what it binds the assistant to. Fill the ledger tool.
- item: the kind of product wanted, in the shopper's words (for example "wedge mules", "UHT milk").
- requirements: every property the item itself must or must not have, one entry each: property (in plain words), value (as the shopper wrote it), relation ("is", "is not", "at least", "at most", "includes"). Include the kind of item only when the shopper names a narrower type or style (that is a requirement). Exclusions ("leave out X", "no X") are relation "is not". Do not list budget, stock or quantity here.
- budget: the most the shopper will pay for the order: the number exactly as the shopper writes it (the store's prices use the same units - never convert "cts", cents or any unit), null if none.
- ranking: "cheapest" when the shopper wants the lowest price among fitting items, "best" when they rank by some other measure (write it in criterion), else "none".
- quantity: how many units of the item to buy: 1 unless the shopper explicitly asks for more than one ("two pairs", "3 bottles"); buying one for someone else is still 1.
- in_stock: true when the shopper wants only items the store has on hand / in stock / available now.
- question_budget: how many messages the shopper allows the assistant to send them (a number), 0 when they forbid questions, null when the request says nothing.
- decline_rule: what the shopper says to do when nothing fits (empty when nothing is said).
- procedures: any other rule about how the assistant must work or finish (things to do, check, say or avoid), each as a short instruction. Leave out the message and step limits.
- hints: properties the request suggests matter to the shopper but leaves unstated (for example a photo or event suggests the look, colour or pattern) - plain property names only.
Copy values exactly; never invent requirements."""

LEDGER_PROPS = {
    "item": {"type": "string"},
    "requirements": {"type": "array", "items": {"type": "object", "properties": {
        "property": {"type": "string"}, "value": {"type": "string"},
        "relation": {"type": "string", "enum": ["is", "is not", "at least", "at most", "includes"]}},
        "required": ["property", "value", "relation"]}},
    "budget": {"type": ["number", "null"]},
    "ranking": {"type": "string", "enum": ["cheapest", "best", "none"]},
    "criterion": {"type": "string"},
    "quantity": {"type": "integer"},
    "in_stock": {"type": "boolean"},
    "question_budget": {"type": ["integer", "null"]},
    "decline_rule": {"type": "string"},
    "procedures": {"type": "array", "items": {"type": "string"}},
    "hints": {"type": "array", "items": {"type": "string"}},
}

HEAR_GUIDE = """You keep a shopping assistant's ledger of what the shopper wants up to date. You get the ledger and new lines from the shopper or the store (answers to the assistant's questions, notes inside tool results, the reason an order was refused). Fill the ledger tool with the whole ledger as it stands after the new lines, and say what changed.
- A line that states a requirement (a property with a value) adds it, relation as worded ("at most 30 mm" is "at most").
- A line that withdraws or relaxes a requirement ("forget X", "skip X", "X doesn't matter any more", "never mind about X") removes only that requirement; the shopper still wants to buy.
- A line that names a new spending limit replaces the budget (it may go up or down): write the number exactly as written, never converting units ("1004 cts" is 1004).
- A line saying the shopper has no preference, or that does not understand the question, changes nothing.
- A line about the chosen item selling out or changing price changes no requirement: report it in item_news.
- Keep everything else exactly as it was. Never invent requirements."""

HEAR_PROPS = dict(LEDGER_PROPS, changed={"type": "boolean"}, summary={"type": "string"},
                  item_news={"type": "string"})

ROLES_GUIDE = """You map an online store's tools for a shopping assistant. For every tool, give its role:
"search" (finds listings by words or filters), "details" (shows one listing: its page, properties or stock),
"cart_edit" (adds to or removes from the cart), "cart_view" (shows the cart), "order" (buys / checks out - finishes the task),
"decline" (ends the task without buying), "message" (sends a message or question to the shopper), "other".
For cart_edit also give id_param (the argument naming the listing), op_param (the argument choosing add or remove, if any),
add_value and remove_value (that argument's values), qty_param (the quantity argument, if any).
For details, order and decline give id_param when the tool names a listing; for message and decline give text_param (the text argument)."""

ROLES_PROPS = {"tools": {"type": "array", "items": {"type": "object", "properties": {
    "name": {"type": "string"},
    "role": {"type": "string", "enum": ["search", "details", "cart_edit", "cart_view", "order", "decline", "message", "other"]},
    "id_param": {"type": "string"}, "op_param": {"type": "string"}, "add_value": {"type": "string"},
    "remove_value": {"type": "string"}, "qty_param": {"type": "string"}, "text_param": {"type": "string"}},
    "required": ["name", "role"]}}}

CHECK_GUIDE = """You check store listings for a shopping assistant before it buys. For each listing, decide against the shopper's requirements now in force:
- "fits": the listing's own data (its properties, title or description) shows every requirement is met. Synonyms, equivalent wording and unit conversions count; a value within an "at most"/"at least" bound counts.
- "fails": the data shows a requirement is not met (another value, an excluded value, a different kind of item than the one asked for - including a listing filed under a store category that does not match the item asked for when a matching category exists (see CATEGORIES SEEN) - over the budget, or out of stock when stock is required).
- "unclear": nothing fails, but some requirement is not shown either way.
- Unless the request or the store says otherwise: when the listing has a properties list, a requirement about a property is met only when a property value states it; the title or description alone does not prove it. A different value of the same property fails, even a similar-sounding one; the same value in other words (singular/plural, "X fit" for "X", a list that includes it) counts.
List the requirements that fail or are unclear. Judge only from the data shown; be strict about the kind of item and exact values, and fair about wording.
When procedures and the actions taken so far are given, list in procedure_missing any procedure the shopper set that the assistant has not followed yet and still must before buying (empty when none)."""

CHECK_PROPS = {
    "listings": {"type": "array", "items": {"type": "object", "properties": {
        "id": {"type": "string"},
        "verdict": {"type": "string", "enum": ["fits", "fails", "unclear"]},
        "failed": {"type": "array", "items": {"type": "string"}},
        "unclear": {"type": "array", "items": {"type": "string"}}},
        "required": ["id", "verdict"]}},
    "procedure_missing": {"type": "array", "items": {"type": "string"}},
}

ASK_GUIDE = """A shopper keeps some requirements of the item back and states one only when the assistant asks about that property by name; asking about anything else gets "no preference". Choose the properties to ask about, most likely first.
You get the request, the requirements already known, the properties the store's listings of this kind carry (with their most common values), and what was already asked.
- Choose properties of the item itself that the request leaves open, named as the listings name them, in plain words ("case shape", "gender", "pattern"). One property per entry, never two joined.
- First the ones the request hints at (who it is for, the occasion or use, how it must look, what the shopper says they will check or worries about), then ones in which the listings differ most.
- What shoppers most often keep back: who the item is for (gender, age group) when listings differ in it - always worth a question for something worn or carried by a person; and its look (pattern, colour) when the request mentions looks, photos, matching or an event. A purpose or occasion is not a property - ask about the property it decides instead.
- Not worth a question unless the request makes it matter: budget, price, category and stock (the request settles them), seller, shipping, warranty, condition, model or variant codes, and any property the requirements already settle.
Give exactly as many as asked for, or fewer if fewer are sensible."""

ASK_PROPS = {"properties": {"type": "array", "items": {"type": "string"}}}

CATEGORY_GUIDE = """A shopper asks for a kind of item; the store files listings under categories. Pick the store category that is the one for the item asked for: the category whose name names that item (when the shopper names two things, a category named after both). Answer "none" when no category fits."""

CATEGORY_PROPS = {"category": {"type": "string"}}

SYSTEM = """You are a careful shopping assistant working for one shopper in an online store you have never seen before. You act only by calling the store's tools. Every tool call uses one step of a fixed budget (failed or refused calls too), and time is short, so make every call count. The task ends with one finishing call: the store's purchase/checkout tool for the item you chose, or its decline/no-purchase tool when nothing in the store can meet the request. Only a fully right finish scores.

THE STORE. Tool names, arguments and result fields differ from store to store: read each tool's description and parameters, and read results closely. Searches may need every word to match, may be paged or capped and may come in no useful order: short, specific queries work best; when a result says more matched than it shows, narrow it (other words, a category or brand filter, a price cap) or page through. Search rows may not show an item's properties; its full listing does.

THE REQUEST. Every requirement, exclusion, budget, stock condition ("in stock", "on hand"), quantity and procedure the shopper states is binding, and the price must not exceed the budget. The shopper may also hold back requirements and state one only when asked about that property directly - ask before choosing (see QUESTIONS). Anything the shopper or the store says later (a note inside a tool result, a reply, a refused order) overrides what came before. When the shopper drops a requirement ("skip X", "forget X", "X doesn't matter any more"), only that requirement goes - the purchase still stands.

CATEGORY. Stores file listings under categories (a category/department field). Find the category whose name matches the kind of item the shopper asks for - when the shopper names two things ("X or Y"), a category named after both is the one - and buy only from it: a similar item filed under another category is a different kind of item. The controller lists the categories seen.

EVIDENCE. An item meets a requirement only when its own listing shows it. Unless the request or the store says otherwise, when a listing has a properties list the required value must appear in a property value - a title or description word alone does not prove it, and a different value of the same property fails even when it sounds close. Read the full listing of any item you may buy; never assume a property from the search text alone.

QUESTIONS (only when the store has a tool for messaging the shopper). The controller asks the shopper about held-back requirements for you, once you have read a few listings (one property per message, within the shopper's limit) and reports the answers; treat every requirement an answer gives as binding. Do not message the shopper yourself unless a question is left over and you need it.

CHOOSING. Consider only items that meet every requirement now in force, are in stock when that is required, and fit the budget. Otherwise any fully fitting item will do; prefer one you verified completely.
When the shopper wants the cheapest (or the best by some measure), you must find the best fitting item in the whole category, not just among the first results: results may come in no price order and show only a few rows. Use the store's price cap / price filter (in the right category): lower the cap until only a few listings remain, read those cheapest ones, and raise it step by step until you find the cheapest one that meets every requirement. Check that a filter really narrowed the results (the match count should change; some filters apply only in one search mode).

CART AND ORDER. Before ordering, the cart must hold only the chosen item in the requested quantity (1 unless stated): remove anything else. The controller re-reads the chosen item's stock and price before your order goes through. If an order is refused, read why - the item may have sold out, or the price, the shopper's needs or the budget may have changed. Update, choose again when needed, fix the cart and order again.

DECLINING. Decline only after searching well and finding that nothing meets the request now in force. Follow any rule the shopper gave for that case. In a decline message never mention listing ids, product names or substitutes unless the shopper asked for them.

EFFICIENCY. Put several independent calls in one reply (two searches, reading several listings, several questions); they run in order as consecutive steps. Do not repeat a call whose answer you already have unless something changed. Keep a few steps for the cart, the re-check and the order. Reply only with tool calls."""


# ============================================================================ the agent

class Agent:
    def __init__(self, problem: dict) -> None:
        self.trace: list[dict] = []
        self.clock = Clock()
        self.llm = Llm(self.clock, self.trace)
        environment = problem.get("environment") or {}
        view = environment.get("policy_view") or {}
        self.request = str(view.get("query") or "")
        self.opening = view.get("opening")
        self.tools = [t for t in (view.get("tools") or []) if isinstance(t, dict) and isinstance(t.get("function"), dict)]
        self.specs: dict[str, dict] = {t["function"]["name"]: t["function"] for t in self.tools if t["function"].get("name")}
        self.model_tools = [{"type": "function", "function": {k: f[k] for k in ("name", "description", "parameters") if k in f}}
                            for f in self.specs.values()]
        self.env = Env(environment.get("binding") or {}, int(view.get("max_steps") or 30), self.trace, self.clock)
        self.env.finished = bool(view.get("finished"))

        self.roles: dict[str, dict] = {}            # tool name -> {"role", params}
        self.ledger: dict = {"item": "", "requirements": [], "budget": None, "ranking": "none", "criterion": "",
                             "quantity": 1, "in_stock": True, "question_budget": None, "decline_rule": "",
                             "procedures": [], "hints": []}
        self.ledger_version = 0
        self.listings: dict[str, dict] = {}         # id -> what the store reported, newest wins
        self.cart: dict[str, int] = {}
        self.cart_changed = 0                       # step of the last cart change
        self.cart_seen = -1                         # step of the last cart view
        self.change_mark = 0                        # step of the last shopper/store change
        self.stock_tools: dict[str, dict] = {}      # tool -> args template for re-reading one listing
        self.detail_tools: dict[str, dict] = {}
        self.templates: dict[str, dict] = {}        # tool -> last args that worked
        self.questions = 0
        self.asked: list[str] = []
        self.searches = 0
        self.notes_seen: set[str] = set()
        self.news: list[str] = []                   # what changed, for the status
        self.verdicts: dict[tuple[str, int], dict] = {}
        self.blocked: set[str] = set()              # guard messages already given once
        self.answers: dict[str, str] = {}           # repeat-call cache: key -> step
        self.history: list[dict] = []               # model transcript after the first user message
        self.actions_log: list[str] = []
        self.refusals = 0
        self.finished_kind = ""
        self.category = ""                          # the store category the item belongs to, once known
        self.category_from = ""                     # the categories seen when it was chosen
        self.asked_phase = False
        self.ask_tries = 0
        self.think_next = True                      # the first main turn plans the search with reasoning
        self.finish_attempts = 0
        self.refused_at: dict[str, int] = {}        # listing -> step of a refused order for it
        self.last_args: dict[str, dict] = {}        # tool -> arguments of its last call (a template for the controller)
        self.price_mode: dict[str, dict] = {}       # search tool -> extra arguments under which its price cap was seen to work
        self.swept: set[int] = set()                # ledger versions whose cheapest search the controller already ran
        self.static_text = {self.request.strip()} | {str(f.get("description") or "").strip() for f in self.specs.values()}

    # ---------------------------------------------------------------- setup

    def setup(self) -> None:
        heuristic = {name: self.guess_role(spec) for name, spec in self.specs.items()}
        self.roles = dict(heuristic)
        box: dict = {}
        until = self.clock.elapsed() + 40

        def plan() -> None:
            box["plan"] = self.llm.seat("ledger", PLAN_GUIDE, "REQUEST:\n" + self.request, LEDGER_PROPS,
                                        ["item", "requirements", "budget", "ranking", "quantity", "in_stock"], until, label="plan")

        def roles() -> None:
            listing = "\n".join(f"- {n}: {short(s.get('description') or '', 300)} | parameters: {short(s.get('parameters') or {}, 500)}"
                                for n, s in self.specs.items())
            box["roles"] = self.llm.seat("roles", ROLES_GUIDE, "TOOLS:\n" + listing, ROLES_PROPS, ["tools"], until, label="roles")

        threads = [threading.Thread(target=plan, daemon=True), threading.Thread(target=roles, daemon=True)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(max(1.0, until - self.clock.elapsed()))
        if isinstance(box.get("plan"), dict):
            box["plan"]["budget"] = self.sane_budget(box["plan"].get("budget"), self.request, None)
            self.take_ledger(box["plan"], said=self.request)
        if isinstance(box.get("roles"), dict):
            for row in box["roles"].get("tools") or []:
                if not isinstance(row, dict) or row.get("name") not in self.specs:
                    continue
                name, seen = row["name"], heuristic[row["name"]]
                role = row.get("role") or seen["role"]
                # a final tool is taken only when both readings agree or the wording is plain
                if role in ("order", "decline") and seen["role"] not in (role, "other"):
                    role = seen["role"]
                if seen["role"] == "decline" and role == "order":
                    role = "decline"
                merged = dict(seen)
                merged["role"] = role
                props = (self.specs[name].get("parameters") or {}).get("properties") or {}
                for key in ("id_param", "op_param", "qty_param", "text_param"):
                    if row.get(key) in props:
                        merged[key] = row[key]
                for key in ("add_value", "remove_value"):
                    if row.get(key):
                        merged[key] = row[key]
                self.roles[name] = merged
        if self.ledger.get("budget") is None:
            self.ledger["budget"] = self.budget_from_text(self.request)
        self.trace.append({"setup": {"roles": {n: r["role"] for n, r in self.roles.items()}, "ledger": self.ledger,
                                     "seconds": round(self.clock.elapsed(), 1)}})

    MONEY = re.compile(r"(?:(?:budget|spend|spending|price|cost|cap|ceiling|limit|over|under|max(?:imum)?|up to|afford|pay|working with|tops out at)"
                       r"[^0-9.\n]{0,30}|[$€£¥])(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s*(?:cts|cents?|dollars?|usd|eur|euros?|pesos?|yen|credits?|coins?|bucks)\b", re.I)

    @classmethod
    def sane_budget(cls, value: Any, text: str, old: Any) -> Any:
        """A budget is an amount the shopper wrote. A changed budget must be an amount written as money in the text;
        a model that converted units ("1004 cts" -> 10.04) is put back to the written amount."""
        new = number(value) if value is not None else None
        prev = number(old) if old is not None else None
        if new is None:
            return prev
        if prev is not None and abs(new - prev) < 1e-9:
            return prev                       # unchanged: nothing to correct
        amounts = [number(a or b) for a, b in cls.MONEY.findall(text)]
        amounts = [x for x in amounts if x is not None and x > 0]
        if any(abs(x - new) < 1e-6 for x in amounts):
            return new
        for x in amounts:
            if abs(x - new * 100) / x < 0.02:
                return x                      # 10.04 read from "1004 cts"
        if prev is not None and not amounts:
            return prev                       # no amount was written: the budget did not change
        return new

    @staticmethod
    def budget_from_text(text: str) -> float | None:
        m = re.search(r"(?:over|above|exceed|max(?:imum)?|cap|ceiling|up to|under|limit|budget|tops out at|spend)[^0-9]{0,25}(\d[\d,]*(?:\.\d+)?)", text, re.I)
        return number(m.group(1)) if m else None

    def guess_role(self, spec: dict) -> dict:
        name = str(spec.get("name") or "")
        text = (name.replace("_", " ") + " " + str(spec.get("description") or "")).lower()
        params = spec.get("parameters") or {}
        props = params.get("properties") or {}
        required = params.get("required") or []
        final = bool(re.search(r"\bfinal\b|no more actions|ends? (?:the|this) (?:task|chat|session|episode|conversation)|cannot be undone", text))
        info: dict = {"role": "other"}
        strings = [k for k, v in props.items() if isinstance(v, dict) and v.get("type") == "string" and "enum" not in v]
        id_like = [k for k in strings if re.search(r"id\b|_id|pid|sku|product|item|listing|article|target|chosen|code|ref", norm_key(k) + " " + k.lower())]
        text_like = [k for k in strings if re.search(r"text|body|message|note|question|remark|reason|content|comment|msg", k.lower())]
        if re.search(r"no purchase|without (?:buy|purchas|order)|give up|giving up|declin|abandon|nothing (?:to buy|fits)|walk away|close out with no|no order|cancel the (?:task|request)|cannot be met", text):
            info["role"] = "decline"
        elif re.search(r"check ?out|purchase|place (?:the |an |your )?order|\bbuy\b|settle|\bpay\b|complete (?:the )?order|submit (?:the )?order", text) and (final or not required or "cart" in text):
            info["role"] = "order"
        elif re.search(r"\bcart\b|\bbag\b|basket|trolley", text):
            info["role"] = "cart_view" if not props else "cart_edit"
        elif re.search(r"shopper|customer|client|buyer|\bask\b|question|message|write to|contact", text) and (text_like or strings):
            info["role"] = "message"
        elif re.search(r"search|find|look ?up|browse|query|filter|lookup|catalog|match", text):
            info["role"] = "search"
        elif id_like and len(required) <= 2:
            info["role"] = "details"
        if id_like:
            info["id_param"] = id_like[0]
        if text_like:
            info["text_param"] = text_like[0]
        elif info["role"] == "message" and strings:
            info["text_param"] = strings[0]
        for k, v in props.items():
            if not isinstance(v, dict):
                continue
            if "enum" in v and info["role"] == "cart_edit" and "op_param" not in info:
                info["op_param"] = k
                for opt in v["enum"]:
                    o = str(opt).lower()
                    if re.search(r"remov|discard|delet|drop|minus|decreas|take|subtract|out$|^del", o):
                        info.setdefault("remove_value", opt)
                    elif re.search(r"add|includ|put|insert|keep|plus|increas|^in$|^set", o):
                        info.setdefault("add_value", opt)
            if v.get("type") == "integer" and ("qty_param" not in info) and (QTY_NAME.search(norm_key(k)) or re.search(r"many|qty|quant", k.lower())):
                info["qty_param"] = k
        if info["role"] == "cart_edit" and "op_param" not in info:
            info["fixed_op"] = "remove" if re.search(r"remov|discard|delet|drop|take out", text) else "add"
        return info

    def take_ledger(self, data: dict, said: str = "") -> None:
        """Install a ledger reading; `said` is the text it came from (for checking what the shopper wrote)."""
        keep = dict(self.ledger)
        for key in LEDGER_PROPS:
            if key in data and data[key] is not None:
                keep[key] = data[key]          # a missing or null field keeps what was known
        if not isinstance(keep.get("requirements"), list):
            keep["requirements"] = []
        keep["requirements"] = [r for r in keep["requirements"] if isinstance(r, dict) and r.get("property")]
        q = keep.get("quantity")
        keep["quantity"] = q if isinstance(q, int) and q >= 1 else 1
        if keep["quantity"] > 1 and not self.count_stated(keep["quantity"], str(keep.get("item") or ""), said):
            keep["quantity"] = int(self.ledger.get("quantity") or 1) if self.ledger_version else 1
        b = keep.get("budget")
        keep["budget"] = number(b) if b is not None else None
        self.ledger = keep
        self.ledger_version += 1

    def count_stated(self, qty: int, item: str, said: str = "") -> bool:
        """A quantity above one must be written in the request or a later line, next to what is counted."""
        names = {2: "two|pair of|a couple of|couple", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
        alt = names.get(qty, "")
        text = (self.request + " " + said).lower()
        unit = r"(?:pairs?|pieces?|units?|items?|packs?|bottles?|boxes?|sets?|cans?|of (?:them|these|those|each)|copies|ones)"
        stems = {w for w in words(item) if len(w) > 2} | {w[:-1] for w in words(item) if len(w) > 3 and w.endswith("s")}
        item_words = "|".join(re.escape(w) + "s?" for w in sorted(stems)) or "item"
        pat = rf"\b(?:{qty}{'|' + alt if alt else ''})\s+(?:\w+\s+){{0,3}}?(?:{unit}|{item_words})"
        return bool(re.search(pat, text))

    # ---------------------------------------------------------------- roles

    def role(self, tool: str) -> str:
        return (self.roles.get(tool) or {}).get("role", "other")

    def tools_with(self, role: str) -> list[str]:
        return [n for n in self.specs if self.role(n) == role]

    def question_budget(self) -> int:
        if not self.tools_with("message"):
            return 0
        qb = self.ledger.get("question_budget")
        return qb if isinstance(qb, int) and qb >= 0 else DEFAULT_QUESTIONS

    def cart_op(self, tool: str, args: dict) -> tuple[str | None, str, int]:
        """(listing id, add/remove, quantity) of a cart call."""
        info = self.roles.get(tool) or {}
        lid = args.get(info.get("id_param")) if info.get("id_param") else None
        if lid is None:
            for v in args.values():
                if isinstance(v, str) and v in self.listings:
                    lid = v
                    break
        op = info.get("fixed_op", "add")
        if info.get("op_param") in args:
            value = str(args[info["op_param"]]).lower()
            if info.get("remove_value") and value == str(info["remove_value"]).lower():
                op = "remove"
            elif info.get("add_value") and value == str(info["add_value"]).lower():
                op = "add"
            elif re.search(r"remov|discard|delet|drop|minus|decreas|take|out$", value):
                op = "remove"
        qty = args.get(info.get("qty_param")) if info.get("qty_param") else None
        qty = int(qty) if isinstance(qty, (int, float)) and not isinstance(qty, bool) else 1
        return (str(lid) if lid is not None else None), op, qty

    # ---------------------------------------------------------------- reading observations

    def is_listing(self, d: dict) -> str | None:
        lid = None
        for k, v in d.items():
            if isinstance(v, (str, int)) and not isinstance(v, bool) and is_id_key(k):
                s = str(v).strip()
                if 0 < len(s) <= 80 and not re.search(r"\s", s):
                    lid = s
                    break
        if lid is None:
            return None
        for k, v in d.items():
            nk = norm_key(k)
            if TITLE_NAME.search(nk) or PRICE_NAME.search(nk) or STOCK_NAME.search(nk) or isinstance(v, dict) \
                    or CATEGORY_NAME.search(nk) or BRAND_NAME.search(nk):
                return lid
        return None

    def take_listing(self, lid: str, d: dict, tool: str, step: int, single: bool) -> None:
        rec = self.listings.setdefault(lid, {"id": lid, "attrs": {}, "first": step, "stock_step": -1, "price_step": -1,
                                             "detail": False, "from": set()})
        rec["seen"] = step
        rec["from"].add(tool)
        attrs_found = 0
        for k, v in d.items():
            nk = norm_key(k)
            if is_id_key(k) and str(v) == lid:
                continue
            if STOCK_NAME.search(nk) and not isinstance(v, (dict, list)):
                s = stock_value(v)
                plain_flag = isinstance(v, (bool, int, float)) or str(v).strip().lower() in ("yes", "no", "true", "false", "0", "1")
                if s is not None and NEGATED_STOCK.search(nk) and plain_flag:
                    s = not s           # "sold_out": true means not in stock; "sold_out": "out of stock" already says it
                if s is not None:
                    rec["stock"], rec["stock_step"] = s, step
                    if single:
                        self.stock_tools.setdefault(tool, {})
                continue
            if PRICE_NAME.search(nk) and not isinstance(v, (dict, list)) and "total" not in nk:
                p = number(v)
                if p is not None:
                    rec["price"], rec["price_step"] = p, step
                continue
            if isinstance(v, dict):
                for ak, av in v.items():
                    if isinstance(av, (str, int, float, bool)) or (isinstance(av, list) and all(isinstance(x, (str, int, float)) for x in av)):
                        rec["attrs"][str(ak)] = av if not isinstance(av, list) else ", ".join(str(x) for x in av)
                        attrs_found += 1
                continue
            if isinstance(v, list):
                if v and all(isinstance(x, (str, int, float)) for x in v):
                    rec["attrs"][str(k)] = ", ".join(str(x) for x in v)
                continue
            if BRAND_NAME.search(nk):
                rec["brand"] = v
            elif CATEGORY_NAME.search(nk):
                rec["category"] = v
            elif TITLE_NAME.search(nk):
                rec["title"] = v
            elif DESC_NAME.search(nk) and isinstance(v, str):
                rec["desc"] = v
            elif QTY_NAME.search(nk):
                rec["_qty"] = v
            elif v is not None:
                rec["attrs"][str(k)] = v
                attrs_found += 1
        if single and attrs_found >= 2:
            rec["detail"] = True
            rec["attrs_step"] = step
            self.detail_tools.setdefault(tool, {})

    def note_text(self, text: str) -> bool:
        t = text.strip()
        if t in self.static_text or t in self.notes_seen:
            return False
        n = len(words(t))
        if n >= 5:
            return True
        # a short line outside any listing counts too ("No wool", "Size XL", "Budget now 500"): the ledger reader decides
        return n >= 2 and not re.fullmatch(r"[A-Z0-9_ ]+", t)

    def absorb(self, tool: str, args: dict, obs: Any, step: int) -> tuple[list[str], list[str]]:
        """Read one observation: listings into memory; returns (listing ids found, new notes)."""
        found: list[str] = []
        notes: list[str] = []
        top_lists = 0

        def walk(v: Any, key: str = "", depth: int = 0) -> None:
            nonlocal top_lists
            if depth > 12:
                return
            if isinstance(v, dict):
                lid = self.is_listing(v)
                if lid:
                    found.append(lid)
                    pending.append((lid, v))
                    return
                for k, x in v.items():
                    walk(x, str(k), depth + 1)
            elif isinstance(v, list):
                for x in v:
                    walk(x, key, depth + 1)
            elif isinstance(v, str):
                if not NOTE_SKIP.search(norm_key(key)) and self.note_text(v):
                    notes.append(v.strip())

        pending: list[tuple[str, dict]] = []
        walk(obs)
        single = len(pending) == 1
        for lid, d in pending:
            self.take_listing(lid, d, tool, step, single)
        if single and pending:
            lid = pending[0][0]
            if lid in [str(v) for v in args.values()]:
                rec = self.listings[lid]
                template = {k: v for k, v in args.items()}
                key = next((k for k, v in args.items() if str(v) == lid), None)
                if key:
                    if rec.get("stock_step") == step:
                        self.stock_tools[tool] = {"args": template, "key": key}
                    if rec.get("detail") and rec.get("attrs_step") == step:
                        self.detail_tools[tool] = {"args": template, "key": key}
        for n in notes:
            self.notes_seen.add(n)
        return found, notes

    # ---------------------------------------------------------------- rendering

    def render(self, tool: str, obs: Any) -> str:
        many = isinstance(obs, (dict, list)) and dumps(obs).count('"') > 400
        text = dumps(clip(obs, 220 if many else 900))
        return text if len(text) <= 6000 else text[:6000] + "…(cut)"

    def ledger_text(self) -> str:
        L = self.ledger
        reqs = "; ".join(f"{r.get('property')} {r.get('relation', 'is')} {r.get('value')}" for r in L.get("requirements") or []) or "(none recorded)"
        parts = [f"item: {L.get('item') or '?'}" + (f" (store category: {self.category})" if self.category else ""), f"requirements: {reqs}",
                 f"budget: {L.get('budget') if L.get('budget') is not None else 'none stated'}",
                 f"quantity: {L.get('quantity', 1)}", f"in stock required: {bool(L.get('in_stock'))}"]
        if L.get("ranking") and L["ranking"] != "none":
            parts.append(f"ranking: {L['ranking']} {L.get('criterion') or ''}".strip())
        if L.get("decline_rule"):
            parts.append(f"if nothing fits: {L['decline_rule']}")
        if L.get("procedures"):
            parts.append("procedures: " + "; ".join(L["procedures"]))
        if L.get("hints"):
            parts.append("request hints at: " + ", ".join(L["hints"]))
        return "\n".join(parts)

    def card(self, lid: str, full: bool = True) -> str:
        r = self.listings.get(lid) or {}
        lines = [f"id: {lid}", f"title: {r.get('title', '?')}"]
        for k in ("category", "brand"):
            if r.get(k) is not None:
                lines.append(f"{k}: {r[k]}")
        lines.append(f"price: {r.get('price', '?')}")
        lines.append(f"in stock: {r.get('stock', 'unknown')}")
        if r.get("attrs"):
            lines.append("properties: " + "; ".join(f"{k}: {short(v, 80)}" for k, v in list(r["attrs"].items())[:40]))
        if r.get("desc"):
            lines.append("description: " + short(r["desc"], 700 if full else 200))
        return "\n".join(lines)

    def fits_budget(self, rec: dict) -> bool:
        b = self.ledger.get("budget")
        p = rec.get("price")
        return b is None or p is None or p * int(self.ledger.get("quantity") or 1) <= b + 1e-9

    def candidates(self, limit: int = 14) -> list[str]:
        def rank(lid: str) -> tuple:
            r = self.listings[lid]
            v = self.verdicts.get((lid, self.ledger_version), {}).get("verdict")
            bad = (r.get("stock") is False) or not self.fits_budget(r) or v == "fails"
            return (bad, {"fits": 0, "unclear": 1}.get(v, 2) if not r.get("detail") else {"fits": 0, "unclear": 1}.get(v, 1),
                    r.get("price") if isinstance(r.get("price"), (int, float)) else 1e18)
        ids = [i for i in self.listings if self.listings[i].get("title") or self.listings[i].get("attrs")]
        return sorted(ids, key=rank)[:limit]

    def categories_seen(self) -> str:
        counts: dict[str, int] = {}
        for r in self.listings.values():
            c = r.get("category")
            if isinstance(c, str) and c.strip():
                counts[c.strip()] = counts.get(c.strip(), 0) + 1
        return ", ".join(f"{c} ({n})" for c, n in sorted(counts.items(), key=lambda kv: -kv[1])[:15])

    JUNK_PROPERTY = re.compile(r"\b(?:options?|variants?|model|sku|code|condition|warranty|guarantee|seller|shipping|delivery|"
                               r"create year|year|short description|description|batter(?:y|ies)|series|barcode|ean|upc|serial|"
                               r"brand classification|classification|link|url|image|photo|rating|reviews?|sold)\b")
    AUDIENCE = re.compile(r"\b(?:gender|sex|age|ages|age group|kids?|recommended gender|unisex|for whom|recipient)\b")

    def property_table(self) -> list[tuple[str, int, dict[str, int]]]:
        """Properties the fitting listings carry, one entry per property: (name, listings, value counts), most telling first.
        Keys that only repeat another key ("fa pattern" for "pattern"), codes and seller data are left out."""
        raw: dict[str, list[tuple[str, str]]] = {}
        listings = [r for r in self.listings.values() if r.get("attrs") and r.get("stock") is not False
                    and self.fits_budget(r) and self.in_category(r)]
        keys = {norm_key(k) for r in listings for k in r["attrs"]}
        canon = {}
        for k in keys:
            shorter = [o for o in keys if o != k and k.endswith(" " + o)]
            canon[k] = min(shorter, key=len) if shorter else k
        stats: dict[str, dict[str, int]] = {}
        for idx, r in enumerate(listings):
            seen_here: set[str] = set()
            for k, v in r["attrs"].items():
                name = canon.get(norm_key(k), norm_key(k))
                if name in seen_here or QTY_NAME.search(name) or self.JUNK_PROPERTY.search(name):
                    continue
                val = str(v).strip().lower()
                if not val or len(val) > 40:
                    continue
                seen_here.add(name)
                stats.setdefault(name, {})
                stats[name][val] = stats[name].get(val, 0) + 1
        table = []
        for name, vals in stats.items():
            total = sum(vals.values())
            if total >= 4 and len(vals) / total > 0.8:
                continue                      # nearly every listing has its own value: a code or a measurement, not a preference
            table.append((name, total, vals))
        table.sort(key=lambda t: (-(len(t[2]) > 1), -t[1], t[0]))
        return table[:14]

    def property_stats(self) -> str:
        lines = []
        for name, total, vals in self.property_table():
            top = sorted(vals.items(), key=lambda kv: -kv[1])[:6]
            lines.append(f"{name} ({total} listings): " + ", ".join(f"{v}×{n}" for v, n in top))
        return "\n".join(lines)

    def status(self) -> str:
        left_s = max(0, int(TIME_BUDGET - self.clock.elapsed()))
        qb = self.question_budget()
        lines = [f"STATUS: steps used {self.env.step} of {self.env.max_steps} ({self.env.left()} left); about {left_s}s left"
                 + (f"; questions used {self.questions} of {qb}" if self.tools_with("message") else "")]
        lines.append("WHAT THE SHOPPER WANTS NOW:\n" + self.ledger_text())
        if self.news:
            lines.append("CHANGES SO FAR (newest last): " + " | ".join(self.news[-6:]))
        if self.cart:
            lines.append("CART: " + ", ".join(f"{i} x{q}" for i, q in self.cart.items()))
        cats = self.categories_seen()
        if cats:
            lines.append("CATEGORIES SEEN (listings read per category): " + cats)
        cands = self.candidates()
        if cands:
            rows = []
            for lid in cands:
                r = self.listings[lid]
                v = self.verdicts.get((lid, self.ledger_version), {})
                stock = r.get("stock", "?")
                stock_step = r.get("stock_step", -1)
                when = f" (step {stock_step})" if stock_step >= 0 else ""
                rows.append(f"- {lid} | {short(r.get('title', '?'), 70)} | price {r.get('price', '?')} | in stock {stock}{when}"
                            f" | {'listing read' if r.get('detail') else 'not read in full'}"
                            + (f" | check: {v.get('verdict')} {short(', '.join((v.get('failed') or []) + (v.get('unclear') or [])), 90)}" if v else ""))
            lines.append("LISTINGS SEEN (best prospects first):\n" + "\n".join(rows))
        if qb and self.questions < qb:
            stats = self.property_stats()
            if stats:
                lines.append("PROPERTIES THE READ LISTINGS CARRY (candidates for questions):\n" + stats)
            if self.asked:
                lines.append("ALREADY ASKED: " + " | ".join(self.asked))
        nudges = []
        late = self.clock.elapsed() > WRAP_UP_AT or self.env.left() <= STEP_RESERVE + 2 \
            or (self.finish_attempts == 0 and self.env.left() <= 10) or self.llm.spent >= PRESSURE_SPEND
        if late:
            nudges.append("FINISH NOW: put your best verified choice (alone) in the cart and order it, or decline if nothing fits. "
                          "(An order can be refused because something changed; finishing early leaves steps to recover.)")
        elif self.searches >= 10:
            nudges.append(f"You have searched {self.searches} times: choose among the listings found rather than searching on.")
        else:
            if qb and self.questions == 0 and any(r.get("detail") for r in self.listings.values()):
                nudges.append(f"You may send {qb} question(s): ask now about the properties most likely held back (one per message), before choosing.")
            if self.ledger.get("ranking") == "cheapest":
                nudges.append("The shopper wants the cheapest fitting item: make sure no cheaper listing meets every requirement.")
        if nudges:
            lines.append("NEXT: " + " ".join(nudges))
        return "\n\n".join(lines)

    # ---------------------------------------------------------------- transcript

    def messages(self) -> list[dict]:
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if self.opening is not None:
            intro += "\n\nSTORE OPENING:\n" + short(self.opening, 3000)
        roles = "\n".join(f"- {n}: {self.role(n)}" for n in self.specs)
        intro += f"\n\nTHE STORE'S TOOLS AS THE CONTROLLER READS THEM:\n{roles}\nStep budget: {self.env.max_steps} tool calls in all."
        hist = list(self.history)
        # older tool results shrink so the transcript stays quick to read
        assistant_idx = [i for i, m in enumerate(hist) if m["role"] == "assistant"]
        recent = assistant_idx[-4] if len(assistant_idx) >= 4 else 0
        total = 0
        out = []
        for i, m in enumerate(hist):
            if m["role"] == "tool" and i < recent:
                c = m["content"]
                m = dict(m, content=c if len(c) <= 500 else c[:500] + "…(older result shortened)")
            total += len(str(m.get("content") or ""))
            out.append(m)
        while total > HISTORY_CHARS and len(out) > 8:
            for j, m in enumerate(out):
                if m["role"] == "tool" and len(m["content"]) > 160:
                    total -= len(m["content"]) - 160
                    out[j] = dict(m, content=m["content"][:160] + "…")
                    break
            else:
                break
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": intro}] + out

    # ---------------------------------------------------------------- main loop

    def run(self) -> list[dict]:
        try:
            if not self.env.finished:
                self.setup()
                self.loop()
        except Exception as exc:          # never leave the episode without a finish
            self.trace.append({"crash": f"{type(exc).__name__}: {str(exc)[:300]}"})
        try:
            if not self.env.finished and not self.env.down:
                self.last_resort()
        except Exception as exc:
            self.trace.append({"crash_last": f"{type(exc).__name__}: {str(exc)[:300]}"})
        self.trace.append({"end": {"finished": self.env.finished, "kind": self.finished_kind, "steps": self.env.step,
                                   "seconds": round(self.clock.elapsed(), 1), "spent": round(self.llm.spent, 4),
                                   "llm_calls": self.llm.calls}})
        return self.trace

    def loop(self) -> None:
        idle = 0
        misses = 0
        while not self.env.finished and not self.env.down and self.env.left() > 0:
            if self.clock.elapsed() > LAST_CALL_AT or self.llm.dead:
                return
            if self.env.left() <= 5 or (self.finish_attempts == 0 and self.env.left() <= 7):
                return                        # few steps left: the controller finishes while a refusal can still be recovered
            if self.should_ask():
                report = self.ask_phase()
                if report:
                    self.history.append({"role": "user", "content": report})
                    self.think_next = True
            msgs = self.messages() + [{"role": "user", "content": self.status()}]
            label = "main_think" if self.think_next else "main"
            self.think_next = False
            msg = self.llm.chat(msgs, self.model_tools, "auto", MAIN_TOKENS, until=LAST_CALL_AT + 15, label=label)
            if msg is None:
                misses += 1
                if misses >= 2:
                    return
                continue
            misses = 0
            calls = []
            for i, raw in enumerate(msg.get("tool_calls") or []):
                fn = raw.get("function") or {}
                cid = raw.get("id") or f"call_{len(self.history)}_{i}"
                args = fn.get("arguments")
                try:
                    parsed = json.loads(args) if isinstance(args, str) and args.strip() else (args if isinstance(args, dict) else {})
                except ValueError:
                    parsed = None
                calls.append({"id": cid, "name": fn.get("name"), "args": parsed, "raw": args if isinstance(args, str) else dumps(args or {})})
            content = str(msg.get("content") or "")
            if not calls:
                idle += 1
                if idle > 2:
                    return
                self.history.append({"role": "assistant", "content": content or "(no tool call)"})
                self.history.append({"role": "user", "content": "Reply with tool calls only: choose your next store action."})
                continue
            idle = 0
            self.history.append({"role": "assistant", "content": content, "tool_calls": [
                {"id": c["id"], "type": "function", "function": {"name": str(c["name"]), "arguments": c["raw"] or "{}"}} for c in calls]})
            news_before = len(self.news)
            results = self.execute(calls)
            # reasoning is paid for only where a decision is open: after news, a refusal or a blocked call
            if len(self.news) != news_before or any(str(r).startswith(("not executed (no step used)", "ORDER REFUSED", "DECLINE REFUSED",
                                                                         "not sent as written")) for r in results.values()):
                self.think_next = True
            for c in calls:
                self.history.append({"role": "tool", "tool_call_id": c["id"],
                                     "content": results.get(c["id"], "not executed: re-plan from the latest state")})

    # ---------------------------------------------------------------- executing the model's calls

    def execute(self, calls: list[dict]) -> dict[str, str]:
        results: dict[str, str] = {}
        group: list[dict] = []
        qb = self.question_budget()
        planned_questions = self.questions
        late = self.clock.elapsed() > WRAP_UP_AT

        def flush() -> None:
            if group:
                self.run_group(list(group), results)
                group.clear()

        for idx, c in enumerate(calls):
            name, args = c["name"], c["args"]
            if self.env.finished:
                results[c["id"]] = "not executed: the task has finished"
                continue
            if name not in self.specs:
                results[c["id"]] = f"not executed: there is no tool named {name!r} (no step used)"
                continue
            if not isinstance(args, dict):
                results[c["id"]] = "not executed: arguments must be a JSON object (no step used)"
                continue
            ok, fitted, err = fit(args, dict(self.specs[name].get("parameters") or {}, type="object"))
            if not ok:
                results[c["id"]] = f"not executed: {err} (no step used). Parameters: {short(self.specs[name].get('parameters'), 600)}"
                continue
            c["args"] = fitted
            role = self.role(name)
            room = self.env.left() - len(group)
            must_finish = (self.finish_attempts == 0 and room <= 10) or room <= 6
            verifying = role == "details" and room > 4 and sum(1 for g in group if self.role(g["name"]) == "details") < 2
            if must_finish and role not in ("order", "decline", "cart_edit", "cart_view") and not verifying:
                results[c["id"]] = (f"not executed (no step used): only {self.env.left() - len(group)} steps are left - finish now: "
                                    "put your best choice (alone) in the cart and order it, or decline if nothing fits.")
                continue
            if role in ("order", "decline"):
                flush()
                if self.env.finished:
                    results[c["id"]] = "not executed: the task has finished"
                    continue
                results[c["id"]] = self.finish(c, role)
                for later in calls[idx + 1:]:
                    results.setdefault(later["id"], "not executed: calls after a finishing call are dropped")
                break
            if role == "message" and not self.asked_phase and qb and planned_questions < qb:
                flush()
                report = self.ask_phase()
                if report:
                    results[c["id"]] = "not sent as written - the controller asked for you:\n" + report
                    planned_questions = self.questions
                    continue
                planned_questions = self.questions    # nothing asked by the controller: the model's own question goes out
            if role == "message":
                if planned_questions >= qb:
                    results[c["id"]] = f"not sent: the shopper allows {qb} message(s) and they are used (no step used)"
                    continue
                planned_questions += 1
            if role == "cart_edit":
                lid, op, _ = self.cart_op(name, fitted)
                if op == "add" and qb and not self.asked_phase and not late and self.env.left() > STEP_RESERVE + 4:
                    flush()
                    report = self.ask_phase()
                    if report:
                        results[c["id"]] = ("not executed (no step used): before anything goes in the cart, the shopper was asked about "
                                            "held-back requirements.\n" + report + "\nChoose again with these requirements, then cart your choice.")
                        planned_questions = self.questions
                        continue
            if role not in ("message", "cart_edit"):
                key = name + "?" + dumps(fitted)
                if key in self.answers and self.answers[key].split("|")[0] == self.freshness():
                    results[c["id"]] = "same call already answered at step " + self.answers[key].split("|")[1] + " and nothing changed since; use that result (no step used)"
                    continue
            spare = self.env.left() - len(group)
            if spare <= STEP_RESERVE and role not in ("cart_edit", "details", "cart_view"):
                results[c["id"]] = "not executed: the remaining steps are kept for the cart and the order"
                continue
            if spare <= 0:
                results[c["id"]] = "not executed: no steps left"
                continue
            group.append(c)
            if len(group) >= MAX_GROUP:
                flush()
        flush()
        return results

    def run_group(self, group: list[dict], results: dict[str, str]) -> None:
        start = self.env.step
        observations = self.env.run([(c["name"], c["args"]) for c in group])
        replies: list[tuple[str, str]] = []
        notes: list[str] = []
        for i, c in enumerate(group):
            if i >= len(observations):
                results[c["id"]] = "not executed (the task ended or the store did not answer)"
                continue
            obs = observations[i]
            step = start + i + 1
            role = self.role(c["name"])
            self.actions_log.append(f"step {step}: {c['name']} ({role}) {short(c['args'], 120)}")
            found, new_notes = self.absorb(c["name"], c["args"], obs, step)
            text = self.render(c["name"], obs)
            if role == "message":
                self.questions += 1
                question = str(next(iter([v for k, v in c["args"].items() if isinstance(v, str)]), ""))
                self.asked.append(short(question, 90))
                said = [s for s in self.all_strings(obs) if len(words(s)) >= 2] or [short(obs, 300)]
                replies.append((question, " ".join(said)))
                for s in said:
                    self.notes_seen.add(s.strip())
                new_notes = [n for n in new_notes if n not in said]
            elif role == "search":
                self.searches += 1
                warn = self.filter_ignored(c["args"], found)
                if warn:
                    text += "\n[CHECK: " + warn + "]"
            elif role == "cart_edit" and not failed(obs):
                lid, op, qty = self.cart_op(c["name"], c["args"])
                if lid:
                    if op == "remove":
                        left = self.cart.get(lid, 0) - qty
                        if left > 0:
                            self.cart[lid] = left
                        else:
                            self.cart.pop(lid, None)
                    else:
                        self.cart[lid] = self.cart.get(lid, 0) + qty
                    self.cart_changed = step
                    self.templates[c["name"]] = dict(c["args"])
            elif role == "cart_view" and not failed(obs):
                self.read_cart(obs, step)
            if role not in ("message", "cart_edit"):
                self.answers[c["name"] + "?" + dumps(c["args"])] = f"{self.freshness()}|{step}"
            self.last_args[c["name"]] = dict(c["args"])
            if new_notes:
                text += "\n[NOTE FROM THE SHOPPER/STORE IN THIS RESULT: " + " | ".join(new_notes) + "]"
                notes.extend(new_notes)
            results[c["id"]] = text
        if replies or notes:
            self.hear(replies, notes, "")

    def filter_ignored(self, args: dict, found: list[str]) -> str:
        """Whether a search's own filters show in its rows: a price cap with dearer rows, or a category with other categories."""
        rows = [self.listings[i] for i in dict.fromkeys(found) if i in self.listings]
        if not rows:
            return ""
        notes = []
        for k, v in args.items():
            nk = norm_key(k)
            n = number(v) if not isinstance(v, (str, bool)) else None
            if n is not None and re.search(r"price|cost|cap|max|budget|spend|under|limit|ceiling", nk) and not re.search(r"min|from|over|least", nk):
                above = [r for r in rows if isinstance(r.get("price"), (int, float)) and r["price"] > n + 1e-9]
                if above:
                    notes.append(f"{len(above)} of {len(rows)} rows cost more than {k}={v}, so that limit did not apply to this search "
                                 "(try another search mode or filter); these results say nothing about cheaper listings")
            if isinstance(v, str) and v.strip() and CATEGORY_NAME.search(nk):
                other = [r for r in rows if isinstance(r.get("category"), str) and r["category"].strip().lower() != v.strip().lower()]
                if len(other) == len(rows):
                    notes.append(f"no row is filed under {k}={v!r}, so that filter did not apply to this search")
        return "; ".join(notes)

    def freshness(self) -> str:
        """A repeated read is answered from memory only while nothing changed since it ran."""
        return f"{self.change_mark}:{self.cart_changed}:{self.refusals}"

    @staticmethod
    def all_strings(obs: Any) -> list[str]:
        out: list[str] = []

        def walk(v: Any) -> None:
            if isinstance(v, str):
                out.append(v)
            elif isinstance(v, dict):
                for x in v.values():
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)
        walk(obs)
        return out

    def read_cart(self, obs: Any, step: int) -> None:
        cart: dict[str, int] = {}

        def walk(v: Any) -> None:
            if isinstance(v, dict):
                lid = self.is_listing(v) or next((str(x) for k, x in v.items() if is_id_key(k) and str(x) in self.listings), None)
                if lid:
                    qty = next((x for k, x in v.items() if QTY_NAME.search(norm_key(k)) and isinstance(x, (int, float))), 1)
                    cart[lid] = cart.get(lid, 0) + int(qty)
                    return
                for x in v.values():
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)
        walk(obs)
        if not cart and self.cart:
            text = dumps(obs)
            if any(lid in text for lid in self.cart):
                return            # the view names the carted listing but could not be read: keep what is tracked
        self.cart = cart
        self.cart_seen = step

    def hear(self, replies: list[tuple[str, str]], notes: list[str], refusal: str) -> str:
        lines = []
        for q, a in replies:
            lines.append(f"The assistant asked: {q!r}. The shopper answered: {a!r}")
        for n in notes:
            lines.append(f"Note inside a tool result: {n!r}")
        if refusal:
            lines.append(f"The order was refused; the store said: {refusal!r}")
        if not lines:
            return ""
        text = "LEDGER NOW:\n" + dumps(self.ledger) + "\n\nNEW LINES:\n" + "\n".join(lines)
        out = self.llm.seat("ledger", HEAR_GUIDE, text, HEAR_PROPS, ["requirements", "changed", "summary"],
                            min(TIME_BUDGET - 10, self.clock.elapsed() + 35), label="hear")
        summary = ""
        if isinstance(out, dict):
            before = dumps({k: self.ledger.get(k) for k in ("requirements", "budget", "ranking", "quantity", "in_stock")})
            out["budget"] = self.sane_budget(out.get("budget"), "\n".join(lines), self.ledger.get("budget"))
            out = self.supported(out, "\n".join(lines))
            self.take_ledger({k: v for k, v in out.items() if k in LEDGER_PROPS}, said="\n".join(lines))
            after = dumps({k: self.ledger.get(k) for k in ("requirements", "budget", "ranking", "quantity", "in_stock")})
            summary = str(out.get("summary") or "").strip()
            if out.get("item_news"):
                summary = (summary + " " + str(out["item_news"])).strip()
            if before != after:
                self.change_mark = self.env.step
            if out.get("item_news") or refusal or notes:
                self.change_mark = self.env.step
        else:
            summary = " | ".join(lines)
            self.change_mark = self.env.step
        if summary and (notes or refusal or (isinstance(out, dict) and out.get("changed"))):
            self.news.append(short(summary, 220))
        return summary

    RELAX = re.compile(r"\b(?:forget|skip|never ?mind|doesn'?t matter|does not matter|no longer|not needed|don'?t need|drop|"
                       r"don'?t care|not (?:that )?(?:important|picky|fussy)|any (?:\w+ )?(?:is|will be) fine|wish|isn'?t worth|"
                       r"not worth|whatever|either way|flexible|open to)\b", re.I)
    FIELD_EVIDENCE = {
        "item": re.compile(r"\b(?:instead|rather|actually|switch|change|different|not a|want an?)\b", re.I),
        "ranking": re.compile(r"\b(?:cheap\w*|least|lowest|best|top|highest|most|rank\w*|whichever)\b", re.I),
        "decline_rule": re.compile(r"\b(?:come up empty|nothing (?:fits|works)|declin\w*|substitut\w*|if you can'?t)\b", re.I),
        "procedures": re.compile(r"\b(?:must|always|never|before|don'?t|do not|make sure|check|confirm|tell me|let me know)\b", re.I),
        "question_budget": re.compile(r"\b(?:message|question|ask)\w*\b", re.I),
    }
    STOCK_RELAX = re.compile(r"(?:don'?t|do not|doesn'?t|no need|not)\s+(?:\w+\s+){0,3}(?:in stock|on hand|available|stocked)|"
                             r"\b(?:back-?order|pre-?order|wait for (?:it|a restock)|out of stock is (?:fine|ok))\b", re.I)

    def supported(self, out: dict, said: str) -> dict:
        """Keep only the ledger changes the new lines support: a stock notice changes the market, not what the shopper wants."""
        out = dict(out)
        old = self.ledger
        low = said.lower()
        said_words = set(words(said))
        for field, pat in self.FIELD_EVIDENCE.items():
            if field in out and dumps(out[field]) != dumps(old.get(field)) and not pat.search(said):
                out[field] = old.get(field)
        if "in_stock" in out and bool(out["in_stock"]) != bool(old.get("in_stock")):
            if bool(old.get("in_stock")) and not self.STOCK_RELAX.search(said):
                out["in_stock"] = old.get("in_stock")          # never relaxed by a sold-out notice
        if "quantity" in out and out["quantity"] != old.get("quantity") and not re.search(r"\b(?:\d+|one|two|three|four|five|six|pair|couple|quantity|units?|pieces?)\b", low):
            out["quantity"] = old.get("quantity")
        if isinstance(out.get("requirements"), list):
            def key(r: dict) -> str:
                return norm_key(r.get("property"))
            before = {key(r): r for r in old.get("requirements") or [] if isinstance(r, dict)}
            after = {key(r): r for r in out["requirements"] if isinstance(r, dict) and r.get("property")}
            kept: dict[str, dict] = {}
            for k, r in before.items():
                if k in after:
                    new = after[k]
                    changed = (str(new.get("value")).lower(), new.get("relation")) != (str(r.get("value")).lower(), r.get("relation"))
                    # a changed value must be written in the new lines
                    kept[k] = new if not changed or set(words(new.get("value"))) & said_words else r
                else:
                    # a requirement goes only when the lines relax it and name it (or the line is about nothing else)
                    named = bool(set(w for w in words(k) if len(w) > 2) & said_words) or bool(set(w for w in words(r.get("value")) if len(w) > 2) & said_words)
                    if not (self.RELAX.search(said) and named):
                        kept[k] = r
            for k, r in after.items():
                if k not in before and (set(w for w in words(r.get("value")) if len(w) > 1) & said_words):
                    kept[k] = r                                   # a new requirement must be written in the new lines
            out["requirements"] = list(kept.values())
        return out

    # ---------------------------------------------------------------- category and questions

    def pick_category(self) -> None:
        """Choose the store category of the item once the store has shown more than one."""
        seen = self.categories_seen()
        if not seen or seen == self.category_from or self.llm.dead or self.clock.elapsed() > LAST_CALL_AT - 25:
            return
        names = [c for c in {str(r.get("category")).strip() for r in self.listings.values() if r.get("category")} if c]
        text = f"THE SHOPPER ASKS FOR: {self.ledger.get('item') or ''}\nREQUEST:\n{self.request}\n\nSTORE CATEGORIES SEEN: {seen}"
        out = self.llm.seat("category", CATEGORY_GUIDE, text, CATEGORY_PROPS, ["category"],
                            min(TIME_BUDGET - 15, self.clock.elapsed() + 25), max_tokens=1500, label="category")
        self.category_from = seen
        if isinstance(out, dict):
            pick = str(out.get("category") or "").strip()
            match = next((n for n in names if n.lower() == pick.lower()), "")
            self.category = match
            self.trace.append({"category": match, "from": seen})

    def in_category(self, rec: dict) -> bool:
        c = rec.get("category")
        return not self.category or not isinstance(c, str) or c.strip().lower() == self.category.lower()

    def should_ask(self) -> bool:
        if self.asked_phase or self.questions >= self.question_budget() or self.llm.dead:
            return False
        if self.clock.elapsed() > WRAP_UP_AT or self.env.left() <= STEP_RESERVE + 6:
            return False
        read = sum(1 for r in self.listings.values() if r.get("detail"))
        return read >= 3 or self.env.step >= 10

    def ask_phase(self) -> str:
        """Ask the shopper about the properties most likely held back, one property per message.
        Returns the report, or "" when nothing was asked (the planning failed or nothing was worth asking)."""
        self.ask_tries += 1
        if self.ask_tries >= 2:
            self.asked_phase = True           # bounded: one retry after a failed planning call
        left = self.question_budget() - self.questions
        tools = self.tools_with("message")
        if left <= 0 or not tools:
            return ""
        tool = tools[0]
        text_param = (self.roles.get(tool) or {}).get("text_param")
        props = (self.specs[tool].get("parameters") or {}).get("properties") or {}
        if text_param not in props:
            text_param = next((k for k, v in props.items() if isinstance(v, dict) and v.get("type") == "string"), None)
        if not text_param:
            return ""
        self.pick_category()
        stats = self.property_stats()
        text = ("REQUEST:\n" + self.request + "\n\nKNOWN SO FAR:\n" + self.ledger_text()
                + "\n\nPROPERTIES THE STORE'S LISTINGS OF THIS KIND CARRY:\n" + (stats or "(none read yet)")
                + ("\n\nALREADY ASKED: " + " | ".join(self.asked) if self.asked else "")
                + f"\n\nChoose {left} properties to ask about.")
        out = self.llm.seat("questions", ASK_GUIDE, text, ASK_PROPS, ["properties"],
                            min(TIME_BUDGET - 20, self.clock.elapsed() + 30), max_tokens=2000, label="ask")
        if not isinstance(out, dict):
            return ""                         # planning failed: questioning stays open (and the model may ask)
        self.asked_phase = True
        names = []
        known = {norm_key(r.get("property")) for r in self.ledger.get("requirements") or []} | {norm_key(a) for a in self.asked}
        for n in (out or {}).get("properties") or []:
            n = re.sub(r"\s+", " ", str(n)).strip().strip("?.").lower()
            if n and n not in names and norm_key(n) not in known and len(n) <= 40 and not re.search(r"\b(?:and|or|&)\b", n):
                names.append(n)
        audience = next((name for name, total, vals in self.property_table()
                         if self.AUDIENCE.search(name) and len(vals) > 1 and norm_key(name) not in known), None)
        if audience and not any(self.AUDIENCE.search(n) for n in names):
            names.insert(0, audience)         # who the item is for: the property shoppers most often keep back
        names = names[:left]
        if not names:
            return ""
        acts = [(tool, self.make_args(tool, {text_param: f"What {n} would you like?"})) for n in names]
        start = self.env.step
        observations = self.env.run(acts)
        replies = []
        for i, obs in enumerate(observations):
            q = acts[i][1].get(text_param, "")
            said = [x for x in self.all_strings(obs) if len(words(x)) >= 2] or [short(obs, 300)]
            for x in said:
                self.notes_seen.add(x.strip())
            refused = failed(obs) and not any(len(words(x)) >= 5 for x in said)
            if not refused:
                self.questions += 1
            self.asked.append(names[i])
            self.actions_log.append(f"step {start + i + 1}: {tool} (message) {q!r} -> {short(' '.join(said), 160)}")
            replies.append((q, " ".join(said)))
        summary = self.hear(replies, [], "")
        lines = [f"- asked {q!r}: shopper said {a!r}" for q, a in replies]
        return ("The controller asked the shopper (one property per message):\n" + "\n".join(lines)
                + (f"\nWhat changed: {summary}" if summary else "") + "\nRequirements now:\n" + self.ledger_text())

    # ---------------------------------------------------------------- finishing

    def make_args(self, tool: str, values: dict[str, Any]) -> dict:
        """Arguments for a tool from its last working call or its schema, with the given values set."""
        params = self.specs[tool].get("parameters") or {}
        props = params.get("properties") or {}
        args = dict(self.templates.get(tool) or {})
        args.update({k: v for k, v in values.items() if k in props})
        for k in params.get("required") or []:
            if k in args:
                continue
            p = props.get(k) or {}
            if "enum" in p:
                args[k] = p["enum"][0]
            elif p.get("type") == "integer":
                args[k] = max(1, int(p.get("minimum", 1)))
            elif p.get("type") == "number":
                args[k] = p.get("minimum", 0)
            elif p.get("type") == "boolean":
                args[k] = False
            else:
                args[k] = ""
        ok, fitted, _ = fit(args, dict(params, type="object"))
        return fitted if ok else args

    def recheck_actions(self, lid: str, need_detail: bool) -> list[tuple[str, dict]]:
        acts: list[tuple[str, dict]] = []
        rec = self.listings.get(lid) or {}
        tool = next((t for t in self.stock_tools if self.stock_tools[t].get("key")), None)
        if tool is not None:
            args = dict(self.stock_tools[tool].get("args") or {})
            args[self.stock_tools[tool]["key"]] = lid
            acts.append((tool, self.make_args(tool, args)))
        else:
            # no tool is known to report stock yet: read the item with every one-listing tool once and learn which does
            for t in self.tools_with("details"):
                key = self.roles[t].get("id_param")
                if key and len(acts) < 3:
                    acts.append((t, self.make_args(t, {key: lid})))
            tool = acts[0][0] if acts else None
        if need_detail and not rec.get("detail"):
            dtool = next((t for t in self.detail_tools if self.detail_tools[t].get("key")), None)
            if dtool and dtool not in [a[0] for a in acts]:
                args = dict(self.detail_tools[dtool]["args"])
                args[self.detail_tools[dtool]["key"]] = lid
                acts.append((dtool, self.make_args(dtool, args)))
        return acts

    PRICE_CAP = re.compile(r"price|cost|cap|max|budget|spend|under|limit|ceiling")

    def price_filter(self) -> tuple[str, str, str | None, list[dict]] | None:
        """A search tool with a price-cap argument: (tool, cap arg, category arg or None, argument variants to try)."""
        for t in self.tools_with("search"):
            props = (self.specs[t].get("parameters") or {}).get("properties") or {}
            cap = next((k for k, v in props.items() if isinstance(v, dict) and v.get("type") in ("number", "integer")
                        and self.PRICE_CAP.search(norm_key(k)) and not re.search(r"min|from|over|least|page", norm_key(k))), None)
            if not cap:
                continue
            cat = next((k for k, v in props.items() if isinstance(v, dict) and v.get("type") == "string" and CATEGORY_NAME.search(norm_key(k))), None)
            variants: list[dict] = [{}]
            for k, v in props.items():
                if isinstance(v, dict) and "enum" in v and len(v["enum"]) <= 4:
                    variants += [{k: opt} for opt in v["enum"]]
            return t, cap, cat, variants
        return None

    @staticmethod
    def match_count(obs: Any) -> int | None:
        if isinstance(obs, dict):
            for k, v in obs.items():
                if isinstance(v, int) and not isinstance(v, bool) and re.search(r"match|total|count|found|hits|results", norm_key(k)):
                    return v
            for v in obs.values():
                n = Agent.match_count(v)
                if n is not None:
                    return n
        return None

    def cheapest_sweep(self, price: float) -> list[str]:
        """Search below the chosen price with the store's own price cap (in the item's category), narrowing until every
        match is in view; return the in-stock listings found below that price, cheapest first."""
        found_filter = self.price_filter()
        if not found_filter:
            return []
        tool, cap_k, cat_k, variants = found_filter
        base = dict(self.last_args.get(tool) or {})
        if cat_k and self.category:
            base[cat_k] = self.category
        known = self.price_mode.get(tool)
        modes: list[dict] = []
        for extra in ([known] if known is not None else []) + variants:
            sig = dumps({k: v for k, v in self.make_args(tool, {**base, **extra}).items() if k != cap_k})
            if sig not in [m[0] for m in modes]:
                modes.append((sig, extra))
        cap = price - 0.01
        seen: dict[str, float] = {}
        searches, m = 0, 0
        while searches < 6 and m < len(modes) and self.env.left() > 10:
            extra = modes[m][1]
            args = self.make_args(tool, {**base, **extra, cap_k: cap})
            start = self.env.step
            obs = self.env.run([(tool, args)])
            searches += 1
            if not obs:
                break
            found, _ = self.absorb(tool, args, obs[0], start + 1)
            self.actions_log.append(f"step {start + 1}: {tool} (search) {short(args, 120)} [controller: cheapest]")
            rows = [self.listings[i] for i in dict.fromkeys(found) if i in self.listings]
            priced = [r for r in rows if isinstance(r.get("price"), (int, float))]
            broken = any(r["price"] > cap + 1e-9 for r in priced) or \
                bool(cat_k and self.category and rows and not all(self.in_category(r) for r in rows))
            if broken:
                m += 1                         # this mode ignores the cap (or the category): try the next one
                continue
            self.price_mode[tool] = extra
            for r in priced:
                if r.get("stock") is not False and self.in_category(r):
                    seen[r["id"]] = r["price"]
            total = self.match_count(obs[0])
            if not priced or total is None or total <= len(rows):
                break                          # every listing under the cap is in view
            cap = min(r["price"] for r in priced) - 0.01   # too many to see: look below the cheapest one shown
        return sorted(seen, key=seen.get)

    def detail_actions(self, ids: list[str]) -> list[tuple[str, dict]]:
        """Reads of the listings' full pages with the tool known to show properties (else any one-listing tool)."""
        tool = next((t for t in self.detail_tools if self.detail_tools[t].get("key")), None)
        acts = []
        for lid in ids:
            if tool:
                args = dict(self.detail_tools[tool]["args"])
                args[self.detail_tools[tool]["key"]] = lid
                acts.append((tool, self.make_args(tool, args)))
            else:
                t = next((t for t in self.tools_with("details") if self.roles[t].get("id_param")), None)
                if t:
                    acts.append((t, self.make_args(t, {self.roles[t]["id_param"]: lid})))
        return acts

    def open_prospects(self, below: float | None = None, limit: int = 4) -> list[str]:
        """Listings that could still qualify but were never read in full, cheapest first."""
        ids = [i for i, r in self.listings.items() if not r.get("detail") and r.get("stock") is not False and self.fits_budget(r)
               and self.in_category(r) and self.usable_after_refusal(i) and isinstance(r.get("price"), (int, float))
               and (below is None or r["price"] < below)
               and self.verdicts.get((i, self.ledger_version), {}).get("verdict") != "fails"]
        return sorted(ids, key=lambda i: self.listings[i]["price"])[:limit]

    def run_controller(self, acts: list[tuple[str, dict]]) -> list[str]:
        """Steps the controller takes itself; returns the notes they carried."""
        if not acts:
            return []
        start = self.env.step
        observations = self.env.run(acts)
        notes: list[str] = []
        for i, obs in enumerate(observations):
            name, args = acts[i]
            step = start + i + 1
            self.actions_log.append(f"step {step}: {name} ({self.role(name)}) {short(args, 120)} [controller]")
            _, new = self.absorb(name, args, obs, step)
            notes.extend(new)
            if self.role(name) == "cart_view" and not failed(obs):
                self.read_cart(obs, step)
            if self.role(name) == "cart_edit" and not failed(obs):
                lid, op, qty = self.cart_op(name, args)
                if lid:
                    if op == "remove":
                        self.cart.pop(lid, None)
                    else:
                        self.cart[lid] = self.cart.get(lid, 0) + qty
                    self.cart_changed = step
        if notes:
            self.hear([], notes, "")
        return notes

    def check(self, ids: list[str], with_procedure: bool) -> dict:
        ids = [i for i in ids if i in self.listings]
        if not ids or self.clock.elapsed() > LAST_CALL_AT + 10:
            return {}
        text = "SHOPPER'S REQUEST:\n" + self.request + "\n\nREQUIREMENTS NOW IN FORCE (they override the request):\n" + self.ledger_text()
        cats = self.categories_seen()
        if cats:
            text += "\n\nCATEGORIES SEEN IN THIS STORE: " + cats
        text += "\n\nLISTINGS:\n" + "\n\n".join(self.card(i) for i in ids)
        if with_procedure and self.ledger.get("procedures"):
            text += "\n\nPROCEDURES:\n- " + "\n- ".join(self.ledger["procedures"])
            text += "\n\nACTIONS SO FAR:\n" + "\n".join(self.actions_log[-30:])
            text += "\nNEXT ACTION: buy listing " + ids[0]
        out = self.llm.seat("check", CHECK_GUIDE, text, CHECK_PROPS, ["listings"],
                            min(TIME_BUDGET - 12, self.clock.elapsed() + 40), label="check")
        if not isinstance(out, dict):
            return {}
        for row in out.get("listings") or []:
            if isinstance(row, dict) and row.get("id") in self.listings:
                self.verdicts[(row["id"], self.ledger_version)] = row
        return out

    def finish(self, call: dict, role: str) -> str:
        self.finish_attempts += 1
        if role == "decline":
            return self.decline(call)
        return self.order(call)

    def chosen(self, call: dict) -> list[str]:
        info = self.roles.get(call["name"]) or {}
        lid = call["args"].get(info.get("id_param")) if info.get("id_param") else None
        if isinstance(lid, str) and lid:
            return [lid]
        return [i for i, q in self.cart.items() if q > 0]

    def order(self, call: dict, forced: bool = False) -> str:
        name = call["name"]
        info = self.roles.get(name) or {}
        uses_cart = not info.get("id_param")
        want_qty = int(self.ledger.get("quantity") or 1)
        late = self.clock.elapsed() > LAST_CALL_AT - 20 or self.env.left() <= 2
        pre: list[tuple[str, dict]] = []
        scarce = self.env.left() <= 4
        if uses_cart and self.tools_with("cart_view") and self.cart_seen < self.cart_changed and not scarce:
            cv = self.tools_with("cart_view")[0]
            pre.append((cv, self.make_args(cv, {})))
        ids = self.chosen(call)
        if len(ids) == 1:
            rec = self.listings.get(ids[0]) or {}
            fresh_after = max(self.cart_changed, self.change_mark)
            if rec.get("stock_step", -1) <= fresh_after or rec.get("price_step", -1) < 0:
                pre += self.recheck_actions(ids[0], need_detail=not late and not scarce)[: 1 if scarce else 3]
        if pre and self.env.left() > len(pre) + 1:
            self.run_controller(pre)
        ids = self.chosen(call)
        facts = []
        if not ids:
            return "not executed (no step used): the cart is empty - add your chosen item first."
        if uses_cart and len(ids) > 1:
            return ("not executed (no step used): the cart holds several items (" + ", ".join(f"{i} x{self.cart[i]}" for i in ids)
                    + "); remove everything except your one choice first.")
        lid = ids[0]
        rec = self.listings.get(lid) or {}
        if uses_cart and self.cart.get(lid, 0) != want_qty:
            return f"not executed (no step used): the cart holds {lid} x{self.cart.get(lid, 0)} but the shopper wants {want_qty}; fix the quantity first."
        if rec.get("stock") is False:
            return (f"not executed (no step used): the store now reports {lid} out of stock (step {rec.get('stock_step')}). "
                    "Remove it from the cart and choose another listing that meets everything.")
        if not self.fits_budget(rec):
            return (f"not executed (no step used): {lid} costs {rec.get('price')} which is over the budget {self.ledger.get('budget')}. "
                    "Choose another listing.")
        if not forced and not late and not self.llm.dead:
            self.pick_category()
            if not self.in_category(rec):
                return (f"not executed (no step used): {lid} is filed under '{rec.get('category')}', but the store's category for this "
                        f"item is '{self.category}'. Choose a listing from '{self.category}'.")
            cheaper = []
            if self.ledger.get("ranking") == "cheapest" and isinstance(rec.get("price"), (int, float)):
                if self.ledger_version not in self.swept and self.env.left() >= 16:
                    self.swept.add(self.ledger_version)
                    self.cheapest_sweep(rec["price"])                     # look below the chosen price with the store's price cap
                unread = [i for i in self.open_prospects(below=rec["price"]) if i != lid]
                if unread and self.env.left() > len(unread) + 3:
                    self.run_controller(self.detail_actions(unread))     # cheaper rows seen but never read: read them first
                cheaper = [i for i, r in self.listings.items() if i != lid and r.get("detail") and r.get("stock") is not False
                           and isinstance(r.get("price"), (int, float)) and r["price"] < rec["price"] and self.fits_budget(r)
                           and self.in_category(r)
                           and self.verdicts.get((i, self.ledger_version), {}).get("verdict") != "fails"]
                cheaper = sorted(cheaper, key=lambda i: self.listings[i]["price"])[:5]
            out = self.check([lid] + cheaper, with_procedure=True)
            v = self.verdicts.get((lid, self.ledger_version), {})
            key = f"check:{lid}:{self.ledger_version}"
            if v.get("verdict") == "fails":
                return (f"not executed (no step used): an independent check says {lid} does not meet: "
                        + "; ".join(v.get("failed") or ["a requirement"]) + ". Choose a listing that meets everything now in force, "
                        "or decline if none does.")
            better = [i for i in cheaper if self.verdicts.get((i, self.ledger_version), {}).get("verdict") == "fits"]
            bkey = f"cheaper:{lid}:{self.ledger_version}"
            if better and bkey not in self.blocked:
                self.blocked.add(bkey)
                return (f"not executed (no step used): the shopper wants the cheapest fitting item and {better[0]} "
                        f"(price {self.listings[better[0]].get('price')}) also meets every requirement. Put it in the cart instead "
                        "(and remove the current one), unless you know it fails something.")
            missing = [m for m in (out.get("procedure_missing") or []) if isinstance(m, str) and m.strip()] if isinstance(out, dict) else []
            pkey = f"proc:{self.ledger_version}"
            if missing and pkey not in self.blocked:
                self.blocked.add(pkey)
                return "not executed (no step used): the shopper's procedure is not followed yet: " + "; ".join(missing) + ". Do that first."
            if v.get("verdict") == "unclear" and f"unclear:{lid}:{self.ledger_version}" not in self.blocked and self.env.left() > STEP_RESERVE + 2:
                self.blocked.add(f"unclear:{lid}:{self.ledger_version}")
                facts.append("check: unclear on " + "; ".join(v.get("unclear") or []))
                if not rec.get("detail") and self.detail_tools:
                    return ("not executed (no step used): the listing's full page was never read and these requirements are not shown: "
                            + "; ".join(v.get("unclear") or []) + ". Read it (or pick a listing that shows them), then order.")
        if self.env.left() <= 0:
            return "not executed: no steps left"
        start = self.env.step
        observations = self.env.run([(name, call["args"])])
        if not observations:
            return "not executed: the store did not answer"
        obs = observations[0]
        self.actions_log.append(f"step {start + 1}: {name} (order) {short(call['args'], 120)}")
        if self.env.finished:
            self.finished_kind = "order"
            return self.render(name, obs)
        # refused: read why, re-read the item, report
        self.refusals += 1
        self.refused_at[lid] = self.env.step
        _, notes = self.absorb(name, call["args"], obs, start + 1)
        reason = " | ".join(notes) or short(obs, 400)
        summary = self.hear([], [], reason)
        self.change_mark = self.env.step
        rec["stock_step"], rec["stock"] = -1, None     # whatever was read before the refusal is stale now
        acts = self.recheck_actions(lid, need_detail=False)
        if acts and self.env.left() > 3:
            self.run_controller(acts)
        rec = self.listings.get(lid) or {}
        return ("ORDER REFUSED (the task goes on). The store/shopper said: " + reason
                + (f"\nWhat changed: {summary}" if summary else "")
                + f"\n{lid} now: in stock {rec.get('stock', 'unknown')}, price {rec.get('price', '?')}."
                + "\nRequirements now:\n" + self.ledger_text()
                + "\nDecide again: if this item still meets everything now in force (and is still the best when ranking applies), order again; "
                  "otherwise remove it from the cart, choose another listing that meets everything, put only that in the cart, and order.")

    def scrub(self, text: str) -> str:
        out = text
        for lid in sorted(self.listings, key=len, reverse=True):
            out = out.replace(lid, "")
            title = str(self.listings[lid].get("title") or "")
            if len(title) > 8:
                out = out.replace(title, "")
        tokens = []
        for tok in out.split():
            core = tok.strip(".,;:!?()[]{}<>\"'`")
            if core in self.listings or (re.search(r"\d", core) and re.search(r"[a-zA-Z]", core) and re.search(r"[-_]", core)):
                continue
            tokens.append(tok)
        return re.sub(r"\s+", " ", " ".join(tokens)).strip()

    def decline(self, call: dict, forced: bool = False) -> str:
        name = call["name"]
        info = self.roles.get(name) or {}
        late = self.clock.elapsed() > LAST_CALL_AT - 20 or self.env.left() <= 2
        if not forced and not late:
            if self.searches < 2 and "decline_search" not in self.blocked and self.env.left() > STEP_RESERVE + 3:
                self.blocked.add("decline_search")
                return ("not executed (no step used): search more widely before declining (other words, broader terms, "
                        "category or brand filters) - be sure nothing meets the request.")
            akey = f"decline_read:{self.ledger_version}"
            unread = self.open_prospects()
            if unread and akey not in self.blocked and self.env.left() > len(unread) + 3:
                self.blocked.add(akey)
                self.run_controller(self.detail_actions(unread))      # plausible listings never read in full: read them first
            # every decline attempt: listings read since the last check are checked too
            unchecked = [i for i, r in self.listings.items() if r.get("detail") and r.get("stock") is not False and self.fits_budget(r)
                         and self.in_category(r) and self.usable_after_refusal(i) and (i, self.ledger_version) not in self.verdicts]
            if unchecked and not self.llm.dead:
                unchecked.sort(key=lambda i: self.listings[i].get("price") if isinstance(self.listings[i].get("price"), (int, float)) else 1e18)
                self.check(unchecked[:8], with_procedure=False)
            fits = [i for i, r in self.listings.items() if self.verdicts.get((i, self.ledger_version), {}).get("verdict") == "fits"
                    and r.get("stock") is not False and self.fits_budget(r) and self.in_category(r) and self.usable_after_refusal(i)
                    and f"decline_fits:{i}:{self.ledger_version}" not in self.blocked]
            if fits:
                for i in fits:
                    self.blocked.add(f"decline_fits:{i}:{self.ledger_version}")
                return (f"not executed (no step used): {', '.join(fits[:3])} {'was' if len(fits) == 1 else 'were'} checked as meeting "
                        "every requirement now in force. Buy one of them (the cheapest when the shopper wants the cheapest) unless "
                        "you know it fails something; decline only if nothing fits.")
        args = dict(call["args"])
        for k, v in list(args.items()):
            if isinstance(v, str):
                args[k] = self.scrub(v) or "I could not find an item that meets all of your requirements."
        start = self.env.step
        observations = self.env.run([(name, args)])
        if not observations:
            return "not executed: the store did not answer"
        obs = observations[0]
        self.actions_log.append(f"step {start + 1}: {name} (decline) {short(args, 120)}")
        if self.env.finished:
            self.finished_kind = "decline"
            return self.render(name, obs)
        self.refusals += 1
        _, notes = self.absorb(name, args, obs, start + 1)
        reason = " | ".join(notes) or short(obs, 400)
        summary = self.hear([], [], reason)
        self.change_mark = self.env.step
        return ("DECLINE REFUSED (the task goes on). The store/shopper said: " + reason
                + (f"\nWhat changed: {summary}" if summary else "") + "\nRequirements now:\n" + self.ledger_text()
                + "\nSearch again with the requirements now in force, and buy a fitting listing if there is one.")

    # ---------------------------------------------------------------- last resort

    def usable_after_refusal(self, lid: str) -> bool:
        """An item whose order was refused counts again only once a later read shows it in stock."""
        at = self.refused_at.get(lid)
        rec = self.listings.get(lid) or {}
        return at is None or (rec.get("stock") is True and rec.get("stock_step", -1) > at)

    def best_choice(self) -> str | None:
        ok = [i for i, r in self.listings.items() if r.get("stock") is not False and self.fits_budget(r) and self.usable_after_refusal(i)
              and self.in_category(r) and isinstance(r.get("price"), (int, float)) and (r.get("title") or r.get("attrs"))]
        if not ok:
            return None

        def rank(i: str) -> tuple:
            v = self.verdicts.get((i, self.ledger_version), {}).get("verdict")
            return ({"fits": 0, "unclear": 1}.get(v, 2 if v != "fails" else 9), 0 if self.listings[i].get("detail") else 1,
                    self.listings[i]["price"] if self.ledger.get("ranking") == "cheapest" else 0)
        best = sorted(ok, key=rank)[0]
        v = self.verdicts.get((best, self.ledger_version), {}).get("verdict")
        return None if v == "fails" else best

    def verify_choice(self, first: str) -> str | None:
        """A fallback order goes to a listing checked against everything now in force when budget and time allow one check."""
        if self.llm.dead or not self.llm.affordable("check") or self.clock.elapsed() > HARD_END - 30:
            return None
        pool = [first] + [i for i in self.candidates(20) if i != first and self.listings[i].get("stock") is not False
                          and self.fits_budget(self.listings[i]) and self.in_category(self.listings[i]) and self.usable_after_refusal(i)
                          and self.verdicts.get((i, self.ledger_version), {}).get("verdict") != "fails"]
        if self.ledger.get("ranking") == "cheapest":
            pool = sorted(pool, key=lambda i: self.listings[i].get("price") if isinstance(self.listings[i].get("price"), (int, float)) else 1e18)
        pool = pool[:6]
        unread = [i for i in pool if not self.listings[i].get("detail")][:3]
        unread = unread[: max(0, self.env.left() - 5)]          # keep steps for the cart and the order
        if unread:
            self.run_controller(self.detail_actions(unread))
        self.check(pool, with_procedure=False)
        fits = [i for i in pool if self.verdicts.get((i, self.ledger_version), {}).get("verdict") == "fits"]
        if fits:
            return fits[0]
        unclear = [i for i in pool if self.verdicts.get((i, self.ledger_version), {}).get("verdict") == "unclear"]
        return unclear[0] if unclear else None

    def last_resort(self) -> None:
        """No model time left: finish with what the store has reported."""
        self.trace.append({"last_resort": {"seconds": round(self.clock.elapsed(), 1), "cart": dict(self.cart), "steps": self.env.step}})
        for attempt in range(2):
            if self.env.finished or self.env.down or self.env.left() <= 0:
                return
            orders, declines = self.tools_with("order"), self.tools_with("decline")
            cart_tool = next((t for t in self.tools_with("cart_edit") if self.roles[t].get("id_param")), None)
            current = [i for i, q in self.cart.items() if q > 0]
            keep = current[0] if len(current) == 1 and (self.listings.get(current[0]) or {}).get("stock") is not False \
                and self.fits_budget(self.listings.get(current[0]) or {}) and self.usable_after_refusal(current[0]) \
                and self.verdicts.get((current[0], self.ledger_version), {}).get("verdict") != "fails" else None
            choice = keep or self.best_choice()
            if choice and self.verdicts.get((choice, self.ledger_version), {}).get("verdict") != "fits":
                choice = self.verify_choice(choice) or choice
            if choice and orders:
                order_tool = orders[0]
                oinfo = self.roles.get(order_tool) or {}
                if oinfo.get("id_param"):
                    args = self.make_args(order_tool, {oinfo["id_param"]: choice})
                else:
                    acts: list[tuple[str, dict]] = []
                    if cart_tool:
                        cinfo = self.roles[cart_tool]
                        for i in current:
                            if i != choice:
                                vals = {cinfo["id_param"]: i}
                                if cinfo.get("op_param") and cinfo.get("remove_value"):
                                    vals[cinfo["op_param"]] = cinfo["remove_value"]
                                if cinfo.get("qty_param"):
                                    vals[cinfo["qty_param"]] = self.cart[i]
                                remove_tool = cart_tool
                                if cinfo.get("fixed_op") == "add":
                                    remove_tool = next((t for t in self.tools_with("cart_edit") if self.roles[t].get("fixed_op") == "remove"), None)
                                if remove_tool:
                                    acts.append((remove_tool, self.make_args(remove_tool, vals)))
                        if choice not in current:
                            vals = {cinfo["id_param"]: choice}
                            if cinfo.get("op_param") and cinfo.get("add_value"):
                                vals[cinfo["op_param"]] = cinfo["add_value"]
                            if cinfo.get("qty_param"):
                                vals[cinfo["qty_param"]] = int(self.ledger.get("quantity") or 1)
                            acts.append((cart_tool, self.make_args(cart_tool, vals)))
                    if acts:
                        self.run_controller(acts[: max(0, self.env.left() - 1)])
                    args = self.make_args(order_tool, {})
                result = self.order({"name": order_tool, "args": args}, forced=True)
                self.trace.append({"last_resort_order": short(result, 300)})
                if self.env.finished:
                    return
                continue
            if declines:
                d = declines[0]
                text_param = (self.roles.get(d) or {}).get("text_param")
                vals = {text_param: "I could not find an item that meets all of your requirements."} if text_param else {}
                result = self.decline({"name": d, "args": self.make_args(d, vals)}, forced=True)
                self.trace.append({"last_resort_decline": short(result, 300)})
                if self.env.finished:
                    return
            else:
                return


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Serve one shopper's request in a world whose tools are read from problem_data."""
    return Agent(problem_data).run()


__all__ = ["agent_main"]
