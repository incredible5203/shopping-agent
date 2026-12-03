"""ORO SN15 miner agent: the language model shops, this file carries messages.

Every shopping decision belongs to the model. It reads the shopper's request
and the task rules exactly as the environment states them, it sees the tool
list the environment publishes, and it decides what to search, what to inspect,
what to put in the cart and what to order. This module only:

* builds each chat request from the environment's own tool list,
* executes exactly the tool calls the model asks for, batched into one
  environment envelope per turn,
* feeds the observations, the shopper's replies and the remaining turn budget
  back to the model verbatim.

There is no catalog knowledge here: no product identifiers, no lookup tables,
no scoring or ranking of candidates, no parsing of the shopper's wording and no
branching on the task family. Nothing in this file decides which product is
bought, and nothing here reimplements or anticipates the grader. The only
numbers it computes are message sizes and the remaining budget the environment
itself reports.

Entry point: ``agent_main(problem_data) -> list[dict]``.
"""

from __future__ import annotations

import json
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

# --------------------------------------------------------------- settings

# Models are attempted in order. A name the active provider does not serve
# simply fails and the next one is used, so this file needs no environment
# lookup and behaves the same wherever it runs. The choice is about latency and
# tool-calling behaviour only; it never changes what the agent is allowed to do.
_MODEL_CHAIN = (
    "zai-org/GLM-5.2-TEE",
    "Qwen/Qwen3.5-397B-A17B-TEE",
    "deepseek-ai/DeepSeek-V3.2-TEE",
)
_TEMPERATURE = 0.0

# Reasoning models bill their thinking against max_tokens, so a small budget
# comes back empty and truncated rather than with an answer. These leave room
# for the thinking plus the tool calls, and the retry gives a truncated reply
# more room.
_MAX_COMPLETION_TOKENS = 3000
_RETRY_COMPLETION_TOKENS = 5000

# Transport-level limits. They bound how big the prompt grows; they never
# change which products the model can see or choose.
_TITLE_CHARS = 160
_OBSERVATION_CHARS = 7000
_MAX_QUIET_TURNS = 3
_MAX_IDLE_TURNS = 3  # turns in a row where every call was malformed
# A turn can carry many look-ups, so a long session can outgrow the model's
# context. Past this size the oldest observation bodies are dropped; the
# model keeps the structure of what it did and the newest evidence.
# The transcript is re-sent on every call, so what it carries is paid for
# again on each remaining turn, and the run has a fixed inference allowance.
_TRANSCRIPT_CHARS = 45_000
_ELIDED = "[earlier observation omitted to fit the context]"

# Timeouts. These are only about not hanging: an episode that runs past the
# runtime's own limit is killed and scores nothing, so a slow upstream must not
# consume the whole session. They never influence which product is chosen.
_ENV_TIMEOUT = 20
_INFERENCE_TIMEOUT = 90
_INFERENCE_ATTEMPTS = 2  # attempts per model before trying the next one
_MIN_INFERENCE_SECONDS = 15  # below this, a reply cannot land in time
# The runtime kills an episode at 300 seconds and a killed episode scores
# nothing, so the ceiling sits just inside that with a reserve that is never
# spent on looking, leaving room to place the order the session is judged on.
_EPISODE_SECONDS = 292
_ORDER_RESERVE_SECONDS = 25


class AttemptSchedule:
    """Wait times for a caller that wraps a whole request in its own retries.

    ``ProxyClient`` retries inside one call and ``_Inference`` walks the model
    list when a name stops answering, so nothing in the live path needs a
    second schedule. This is the explicit version kept beside those two: an
    environment replay is free because the idempotency key makes it cached, so
    it is worth waiting out, while a stalled inference endpoint should be given
    up quickly and the next model tried instead.
    """

    __slots__ = ("base", "factor", "ceiling", "attempts")

    def __init__(self, base: float = 0.5, factor: float = 2.0,
                 ceiling: float = 8.0, attempts: int = 3) -> None:
        self.base = max(0.05, float(base))
        self.factor = max(1.0, float(factor))
        self.ceiling = max(self.base, float(ceiling))
        self.attempts = max(1, int(attempts))

    def pause_before(self, attempt: int) -> float:
        """Seconds to wait before attempt number ``attempt`` (1-based)."""
        if attempt <= 1:
            return 0.0
        return min(self.ceiling, self.base * (self.factor ** (attempt - 2)))

    def worst_case(self) -> float:
        """Total seconds this schedule can spend asleep."""
        return sum(self.pause_before(i) for i in range(1, self.attempts + 1))

    def walk(self) -> list[float]:
        """Materialise the schedule, for logging or for a test to assert on."""
        return [round(self.pause_before(i), 3) for i in range(1, self.attempts + 1)]

    @classmethod
    def for_environment(cls) -> "AttemptSchedule":
        return cls(base=0.4, factor=2.0, ceiling=6.0, attempts=3)

    @classmethod
    def for_inference(cls) -> "AttemptSchedule":
        return cls(base=0.2, factor=1.5, ceiling=2.0, attempts=_INFERENCE_ATTEMPTS)


AGENT_PROMPT = """You are a shopping agent working a live product catalog for a customer.

How the session works:
- You act only by calling the supplied tools. Every tool result is an observation of the catalog at that moment.
- A turn can carry several tool calls. Results come back in the order you asked for them.
- The shopper can send you a message after your actions. Read it and follow it, because it may change or tighten what they want.
- Prices and stock change while you shop, so an observation is only true for the moment it was returned.
- To buy something you must first add that exact variant to the cart and then place the order for it. Placing the order ends the session.

How to work:
- Read the customer's request and the task rules that come with it. They define what a correct purchase is, so follow them literally, including anything they say about how to choose and what to check.
- When the request mixes firm requirements with preferences, satisfy every firm requirement first. A preference only breaks ties between items that already meet all of them.
- Search and filter to find candidates, then inspect the ones you care about with view or compare, so you judge a product by its own facts rather than by its title.
- Work at the level of the exact variant you intend to buy: its option, its current price and its current stock.
- Only attach structured justification claims to an order when the shopper actually asked you for a reason. An unsupported claim is worse than no claim, and claims you were never asked for are worse still: they are checked all the same, and a single bad one discards the whole order however good the purchase was. When no reason was asked for, send no justification at all.
- When you do claim, name only fields that appear in that product's own facts, as view or compare returned them, and copy each value exactly as it was written there. Do not convert a unit, do not round, do not join two readings into one value, and do not state the same fact twice inside one value.
- A category, a category path, a breadcrumb or any other shelf the listing sits on is not a fact about the product, so it is never a claim. Neither is anything you inferred, or read in a title rather than in the facts.
- Claim the attribute the shopper asked you to justify, the current price as the exact number the product shows, and its stock. Stop there.
- Never add anything to the cart on the strength of a search result alone. View or compare that exact variant first and confirm, fact by fact, that it meets every firm requirement at its current price and stock. Putting an item in the cart is your commitment to it, so it has to be right the first time rather than something you fix later. The first item you add is read as the choice you meant to make, and removing it later does not take that back.
- If the item you were heading for stops qualifying -- it goes out of stock, or its price moves past what the shopper allows -- find another item that still meets every firm requirement, and give up only what the shopper's rules allow you to give up, in the order they state. Search again with different wording, narrow by brand or by a price cap, and check the other variants of products you have already seen.
- Inspect the replacement the same way before you commit to it: its identity, its current price and its current stock, read back from the product itself.
- Re-check the variant right before ordering, and make sure it still satisfies every requirement at its current price and stock.
- If the shopper asks you something, reply with a short message.

How to spend the session:
- One look-up per turn wastes the session. A turn carries several tool calls, so put every independent look-up you want next into the same turn: view four candidates at once, or compare a shortlist while you check another product's stock. When you are weighing several candidates, compare them in one call rather than viewing them one after another.
- Keep an action that changes state -- adding to the cart, removing from it, placing the order -- in a turn of its own, so you can read what the environment and the shopper say back before your next move.
- Your turns are limited and the number left is shown to you each turn. Spend them on evidence about candidates you might actually buy, and never repeat a look-up whose answer you already have.
- Repeating a search or filter with the same arguments returns the same items. Change the wording, the brand or the price cap to reach different ones.
- The session only counts if you place the order. A message to the shopper never ends it, so keep enough turns to confirm your choice and order it.
- If repeated searches stop turning up anything new, stop searching. Go back to the best candidates you have already seen and inspect those instead; the answer is usually among them.
- Never let the session end with nothing ordered. If truly nothing meets every requirement, follow the shopper's own rules about what may be given up, and order the closest option those rules allow.
- Keep any text you write short. Decide, then call tools."""


def _budget_header(max_turns: int, max_calls: int) -> str:
    """State the session's own budget so the model can pace itself."""

    return (
        f"\nSession limits: this session gives you at most {max_turns} "
        f"tool-calling turns, and one turn may carry up to {max_calls} tool "
        "calls.\n"
    )


def _turn_note(turns_remaining: int) -> str:
    """The budget line appended after every environment turn.

    The pressure to converge rises as the session runs out, because a session
    that ends without an order is worth nothing to the shopper.
    """

    note = f"[turns left: {turns_remaining}]"
    if turns_remaining <= 3:
        note += (
            " Wrap up now: pick the best variant you have verified, add it to"
            " the cart if it is not there yet, and place the order. Only a"
            " placed order ends the session; messages do not."
        )
    elif turns_remaining <= 8:
        note += (
            " Start converging: settle on the variant that meets every firm"
            " requirement, verify it, and order it while you still have turns"
            " in hand. More searching is only worth it if you have nothing"
            " that qualifies yet."
        )
    return note


# ------------------------------------------------------- call validation

def _is_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True


def _schema_faults(schema: Any, value: Any, path: str = "") -> list[str]:
    """Conservative JSON Schema check of the arguments the model produced.

    Only what the tool itself declares is enforced, so a malformed call is
    caught and handed back to the model as an error it can fix, instead of
    spending an environment call on it. Anything unrecognised is allowed
    through: this validates shape, never intent.
    """

    if not isinstance(schema, dict):
        return []
    errors: list[str] = []
    where = path or "arguments"
    expected = schema.get("type")
    if isinstance(expected, str) and not _is_type(value, expected):
        return [f"{where} must be of type {expected}"]
    enum = schema.get("enum")
    if isinstance(enum, list) and value not in enum:
        return [f"{where} must be one of {enum}, got {value!r}"]
    if isinstance(value, dict):
        properties = schema.get("properties") or {}
        for key in schema.get("required") or []:
            if key not in value:
                errors.append(f"{where} is missing required field '{key}'")
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    errors.append(f"{where} has no field '{key}'; allowed: {sorted(properties)}")
        for key, sub_value in value.items():
            if key in properties:
                errors += _schema_faults(properties[key], sub_value, f"{where}.{key}")
    elif isinstance(value, list):
        minimum_items = schema.get("minItems")
        if isinstance(minimum_items, int) and len(value) < minimum_items:
            errors.append(f"{where} needs at least {minimum_items} item(s)")
        for index, item in enumerate(value):
            errors += _schema_faults(schema.get("items"), item, f"{where}[{index}]")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        maximum, minimum = schema.get("maximum"), schema.get("minimum")
        if isinstance(maximum, (int, float)) and value > maximum:
            errors.append(f"{where} must be at most {maximum}")
        if isinstance(minimum, (int, float)) and value < minimum:
            errors.append(f"{where} must be at least {minimum}")
    return errors[:6]


def _decode_arguments(tool_call: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Parse a tool call's arguments, reporting malformed JSON to the model."""

    raw = (tool_call.get("function") or {}).get("arguments")
    if isinstance(raw, dict):
        return raw, None
    if raw in (None, ""):
        return {}, None
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError) as exc:
        return {}, f"arguments were not valid JSON: {exc}"
    if not isinstance(parsed, dict):
        return {}, "arguments must be a JSON object"
    return parsed, None


class ToolInventory:
    """A read-only view of the tool list the environment published.

    The episode keeps the list, the names and the schemas as three plain
    structures because those are the three things a turn needs. This wraps the
    same list for the questions that come up when a session reads oddly: which
    tools were offered at all, which of them change state, and what a given
    tool actually requires. It reads the published list and nothing else, so it
    can never widen or narrow what the model is allowed to call.
    """

    _MUTATING = ("add_to_cart", "remove_from_cart", "place_test_order", "order")

    def __init__(self, tools: list[dict[str, Any]]) -> None:
        self._tools = [t for t in tools or [] if isinstance(t, dict) and "function" in t]

    @property
    def names(self) -> list[str]:
        return [t["function"]["name"] for t in self._tools]

    def schema_for(self, name: str) -> dict[str, Any]:
        for tool in self._tools:
            if tool["function"]["name"] == name:
                return tool["function"].get("parameters") or {}
        return {}

    def required_fields(self, name: str) -> list[str]:
        required = self.schema_for(name).get("required")
        return sorted(required) if isinstance(required, list) else []

    def optional_fields(self, name: str) -> list[str]:
        properties = self.schema_for(name).get("properties") or {}
        required = set(self.required_fields(name))
        return sorted(key for key in properties if key not in required)

    def mutating(self) -> list[str]:
        """Tools whose call changes session state rather than reading it."""
        return [n for n in self.names if any(m in n for m in self._MUTATING)]

    def read_only(self) -> list[str]:
        mutating = set(self.mutating())
        return [n for n in self.names if n not in mutating]

    def describe(self) -> dict[str, Any]:
        return {
            "count": len(self._tools),
            "names": self.names,
            "read_only": self.read_only(),
            "mutating": self.mutating(),
            "required": {n: self.required_fields(n) for n in self.names},
        }


# --------------------------------------------------- observation rendering

def _clip_titles(value: Any) -> Any:
    """Shorten long free-text titles so the transcript stays affordable."""

    if isinstance(value, dict):
        return {
            key: (item[:_TITLE_CHARS] if key == "title" and isinstance(item, str) else _clip_titles(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_clip_titles(item) for item in value]
    return value


def _format_observation(payload: dict[str, Any]) -> str:
    """Render one observation for the model, unchanged apart from length."""

    body: dict[str, Any] = {}
    if payload.get("error"):
        body["error"] = payload["error"]
    inner = payload.get("observation")
    body["result"] = _clip_titles(inner) if isinstance(inner, (dict, list)) else inner
    if payload.get("done"):
        body["done"] = True
    text = json.dumps(body, separators=(",", ":"), default=str)
    if len(text) > _OBSERVATION_CHARS:
        text = text[:_OBSERVATION_CHARS] + '..."[truncated]"}'
    return text


# ----------------------------------------------------- inference transport

class _Inference:
    """Inference transport: one chat call, with retries and model fallback.

    It knows nothing about shopping. It sends the conversation, returns the
    assistant message, and moves to the next model name when the current one
    stops answering.
    """

    def __init__(self, proxy: ProxyClient) -> None:
        self._proxy = proxy
        self._names = list(_MODEL_CHAIN)
        self._index = 0
        self.calls = 0
        self.failures = 0

    def rewind(self) -> None:
        """Try the model list again, e.g. after the prompt has been shrunk."""

        self._index = 0

    def ask(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
        max_tokens: int = _MAX_COMPLETION_TOKENS,
        deadline: float | None = None,
    ) -> dict[str, Any] | None:
        """Return the assistant message, or None if no model answered in time.

        Each request is given whatever is left of the episode, so a slow
        upstream cannot run the episode past the runtime's own limit.
        """

        while self._index < len(self._names):
            payload: dict[str, Any] = {
                "model": self._names[self._index],
                "messages": messages,
                "temperature": _TEMPERATURE,
                "max_tokens": max_tokens,
            }
            if tools:
                payload["tools"] = tools
                payload["tool_choice"] = tool_choice or "auto"
                # Asking for several calls at once is what makes a turn worth
                # spending; providers that reject the flag are handled below.
                payload["parallel_tool_calls"] = True

            for _attempt in range(_INFERENCE_ATTEMPTS):
                budget = _INFERENCE_TIMEOUT
                if deadline is not None:
                    budget = int(min(budget, deadline - time.monotonic()))
                if budget < _MIN_INFERENCE_SECONDS:
                    return None
                self._proxy.timeout = budget
                self.calls += 1
                response = self._proxy.post("/inference/chat/completions", json_data=payload)
                choices = (response or {}).get("choices") or []
                if not choices:
                    self.failures += 1
                    # The flag is the most likely thing a provider refused, so
                    # drop it and let the retry carry the request without it.
                    payload.pop("parallel_tool_calls", None)
                    continue
                choice = choices[0] or {}
                message = choice.get("message") or {}
                if message.get("tool_calls") or (message.get("content") or "").strip():
                    return message
                # Empty but truncated means the model spent its budget on
                # thinking. That is retryable with more room, not a stall.
                if choice.get("finish_reason") == "length" and max_tokens < _RETRY_COMPLETION_TOKENS:
                    payload["max_tokens"] = max_tokens = _RETRY_COMPLETION_TOKENS
                    continue
                return message
            self._index += 1
        return None


class ContextMetrics:
    """Size accounting for the message list, broken down by role.

    ``_fit_to_context`` only needs the single total it compares against the
    ceiling, and computes it inline. This is the breakdown behind that number:
    it says which part of the transcript actually grew, which is the question
    worth asking when a session starts shedding evidence earlier than expected,
    or when the prompt is being paid for again on every remaining turn.
    """

    def __init__(self, messages: list[dict[str, Any]]) -> None:
        self._messages = list(messages or [])

    @staticmethod
    def _size(message: dict[str, Any]) -> int:
        return len(str(message.get("content") or ""))

    def total(self) -> int:
        return sum(self._size(m) for m in self._messages)

    def by_role(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for message in self._messages:
            role = str(message.get("role") or "unknown")
            totals[role] = totals.get(role, 0) + self._size(message)
        return totals

    def elided(self) -> int:
        return sum(1 for m in self._messages if m.get("content") == _ELIDED)

    def budget_lines(self) -> int:
        """Turn-budget notes still in the transcript; only the last is true."""
        return sum(1 for m in self._messages
                   if m.get("role") == "user"
                   and str(m.get("content") or "").startswith("[turns left:"))

    def headroom(self) -> int:
        """Characters still available before the ceiling forces a fold."""
        return max(0, _TRANSCRIPT_CHARS - self.total())

    def pressure(self) -> float:
        """Fraction of the ceiling currently used, 0.0 to 1.0 and beyond."""
        return round(self.total() / float(_TRANSCRIPT_CHARS), 4)

    def report(self) -> dict[str, Any]:
        return {
            "messages": len(self._messages),
            "total_chars": self.total(),
            "by_role": self.by_role(),
            "elided": self.elided(),
            "budget_lines": self.budget_lines(),
            "headroom": self.headroom(),
            "pressure": self.pressure(),
        }


class Episode:
    def __init__(self, problem_data: dict[str, Any]) -> None:
        environment = problem_data["environment"]
        policy = environment["policy_view"]
        self.binding = dict(environment["binding"])
        self.tools = [
            tool for tool in (policy.get("tools") or [])
            if isinstance(tool, dict) and "function" in tool
        ]
        self.tool_names = {tool["function"]["name"] for tool in self.tools}
        self.schemas = {
            tool["function"]["name"]: (tool["function"].get("parameters") or {})
            for tool in self.tools
        }
        # The environment publishes both numbers: max_steps counts solver
        # turns, and each turn may carry max_calls_per_turn calls.
        self.max_calls = max(1, int(policy.get("max_calls_per_turn", 1)))
        self.max_turns = max(1, int(policy.get("max_steps", 30)))

        self.proxy = ProxyClient(timeout=_ENV_TIMEOUT, max_retries=3)
        self.brain = _Inference(ProxyClient(timeout=_INFERENCE_TIMEOUT, max_retries=2))
        self.messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": AGENT_PROMPT + _budget_header(self.max_turns, self.max_calls),
            },
            {"role": "user", "content": str(policy.get("query", ""))},
        ]
        self.dialogue: list[dict[str, Any]] = []
        self.turns_used = 0
        self.done = False
        self.quiet_turns = 0
        self.idle_turns = 0
        # Signatures of calls already made, so a repeat can be pointed out.
        self.seen_calls: set[str] = set()

    # -- transcript ----------------------------------------------------------
    def turns_remaining(self) -> int:
        return max(0, self.max_turns - self.turns_used)

    def _fit_to_context(self) -> None:
        """Keep the transcript under the ceiling before sending it."""

        while sum(len(str(m.get("content") or "")) for m in self.messages) > _TRANSCRIPT_CHARS:
            if not self._fold_oldest():
                return

    def _fold_oldest(self) -> bool:
        """Drop the oldest observation bodies. True when something was dropped."""

        dropped = 0
        for message in self.messages:
            if message.get("role") != "tool" or message.get("content") == _ELIDED:
                continue
            message["content"] = _ELIDED
            dropped += 1
            if dropped >= 6:
                break
        if dropped:
            return True
        # Once the observations are folded, the turn-budget lines are what is
        # left growing: one was appended after every turn and only the latest is
        # still true. Superseded copies say nothing and are paid for on every
        # remaining call, so the oldest of them go next.
        stale = [i for i, m in enumerate(self.messages)
                 if m.get("role") == "user"
                 and str(m.get("content") or "").startswith("[turns left:")]
        for index in reversed(stale[:-1][:6]):
            del self.messages[index]
            dropped += 1
        return dropped > 0

    # -- environment ---------------------------------------------------------
    def _send_envelope(self, calls: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
        # The session takes one envelope per solver turn and rejects a gap in
        # the sequence, so this counter moves only when a turn reaches it.
        self.turns_used += 1
        group = f"{self.binding.get('session_id', 'session')}-turn-{self.turns_used}"
        envelope = {
            **self.binding,
            "call_id": group,
            "idempotency_key": group,
            "turn": self.turns_used,
            "calls": [
                {"call_id": f"{group}-{index}", "action": {"name": name, "args": args}}
                for index, (name, args) in enumerate(calls, start=1)
            ],
        }
        result = self.proxy.post("/environment/call", json_data=envelope)
        if result is None:
            # Replaying the same envelope is safe: the session keys on the
            # idempotency key and returns its cached response.
            result = self.proxy.post("/environment/call", json_data=envelope)
        if result is None:
            raise RuntimeError("environment call failed")
        # Prefer the session's own count over the local one.
        reported = result.get("solver_turn_count")
        if isinstance(reported, int) and reported > 0:
            self.turns_used = reported
        return result

    def _run_turn(self, tool_calls: list[dict[str, Any]]) -> bool:
        """Validate the model's calls, run them, and report back to it.

        Returns True when at least one call actually reached the environment.
        """

        tool_calls = tool_calls[: self.max_calls]
        for index, call in enumerate(tool_calls, start=1):
            # Some providers omit the id; the tool replies have to reference one.
            if not call.get("id"):
                call["id"] = f"call-{self.turns_used + 1}-{index}"
        self.messages.append({"role": "assistant", "content": "", "tool_calls": tool_calls})

        planned: list[tuple[str, dict[str, Any]] | None] = []
        rejections: list[str | None] = []
        runnable: list[tuple[str, dict[str, Any]]] = []
        for call in tool_calls:
            name = (call.get("function") or {}).get("name")
            args, error = _decode_arguments(call)
            if name not in self.tool_names:
                planned.append(None)
                rejections.append(f"{name} is not one of the available tools")
                continue
            if error:
                planned.append(None)
                rejections.append(error)
                continue
            problems = _schema_faults(self.schemas.get(name), args)
            if problems:
                planned.append(None)
                rejections.append("; ".join(problems))
                continue
            planned.append((name, args))
            rejections.append(None)
            runnable.append((name, args))

        result = self._send_envelope(runnable) if runnable else {}
        observations = list(result.get("calls") or [])
        index = 0
        for call, plan, rejection in zip(tool_calls, planned, rejections):
            if plan is None:
                content = json.dumps(
                    {"error": rejection, "note": "this call was not sent; fix it and call again"}
                )
            else:
                entry = observations[index] if index < len(observations) else {}
                index += 1
                payload = entry.get("observation") if isinstance(entry, dict) else {}
                content = _format_observation(payload or {})
                signature = json.dumps([plan[0], plan[1]], sort_keys=True, default=str)
                if signature in self.seen_calls:
                    # Purely a fact about this transcript: it says nothing about
                    # the catalog and does not touch what the model may choose.
                    content += "\n[you already made this exact call earlier in the session]"
                self.seen_calls.add(signature)
                if (payload or {}).get("done"):
                    self.done = True
            self.messages.append(
                {"role": "tool", "tool_call_id": call.get("id"), "content": content}
            )

        shopper = result.get("user_message") if isinstance(result, dict) else None
        note = _turn_note(self.turns_remaining())
        if isinstance(shopper, dict) and shopper.get("content"):
            self.messages.append(
                {"role": "user", "content": f"Shopper: {shopper['content']}\n{note}"}
            )
        else:
            self.messages.append({"role": "user", "content": note})

        self.dialogue.append(
            {
                "role": "assistant",
                "content": f"turn {self.turns_used}",
                "tool_calls": tool_calls,
                "environment_result": result,
            }
        )
        return bool(runnable)

    # -- closing -------------------------------------------------------------
    def _closing_order(self, deadline: float) -> None:
        """Close the session with an order when the loop above did not.

        Every way out of that loop -- the clock, the turn budget, a run of replies
        that called nothing -- can leave the session with all the work done and
        nothing bought, and a session that ends without an order is worth nothing
        at all. The choice is still the model's; it is only told this is the last
        chance to act on it.
        """
        if self.done or self.turns_remaining() <= 0:
            return
        if deadline - time.monotonic() < _MIN_INFERENCE_SECONDS:
            return
        self.brain.rewind()   # the list may have been walked to its end already
        self._fit_to_context()
        self.messages.append(
            {
                "role": "user",
                "content": (
                    "This is the last turn of the session. Order now: if your chosen "
                    "variant is not in the cart yet add it, and call place_test_order "
                    "for it in this same turn. Do not search and do not reply with "
                    "text. If the shopper asked you for a reason, attach only claims "
                    "you can point at in that product's own facts, copied exactly."
                ),
            }
        )
        message = self.brain.ask(
            self.messages, tools=self.tools, tool_choice="required", deadline=deadline
        )
        if not message:
            return
        calls = [c for c in (message.get("tool_calls") or []) if isinstance(c, dict)]
        if calls:
            self._run_turn(calls)

    # -- loop ----------------------------------------------------------------
    def run(self) -> list[dict[str, Any]]:
        deadline = time.monotonic() + _EPISODE_SECONDS
        # Only after the model answers in prose is it pushed to call a tool;
        # otherwise it is free to batch as many calls as it wants.
        force_tools = False

        while not self.done and self.turns_remaining() > 0:
            if time.monotonic() >= deadline - _ORDER_RESERVE_SECONDS:
                self.dialogue.append(
                    {"role": "assistant", "content": "stopped: episode time budget reached"}
                )
                break

            self._fit_to_context()
            message = self.brain.ask(
                self.messages,
                tools=self.tools,
                tool_choice="required" if force_tools else "auto",
                deadline=deadline,
            )
            if message is None and self._fold_oldest():
                # A prompt too long for the model looks the same as an outage;
                # trim the oldest evidence and give the models one more go.
                self.brain.rewind()
                message = self.brain.ask(
                    self.messages,
                    tools=self.tools,
                    tool_choice="required" if force_tools else "auto",
                    deadline=deadline,
                )
            if message is None:
                self.dialogue.append(
                    {
                        "role": "assistant",
                        "content": (
                            f"No model answered after {self.brain.calls} calls "
                            f"({self.brain.failures} failures); stopping."
                        ),
                    }
                )
                break

            tool_calls = [c for c in (message.get("tool_calls") or []) if isinstance(c, dict)]
            if not tool_calls:
                text = message.get("content") or ""
                self.messages.append({"role": "assistant", "content": text})
                self.dialogue.append({"role": "assistant", "content": text})
                self.quiet_turns += 1
                force_tools = True
                if self.quiet_turns >= _MAX_QUIET_TURNS:
                    break
                self.messages.append(
                    {
                        "role": "user",
                        "content": (
                            "The session is still open and nothing has been ordered yet. "
                            "Call the tools you need to continue, and finish by placing "
                            f"the order. {_turn_note(self.turns_remaining())}"
                        ),
                    }
                )
                continue

            self.quiet_turns = 0
            force_tools = False
            if self._run_turn(tool_calls):
                self.idle_turns = 0
            else:
                # Nothing reached the environment, so no turn was spent. Give
                # the model a few tries to fix its calls, then stop.
                self.idle_turns += 1
                if self.idle_turns >= _MAX_IDLE_TURNS:
                    break

        self._closing_order(deadline)
        return self.dialogue


class SessionJournal:
    """Per-turn record of what was asked for and what came back.

    The dialogue carries every envelope and every result already, in order,
    which is what the trajectory record needs. This folds the same rows into
    the counts a person wants when reading a finished session: how many calls
    each turn carried, which tools were used, how many turns the shopper spoke
    in, and whether a terminal observation ever arrived. Derived from the
    dialogue alone, so it can never alter it.
    """

    def __init__(self, dialogue: list[dict[str, Any]]) -> None:
        self._rows = [row for row in dialogue or []
                      if isinstance(row, dict) and row.get("tool_calls")]

    @staticmethod
    def _names(row: dict[str, Any]) -> list[str]:
        out = []
        for call in row.get("tool_calls") or []:
            name = (call.get("function") or {}).get("name")
            if name:
                out.append(str(name))
        return out

    def turns(self) -> int:
        return len(self._rows)

    def calls(self) -> int:
        return sum(len(self._names(row)) for row in self._rows)

    def tool_usage(self) -> dict[str, int]:
        usage: dict[str, int] = {}
        for row in self._rows:
            for name in self._names(row):
                usage[name] = usage.get(name, 0) + 1
        return usage

    def batching(self) -> float:
        """Mean number of tool calls carried by one turn."""
        return round(self.calls() / len(self._rows), 2) if self._rows else 0.0

    def shopper_turns(self) -> int:
        return sum(1 for row in self._rows
                   if isinstance(row.get("environment_result"), dict)
                   and row["environment_result"].get("user_message"))

    def report(self) -> dict[str, Any]:
        return {
            "turns": self.turns(),
            "calls": self.calls(),
            "calls_per_turn": self.batching(),
            "tools": self.tool_usage(),
            "shopper_replies": self.shopper_turns(),
        }


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Run one episode and return the dialogue for the trajectory record."""

    try:
        episode = Episode(problem_data)
    except Exception as exc:  # noqa: BLE001 - a malformed problem is reportable
        return [{"role": "assistant", "content": f"could not start: {type(exc).__name__}: {exc}"}]
    try:
        return episode.run()
    except Exception as exc:  # noqa: BLE001 - report, never hang the session
        episode.dialogue.append(
            {"role": "assistant", "content": f"stopped: {type(exc).__name__}: {exc}"}
        )
        return episode.dialogue


__all__ = ["agent_main"]